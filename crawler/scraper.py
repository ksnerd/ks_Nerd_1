"""Web crawler for kirche-leipzig.de that extracts page content and links."""

import logging
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

from config import Settings

logger = logging.getLogger(__name__)


@dataclass
class Page:
    url: str
    title: str
    content: str
    meta_description: str = ""


@dataclass
class CrawlResult:
    pages: list[Page] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class KircheCrawler:
    """Crawls kirche-leipzig.de and extracts text content."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "KircheLeipzigSearch/1.0 "
                    "(Semantische Suche fuer kirche-leipzig.de; Kontakt: admin)"
                ),
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "de-DE,de;q=0.9,en;q=0.5",
            }
        )
        self.visited: set[str] = set()

    def _normalize_url(self, url: str) -> str:
        """Normalize URL by removing fragments and trailing slashes."""
        parsed = urlparse(url)
        # Only keep URLs from the target domain
        if parsed.hostname and parsed.hostname != urlparse(self.settings.base_url).hostname:
            return ""
        path = parsed.path.rstrip("/") or "/"
        return f"{parsed.scheme}://{parsed.hostname}{path}"

    def _is_valid_url(self, url: str) -> bool:
        """Check if URL should be crawled."""
        if not url:
            return False
        parsed = urlparse(url)
        # Skip non-HTML resources
        skip_extensions = {
            ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg",
            ".css", ".js", ".zip", ".mp3", ".mp4", ".doc", ".docx",
        }
        if any(parsed.path.lower().endswith(ext) for ext in skip_extensions):
            return False
        return True

    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extract main text content from parsed HTML."""
        # Remove script, style, nav, footer, header elements
        for tag in soup.find_all(["script", "style", "nav", "footer", "noscript", "iframe"]):
            tag.decompose()

        # Try to find main content area
        main = (
            soup.find("main")
            or soup.find("article")
            or soup.find("div", class_=re.compile(r"content|main|entry|post", re.I))
            or soup.find("div", id=re.compile(r"content|main", re.I))
        )

        target = main if main else soup.body
        if not target:
            return ""

        text = target.get_text(separator="\n", strip=True)
        # Collapse multiple blank lines
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _extract_links(self, soup: BeautifulSoup, current_url: str) -> list[str]:
        """Extract and normalize all internal links from a page."""
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            absolute = urljoin(current_url, href)
            normalized = self._normalize_url(absolute)
            if normalized and self._is_valid_url(normalized):
                links.append(normalized)
        return links

    def crawl(self) -> CrawlResult:
        """Crawl the website starting from base_url."""
        result = CrawlResult()
        queue = [self._normalize_url(self.settings.base_url)]

        pbar = tqdm(desc="Crawling", unit=" pages")

        while queue and len(self.visited) < self.settings.max_pages:
            url = queue.pop(0)
            if url in self.visited:
                continue
            self.visited.add(url)

            try:
                resp = self.session.get(url, timeout=self.settings.request_timeout)
                resp.raise_for_status()

                if "text/html" not in resp.headers.get("Content-Type", ""):
                    continue

                resp.encoding = resp.apparent_encoding or "utf-8"
                soup = BeautifulSoup(resp.text, "lxml")

                title_tag = soup.find("title")
                title = title_tag.get_text(strip=True) if title_tag else url

                meta_desc = ""
                meta_tag = soup.find("meta", attrs={"name": "description"})
                if meta_tag and meta_tag.get("content"):
                    meta_desc = meta_tag["content"]

                content = self._extract_content(soup)

                if content and len(content) > 50:
                    result.pages.append(
                        Page(
                            url=url,
                            title=title,
                            content=content,
                            meta_description=meta_desc,
                        )
                    )

                # Discover new links
                new_links = self._extract_links(soup, url)
                for link in new_links:
                    if link not in self.visited:
                        queue.append(link)

                pbar.update(1)
                pbar.set_postfix(found=len(result.pages), queued=len(queue))

            except requests.RequestException as e:
                result.errors.append(f"{url}: {e}")
                logger.warning("Failed to crawl %s: %s", url, e)

            time.sleep(self.settings.crawl_delay)

        pbar.close()
        logger.info(
            "Crawling complete: %d pages extracted, %d errors",
            len(result.pages),
            len(result.errors),
        )
        return result
