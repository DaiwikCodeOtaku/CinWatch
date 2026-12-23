"""Notebook-compatible hybrid movie recommender with cached sparse artifacts."""
from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import hstack, load_npz, save_npz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("CINWATCH_DATA_DIR", ROOT / "data/raw/ml-latest-small"))
ARTIFACT_DIR = Path(os.getenv("CINWATCH_ARTIFACT_DIR", ROOT / "backend/artifacts"))
ARTIFACT_VERSION = "1"


class MovieNotFoundError(LookupError):
    pass


class MovieRecommender:
    def __init__(self) -> None:
        self._lock = Lock()
        self.movies: pd.DataFrame | None = None
        self.matrix = None
        self.ready = False
        self._load_or_build()

    def _load_or_build(self) -> None:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        metadata_path = ARTIFACT_DIR / "movies.csv"
        matrix_path = ARTIFACT_DIR / "combined_matrix.npz"
        model_path = ARTIFACT_DIR / "tfidf_vectorizer.joblib"
        manifest_path = ARTIFACT_DIR / "manifest.json"
        valid = all(p.exists() for p in (metadata_path, matrix_path, model_path, manifest_path))
        if valid:
            try:
                manifest = json.loads(manifest_path.read_text())
                valid = manifest.get("version") == ARTIFACT_VERSION
            except (OSError, json.JSONDecodeError):
                valid = False
        if valid:
            self.movies = pd.read_csv(metadata_path)
            self.matrix = load_npz(matrix_path).tocsr()
            joblib.load(model_path)  # Keep the fitted notebook vectorizer available for reuse.
            if self.matrix.shape[0] == len(self.movies):
                self.ready = True
                return
        self._build_artifacts(metadata_path, matrix_path, model_path, manifest_path)

    def _build_artifacts(self, metadata_path: Path, matrix_path: Path, model_path: Path, manifest_path: Path) -> None:
        movies_path, tags_path = DATA_DIR / "movies.csv", DATA_DIR / "tags.csv"
        if not movies_path.exists() or not tags_path.exists():
            raise FileNotFoundError(f"MovieLens movies.csv and tags.csv are required in {DATA_DIR}")
        movies = pd.read_csv(movies_path)
        tags = pd.read_csv(tags_path)
        # Preserve CSV row order exactly, matching the notebook's movies.iloc[index] mapping.
        movies = movies[["movieId", "title", "genres"]].reset_index(drop=True)
        genres = movies["genres"].fillna("").str.split("|").explode().unique()
        genre_matrix = np.zeros((len(movies), len(genres)), dtype=np.float32)
        genre_to_index = {genre: i for i, genre in enumerate(genres)}
        for row, row_genres in enumerate(movies["genres"].fillna("").str.split("|")):
            for genre in row_genres:
                if genre in genre_to_index:
                    genre_matrix[row, genre_to_index[genre]] = 1.0
        tag_text = tags.groupby("movieId")["tag"].agg(lambda values: ", ".join(values.astype(str)))
        movies["tag"] = movies["movieId"].map(tag_text).fillna("")
        vectorizer = TfidfVectorizer()
        tag_matrix = vectorizer.fit_transform(movies["tag"])
        matrix = hstack([genre_matrix, tag_matrix], format="csr", dtype=np.float32)
        # Movie row index is persisted explicitly to make matrix alignment inspectable.
        movies.insert(0, "matrix_index", np.arange(len(movies), dtype=np.int32))
        movies.to_csv(metadata_path, index=False)
        save_npz(matrix_path, matrix, compressed=True)
        joblib.dump(vectorizer, model_path, compress=3)
        manifest_path.write_text(json.dumps({"version": ARTIFACT_VERSION, "movie_count": len(movies), "feature_count": matrix.shape[1]}))
        self.movies, self.matrix, self.ready = movies, matrix, True

    def search(self, query: str, limit: int = 20) -> list[dict]:
        assert self.movies is not None
        q = query.strip()
        if not q:
            return []
        rows = self.movies[self.movies["title"].str.contains(q, case=False, na=False, regex=False)].head(limit)
        return [{"movieId": int(r.movieId), "title": str(r.title), "genres": str(r.genres)} for r in rows.itertuples()]

    def recommend(self, movie_id: int, top_n: int = 10) -> list[dict]:
        assert self.movies is not None and self.matrix is not None
        selected = self.movies[self.movies["movieId"] == movie_id]
        if selected.empty:
            raise MovieNotFoundError(movie_id)
        index = int(selected.iloc[0]["matrix_index"])
        with self._lock:
            scores = cosine_similarity(self.matrix[index], self.matrix).ravel()
        scores[index] = -1.0
        indices = np.argsort(scores)[::-1][:top_n]
        return [{"movieId": int(self.movies.iloc[i]["movieId"]), "title": str(self.movies.iloc[i]["title"]),
                 "genres": str(self.movies.iloc[i]["genres"]), "similarity": float(scores[i])} for i in indices]


_instance: MovieRecommender | None = None


def get_recommender() -> MovieRecommender:
    global _instance
    if _instance is None:
        _instance = MovieRecommender()
    return _instance
