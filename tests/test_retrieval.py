import csv
import io
import json

import numpy as np
import pytest

from src import retrieval

IDS = ["d1", "d2", "d3"]
TEXTS = ["cat cat dog", "dog", "fish fish"]
QUERIES = ["cat", "dog", "fish", "the", "cats and dogs"]


class FakeEmbedder:
    """Vectores deterministas: cuántas veces aparece cada animal."""

    name = "falso"

    def _vector(self, text):
        return np.array([text.count(word) for word in ("cat", "dog", "fish")], dtype=float)

    def passage_embed(self, texts):
        return [self._vector(text) for text in texts]

    query_embed = passage_embed

    def count_truncated(self, texts):
        return sum(len(text.split()) > 2 for text in texts)


def _write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        writer.writerows(rows)


def _data(tmp_path, queries=QUERIES, qrels=None, corpora=None):
    gold = tmp_path / "gold_standard"
    query_rows = [(f"q{i}", text) for i, text in enumerate(queries, 1)]
    _write(gold / "queries.csv", ["query_id", "query"], query_rows)
    if qrels is None:
        qrels = [(q, d, "0") for q, _ in query_rows for d in IDS]
    _write(gold / "qrels_50.csv", ["query_id", "doc_id", "relevance"], qrels)
    for name in retrieval.CORPORA + retrieval.FULL_CORPORA:
        rows = (corpora or {}).get(name, list(zip(IDS, TEXTS, strict=True)))
        _write(tmp_path / "processed" / "corpus" / f"{name}.csv", ["doc_id", "text"], rows)
    return tmp_path


def _rankings(path):
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))


def _run(data_dir):
    return retrieval.run(data_dir, FakeEmbedder)


def test_preprocess_lowercases_stems_and_drops_stopwords():
    assert retrieval.preprocess("The CATS are running, in 1984!") == ["cat", "run", "1984"]


def test_bm25_matches_hand_calculation():
    docs = {"d1": ["cat", "cat", "dog"], "d2": ["dog"], "d3": ["fish", "fish"]}
    assert retrieval.bm25_scores(docs, ["cat"]) == {"d1": pytest.approx(1.182369, abs=1e-5)}
    assert retrieval.bm25_scores(docs, ["dog"]) == {
        "d1": pytest.approx(0.390192, abs=1e-5),
        "d2": pytest.approx(0.590862, abs=1e-5),
    }


def test_bm25_counts_repeated_query_terms_once():
    docs = {"d1": ["cat"], "d2": ["dog"]}
    assert retrieval.bm25_scores(docs, ["cat", "cat"]) == retrieval.bm25_scores(docs, ["cat"])


def test_rank_breaks_ties_by_doc_id():
    assert retrieval.rank({"b": 1.0, "c": 2.0, "a": 1.0}) == [("c", 2.0), ("a", 1.0), ("b", 1.0)]


def test_writes_eight_systems_with_contract_columns(tmp_path):
    target = _run(_data(tmp_path))
    rows = _rankings(target / "rankings.csv")

    assert list(rows[0]) == ["query_id", "doc_id", "rank", "score", "corpus", "model"]
    assert {(r["corpus"], r["model"]) for r in rows} == {
        (c, m) for c in retrieval.CORPORA for m in ("bm25", "dense")
    } | {("A", "bm25"), ("B", "bm25")}
    keys = [(r["corpus"], r["model"], r["query_id"], int(r["rank"])) for r in rows]
    assert keys == sorted(keys)


def test_dense_ranks_every_document_and_bm25_omits_zero(tmp_path):
    rows = _rankings(_run(_data(tmp_path)) / "rankings.csv")

    def docs(model, query_id):
        return [
            r["doc_id"]
            for r in rows
            if (r["corpus"], r["model"], r["query_id"]) == ("A50", model, query_id)
        ]

    assert docs("bm25", "q1") == ["d1"]
    assert docs("dense", "q1") == ["d1", "d2", "d3"]
    assert docs("bm25", "q4") == []  # solo stopwords


def test_metadata_records_parameters_truncation_and_hashes(tmp_path):
    meta = json.loads((_run(_data(tmp_path)) / "rankings_meta.json").read_text(encoding="utf-8"))

    assert meta["bm25"] == {"k1": 1.2, "b": 0.75}
    assert meta["dense"]["model"] == "falso"
    assert meta["dense"]["truncated"] == {"A50": 1, "B50": 1, "C50": 1}
    assert len(meta["inputs_sha256"]) == 7


def test_two_runs_produce_the_same_bytes(tmp_path):
    data_dir = _data(tmp_path)
    first = (_run(data_dir) / "rankings.csv").read_bytes()
    assert (_run(data_dir) / "rankings.csv").read_bytes() == first


def _complete_qrels(grade="0"):
    return [(f"q{i}", d, grade) for i in range(1, 6) for d in IDS]


