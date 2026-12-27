"""M8: P@5 y NDCG@10 de los rankings de M7, con las convenciones de Proyecto-1B-RI."""

import argparse
import csv
import json
import math
from pathlib import Path

from src.common import atomic_write, csv_bytes

SAMPLE_SYSTEMS = [(c, m) for c in ("A50", "B50", "C50") for m in ("bm25", "dense")]
CATALOG_SYSTEMS = [("A", "bm25"), ("B", "bm25")]
SCOPES = {"catalogo": CATALOG_SYSTEMS, "muestra": SAMPLE_SYSTEMS}
# Segunda pasada: cada persona juzga las consultas que no juzgó en la primera.
SECOND_PASS = {"DM": ("q1", "q2", "q3"), "JA": ("q4", "q5", "q6")}
GRADES = {"0": 0, "1": 1, "2": 2}
JUDGE_FIELDS = ["query_id", "doc_id", "relevance", "title", "source_url"]
DIFF_FIELDS = ["archivo", "query_id", "doc_id", "grado_1", "grado_2", "title", "source_url"]
METRIC_FIELDS = ["scope", "corpus", "model", "query_id", "p_at_5", "ndcg_at_10"]
SUMMARY_FIELDS = ["scope", "corpus", "model", "queries", "p_at_5", "ndcg_at_10"]


class EvaluationError(Exception):
    """Una entrada impide evaluar o crear una plantilla."""


def precision_at_5(ranked: list[str], grades: dict[str, int]) -> float:
    return sum(grades[doc_id] >= 1 for doc_id in ranked[:5]) / 5


def _dcg(grades: list[int]) -> float:
    return sum((2**grade - 1) / math.log2(position + 1) for position, grade in enumerate(grades, 1))


def ndcg_at_10(ranked: list[str], grades: dict[str, int]) -> float:
    """El ideal usa todos los juicios de la consulta, no solo lo recuperado."""
    ideal = _dcg(sorted(grades.values(), reverse=True)[:10])
    return _dcg([grades[doc_id] for doc_id in ranked[:10]]) / ideal


