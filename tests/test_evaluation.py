import csv
import math

import pytest

from src import evaluation as ev

QUERIES = ["q1", "q2", "q3", "q4", "q5", "q6"]
SAMPLE = ["s1", "s2", "s3"]
OUTSIDE = "x1"


def _csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        writer.writerows(rows)


def _rows(path):
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _data(tmp_path):
    gold = tmp_path / "gold_standard"
    processed = tmp_path / "processed"
    _csv(gold / "queries.csv", ["query_id", "query"], [(q, "texto") for q in QUERIES])
    _csv(
        processed / "corpus" / "metadata.csv",
        ["doc_id", "title", "source_url", "in_sample"],
        [
            (d, f"Libro {d}", f"https://example.invalid/{d}", int(d != OUTSIDE))
            for d in [*SAMPLE, OUTSIDE]
        ],
    )
    rankings = []
    for corpus, model in ev.SAMPLE_SYSTEMS + ev.CATALOG_SYSTEMS:
        docs = SAMPLE if corpus.endswith("50") else [OUTSIDE, "s1"]
        rankings += [(q, d, i, corpus, model) for q in QUERIES for i, d in enumerate(docs, 1)]
    _csv(processed / "rankings.csv", ["query_id", "doc_id", "rank", "corpus", "model"], rankings)
    (processed / "rankings_meta.json").write_text(
        '{"dense": {"truncated": {"A50": 1}}}', encoding="utf-8"
    )
    grades = {"s1": 2, "s2": 0, "s3": 1}
    _grades(gold / "qrels_50.csv", [(q, d, grades[d]) for q in QUERIES for d in SAMPLE])
    _grades(gold / "qrels_pool.csv", [(q, OUTSIDE, 1) for q in QUERIES])
    _csv(gold / "desacuerdos.csv", ev.DIFF_FIELDS, [])
    return tmp_path


def _grades(path, rows):
    _csv(path, ["query_id", "doc_id", "relevance"], rows)


def test_ejemplo_de_la_especificacion():
    # "d" es relevante y no se recupera: juicios {2, 1, 1} más un 0.
    grades = {"a": 2, "b": 0, "c": 1, "d": 1}
    ranked = ["a", "b", "c"]
    assert ev.precision_at_5(ranked, grades) == pytest.approx(0.4)
    assert ev.ndcg_at_10(ranked, grades) == pytest.approx(0.8473, abs=5e-5)


def test_un_relevante_no_recuperado_baja_el_ndcg():
    assert ev.ndcg_at_10(["a"], {"a": 1}) == 1.0
    assert ev.ndcg_at_10(["a"], {"a": 1, "b": 1}) < 1.0


def test_un_solo_relevante_en_la_posicion_6():
    ranked = ["n1", "n2", "n3", "n4", "n5", "r"]
    grades = dict.fromkeys(ranked[:5], 0) | {"r": 1}
    assert ev.precision_at_5(ranked, grades) == 0.0
    assert ev.ndcg_at_10(ranked, grades) == pytest.approx(1 / math.log2(7))


def test_sin_resultados_puntua_cero():
    assert ev.precision_at_5([], {"a": 2}) == ev.ndcg_at_10([], {"a": 2}) == 0.0


def test_con_menos_de_5_resultados_p_at_5_divide_entre_5():
    assert ev.precision_at_5(["a"], {"a": 2}) == 0.2


def test_escribe_los_dos_alcances_y_es_reproducible(tmp_path):
    data = _data(tmp_path)
    report = tmp_path / "informe.md"
    ev.run(data, report)
    first = (data / "processed" / "metrics_summary.csv").read_bytes(), report.read_bytes()
    ev.run(data, report)
    assert first == ((data / "processed" / "metrics_summary.csv").read_bytes(), report.read_bytes())

    summary = _rows(data / "processed" / "metrics_summary.csv")
    assert [(r["scope"], r["corpus"], r["model"]) for r in summary] == [
        (scope, *system) for scope, systems in ev.SCOPES.items() for system in systems
    ]
    # catalogo: recupera x1 (grado 1) y s1 (grado 2); el ideal usa {2, 1, 1, 0}.
    ideal = 3 + 1 / math.log2(3) + 1 / 2
    assert summary[0]["p_at_5"] == "0.4000"
    assert summary[0]["ndcg_at_10"] == f"{(1 + 3 / math.log2(3)) / ideal:.4f}"
    assert len(_rows(data / "processed" / "metrics_per_query.csv")) == 8 * 6
    assert "A50: 1" in report.read_text(encoding="utf-8")


