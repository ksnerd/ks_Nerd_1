#!/usr/bin/env python3
"""
Semantische Suche für kirche-leipzig.de

Commands:
    python main.py crawl     – Website crawlen und Seiten sammeln
    python main.py index     – Gecrawlte Seiten in den Suchindex aufnehmen
    python main.py build     – Crawl + Index in einem Schritt
    python main.py serve     – Such-Server starten (API + Widget)
    python main.py search    – Interaktive Suche im Terminal
"""

import argparse
import json
import logging
import sys
from pathlib import Path

import uvicorn

from config import Settings

PAGES_FILE = Path("crawled_pages.json")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_crawl(settings: Settings) -> None:
    """Crawl kirche-leipzig.de and save pages to JSON."""
    from crawler.scraper import KircheCrawler

    crawler = KircheCrawler(settings)
    result = crawler.crawl()

    pages_data = [
        {
            "url": p.url,
            "title": p.title,
            "content": p.content,
            "meta_description": p.meta_description,
        }
        for p in result.pages
    ]

    PAGES_FILE.write_text(json.dumps(pages_data, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Saved %d pages to %s", len(pages_data), PAGES_FILE)

    if result.errors:
        logger.warning("%d crawl errors occurred", len(result.errors))


def cmd_index(settings: Settings) -> None:
    """Build the search index from crawled pages."""
    from crawler.scraper import Page
    from search.indexer import SearchIndexer

    if not PAGES_FILE.exists():
        logger.error("No crawled pages found. Run 'crawl' first.")
        sys.exit(1)

    pages_data = json.loads(PAGES_FILE.read_text(encoding="utf-8"))
    pages = [Page(**p) for p in pages_data]

    indexer = SearchIndexer(settings)
    count = indexer.build_index(pages)
    logger.info("Index built with %d chunks", count)


def cmd_build(settings: Settings) -> None:
    """Crawl and index in one step."""
    cmd_crawl(settings)
    cmd_index(settings)


def cmd_serve(settings: Settings) -> None:
    """Start the search API server."""
    logger.info("Starting server on %s:%d", settings.host, settings.port)
    logger.info("Widget: http://localhost:%d/widget", settings.port)
    logger.info("API:    http://localhost:%d/api/search?q=Gottesdienst", settings.port)
    uvicorn.run("server:app", host=settings.host, port=settings.port, reload=False)


def cmd_search(settings: Settings) -> None:
    """Interactive terminal search."""
    from search.engine import SearchEngine

    engine = SearchEngine(settings)
    print("Semantische Suche – kirche-leipzig.de")
    print("Eingabe leer lassen zum Beenden.\n")

    while True:
        query = input("Suche: ").strip()
        if not query:
            break

        results = engine.search(query)
        if not results:
            print("  Keine Ergebnisse.\n")
            continue

        for i, r in enumerate(results, 1):
            print(f"\n  {i}. {r.title}")
            print(f"     {r.url}")
            print(f"     Relevanz: {r.score:.0%}")
            print(f"     {r.snippet[:150]}")
        print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Semantische Suche für kirche-leipzig.de",
    )
    parser.add_argument(
        "command",
        choices=["crawl", "index", "build", "serve", "search"],
        help="Auszuführender Befehl",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Maximale Anzahl zu crawlender Seiten",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Server-Port (Standard: 8000)",
    )

    args = parser.parse_args()
    settings = Settings()

    if args.max_pages:
        settings.max_pages = args.max_pages
    if args.port:
        settings.port = args.port

    commands = {
        "crawl": cmd_crawl,
        "index": cmd_index,
        "build": cmd_build,
        "serve": cmd_serve,
        "search": cmd_search,
    }

    commands[args.command](settings)


if __name__ == "__main__":
    main()
