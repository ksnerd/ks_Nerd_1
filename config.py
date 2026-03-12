"""Configuration for the semantic search application."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Crawling
    base_url: str = "https://www.kirche-leipzig.de"
    max_pages: int = 500
    crawl_delay: float = 1.0  # seconds between requests
    request_timeout: int = 15

    # Embeddings
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    chunk_size: int = 500  # characters per chunk
    chunk_overlap: int = 50

    # Vector Store
    chroma_persist_dir: str = "./chroma_db"
    collection_name: str = "kirche_leipzig"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    allowed_origins: list[str] = [
        "https://www.kirche-leipzig.de",
        "http://localhost:*",
        "http://127.0.0.1:*",
    ]

    # Search
    top_k: int = 8

    model_config = {"env_file": ".env", "env_prefix": "SEARCH_"}
