"""M5: compara las salidas de M3 y M4 con el gold standard."""

import argparse
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.common import atomic_write, csv_bytes, read_csv

CAMPOS = [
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
]
EXTRACTORES = {"classical": "books_classical.csv", "llm": "books_llm.csv"}
NUMERICOS = {"price", "rating", "available_stock", "number_of_reviews"}
COLUMNAS = [
    "extractor",
    "field",
    "evaluated",
    "correct",
    "omitted",
    "wrong",
    "invented",
    "present",
    "correct_present",
    "filled_present",
    "execution_errors",
    "accuracy",
    "accuracy_present",
    "completeness",
]


def _normalize(field: str, value: str) -> str | Decimal:
    text = " ".join(unicodedata.normalize("NFC", value or "").split())
    if field == "currency":
        return text.upper()
    if field in NUMERICOS and text:
        try:
            return Decimal(text)
        except InvalidOperation:
            return text
    return text


def classify(field: str, gold: str, output: str) -> str:
    """Devuelve correct, omitted, wrong o invented."""
    expected, got = _normalize(field, gold), _normalize(field, output)
    if expected == got:
        return "correct"
    if got == "":
        return "omitted"
    return "invented" if expected == "" else "wrong"


def _ratio(part: int, total: int) -> float | str:
    return part / total if total else ""


def _metrics(field: str, counts: Counter, errors: int) -> dict:
    return {
        "field": field,
        **{name: counts[name] for name in COLUMNAS[2:10]},
        "execution_errors": errors,
        "accuracy": _ratio(counts["correct"], counts["evaluated"]),
        "accuracy_present": _ratio(counts["correct_present"], counts["present"]),
        "completeness": _ratio(counts["filled_present"], counts["present"]),
    }


def evaluate(sample: list[str], gold: dict, output: dict) -> list[dict]:
    """Métricas por campo y, en la última fila, globales."""
    errors = sum(doc_id not in output for doc_id in sample)
    rows, total = [], Counter()
    for field in CAMPOS:
        counts = Counter()
        for doc_id in sample:
            expected = gold[doc_id].get(field, "")
            got = output.get(doc_id, {}).get(field, "")
            result = classify(field, expected, got)
            present = _normalize(field, expected) != ""
            counts.update(
                {
                    "evaluated": 1,
                    result: 1,
                    "present": present,
                    "correct_present": present and result == "correct",
                    "filled_present": present and _normalize(field, got) != "",
                }
            )
        total.update(counts)
        rows.append(_metrics(field, counts, errors))
    return [*rows, _metrics("global", total, errors)]


def _load(path: Path, columns: list[str]) -> dict[str, dict[str, str]]:
    rows = read_csv(path)
    if not rows:
        raise ValueError(f"{path.name}: falta o está vacío")
    missing = [name for name in ["doc_id", *columns] if name not in rows[0]]
    if missing:
        raise ValueError(f"{path.name}: faltan las columnas {', '.join(missing)}")
    by_id = {row["doc_id"]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError(f"{path.name}: hay doc_id repetidos")
    return by_id


def run(data_dir: Path = Path("data")) -> list[dict]:
    """Escribe extraction_metrics.csv y devuelve sus filas."""
    gold_dir, processed = data_dir / "gold_standard", data_dir / "processed"
    sample = list(_load(gold_dir / "sample_50.csv", []))
    gold = _load(gold_dir / "gold_extraction.csv", CAMPOS)
    if unannotated := [doc_id for doc_id in sample if doc_id not in gold]:
        raise ValueError(f"fichas de la muestra sin anotar: {len(unannotated)}")

    rows = []
    for extractor, name in EXTRACTORES.items():
        output = _load(processed / name, CAMPOS)
        rows += [{"extractor": extractor, **row} for row in evaluate(sample, gold, output)]
    atomic_write(processed / "extraction_metrics.csv", csv_bytes(rows, COLUMNAS))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="M5: métricas de extracción")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    try:
        rows = run(args.data_dir)
    except ValueError as error:
        print(error)
        return 1
    for row in rows:
        if row["field"] == "global":
            print(
                f"{row['extractor']}: {row['correct']}/{row['evaluated']} correctos, "
                f"{row['execution_errors']} fichas sin fila"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
