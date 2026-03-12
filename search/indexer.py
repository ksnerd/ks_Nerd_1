"""Indexes crawled pages into a ChromaDB vector store using sentence-transformers."""

import logging
import re

import chromadb
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

from config import Settings
from crawler.scraper import Page

logger = logging.getLogger(__name__)


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks at sentence boundaries."""
    # Split on sentence endings or double newlines
    sentences = re.split(r"(?<=[.!?])\s+|\n\n+", text)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if len(current) + len(sentence) + 1 > chunk_size and current:
            chunks.append(current.strip())
            # Keep overlap from the end of the current chunk
            if overlap > 0:
                current = current[-overlap:] + " " + sentence
            else:
                current = sentence
        else:
            current = current + " " + sentence if current else sentence

    if current.strip():
        chunks.append(current.strip())

    return chunks


class SearchIndexer:
    """Creates and manages the vector search index."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.model = SentenceTransformer(self.settings.embedding_model)
        self.client = chromadb.PersistentClient(path=self.settings.chroma_persist_dir)

    def build_index(self, pages: list[Page]) -> int:
        """Index all pages into ChromaDB. Returns number of chunks indexed."""
        # Delete existing collection and recreate
        try:
            self.client.delete_collection(self.settings.collection_name)
        except ValueError:
            pass

        collection = self.client.get_or_create_collection(
            name=self.settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        all_chunks: list[str] = []
        all_metadatas: list[dict] = []
        all_ids: list[str] = []

        for page in tqdm(pages, desc="Chunking pages"):
            # Prepend title for better context
            full_text = f"{page.title}\n\n{page.content}"
            chunks = chunk_text(
                full_text,
                self.settings.chunk_size,
                self.settings.chunk_overlap,
            )

            for i, chunk in enumerate(chunks):
                chunk_id = f"{hash(page.url)}_{i}"
                all_chunks.append(chunk)
                all_metadatas.append(
                    {
                        "url": page.url,
                        "title": page.title,
                        "meta_description": page.meta_description or "",
                        "chunk_index": i,
                    }
                )
                all_ids.append(chunk_id)

        # Embed and store in batches
        batch_size = 64
        for start in tqdm(range(0, len(all_chunks), batch_size), desc="Embedding"):
            end = min(start + batch_size, len(all_chunks))
            batch_texts = all_chunks[start:end]
            batch_ids = all_ids[start:end]
            batch_meta = all_metadatas[start:end]

            embeddings = self.model.encode(batch_texts, show_progress_bar=False).tolist()

            collection.add(
                ids=batch_ids,
                embeddings=embeddings,
                documents=batch_texts,
                metadatas=batch_meta,
            )

        logger.info("Indexed %d chunks from %d pages", len(all_chunks), len(pages))
        return len(all_chunks)