@pytest.mark.parametrize(
    "changes",
    [
        {"qrels": _complete_qrels()[1:]},
        {"qrels": _complete_qrels("")},
        {"qrels": _complete_qrels("3")},
        {"qrels": _complete_qrels() + [("q1", "d1", "1")]},
        {"qrels": _complete_qrels() + [("q9", "d1", "1")]},
        {"queries": QUERIES[:4]},
        {"queries": QUERIES[:4] + ["  "]},
        {"corpora": {"B50": [("d1", "cat"), ("d2", "dog")]}},
        {"corpora": {"C50": [("d1", "cat"), ("d1", "dog"), ("d2", "x"), ("d3", "y")]}},
    ],
)
def test_invalid_input_stops_before_loading_the_model(tmp_path, changes):
    data_dir = _data(tmp_path, **changes)

    with pytest.raises(retrieval.RetrievalError):
        retrieval.run(data_dir, lambda: pytest.fail("no debe cargar el modelo"))

    assert not (data_dir / "processed" / "rankings.csv").exists()


def test_missing_file_or_column_is_an_error(tmp_path):
    data_dir = _data(tmp_path)
    queries = data_dir / "gold_standard" / "queries.csv"
    _write(queries, ["query_id", "texto"], [("q1", "cat")])
    with pytest.raises(retrieval.RetrievalError, match="columnas"):
        _run(data_dir)
    queries.unlink()
    with pytest.raises(retrieval.RetrievalError, match="falta"):
        _run(data_dir)


def test_template_lists_every_pair_without_grades(tmp_path):
    data_dir = _data(tmp_path)
    path = data_dir / "gold_standard" / "qrels_50.csv"
    path.unlink()

    retrieval.write_qrels_template(data_dir)

    rows = _rankings(path)
    assert len(rows) == len(QUERIES) * len(IDS)
    assert rows[0] == {"query_id": "q1", "doc_id": "d1", "relevance": ""}
    assert {r["relevance"] for r in rows} == {""}


def test_template_never_overwrites_judgements(tmp_path):
    data_dir = _data(tmp_path)
    path = data_dir / "gold_standard" / "qrels_50.csv"
    before = path.read_bytes()

    with pytest.raises(retrieval.RetrievalError, match="ya existe"):
        retrieval.write_qrels_template(data_dir)

    assert path.read_bytes() == before


def test_keeps_only_the_first_ten_results(tmp_path):
    ids = [f"d{i:02}" for i in range(12)]
    rows = [(d, "cat") for d in ids]
    qrels = [(f"q{i}", d, "0") for i in range(1, 6) for d in ids]
    corpora = dict.fromkeys(retrieval.CORPORA + retrieval.FULL_CORPORA, rows)
    data_dir = _data(tmp_path, qrels=qrels, corpora=corpora)

    ranked = _rankings(_run(data_dir) / "rankings.csv")

    for model in ("bm25", "dense"):
        top = [
            r["doc_id"]
            for r in ranked
            if (r["corpus"], r["model"], r["query_id"]) == ("A50", model, "q1")
        ]
        assert top == ids[:10]


@pytest.mark.parametrize(
    "corpora",
    [
        {"B": [("d1", "cat"), ("d2", "dog")]},
        {"A": [("x", "cat")], "B": [("x", "cat")]},
    ],
)
def test_full_catalog_must_match_and_contain_the_sample(tmp_path, corpora):
    with pytest.raises(retrieval.RetrievalError):
        _run(_data(tmp_path, corpora=corpora))


# Casos de la revisión de Dany (PR #32).
def test_review_bm25_penaliza_el_documento_largo():
    docs = {"corto": ["cat"], "largo": ["cat", "dog", "dog", "dog", "dog"]}

    scores = retrieval.bm25_scores(docs, ["cat"])

    assert scores == {
        "corto": pytest.approx(0.250692, abs=1e-6),
        "largo": pytest.approx(0.143253, abs=1e-6),
    }


def test_review_empate_a_seis_decimales():
    ranked = retrieval.rank({"b": 1.0000004, "a": 1.0000001})

    assert [doc_id for doc_id, _ in ranked] == ["a", "b"]


@pytest.mark.parametrize(("delimiter", "accepted"), [(",", True), (";", False)])
def test_review_qrels_guardados_desde_excel(tmp_path, delimiter, accepted):
    data_dir = _data(tmp_path)
    path = data_dir / "gold_standard" / "qrels_50.csv"
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, delimiter=delimiter)
        writer.writerow(["query_id", "doc_id", "relevance", "title"])
        writer.writerows((q, d, grade, "Un título") for q, d, grade in _complete_qrels("2"))

    if accepted:
        assert (_run(data_dir) / "rankings.csv").is_file()
    else:
        with pytest.raises(retrieval.RetrievalError, match="columnas"):
            _run(data_dir)
