"""M1: descubre las URLs de las fichas recorriendo la paginación del catálogo."""

import argparse
import csv
import hashlib
import json
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

START_URL = "https://books.toscrape.com/"
USER_AGENT = "books-scraping-ri/1.0 (trabajo academico EPN)"
TIMEOUT = 15
MIN_DELAY = 1.0
ATTEMPTS = 3


@dataclass
class Response:
    status: int
    url: str
    content_type: str
    content: bytes
    headers: dict[str, str]


@dataclass
class Book:
    doc_id: str
    source_url: str
    catalogue_url: str
    discovered_at: str


@dataclass
class CrawlResult:
    books: list[Book] = field(default_factory=list)
    catalogue: list[bytes] = field(default_factory=list)
    duplicates: int = 0
    errors: list[dict[str, str]] = field(default_factory=list)

    @property
    def pages(self) -> int:
        return len(self.catalogue)


Fetch = Callable[[str], Response]


def normalize_url(url: str) -> str:
    """Esquema y host en minúsculas, sin fragmento; la consulta se conserva."""
    parts = urlsplit(url)
    path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, parts.query, ""))


def doc_id(url: str) -> str:
    """Identificador estable de una ficha, independiente del extractor."""
    return hashlib.sha256(normalize_url(url).encode()).hexdigest()[:16]


def http_fetch(url: str) -> Response:
    """Pide una URL. Los códigos HTTP de error vuelven como respuesta, no como excepción."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        raw = urllib.request.urlopen(request, timeout=TIMEOUT)
    except urllib.error.HTTPError as error:
        raw = error
    with raw:
        headers = {k.lower(): v for k, v in raw.headers.items()}
        return Response(raw.status, raw.url, headers.get("content-type", ""), raw.read(), headers)


class _Client:
    """Solicitudes secuenciales con pausa y reintentos limitados."""

    def __init__(self, fetch: Fetch, delay: float, sleep: Callable[[float], None]):
        self.fetch, self.delay, self.sleep = fetch, delay, sleep
        self.started = False

    def get(self, url: str) -> Response:
        wait = self.delay
        for attempt in range(1, ATTEMPTS + 1):
            if self.started:
                self.sleep(wait)
            self.started = True
            wait = self.delay * 2**attempt
            try:
                response = self.fetch(url)
            except (OSError, HTTPException):
                if attempt == ATTEMPTS:
                    raise
                continue
            if response.status != 429 and response.status < 500:
                return response
            retry_after = response.headers.get("retry-after", "")
            if retry_after.isdigit():
                wait = max(int(retry_after), self.delay)
        return response


def _load_robots(client: _Client, start: str) -> RobotFileParser:
    url = urljoin(start, "/robots.txt")
    response = client.get(url)
    robots = RobotFileParser(url)
    if response.status == 200:
        robots.parse(response.content.decode("utf-8", errors="replace").splitlines())
    elif 400 <= response.status < 500 and response.status != 429:
        robots.parse([])
    else:
        raise OSError(f"HTTP {response.status}")
    return robots


def _in_scope(url: str, start: str) -> bool:
    return urlsplit(url)[:2] == urlsplit(start)[:2]


def crawl(
    start_url: str = START_URL,
    fetch: Fetch = http_fetch,
    delay: float = MIN_DELAY,
    sleep: Callable[[float], None] = time.sleep,
) -> CrawlResult:
    """Recorre la paginación desde `start_url` y devuelve las fichas únicas."""
    if delay < MIN_DELAY:
        raise ValueError(f"La pausa mínima es de {MIN_DELAY} s")
    start = normalize_url(start_url)
    result = CrawlResult()
    client = _Client(fetch, delay, sleep)

    def fail(url: str, message: str) -> None:
        result.errors.append({"url": url, "error": message})

    try:
        robots = _load_robots(client, start)
    except (OSError, HTTPException) as error:
        fail(urljoin(start, "/robots.txt"), f"no se pudo leer robots.txt: {error}")
        return result

    pending, queued, found = deque([start]), {start}, set()
    while pending:
        page_url = pending.popleft()
        if not robots.can_fetch(USER_AGENT, page_url):
            fail(page_url, "prohibida por robots.txt")
            continue
        try:
            response = client.get(page_url)
        except (OSError, HTTPException) as error:
            fail(page_url, f"error de red: {error}")
            continue
        if response.status != 200:
            fail(page_url, f"HTTP {response.status}")
            continue
        if "text/html" not in response.content_type.lower():
            fail(page_url, f"no es HTML: {response.content_type}")
            continue
        base = normalize_url(response.url)
        if not _in_scope(base, start):
            fail(page_url, f"redirige fuera del sitio: {base}")
            continue

        result.catalogue.append(response.content)
        soup = BeautifulSoup(response.content, "html.parser")
        links = soup.select("article.product_pod h3 a[href]")
        if not links:
            fail(page_url, "página sin fichas")

        for link in links:
            url = normalize_url(urljoin(base, link["href"]))
            if not _in_scope(url, start):
                fail(url, "enlace fuera del sitio")
            elif url in found:
                result.duplicates += 1
            else:
                found.add(url)
                now = datetime.now(UTC).isoformat(timespec="seconds")
                result.books.append(Book(doc_id(url), url, base, now))

        next_link = soup.select_one("li.next a[href]")
        if next_link:
            url = normalize_url(urljoin(base, next_link["href"]))
            if not _in_scope(url, start):
                fail(url, "enlace fuera del sitio")
            elif url not in queued:
                queued.add(url)
                pending.append(url)
    return result


def save(result: CrawlResult, data_dir: Path) -> None:
    """Escribe el manifiesto, el informe y los bytes originales del catálogo."""
    processed, catalogue = data_dir / "processed", data_dir / "raw" / "catalogue"
    processed.mkdir(parents=True, exist_ok=True)
    catalogue.mkdir(parents=True, exist_ok=True)
    for number, content in enumerate(result.catalogue, 1):
        (catalogue / f"page-{number:03}.html").write_bytes(content)
    with open(processed / "urls.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(Book.__dataclass_fields__))
        writer.writeheader()
        writer.writerows(asdict(book) for book in result.books)
    report = {
        "pages": result.pages,
        "urls": len(result.books),
        "duplicates": result.duplicates,
        "errors": result.errors,
    }
    (processed / "crawl_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="M1: descubre las URLs de las fichas")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--delay", type=float, default=MIN_DELAY)
    args = parser.parse_args()
    result = crawl(delay=args.delay)
    # Si no se descubrió nada, no se sobrescribe un manifiesto anterior.
    if result.books:
        save(result, args.data_dir)
    print(
        f"Páginas: {result.pages} · URLs: {len(result.books)} · "
        f"duplicados: {result.duplicates} · errores: {len(result.errors)}"
    )
    for error in result.errors:
        print(f"  {error['url']}: {error['error']}")
    return 1 if result.errors or not result.books else 0


if __name__ == "__main__":
    raise SystemExit(main())
