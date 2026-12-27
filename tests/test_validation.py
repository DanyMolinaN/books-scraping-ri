import pytest

from src.common import atomic_write, csv_bytes, read_csv
from src.validation import CAMPOS, DESARROLLO, classify, draw_sample, evaluate, run

VACIO = dict.fromkeys(CAMPOS, "")


@pytest.mark.parametrize(
    ("campo", "gold", "salida", "esperado"),
    [
        ("title", "Café  solo", "Cafe\u0301 solo", "correct"),
        ("title", "Poetry", "poetry", "wrong"),
        ("currency", "GBP", "gbp", "correct"),
        ("price", "51.70", "51.7", "correct"),
        ("price", "51.70", "£51.70", "wrong"),
        ("number_of_reviews", "0", "", "omitted"),
        ("description", "", "", "correct"),
        ("description", "", "algo", "invented"),
    ],
)
def test_classify(campo, gold, salida, esperado):
    assert classify(campo, gold, salida) == esperado


def test_metricas_calculadas_a_mano():
    # Dos fichas; el gold solo tiene título y precio. La segunda no tiene fila en la salida.
    gold = {d: {**VACIO, "title": "A", "price": "10.00"} for d in ("d1", "d2")}
    salida = {"d1": {**VACIO, "title": "A", "price": "9.00", "rating": "3"}}

    total = evaluate(["d1", "d2"], gold, salida)[-1]

    # 20 campos: d1 tiene 8 correctos (título y 7 nulos); d2 tiene 8 nulos correctos.
    assert total["field"] == "global"
    assert (total["evaluated"], total["correct"]) == (20, 16)
    assert (total["omitted"], total["wrong"], total["invented"]) == (2, 1, 1)
    assert total["execution_errors"] == 1
    assert total["accuracy"] == pytest.approx(0.8)
    assert total["accuracy_present"] == pytest.approx(0.25)
    assert total["completeness"] == pytest.approx(0.5)


def _escribir(ruta, filas):
    atomic_write(ruta, csv_bytes(filas, ["doc_id", *CAMPOS]))


def _datos(tmp_path, gold):
    fila = {"doc_id": "d1", **VACIO, "title": "A"}
    _escribir(tmp_path / "gold_standard" / "sample_50.csv", [fila])
    _escribir(tmp_path / "gold_standard" / "gold_extraction.csv", gold)
    for nombre in ("books_classical.csv", "books_llm.csv"):
        _escribir(tmp_path / "processed" / nombre, [fila])


def test_run_escribe_las_metricas(tmp_path):
    _datos(tmp_path, [{"doc_id": "d1", **VACIO, "title": "A"}])

    run(tmp_path)

    filas = read_csv(tmp_path / "processed" / "extraction_metrics.csv")
    assert len(filas) == 2 * (len(CAMPOS) + 1)
    assert {f["extractor"] for f in filas} == {"classical", "llm"}


@pytest.mark.parametrize(
    "gold",
    [[], [{"doc_id": "otro"}], [{"doc_id": "d1"}, {"doc_id": "d1"}]],
)
def test_run_rechaza_un_gold_incompleto_o_repetido(tmp_path, gold):
    _datos(tmp_path, gold)

    with pytest.raises(ValueError):
        run(tmp_path)


def test_sorteo_reproducible_sin_fichas_de_desarrollo(tmp_path):
    ids = [f"d{i:03}" for i in range(80)] + sorted(DESARROLLO)
    filas = [{"doc_id": d, "source_url": f"https://x/{d}"} for d in ids]
    for carpeta, orden in (("a", filas), ("b", filas[::-1])):
        ruta = tmp_path / carpeta / "processed" / "urls.csv"
        atomic_write(ruta, csv_bytes(orden, ["doc_id", "source_url"]))

    muestra = draw_sample(tmp_path / "a")

    assert muestra == draw_sample(tmp_path / "b")
    assert len(set(muestra)) == 50
    assert not set(muestra) & DESARROLLO
    with pytest.raises(ValueError):
        draw_sample(tmp_path / "a")


def test_una_fila_vacia_es_un_error_de_ejecucion():
    gold = {"d1": {**VACIO, "title": "A"}}

    total = evaluate(["d1"], gold, {"d1": {"doc_id": "d1", **VACIO}})[-1]

    assert (total["execution_errors"], total["omitted"]) == (1, 1)
