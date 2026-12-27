"""M7: rankings BM25 y densos sobre los corpus de M6."""

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from collections.abc import Callable
from functools import cache
from importlib.metadata import version
from pathlib import Path

import numpy as np
from py_rust_stemmers import SnowballStemmer

from src.common import atomic_write, csv_bytes

CORPORA = ("A50", "B50", "C50")
FULL_CORPORA = ("A", "B")  # catálogo completo: solo BM25
TOP_K = 10
K1 = 1.2
B = 0.75
DENSE_MODEL = "BAAI/bge-small-en-v1.5"
MIN_QUERIES = 5
GRADES = {"0", "1", "2"}
FIELDS = ["query_id", "doc_id", "rank", "score", "corpus", "model"]

_TOKEN = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    Path(__file__).with_name("stopwords_en.txt").read_text(encoding="utf-8").split()
)
_stemmer = SnowballStemmer("english")


class RetrievalError(Exception):
    """Una entrada impide generar los rankings."""


@cache
def _stem(token: str) -> str:
    return _stemmer.stem_word(token)


def preprocess(text: str) -> list[str]:
    """Términos de un texto; el mismo tratamiento para documentos y consultas."""
    return [_stem(token) for token in _TOKEN.findall(text.lower()) if token not in STOPWORDS]


def bm25_scores(docs: dict[str, list[str]], query: list[str]) -> dict[str, float]:
    """Puntuación BM25 de los documentos que comparten algún término con la consulta."""
    frequencies = {doc_id: Counter(terms) for doc_id, terms in docs.items()}
    average = sum(map(len, docs.values())) / len(docs)
    scores: dict[str, float] = {}
    # sorted(): el orden de la suma no puede depender de la semilla de hash.
    for term in sorted(set(query)):
        matches = [doc_id for doc_id, counts in frequencies.items() if term in counts]
        idf = math.log(1 + (len(docs) - len(matches) + 0.5) / (len(matches) + 0.5))
        for doc_id in matches:
            tf = frequencies[doc_id][term]
            norm = K1 * (1 - B + B * len(docs[doc_id]) / average)
            scores[doc_id] = scores.get(doc_id, 0.0) + idf * tf * (K1 + 1) / (tf + norm)
    return scores


def rank(scores: dict[str, float]) -> list[tuple[str, float]]:
    """Ordena por puntuación (a 6 decimales, como se publica) y después por doc_id."""
    return sorted(scores.items(), key=lambda item: (-round(item[1], 6), item[0]))


class FastEmbedder:
    """Modelo denso en CPU con fastembed; la primera vez lo descarga."""

    name = DENSE_MODEL

    def __init__(self) -> None:
        from fastembed import TextEmbedding  # la importación es lenta y las pruebas no la usan

        self._model = TextEmbedding(DENSE_MODEL)

    def passage_embed(self, texts: list[str]) -> list[np.ndarray]:
        return list(self._model.passage_embed(texts))

    def query_embed(self, texts: list[str]) -> list[np.ndarray]:
        return list(self._model.query_embed(texts))

    def count_truncated(self, texts: list[str]) -> int:
        tokenizer = self._model.model.tokenizer
        return sum(bool(tokenizer.encode(text).overflowing) for text in texts)


def _normalize(vectors: list[np.ndarray]) -> np.ndarray:
    matrix = np.asarray(vectors, dtype=np.float64)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1.0, norms)