def _read(path: Path, columns: list[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise EvaluationError(f"falta {path}")
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
        if missing:
            raise EvaluationError(f"{path.name}: faltan las columnas {', '.join(missing)}")
        return list(reader)


def _pairs(path: Path) -> dict[tuple[str, str], str]:
    """(query_id, doc_id) -> grado tal como está escrito."""
    rows = _read(path, ["query_id", "doc_id", "relevance"])
    pairs = {(r["query_id"], r["doc_id"]): (r["relevance"] or "").strip() for r in rows}
    if len(pairs) != len(rows):
        raise EvaluationError(f"{path.name}: hay pares repetidos")
    return pairs


def _graded(path: Path) -> dict[tuple[str, str], int]:
    pairs = _pairs(path)
    bad = sum(value not in GRADES for value in pairs.values())
    if bad:
        raise EvaluationError(f"{path.name}: {bad} pares sin grado 0, 1 o 2")
    return {pair: GRADES[value] for pair, value in pairs.items()}


def _queries(data_dir: Path) -> list[str]:
    rows = _read(data_dir / "gold_standard" / "queries.csv", ["query_id", "query"])
    ids = sorted(row["query_id"] for row in rows)
    if not ids or len(set(ids)) != len(ids):
        raise EvaluationError("queries.csv: sin consultas o con query_id repetido")
    return ids


def _metadata(data_dir: Path) -> dict[str, dict[str, str]]:
    path = data_dir / "processed" / "corpus" / "metadata.csv"
    rows = _read(path, ["doc_id", "title", "source_url", "in_sample"])
    return {row["doc_id"]: row for row in rows}


def _rankings(data_dir: Path, queries: list[str]) -> dict[tuple[str, str, str], list[str]]:
    """Los 10 primeros doc_id de cada (corpus, modelo, consulta), en orden."""
    path = data_dir / "processed" / "rankings.csv"
    found: dict[tuple[str, str, str], dict[int, str]] = {}
    for row in _read(path, ["query_id", "doc_id", "rank", "corpus", "model"]):
        ranking = found.setdefault((row["corpus"], row["model"], row["query_id"]), {})
        try:
            position = int(row["rank"])
        except ValueError:
            raise EvaluationError("rankings.csv: hay una posición que no es un número") from None
        if position < 1 or position in ranking or row["doc_id"] in ranking.values():
            raise EvaluationError("rankings.csv: posiciones o documentos repetidos o no válidos")
        ranking[position] = row["doc_id"]

    rankings = {}
    for corpus, model in SAMPLE_SYSTEMS + CATALOG_SYSTEMS:
        if not any((corpus, model, query) in found for query in queries):
            raise EvaluationError(f"rankings.csv: falta el sistema {corpus} {model}")
        for query in queries:
            ranking = found.get((corpus, model, query), {})
            if not ranking and model != "bm25":
                raise EvaluationError(f"rankings.csv: falta {query} en {corpus} {model}")
            rankings[corpus, model, query] = [ranking[p] for p in sorted(ranking)][:10]
    return rankings


def _pool(data_dir: Path) -> list[tuple[str, str]]:
    """Pares del top 10 de A y B que no están en la muestra."""
    queries = _queries(data_dir)
    rankings = _rankings(data_dir, queries)
    meta = _metadata(data_dir)
    pool = {
        (query, doc_id)
        for corpus, model in CATALOG_SYSTEMS
        for query in queries
        for doc_id in rankings[corpus, model, query]
    }
    if unknown := {doc_id for _, doc_id in pool} - set(meta):
        raise EvaluationError(f"metadata.csv: faltan {len(unknown)} documentos del pool")
    return sorted(pair for pair in pool if meta[pair[1]]["in_sample"] != "1")


def _write_new(files: dict[Path, bytes]) -> list[Path]:
    """Escribe plantillas solo si ninguna existe: nunca pisa juicios."""
    if existing := [path.name for path in files if path.exists()]:
        raise EvaluationError(f"ya existen y no se sobrescriben: {', '.join(existing)}")
    for path, content in files.items():
        atomic_write(path, content)
    return list(files)


def _template(pairs: list[tuple[str, str]], meta: dict) -> bytes:
    rows = [{**meta[d], "query_id": q, "doc_id": d, "relevance": ""} for q, d in pairs]
    return csv_bytes(rows, JUDGE_FIELDS)


def write_pool(data_dir: Path = Path("data")) -> list[Path]:
    path = data_dir / "gold_standard" / "qrels_pool.csv"
    return _write_new({path: _template(_pool(data_dir), _metadata(data_dir))})


def write_second_pass(data_dir: Path = Path("data")) -> list[Path]:
    """Plantillas vacías de cada persona, sin los grados de la primera pasada."""
    gold = data_dir / "gold_standard"
    meta = _metadata(data_dir)
    sample = sorted(d for d, row in meta.items() if row["in_sample"] == "1")
    pool = _template(_pool(data_dir), meta)
    files = {}
    for person, queries in SECOND_PASS.items():
        pairs = [(q, d) for q in queries for d in sample]
        files[gold / f"qrels_50_{person}.csv"] = _template(pairs, meta)
        files[gold / f"qrels_pool_{person}.csv"] = pool
    return _write_new(files)


def compare(data_dir: Path = Path("data")) -> int:
    """Registra los desacuerdos una sola vez y copia a qrels_pool.csv lo que coincide."""
    gold = data_dir / "gold_standard"
    meta = _metadata(data_dir)
    first = _graded(gold / "qrels_50.csv")
    rows = []
    for person, queries in SECOND_PASS.items():
        name = f"qrels_50_{person}.csv"
        second = _graded(gold / name)
        expected = {pair for pair in first if pair[0] in queries}
        if set(second) != expected:
            raise EvaluationError(f"{name}: sus pares no son los de {', '.join(queries)}")
        rows += [("qrels_50", q, d, first[q, d], second[q, d]) for q, d in sorted(second)]

    pool = {person: _graded(gold / f"qrels_pool_{person}.csv") for person in SECOND_PASS}
    pairs = _pool(data_dir)
    if any(set(grades) != set(pairs) for grades in pool.values()):
        raise EvaluationError("las plantillas del pool no coinciden con los rankings")
    rows += [("qrels_pool", q, d, pool["DM"][q, d], pool["JA"][q, d]) for q, d in pairs]

    differences = [
        {**meta[d], "archivo": name, "query_id": q, "doc_id": d, "grado_1": x, "grado_2": y}
        for name, q, d, x, y in rows
        if x != y
    ]
    agreed = [
        {
            **meta[d],
            "query_id": q,
            "doc_id": d,
            "relevance": pool["DM"][q, d] if pool["DM"][q, d] == pool["JA"][q, d] else "",
        }
        for q, d in pairs
    ]
    record, merged = gold / "desacuerdos.csv", gold / "qrels_pool.csv"
    if record.exists():
        raise EvaluationError(f"ya existen y no se sobrescriben: {record.name}")
    # Se admite la plantilla vacía de --pool, pero nunca se pisan juicios escritos.
    if merged.exists() and any(_pairs(merged).values()):
        raise EvaluationError(f"ya existen y no se sobrescriben: {merged.name} tiene juicios")
    atomic_write(merged, csv_bytes(agreed, JUDGE_FIELDS))
    atomic_write(record, csv_bytes(differences, DIFF_FIELDS))
    return len(differences)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join(f"| {' | '.join(line)} |" for line in lines)


def _report(summary: list[dict], per_query: list[dict], truncated: dict, counts: dict) -> str:
    parts = ["# M8 · Resultados", "Generado con `uv run python -m src.evaluation`."]
    for scope in SCOPES:
        parts.append(f"## Alcance: {scope}")
        parts.append(
            _table(
                ["Corpus", "Modelo", "P@5", "NDCG@10"],
                [
                    [r["corpus"], r["model"], r["p_at_5"], r["ndcg_at_10"]]
                    for r in summary
                    if r["scope"] == scope
                ],
            )
        )
        parts.append("### Por consulta")
        parts.append(
            _table(
                ["Corpus", "Modelo", "Consulta", "P@5", "NDCG@10"],
                [[r[f] for f in METRIC_FIELDS[1:]] for r in per_query if r["scope"] == scope],
            )
        )
    cut = ", ".join(f"{corpus}: {count}" for corpus, count in sorted(truncated.items()))
    parts.append("Los valores de un alcance no se comparan con los del otro.")
    parts.append(
        "## Limitaciones\n\n"
        f"- Truncado a 512 *tokens* en el modelo denso ({cut}, de 50 documentos). La diferencia\n"
        "  densa entre corpus mezcla la extracción con el texto que el modelo no leyó.\n"
        f"- *Pooling*: {counts['pool']} pares fuera de la muestra. El ideal de `catalogo` usa\n"
        "  solo lo juzgado. Pendiente de confirmar con el profesor.\n"
        "- Los juicios del *pool* y la segunda pasada se hicieron con los rankings ya publicados.\n"
        f"- Dos pasadas: {counts['differences']} desacuerdos, resueltos antes de evaluar.\n"
        "- Con 6 consultas las diferencias se describen, sin afirmar significancia.\n"
        "- C50 tiene valores en español y repetidos; `11/22/63` no tiene título en B."
    )
    return "\n\n".join(parts) + "\n"


def build(data_dir: Path) -> tuple[dict[str, bytes], str]:
    """Valida las entradas y devuelve los CSV y el informe, sin escribir nada."""
    gold = data_dir / "gold_standard"
    queries = _queries(data_dir)
    rankings = _rankings(data_dir, queries)
    sample = {d for d, row in _metadata(data_dir).items() if row["in_sample"] == "1"}
    qrels = _graded(gold / "qrels_50.csv")
    if set(qrels) != {(q, d) for q in queries for d in sample}:
        raise EvaluationError("qrels_50.csv: debe juzgar la muestra entera en cada consulta")
    pool = _graded(gold / "qrels_pool.csv")
    if any(d in sample or q not in queries for q, d in pool):
        raise EvaluationError("qrels_pool.csv: hay documentos de la muestra o consultas ajenas")
    differences = len(_read(gold / "desacuerdos.csv", DIFF_FIELDS[:3]))
    meta_path = data_dir / "processed" / "rankings_meta.json"
    try:
        truncated = json.loads(meta_path.read_text(encoding="utf-8"))["dense"]["truncated"]
    except (OSError, ValueError, KeyError) as error:
        raise EvaluationError(f"{meta_path.name}: no se puede leer dense.truncated") from error

    per_query, summary = [], []
    for scope, systems in SCOPES.items():
        judged = qrels if scope == "muestra" else qrels | pool
        grades = {q: {d: g for (query, d), g in judged.items() if query == q} for q in queries}
        if empty := [q for q in queries if not any(grades[q].values())]:
            raise EvaluationError(f"{scope}: sin relevantes en {', '.join(empty)}")
        for corpus, model in systems:
            values = []
            for q in queries:
                ranked = rankings[corpus, model, q]
                if unjudged := [d for d in ranked if d not in grades[q]]:
                    raise EvaluationError(f"{scope} {corpus} {q}: sin juicio {unjudged[0]}")
                p5, ndcg = precision_at_5(ranked, grades[q]), ndcg_at_10(ranked, grades[q])
                values.append((p5, ndcg))
                per_query.append(
                    {
                        "scope": scope,
                        "corpus": corpus,
                        "model": model,
                        "query_id": q,
                        "p_at_5": f"{p5:.4f}",
                        "ndcg_at_10": f"{ndcg:.4f}",
                    }
                )
            summary.append(
                {
                    "scope": scope,
                    "corpus": corpus,
                    "model": model,
                    "queries": len(queries),
                    "p_at_5": f"{_mean([v[0] for v in values]):.4f}",
                    "ndcg_at_10": f"{_mean([v[1] for v in values]):.4f}",
                }
            )
    files = {
        "metrics_per_query.csv": csv_bytes(per_query, METRIC_FIELDS),
        "metrics_summary.csv": csv_bytes(summary, SUMMARY_FIELDS),
    }
    counts = {"pool": len(pool), "differences": differences}
    return files, _report(summary, per_query, truncated, counts)


def run(
    data_dir: Path = Path("data"), report: Path = Path("docs/reports/M8-resultados.md")
) -> None:
    files, text = build(data_dir)
    for name, content in files.items():
        atomic_write(data_dir / "processed" / name, content)
    atomic_write(report, text.encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="M8: P@5 y NDCG@10")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--pool", action="store_true", help="crea qrels_pool.csv vacío")
    action.add_argument("--segunda-pasada", action="store_true", help="plantillas de DM y JA")
    action.add_argument("--desacuerdos", action="store_true", help="compara los dos juicios")
    args = parser.parse_args()
    try:
        if args.pool or args.segunda_pasada:
            writer = write_pool if args.pool else write_second_pass
            for path in writer(args.data_dir):
                print(f"Creado {path}")
        elif args.desacuerdos:
            print(f"{compare(args.data_dir)} desacuerdos en desacuerdos.csv")
        else:
            run(args.data_dir)
            print("Métricas e informe escritos")
    except EvaluationError as error:
        print(f"Error M8: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
