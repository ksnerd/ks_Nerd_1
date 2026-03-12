"""Search engine that queries the vector store."""

import logging
from dataclasses import dataclass

import chromadb
from sentence_transformers import SentenceTransformer

from config import Settings

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    url: str
    title: str
    snippet: str
    score: float
    meta_description: str = ""


class SearchEngine:
    """Performs semantic search against the indexed content."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.model = SentenceTransformer(self.settings.embedding_model)
        self.client = chromadb.PersistentClient(path=self.settings.chroma_persist_dir)
        self.collection = self.client.get_collection(
            name=self.settings.collection_name,
        )

    def search(self, query: str, top_k: int | None = None) -> list[SearchResult]:
        """Search for pages matching the query. Returns deduplicated results by URL."""
        k = top_k or self.settings.top_k
        query_embedding = self.model.encode(query).tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k * 2,  # fetch more to allow deduplication
            include=["documents", "metadatas", "distances"],
        )

        if not results["ids"][0]:
            return []

        # Deduplicate by URL, keeping the best score per page
        seen_urls: dict[str, SearchResult] = {}

        for doc, meta, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            url = meta["url"]
            score = 1.0 - distance  # cosine distance to similarity

            if url not in seen_urls or score > seen_urls[url].score:
                # Truncate snippet
                snippet = doc[:300].strip()
                if len(doc) > 300:
                    snippet += "..."

                seen_urls[url] = SearchResult(
                    url=url,
                    title=meta["title"],
                    snippet=snippet,
                    score=round(score, 4),
                    meta_description=meta.get("meta_description", ""),
                )

        # Sort by score descending, return top_k
        ranked = sorted(seen_urls.values(), key=lambda r: r.score, reverse=True)
        return ranked[:k]
