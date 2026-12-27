"""M5: informe en Markdown con tablas, gráficos y errores para analizar."""

import argparse
import json
import statistics
import time
from pathlib import Path

from bs4 import BeautifulSoup

from src.classical_scraper import extract
from src.common import atomic_write, csv_bytes, read_csv
from src.validation import CAMPOS, EXTRACTORES, classify, run

NOMBRES = {"classical": "Clásico", "llm": "LLM"}
# Elemento del HTML del que sale cada campo (los mismos selectores de M3).
SELECTORES = {
    "book_id": 'table.table-striped th:-soup-contains("UPC") + td',
    "title": "div.product_main h1",
    "category": "ul.breadcrumb li:nth-of-type(3) a",
    "description": "#product_description + p",
    "price": "div.product_main p.price_color",
    "currency": "div.product_main p.price_color",
    "rating": "div.product_main p.star-rating",
    "available_stock": "div.product_main p.availability",
    "number_of_reviews": 'table.table-striped th:-soup-contains("Number of reviews") + td',
    "image_url": "#product_gallery img",
}


def _table(header: list[str], rows: list[list]) -> list[str]:
    lines = [header, ["---"] * len(header), *rows]
    return ["| " + " | ".join(str(cell) for cell in line) + " |" for line in lines] + [""]


def _pct(value) -> str:
    return "-" if value == "" else f"{float(value):.1%}"


def _chart(title: str, axis: str, values: dict[str, float], top: float) -> list[str]:
    names = ", ".join(f'"{NOMBRES[name]}"' for name in values)
    bars = ", ".join(f"{value:.3f}" for value in values.values())
    return [
        "```mermaid",
        "xychart-beta",
        f'  title "{title}"',
        f"  x-axis [{names}]",
        f'  y-axis "{axis}" 0 --> {top:.3f}',
        f"  bar [{bars}]",
        "```",
        "",
    ]


def _classical_latency(data_dir: Path, sample: list[str]) -> list[float]:
    """Lectura y extracción de cada ficha de la muestra, sin la descarga."""
    log = {r["doc_id"]: r for r in read_csv(data_dir / "processed" / "crawl_log.csv")}
    seconds = []
    for doc_id in sample:
        if doc_id not in log:
            continue
        path = data_dir / "raw" / "books" / Path(log[doc_id]["html_path"]).name
        if path.is_file():
            started = time.perf_counter()
            extract(path.read_bytes(), log[doc_id]["final_url"])
            seconds.append(time.perf_counter() - started)
    return seconds


def importar_latencias(origen: Path, data_dir: Path) -> int:
    """Copia la latencia por ficha de la muestra desde otra corrida de M4."""
    path = origen / "processed" / "llm_evidence.jsonl"
    if not path.is_file():
        raise ValueError(f"falta {path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    seconds = {
        item["doc_id"]: item["latency_s"]
        for item in map(json.loads, filter(str.strip, lines))
        if "latency_s" in item
    }
    sample = [r["doc_id"] for r in read_csv(data_dir / "gold_standard" / "sample_50.csv")]
    missing = [doc_id for doc_id in sample if doc_id not in seconds]
    if not sample or missing:
        raise ValueError(f"faltan latencias de {len(missing)} de {len(sample)} fichas")
    rows = [{"doc_id": doc_id, "seconds": seconds[doc_id]} for doc_id in sample]
    target = data_dir / "processed" / "latencia_llm.csv"
    atomic_write(target, csv_bytes(rows, ["doc_id", "seconds"]))
    return len(rows)


def _evidence_rate(data_dir: Path, sample: list[str]) -> tuple[int, int]:
    """Respuestas del modelo con valor cuya evidencia no se pudo verificar."""
    path = data_dir / "processed" / "llm_evidence.jsonl"
    if not path.is_file():
        return 0, 0
    lines = path.read_text(encoding="utf-8").splitlines()
    answered = [
        item
        for item in map(json.loads, filter(str.strip, lines))
        if item["doc_id"] in sample
        and item["extraction_method"] == "ollama"
        and item["field"] != "currency"
        and item["source_value"]
    ]
    return sum(not item["verified"] for item in answered), len(answered)


def _html_line(data_dir: Path, doc_id: str, field: str) -> str:
    """Fragmento del HTML que corresponde al campo, en una línea; vacío si no está."""
    path = data_dir / "raw" / "books" / f"{doc_id}.html"
    if not path.is_file():
        return ""
    soup = BeautifulSoup(path.read_bytes(), "html.parser", from_encoding="utf-8")
    node = soup.select_one(SELECTORES[field])
    if node is None:
        return ""
    # En la tabla se cita la fila entera, para que se vea qué dato es.
    if node.name == "td":
        node = node.parent
    return " ".join(str(node).split())[:200]


def _errors(data_dir: Path, sample: list[str], limit: int = 10) -> list[list]:
    """Hasta `limit` errores, alternando extractor y campo para que sean variados."""
    gold_path = data_dir / "gold_standard" / "gold_extraction.csv"
    gold = {r["doc_id"]: r for r in read_csv(gold_path)}
    groups: dict[tuple[str, str], list[list]] = {}
    for extractor, name in EXTRACTORES.items():
        output = {r["doc_id"]: r for r in read_csv(data_dir / "processed" / name)}
        for doc_id in sample:
            for field in CAMPOS:
                expected = gold[doc_id][field]
                got = output.get(doc_id, {}).get(field, "")
                kind = classify(field, expected, got)
                if kind == "correct":
                    continue
                cells = [NOMBRES[extractor], doc_id, field, kind, expected[:60], got[:60]]
                html = _html_line(data_dir, doc_id, field)
                cells.append(f"`{html}`" if html else "revisar la ficha")
                groups.setdefault((field, extractor), []).append(
                    [str(c).replace("|", "\\|").replace("\n", " ") for c in cells]
                )
    chosen = []
    while groups and len(chosen) < limit:
        for key in list(groups):
            chosen.append(groups[key].pop(0))
            if not groups[key]:
                del groups[key]
            if len(chosen) == limit:
                break
    return chosen


