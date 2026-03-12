"""FastAPI server providing the search API and serving the embeddable widget."""

import logging

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import Settings
from search.engine import SearchEngine, SearchResult

logger = logging.getLogger(__name__)
settings = Settings()

app = FastAPI(
    title="Kirche Leipzig – Semantische Suche",
    description="Semantische Suche über kirche-leipzig.de",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # permissive for embedding; tighten in production
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# Lazy-loaded search engine
_engine: SearchEngine | None = None


def get_engine() -> SearchEngine:
    global _engine
    if _engine is None:
        _engine = SearchEngine(settings)
    return _engine


class SearchResponse(BaseModel):
    query: str
    results: list[dict]
    count: int


@app.get("/api/search", response_model=SearchResponse)
def api_search(
    q: str = Query(..., min_length=1, description="Suchbegriff"),
    limit: int = Query(default=8, ge=1, le=20),
):
    """Perform a semantic search and return ranked results."""
    engine = get_engine()
    results = engine.search(q, top_k=limit)

    return SearchResponse(
        query=q,
        results=[
            {
                "url": r.url,
                "title": r.title,
                "snippet": r.snippet,
                "score": r.score,
            }
            for r in results
        ],
        count=len(results),
    )


@app.get("/widget", response_class=HTMLResponse)
def widget_page():
    """Serve the embeddable search widget as a standalone page (for iframe embedding)."""
    with open("templates/widget.html", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/health")
def health():
    return {"status": "ok"}