def test_el_pool_solo_tiene_pares_fuera_de_la_muestra_y_no_sobrescribe(tmp_path):
    data = _data(tmp_path)
    path = data / "gold_standard" / "qrels_pool.csv"
    path.unlink()
    ev.write_pool(data)
    rows = _rows(path)
    assert list(rows[0]) == ev.JUDGE_FIELDS
    assert [(r["query_id"], r["doc_id"], r["relevance"]) for r in rows] == [
        (q, OUTSIDE, "") for q in QUERIES
    ]
    with pytest.raises(ev.EvaluationError, match="no se sobrescriben"):
        ev.write_pool(data)


def test_segunda_pasada_y_desacuerdos(tmp_path):
    data = _data(tmp_path)
    gold = data / "gold_standard"
    (gold / "qrels_pool.csv").unlink()
    (gold / "desacuerdos.csv").unlink()
    ev.write_pool(data)  # la plantilla vacía no impide comparar
    ev.write_second_pass(data)
    blank = _rows(gold / "qrels_50_DM.csv")
    assert {r["query_id"] for r in blank} == {"q1", "q2", "q3"}
    assert {r["relevance"] for r in blank} == {""}
    with pytest.raises(ev.EvaluationError, match="sin grado"):
        ev.compare(data)

    grades = {"s1": 2, "s2": 0, "s3": 1}
    for person, queries in ev.SECOND_PASS.items():
        second = [(q, d, grades[d]) for q in queries for d in SAMPLE]
        if person == "DM":
            second[0] = ("q1", "s1", 0)
        _grades(gold / f"qrels_50_{person}.csv", second)
        pool = [(q, OUTSIDE, 2 if (person, q) == ("JA", "q1") else 1) for q in QUERIES]
        _grades(gold / f"qrels_pool_{person}.csv", pool)

    assert ev.compare(data) == 2
    assert [r["archivo"] for r in _rows(gold / "desacuerdos.csv")] == ["qrels_50", "qrels_pool"]
    agreed = [r["relevance"] for r in _rows(gold / "qrels_pool.csv")]
    assert agreed == ["", "1", "1", "1", "1", "1"]
    with pytest.raises(ev.EvaluationError, match="no se sobrescriben"):
        ev.compare(data)


def _pool_without_grade(gold):
    _grades(gold / "qrels_pool.csv", [(q, OUTSIDE, "") for q in QUERIES])


def _unjudged(gold):
    _grades(gold / "qrels_pool.csv", [(q, OUTSIDE, 1) for q in QUERIES[1:]])


def _nothing_relevant(gold):
    _grades(gold / "qrels_50.csv", [(q, d, 0) for q in QUERIES for d in SAMPLE])


def _sample_in_pool(gold):
    _grades(gold / "qrels_pool.csv", [(q, d, 1) for q in QUERIES for d in (OUTSIDE, "s1")])


def _no_second_pass(gold):
    (gold / "desacuerdos.csv").unlink()


def _missing_system(gold):
    path = gold.parent / "processed" / "rankings.csv"
    kept = [r for r in _rows(path) if (r["corpus"], r["model"]) != ("A", "bm25")]
    _csv(path, list(kept[0]), [r.values() for r in kept])


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (_pool_without_grade, "sin grado"),
        (_unjudged, "sin juicio"),
        (_nothing_relevant, "sin relevantes"),
        (_sample_in_pool, "muestra"),
        (_no_second_pass, "desacuerdos.csv"),
        (_missing_system, "falta el sistema"),
    ],
)
def test_una_entrada_mala_no_escribe_nada(tmp_path, damage, message):
    data = _data(tmp_path)
    damage(data / "gold_standard")
    with pytest.raises(ev.EvaluationError, match=message):
        ev.run(data, tmp_path / "informe.md")
    assert not (data / "processed" / "metrics_summary.csv").exists()
    assert not (tmp_path / "informe.md").exists()


def test_caso_del_revisor_un_relevante_en_la_posicion_6():
    # José Luis: un solo relevante, de grado 1, en la posición 6: NDCG@10 = 1/log2(7).
    grades = {"a": 0, "b": 0, "c": 0, "d": 0, "e": 0, "f": 1}
    ranked = ["a", "b", "c", "d", "e", "f"]
    assert ev.precision_at_5(ranked, grades) == 0.0
    assert ev.ndcg_at_10(ranked, grades) == pytest.approx(0.3562, abs=5e-5)
