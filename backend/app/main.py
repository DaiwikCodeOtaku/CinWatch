from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .recommender import MovieNotFoundError, get_recommender


class Movie(BaseModel):
    movieId: int
    title: str
    genres: str


class Recommendation(Movie):
    similarity: float


class Health(BaseModel):
    status: str
    recommender_ready: bool
    movie_count: int


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_recommender()
    yield


app = FastAPI(title="CinWatch Movie Recommendations", version="1.0.0", lifespan=lifespan)
origins = [origin.strip() for origin in os.getenv("CINWATCH_CORS_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["GET"], allow_headers=["*"])


@app.get("/api/health", response_model=Health)
def health() -> Health:
    recommender = get_recommender()
    return Health(status="ok", recommender_ready=recommender.ready, movie_count=len(recommender.movies))


@app.get("/api/movies/search", response_model=list[Movie])
def search_movies(q: str = Query(min_length=1, max_length=100)) -> list[Movie]:
    return [Movie(**movie) for movie in get_recommender().search(q)]


@app.get("/api/movies/{movie_id}/recommendations", response_model=list[Recommendation])
def recommendations(movie_id: int) -> list[Recommendation]:
    try:
        return [Recommendation(**movie) for movie in get_recommender().recommend(movie_id, top_n=10)]
    except MovieNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Movie with id {movie_id} was not found") from exc
