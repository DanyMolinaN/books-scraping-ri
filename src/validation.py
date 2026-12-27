"""M5: compara las salidas de M3 y M4 con el gold standard."""

import argparse
import random
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.common import atomic_write, csv_bytes, read_csv
from src.robustness import COLUMNAS as COLUMNAS_ROBUSTEZ
from src.robustness import compare, prepare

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
# Fichas usadas para ajustar selectores y prompts: no pueden entrar en la muestra.
DESARROLLO = {
    "8496bf8dba16cd78",
    "9ce5c6cb27802209",
    "098db6c284fd1cae",
    "e4d2875a79dec790",
    "11d15c9a1da0e8a2",
}
SEMILLA = 42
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
    # Error de ejecución: sin fila, o con la fila vacía que M4 deja en una ficha fallida.
    errors = sum(not any(output.get(d, {}).get(f) for f in CAMPOS) for d in sample)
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


def _load_gold(data_dir: Path, ids: list[str]) -> dict[str, dict[str, str]]:
    gold = _load(data_dir / "gold_standard" / "gold_extraction.csv", CAMPOS)
    if unannotated := [doc_id for doc_id in ids if doc_id not in gold]:
        raise ValueError(f"fichas de la muestra sin anotar: {len(unannotated)}")
    # Toda ficha tiene UPC y título: si faltan ambos, la fila es la plantilla sin llenar.
    if blank := [d for d in ids if not (gold[d]["book_id"].strip() or gold[d]["title"].strip())]:
        raise ValueError(f"filas del gold sin llenar: {len(blank)}")
    return gold


def run(data_dir: Path = Path("data"), outputs: Path | None = None) -> list[dict]:
    """Escribe extraction_metrics.csv y devuelve sus filas."""
    processed = data_dir / "processed"
    sample = list(_load(data_dir / "gold_standard" / "sample_50.csv", []))
    gold = _load_gold(data_dir, sample)

    rows = []
    for extractor, name in EXTRACTORES.items():
        output = _load((outputs or processed) / name, CAMPOS)
        rows += [{"extractor": extractor, **row} for row in evaluate(sample, gold, output)]
    atomic_write(processed / "extraction_metrics.csv", csv_bytes(rows, COLUMNAS))
    return rows


def draw_sample(data_dir: Path = Path("data"), size: int = 50) -> list[str]:
    """Sortea la muestra sobre urls.csv ordenado por doc_id y la guarda una sola vez."""
    target = data_dir / "gold_standard" / "sample_50.csv"
    if target.exists():
        raise ValueError(f"{target.name} ya existe: la muestra está congelada")
    urls = _load(data_dir / "processed" / "urls.csv", ["source_url"])
    candidates = sorted(set(urls) - DESARROLLO)
    if len(candidates) < size:
        raise ValueError(f"solo hay {len(candidates)} fichas candidatas")
    sample = sorted(random.Random(SEMILLA).sample(candidates, size))
    rows = [{"doc_id": d, "source_url": urls[d]["source_url"]} for d in sample]
    atomic_write(target, csv_bytes(rows, ["doc_id", "source_url"]))
    return sample


def run_robustness(data_dir: Path = Path("data"), outputs: Path | None = None) -> list[dict]:
    """Compara las 10 fichas originales con sus variantes y escribe robustness.csv."""
    variants = data_dir / "variantes" / "processed"
    ids = list(_load(variants / "crawl_log.csv", []))
    gold = _load_gold(data_dir, ids)

    rows = []
    for extractor, name in EXTRACTORES.items():
        original = _load((outputs or data_dir / "processed") / name, CAMPOS)
        modified = _load(variants / name, CAMPOS)
        changes = compare(evaluate(ids, gold, original), evaluate(ids, gold, modified))
        rows += [{"extractor": extractor, **row} for row in changes]
    target = data_dir / "processed" / "robustness.csv"
    atomic_write(target, csv_bytes(rows, COLUMNAS_ROBUSTEZ))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="M5: métricas de extracción")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--sortear", action="store_true", help="crear sample_50.csv")
    parser.add_argument("--salidas", type=Path, help="carpeta con las salidas de M3 y M4")
    parser.add_argument("--preparar", action="store_true", help="crear muestra/ y variantes/")
    parser.add_argument("--robustez", action="store_true", help="comparar originales y variantes")
    args = parser.parse_args()
    try:
        if args.sortear:
            print(f"Muestra guardada: {len(draw_sample(args.data_dir))} fichas")
            return 0
        if args.preparar:
            total, changed = prepare(args.data_dir, SEMILLA)
            print(f"Preparadas: {total} originales y {changed} variantes")
            return 0
        if args.robustez:
            for row in run_robustness(args.data_dir, args.salidas):
                if row["field"] == "global":
                    print(f"{row['extractor']}: delta de exactitud {row['delta']:+.3f}")
            return 0
        rows = run(args.data_dir, args.salidas)
    except ValueError as error:
        print(error)
        return 1
    for row in rows:
        if row["field"] == "global":
            print(
                f"{row['extractor']}: {row['correct']}/{row['evaluated']} correctos, "
                f"{row['execution_errors']} fichas con error de ejecución"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
