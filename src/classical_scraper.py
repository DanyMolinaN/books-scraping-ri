"""M3: extrae con selectores los campos de las fichas guardadas por M2, sin usar la red."""

import argparse
import csv
import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

FIELDS = [
    "doc_id",
    "book_id",
    "title",
    "category",
    "description",
    "price",
    "currency",
    "rating",
    "available_stock",
    "number_of_reviews",
    "image_url",
    "source_url",
    "scraped_at",
]
CURRENCIES = {"£": "GBP"}
RATINGS = {"One": "1", "Two": "2", "Three": "3", "Four": "4", "Five": "5"}


def _text(soup: BeautifulSoup, selector: str) -> str:
    node = soup.select_one(selector)
    return node.get_text(strip=True) if node else ""


def extract(html: bytes, page_url: str) -> dict[str, str]:
    """Campos de una ficha; lo que no está o no se entiende queda vacío."""
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
    table = {}
    for row in soup.select("table.table-striped tr"):
        if row.th and row.td:
            table[row.th.get_text(strip=True)] = row.td.get_text(strip=True)

    # «product_main» evita tomar precios y calificaciones de los libros vistos recientemente.
    price = re.fullmatch(r"(\D)(\d+(?:\.\d+)?)", _text(soup, "div.product_main p.price_color"))
    currency = CURRENCIES.get(price[1], "") if price else ""
    stock = re.search(r"\((\d+) available\)", _text(soup, "div.product_main p.availability"))
    stars = soup.select_one("div.product_main p.star-rating")
    rating = next((RATINGS[c] for c in stars.get("class", []) if c in RATINGS), "") if stars else ""
    image = soup.select_one("#product_gallery img[src]")
    reviews = table.get("Number of reviews", "")

    return {
        "book_id": table.get("UPC", ""),
        "title": _text(soup, "div.product_main h1"),
        "category": _text(soup, "ul.breadcrumb li:nth-of-type(3) a"),
        "description": _text(soup, "#product_description + p"),
        "price": price[2] if currency else "",
        "currency": currency,
        "rating": rating,
        "available_stock": stock[1] if stock else "",
        "number_of_reviews": reviews if reviews.isdecimal() else "",
        "image_url": urljoin(page_url, image["src"]) if image else "",
    }


def run(data_dir: Path = Path("data")) -> tuple[int, list[tuple[str, str]]]:
    """Escribe books_classical.csv y devuelve (fichas extraídas, fallos)."""
    processed, books = data_dir / "processed", data_dir / "raw" / "books"
    with open(processed / "crawl_log.csv", encoding="utf-8", newline="") as file:
        log = [row for row in csv.DictReader(file) if row["status"] == "ok"]

    records, failures = [], []
    for row in log:
        # Se busca por nombre en data_dir para que una copia movida siga sirviendo.
        path = books / Path(row["html_path"]).name
        if not path.is_file():
            failures.append((row["doc_id"], "falta el HTML"))
            continue
        html = path.read_bytes()
        if hashlib.sha256(html).hexdigest() != row["sha256"]:
            failures.append((row["doc_id"], "el SHA-256 no coincide"))
            continue
        records.append(
            {
                "doc_id": row["doc_id"],
                **extract(html, row["final_url"]),
                "source_url": row["source_url"],
                "scraped_at": row["fetched_at"],
            }
        )

    output = processed / "books_classical.csv"
    temporary = output.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)
    temporary.replace(output)
    return len(records), failures


def main() -> int:
    parser = argparse.ArgumentParser(description="M3: extractor por reglas")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    try:
        total, failures = run(args.data_dir)
    except FileNotFoundError as error:
        print(f"Falta un archivo de entrada: {error.filename}. Ejecuta antes M2.")
        return 1
    print(f"Extraídas: {total} · fallos: {len(failures)}")
    for doc_id, reason in failures:
        print(f"  {doc_id}: {reason}")
    return 1 if failures or not total else 0


if __name__ == "__main__":
    raise SystemExit(main())