def _read(path: Path, columns: list[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise RetrievalError(f"falta {path}")
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
        if missing:
            raise RetrievalError(f"{path.name}: faltan las columnas {', '.join(missing)}")
        return list(reader)


def _index(rows: list[dict], key: str, value: str, name: str) -> dict[str, str]:
    indexed = {row[key]: row[value] or "" for row in rows}
    if len(indexed) != len(rows):
        raise RetrievalError(f"{name}: hay {key} repetidos")
    return indexed


def _read_queries(path: Path) -> dict[str, str]:
    queries = _index(_read(path, ["query_id", "query"]), "query_id", "query", path.name)
    if len(queries) < MIN_QUERIES:
        raise RetrievalError(f"{path.name}: se necesitan al menos {MIN_QUERIES} consultas")
    if not all(key.strip() and text.strip() for key, text in queries.items()):
        raise RetrievalError(f"{path.name}: hay consultas o identificadores vacíos")
    return queries


def _read_corpora(folder: Path, names: tuple[str, ...]) -> dict[str, dict[str, str]]:
    """Lee corpus que deben contener exactamente los mismos documentos."""
    corpora = {}
    for name in names:
        path = folder / f"{name}.csv"
        corpora[name] = _index(_read(path, ["doc_id", "text"]), "doc_id", "text", path.name)
    ids = set(corpora[names[0]])
    if not ids or any(set(docs) != ids for docs in corpora.values()):
        raise RetrievalError(f"{', '.join(names)} deben tener los mismos doc_id")
    return corpora


def _check_qrels(path: Path, queries: dict[str, str], doc_ids: set[str]) -> None:
    """Exige la relevancia de cada par; los juicios no influyen en los rankings."""
    rows = _read(path, ["query_id", "doc_id", "relevance"])
    pairs = [(row["query_id"], row["doc_id"]) for row in rows]
    expected = {(query_id, doc_id) for query_id in queries for doc_id in doc_ids}
    if len(set(pairs)) != len(pairs):
        raise RetrievalError(f"{path.name}: hay pares repetidos")
    if set(pairs) != expected:
        raise RetrievalError(
            f"{path.name}: faltan {len(expected - set(pairs))} pares y "
            f"sobran {len(set(pairs) - expected)}"
        )
    ungraded = sum((row["relevance"] or "").strip() not in GRADES for row in rows)
    if ungraded:
        raise RetrievalError(f"{path.name}: {ungraded} pares sin grado 0, 1 o 2")


def write_qrels_template(data_dir: Path = Path("data")) -> Path:
    """Escribe todos los pares con el grado vacío, para juzgarlos a mano."""
    path = data_dir / "gold_standard" / "qrels_50.csv"
    if path.exists():
        raise RetrievalError(f"{path} ya existe; no se sobrescriben juicios")
    queries = _read_queries(data_dir / "gold_standard" / "queries.csv")
    corpora = _read_corpora(data_dir / "processed" / "corpus", CORPORA)
    rows = [
        {"query_id": query_id, "doc_id": doc_id, "relevance": ""}
        for query_id in sorted(queries)
        for doc_id in sorted(corpora[CORPORA[0]])
    ]
    atomic_write(path, csv_bytes(rows, ["query_id", "doc_id", "relevance"]))
    return path


def build(data_dir: Path, load_embedder: Callable[[], FastEmbedder]) -> dict[str, bytes]:
    """Valida las entradas y devuelve el contenido de cada salida, sin escribir nada."""
    gold = data_dir / "gold_standard"
    folder = data_dir / "processed" / "corpus"
    queries = _read_queries(gold / "queries.csv")
    corpora = _read_corpora(folder, CORPORA)
    full = _read_corpora(folder, FULL_CORPORA)
    if not set(corpora[CORPORA[0]]) <= set(full[FULL_CORPORA[0]]):
        raise RetrievalError("A y B deben contener los documentos de la muestra")
    _check_qrels(gold / "qrels_50.csv", queries, set(corpora[CORPORA[0]]))

    embedder = load_embedder()  # después de validar: cargarlo puede implicar una descarga
    query_ids = sorted(queries)
    query_matrix = _normalize(embedder.query_embed([queries[q] for q in query_ids]))
    rows, truncated = [], {}
    for name, docs in sorted((corpora | full).items()):
        doc_ids = sorted(docs)
        tokens = {d: preprocess(docs[d]) for d in doc_ids}
        systems = {"bm25": [bm25_scores(tokens, preprocess(queries[q])) for q in query_ids]}
        if name in CORPORA:
            texts = [docs[d] for d in doc_ids]
            similarity = query_matrix @ _normalize(embedder.passage_embed(texts)).T
            truncated[name] = embedder.count_truncated(texts)
            systems["dense"] = [
                dict(zip(doc_ids, map(float, line), strict=True)) for line in similarity
            ]
        for model, results in systems.items():
            for query_id, scores in zip(query_ids, results, strict=True):
                rows += [
                    {
                        "query_id": query_id,
                        "doc_id": doc_id,
                        "rank": position,
                        "score": f"{score:.6f}",
                        "corpus": name,
                        "model": model,
                    }
                    for position, (doc_id, score) in enumerate(rank(scores)[:TOP_K], 1)
                ]

    inputs = [gold / "queries.csv", gold / "qrels_50.csv"] + [
        folder / f"{name}.csv" for name in CORPORA + FULL_CORPORA
    ]
    meta = {
        "top_k": TOP_K,
        "bm25": {"k1": K1, "b": B},
        "dense": {"model": embedder.name, "truncated": truncated},
        "versions": {p: version(p) for p in ("fastembed", "numpy", "py-rust-stemmers")},
        "inputs_sha256": {
            path.relative_to(data_dir).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in inputs
        },
    }
    return {
        "rankings.csv": csv_bytes(rows, FIELDS),
        "rankings_meta.json": (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode(),
    }


def run(
    data_dir: Path = Path("data"),
    load_embedder: Callable[[], FastEmbedder] = FastEmbedder,
) -> Path:
    """Genera los rankings de los ocho sistemas y los escribe en data/processed/."""
    files = build(data_dir, load_embedder)
    target = data_dir / "processed"
    for name, content in files.items():
        atomic_write(target / name, content)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="M7: genera los rankings BM25 y densos")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument(
        "--plantilla", action="store_true", help="crea qrels_50.csv vacío para juzgar a mano"
    )
    args = parser.parse_args()
    try:
        if args.plantilla:
            print(f"Plantilla escrita en {write_qrels_template(args.data_dir)}")
            return 0
        target = run(args.data_dir)
    except RetrievalError as error:
        print(f"Error M7: {error}")
        return 1
    print(f"Rankings escritos en {target / 'rankings.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
