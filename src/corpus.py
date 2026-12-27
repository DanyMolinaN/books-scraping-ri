"""M6: construye los corpus A, B y C a partir de las salidas locales de M2, M3 y M4."""

import argparse
import csv
import hashlib
import html
import json
import re
import statistics
import unicodedata
from pathlib import Path

from bs4 import BeautifulSoup, Comment

from src.common import atomic_write, csv_bytes

# M6 exige esta versión de M4; cambiarla implica regenerar el enriquecimiento.
ENRICHMENT_VERSION = "m4-enrichment-v3"
SAMPLE_SIZE = 50
OMITTED_CATEGORIES = {"Default", "Add a comment"}
CORPORA = ("A", "B", "A50", "B50", "C50")
INFERENCE_FIELDS = ("main_topic", "secondary_topics", "keywords", "audience")
TEXT_FIELDS = ["doc_id", "text"]
METADATA_FIELDS = [
    "doc_id",
    "book_id",
    "title",
    "category",
    "source_url",
    "scraped_at",
    "in_sample",
    "has_enrichment",
]
REPORT_FIELDS = [
    "corpus",
    "documents",
    "bytes",
    "empty_text",
    "coverage",
    "null_title",
    "null_category",
    "null_description",
    "with_enrichment",
    "duplicate_doc_id",
    "duplicate_text",
    "chars_min",
    "chars_median",
    "chars_mean",
    "chars_max",
    "words_min",
    "words_median",
    "words_mean",
    "words_max",
]

_MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December"
    r"|(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.?)"
)
_DAY = r"\d{1,2}(?:st|nd|rd|th)?"
# Se aplican en este orden: una URL puede contener fechas o números.
_REMOVE = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\b(?:https?://|www\.)\S+",
        r"\b(?:[a-z0-9-]+\.)+(?:com|org|net|co\.uk)/\S*",
        rf"\b{_DAY}\s+(?:of\s+)?{_MONTH},?\s+\d{{4}}\b",
        rf"\b{_MONTH}\s+{_DAY},?\s+\d{{4}}\b",
        r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)",
        r"(?<!\d)\d{1,2}([./-])\d{1,2}\1(?:\d{4}|\d{2})(?!\d)",
        r"(?:\b(?:US|CA|AU))?[£$€¥]\s?\d+(?:[.,]\d+)*"
        r"(?:\s?(?:thousand|million|billion|trillion)\b|(?:k|m|bn)\b)?",
        r"(?<!\d)\d{13}(?!\d)",
    )
]
_MORE = re.compile(r"\s*\.\.\.more$")
# Caracteres sin contar espacios que deben coincidir para tratar el comienzo como adelanto.
_MIN_PREVIEW = 8
# Invisibles que parten palabras: guion opcional, espacio de ancho cero y BOM.
_INVISIBLE = dict.fromkeys((0x00AD, 0x200B, 0xFEFF))


class CorpusError(Exception):
    """Una entrada impide construir el corpus."""


def _collapse(text: str) -> str:
    text = html.unescape(text).translate(_INVISIBLE)
    return " ".join(unicodedata.normalize("NFC", text).split())


def clean(text: str, upc: str = "") -> str:
    """Reglas comunes a los tres corpus."""
    text = _collapse(text)
    if upc:
        text = re.sub(re.escape(upc), " ", text, flags=re.IGNORECASE)
    for pattern in _REMOVE:
        text = pattern.sub(" ", text)
    return " ".join(text.split())


def clean_description(text: str) -> str:
    """Quita «...more» y el adelanto que el sitio repite al comienzo (solo B y C)."""
    text = _collapse(text)
    body = _MORE.sub("", text)
    if body == text:
        return text  # sin «...more» el sitio no recortó nada: una repetición es del autor
    # Se compara sin espacios: el adelanto de M3 a veces pega palabras («TheLove»).
    head = "".join(body[: 4 * _MIN_PREVIEW].split())[:_MIN_PREVIEW]
    # El texto completo puede venir pegado al adelanto, sin espacio.
    for start in (i for i in range(1, len(body)) if body[i] == body[0]):
        rest = body[start:]
        if not "".join(rest[: 4 * _MIN_PREVIEW].split()).startswith(head):
            continue
        preview = "".join(body[:start].split())
        if len(preview) >= _MIN_PREVIEW and "".join(rest.split()).startswith(preview):
            return rest
    return body


