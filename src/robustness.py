"""M5: prepara la muestra y sus variantes de HTML, y compara la exactitud entre ambas."""

import hashlib
import random
from pathlib import Path

from bs4 import BeautifulSoup

from src.common import atomic_write, csv_bytes, read_csv

CLASES = {
    "product_main": "ficha-principal",
    "price_color": "importe",
    "instock": "en-existencia",
    "availability": "disponibilidad",
    "star-rating": "valoracion",  # la palabra de la nota (Three) se conserva
    "table-striped": "datos",
}
RUIDO = "Recommendations are refreshed every week. Visit our help page for more information."
COLUMNAS = ["extractor", "field", "accuracy_original", "accuracy_modified", "delta"]


def perturb(html: bytes) -> bytes:
    """Renombra clases, reorganiza elementos y añade ruido sin cambiar ningún dato."""
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
    for node in soup.find_all(class_=True):
        node["class"] = [CLASES.get(name, name) for name in node["class"]]

    table = soup.select_one("table.datos")
    if table:
        for row in reversed(table.find_all("tr")):
            row.parent.append(row.extract())

    title = soup.select_one("div.ficha-principal h1")
    if title:
        title.wrap(soup.new_tag("div", attrs={"class": "encabezado"}))

    if soup.body:
        aside = soup.new_tag("aside", attrs={"class": "aviso"})
        aside.string = RUIDO
        soup.body.insert(0, aside)
    return str(soup).encode("utf-8")


def _write_dataset(target: Path, rows: list[dict], pages: dict[str, bytes]) -> None:
    """Carpeta con la misma forma que data/, para M3 y M4 con --data-dir."""
    log = []
    for row in rows:
        name = Path(row["html_path"]).name
        html = pages[row["doc_id"]]
        atomic_write(target / "raw" / "books" / name, html)
        log.append(
            {
                **row,
                "html_path": f"raw/books/{name}",
                "bytes": len(html),
                "sha256": hashlib.sha256(html).hexdigest(),
            }
        )
    atomic_write(target / "processed" / "crawl_log.csv", csv_bytes(log, list(rows[0])))


def prepare(data_dir: Path, seed: int, size: int = 10) -> tuple[int, int]:
    """Crea muestra/ (las 50 originales) y variantes/ (copias modificadas de 10)."""
    sample = [r["doc_id"] for r in read_csv(data_dir / "gold_standard" / "sample_50.csv")]
    if not sample:
        raise ValueError("falta sample_50.csv: ejecuta antes --sortear")

    log = {
        row["doc_id"]: row
        for row in read_csv(data_dir / "processed" / "crawl_log.csv")
        if row["status"] == "ok"
    }
    pages = {}
    for doc_id in sample:
        if doc_id not in log:
            continue
        path = data_dir / "raw" / "books" / Path(log[doc_id]["html_path"]).name
        if path.is_file():
            html = path.read_bytes()
            if hashlib.sha256(html).hexdigest() == log[doc_id]["sha256"]:
                pages[doc_id] = html
    if missing := len(sample) - len(pages):
        raise ValueError(f"faltan {missing} fichas de la muestra sin descargar o alteradas")

    chosen = sorted(random.Random(seed).sample(sorted(sample), min(size, len(sample))))
    _write_dataset(data_dir / "muestra", [log[d] for d in sorted(sample)], pages)
    variants = {d: perturb(pages[d]) for d in chosen}
    _write_dataset(data_dir / "variantes", [log[d] for d in chosen], variants)
    return len(sample), len(chosen)


def compare(original: list[dict], modified: list[dict]) -> list[dict]:
    """ΔAccuracy por campo entre las métricas de las mismas fichas."""
    after = {row["field"]: row["accuracy"] for row in modified}
    return [
        {
            "field": row["field"],
            "accuracy_original": row["accuracy"],
            "accuracy_modified": after[row["field"]],
            "delta": after[row["field"]] - row["accuracy"],
        }
        for row in original
    ]
