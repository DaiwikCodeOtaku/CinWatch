# CinWatch

CinWatch is a movie discovery web app built on the MovieLens `ml-latest-small` dataset. Search for a movie, select it, and get ten similar films ranked by the project's hybrid content based recommender.

## Project layout

```text
backend/              FastAPI application and reusable recommender module
  app/
  artifacts/          Generated sparse matrix and fitted TF-IDF vectorizer
frontend/             Next.js, TypeScript and Tailwind user interface
data/raw/ml-latest-small/  MovieLens CSV files
notebooks/            Original EDA and content based notebooks (preserved)
```

## Architecture and model

The API loads the MovieLens movie and tag CSVs. On its first start, it applies the feature pipeline from `notebooks/02_content_based.ipynb`: 20 one hot genre features, TF-IDF features from tags grouped by `movieId`, and a sparse horizontal combination of both. It stores the combined matrix as compressed SciPy NPZ, the fitted vectorizer with joblib, and movie metadata with an explicit `matrix_index` column. Later starts load these artifacts without rebuilding the features. Delete `backend/artifacts/` to regenerate them from the CSVs.

Cosine similarity ranks the combined vectors. The selected movie is excluded from the results. The matrix row is looked up through the persisted movie metadata, so metadata and feature rows remain in the same CSV order used to build the matrix.

### API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Backend/model status and movie count |
| GET | `/api/movies/search?q=toy` | Case insensitive partial title search |
| GET | `/api/movies/{movie_id}/recommendations` | Ten ranked similar movies |

## Run locally

Requirements: Python 3.10+ and Node.js 18.18+.

### Backend

From the project root:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

The first backend start builds the sparse model artifacts and can take a little longer. The API is at `http://localhost:8000`; interactive API documentation is at `/docs`.

### Frontend

In another terminal:

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`. The frontend reads `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000`).

## Configuration

Backend settings can be supplied as environment variables. `backend/.env.example` documents the options; FastAPI does not load dotenv automatically, so export them in the shell or use your preferred environment loader.

- `CINWATCH_DATA_DIR`: directory containing MovieLens CSV files (default: repository `data/raw/ml-latest-small`).
- `CINWATCH_ARTIFACT_DIR`: directory for generated artifacts (default: `backend/artifacts`).
- `CINWATCH_CORS_ORIGINS`: comma separated allowed browser origins (default: `http://localhost:3000`).
- `NEXT_PUBLIC_API_BASE_URL`: frontend's FastAPI base URL.

The original notebooks are unchanged. This version uses no database, authentication, or mock recommendation data.