def _join(parts: list[str]) -> str:
    return "\n".join(part for part in parts if part)


def text_a(content: str, upc: str) -> str:
    """Texto visible del body, un fragmento por línea."""
    soup = BeautifulSoup(content, "html.parser")
    if soup.body is None:
        return ""
    for node in soup.body(["script", "style", "noscript"]):
        node.extract()
    for comment in soup.body.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    return _join([clean(part, upc) for part in soup.body.stripped_strings])


def text_b(row: dict[str, str]) -> str:
    upc = row["book_id"]
    category = "" if row["category"] in OMITTED_CATEGORIES else row["category"]
    return _join(
        [
            clean(row["title"], upc),
            clean(category, upc),
            clean(clean_description(row["description"]), upc),
        ]
    )


def _inferences(record: dict | None) -> list[str]:
    if record is None or record.get("status") != "ok":
        return []
    values: list[str] = []
    for field in INFERENCE_FIELDS:
        value = record.get(field)
        values += value if isinstance(value, list) else [value] if value else []
    return values


def _unique(rows: list[dict], name: str) -> dict[str, dict]:
    indexed = {row["doc_id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise CorpusError(f"{name}: hay doc_id repetidos")
    return indexed


def _read_table(path: Path, columns: list[str]) -> dict[str, dict]:
    if not path.is_file():
        raise CorpusError(f"falta {path}")
    with open(path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
        if missing:
            raise CorpusError(f"{path.name}: faltan las columnas {', '.join(missing)}")
        return _unique(list(reader), path.name)


def _read_enrichment(path: Path) -> dict[str, dict]:
    if not path.is_file():
        raise CorpusError(f"falta {path}")
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
        rows = [json.loads(line) for line in lines if line.strip()]
        enrichment = _unique(rows, path.name)
    except (ValueError, KeyError, TypeError) as error:
        raise CorpusError(f"{path.name}: no es un JSONL válido con doc_id") from error
    if any(row.get("prompt_version") != ENRICHMENT_VERSION for row in rows):
        raise CorpusError(f"{path.name}: se requiere {ENRICHMENT_VERSION}; regenera M4")
    return enrichment


def _read_page(books_dir: Path, row: dict[str, str]) -> str:
    doc_id = row["doc_id"]
    # Se busca por nombre en data_dir para que una copia movida siga sirviendo.
    path = books_dir / Path(row["html_path"]).name
    if not path.is_file():
        raise CorpusError(f"{doc_id}: falta el HTML")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != row["sha256"]:
        raise CorpusError(f"{doc_id}: el SHA-256 del HTML no coincide")
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as error:
        raise CorpusError(f"{doc_id}: el HTML no es UTF-8") from error


def _stats(prefix: str, sizes: list[int]) -> dict[str, object]:
    return {
        f"{prefix}_min": min(sizes, default=0),
        f"{prefix}_median": f"{statistics.median(sizes) if sizes else 0:.2f}",
        f"{prefix}_mean": f"{statistics.fmean(sizes) if sizes else 0:.2f}",
        f"{prefix}_max": max(sizes, default=0),
    }


def _report_row(name: str, texts: dict[str, str], size: int, books: dict) -> dict[str, object]:
    rows = [books[doc_id] for doc_id in texts]
    empty = sum(not text for text in texts.values())
    return {
        "corpus": name,
        "documents": len(texts),
        "bytes": size,
        "empty_text": empty,
        "coverage": f"{(len(texts) - empty) / len(texts) if texts else 0:.4f}",
        "null_title": sum(not r["title"] for r in rows),
        "null_category": sum(
            not r["category"] or r["category"] in OMITTED_CATEGORIES for r in rows
        ),
        "null_description": sum(not r["description"] for r in rows),
        "with_enrichment": "",
        "duplicate_doc_id": 0,  # las entradas con doc_id repetido se rechazan
        "duplicate_text": len(texts) - len(set(texts.values())),
        **_stats("chars", [len(text) for text in texts.values()]),
        **_stats("words", [len(text.split()) for text in texts.values()]),
    }


def build(data_dir: Path = Path("data"), sample_size: int = SAMPLE_SIZE) -> dict[str, bytes]:
    """Devuelve el contenido de cada archivo de salida, sin escribir nada."""
    processed = data_dir / "processed"
    log = _read_table(processed / "crawl_log.csv", ["doc_id", "status", "html_path", "sha256"])
    pages = {doc_id: row for doc_id, row in log.items() if row["status"] == "ok"}
    books = _read_table(
        processed / "books_classical.csv",
        ["doc_id", "book_id", "title", "category", "description", "source_url", "scraped_at"],
    )
    if set(pages) != set(books):
        raise CorpusError(
            f"M2 y M3 no coinciden: faltan {len(set(pages) - set(books))} y "
            f"sobran {len(set(books) - set(pages))} en books_classical.csv"
        )
    sample = set(_read_table(data_dir / "gold_standard" / "sample_50.csv", ["doc_id"]))
    if len(sample) != sample_size or not sample <= set(books):
        raise CorpusError(f"la muestra necesita {sample_size} doc_id distintos del catálogo")
    enrichment = _read_enrichment(processed / "books_enriched.jsonl")

    ids = sorted(books)
    sample_ids = sorted(sample)
    books_dir = data_dir / "raw" / "books"
    a = {d: text_a(_read_page(books_dir, pages[d]), books[d]["book_id"]) for d in ids}
    b = {d: text_b(books[d]) for d in ids}
    inferences = {d: _inferences(enrichment.get(d)) for d in sample_ids}
    c = {
        d: _join([b[d], *(clean(v, books[d]["book_id"]) for v in inferences[d])])
        for d in inferences
    }
    corpora = {
        "A": a,
        "B": b,
        "A50": {d: a[d] for d in sample_ids},
        "B50": {d: b[d] for d in sample_ids},
        "C50": c,
    }

    files: dict[str, bytes] = {}
    report, empty = [], []
    for name in CORPORA:
        texts = corpora[name]
        rows = [{"doc_id": d, "text": text} for d, text in texts.items()]
        files[f"{name}.csv"] = csv_bytes(rows, TEXT_FIELDS)
        report.append(_report_row(name, texts, len(files[f"{name}.csv"]), books))
        empty += [{"corpus": name, "doc_id": d} for d, text in texts.items() if not text]
    report[-1]["with_enrichment"] = sum(bool(values) for values in inferences.values())

    metadata = [
        {
            **books[d],
            "in_sample": int(d in sample),
            "has_enrichment": int(bool(inferences.get(d))),
        }
        for d in ids
    ]
    files["metadata.csv"] = csv_bytes(metadata, METADATA_FIELDS)
    files["report.csv"] = csv_bytes(report, REPORT_FIELDS)
    files["empty_text.csv"] = csv_bytes(empty, ["corpus", "doc_id"])
    return files


def run(data_dir: Path = Path("data"), sample_size: int = SAMPLE_SIZE) -> Path:
    """Construye los corpus y los escribe en data/processed/corpus/."""
    files = build(data_dir, sample_size)
    target = data_dir / "processed" / "corpus"
    for name, content in files.items():
        atomic_write(target / name, content)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="M6: construye los corpus A, B y C")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    try:
        target = run(args.data_dir)
    except CorpusError as error:
        print(f"Error M6: {error}")
        return 1
    print(f"Corpus escritos en {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