def build(data_dir: Path = Path("data")) -> str:
    """Calcula las métricas y devuelve el informe."""
    metrics = run(data_dir)  # exige muestra y gold completos
    sample = [r["doc_id"] for r in read_csv(data_dir / "gold_standard" / "sample_50.csv")]
    total = {r["extractor"]: r for r in metrics if r["field"] == "global"}

    classical = _classical_latency(data_dir, sample)
    latency_path = data_dir / "processed" / "latencia_llm.csv"
    llm = [float(r["seconds"]) for r in read_csv(latency_path) if r["doc_id"] in sample]
    latency = {"classical": classical, "llm": llm}
    median = {k: statistics.median(v) for k, v in latency.items() if v}

    def seconds(function, name: str) -> str:
        values = latency[name]
        return f"{function(values):.3f} ({len(values)} fichas)" if values else "no registrada"

    lines = ["# M5 · Resultados", "", "## Resumen", ""]
    summary = [
        ("Exactitud global", lambda n: _pct(total[n]["accuracy"])),
        ("Exactitud sobre campos presentes", lambda n: _pct(total[n]["accuracy_present"])),
        ("Completitud sobre campos presentes", lambda n: _pct(total[n]["completeness"])),
        ("Campos omitidos", lambda n: total[n]["omitted"]),
        ("Valores erróneos", lambda n: total[n]["wrong"]),
        ("Valores inventados", lambda n: total[n]["invented"]),
        ("Errores de ejecución", lambda n: total[n]["execution_errors"]),
        ("Latencia media (s/doc)", lambda n: seconds(statistics.mean, n)),
        ("Latencia mediana (s/doc)", lambda n: seconds(statistics.median, n)),
        ("Costo de API por documento", lambda n: "0 (ejecución local)"),
    ]
    lines += _table(
        ["Métrica", *NOMBRES.values()],
        [[label, *(value(name) for name in NOMBRES)] for label, value in summary],
    )

    lines += [
        f"Las latencias no son comparables ficha a ficha: la del LLM cubre {len(llm)} de "
        f"{len(sample)} fichas (incluye reintentos; excluye descarga y enriquecimiento) y la del "
        f"clásico, {len(classical)}.",
        "",
    ]

    unverified, answered = _evidence_rate(data_dir, sample)
    if answered:
        lines += [
            f"Valores del LLM sin evidencia verificada (descartados): {unverified} de {answered} "
            f"({unverified / answered:.1%}). En el clásico no aplica: no produce evidencias.",
            "",
        ]

    accuracy = {name: float(total[name]["accuracy"]) for name in NOMBRES}
    lines += ["## Gráficos", "", *_chart("Exactitud global", "exactitud", accuracy, 1)]
    if len(median) == len(NOMBRES):
        top = max(median.values()) * 1.1
        lines += _chart("Latencia mediana", "segundos por ficha", median, top)

    lines += ["## Por campo", ""]
    lines += _table(
        ["Extractor", "Campo", "Exactitud", "Completitud", "Omitidos", "Erróneos", "Inventados"],
        [
            [
                NOMBRES[r["extractor"]],
                r["field"],
                _pct(r["accuracy"]),
                _pct(r["completeness"]),
                r["omitted"],
                r["wrong"],
                r["invented"],
            ]
            for r in metrics
        ],
    )

    robustness = read_csv(data_dir / "processed" / "robustness.csv")
    lines += ["## Robustez", ""]
    if robustness:
        lines += _table(
            ["Extractor", "Campo", "Original", "Modificado", "Δ exactitud"],
            [
                [
                    NOMBRES[r["extractor"]],
                    r["field"],
                    _pct(r["accuracy_original"]),
                    _pct(r["accuracy_modified"]),
                    f"{float(r['delta']):+.3f}",
                ]
                for r in robustness
            ],
        )
    else:
        lines += ["Pendiente: ejecutar `python -m src.validation --robustez`.", ""]

    lines += ["## Errores para analizar", ""]
    header = ["Extractor", "doc_id", "Campo", "Tipo", "Gold", "Salida", "Evidencia en HTML"]
    lines += _table(header, _errors(data_dir, sample))
    lines += ["## Análisis", "", "_Escribir la causa de al menos cinco de los errores anteriores._"]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="M5: informe de resultados")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--salida", type=Path, default=Path("docs/reports/M5-resultados.md"))
    parser.add_argument(
        "--latencias", type=Path, help="carpeta de la corrida aparte de la que copiar latencias"
    )
    args = parser.parse_args()
    if args.latencias:
        try:
            total = importar_latencias(args.latencias, args.data_dir)
        except ValueError as error:
            print(error)
            return 1
        print(f"Latencias de {total} fichas guardadas")
        return 0
    if args.salida.exists():
        print(f"{args.salida} ya existe: muévelo para no perder tu análisis")
        return 1
    try:
        report = build(args.data_dir)
    except ValueError as error:
        print(error)
        return 1
    atomic_write(args.salida, report.encode("utf-8"))
    print(f"Informe guardado en {args.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
