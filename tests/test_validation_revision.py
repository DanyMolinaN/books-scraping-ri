"""Casos aportados en la revisión de M5 (Dany). Los xfail son defectos por corregir."""

import pytest

from src.common import atomic_write, csv_bytes
from src.report import _html_line
from src.validation import CAMPOS, classify, evaluate, run

VACIO = dict.fromkeys(CAMPOS, "")


@pytest.mark.parametrize(
    ("campo", "gold", "salida", "esperado"),
    [
        ("price", "51.77", "51.770", "correct"),
        ("available_stock", "22", "In stock (22 available)", "wrong"),
        ("number_of_reviews", "0", "0", "correct"),
        ("image_url", "https://x/media/a.jpg", "https://x/catalogue/a.jpg", "wrong"),
    ],
)
def test_reglas_de_comparacion(campo, gold, salida, esperado):
    assert classify(campo, gold, salida) == esperado


def test_una_ficha_sin_fila_sigue_en_el_denominador():
    gold = {"d1": {**VACIO, "title": "A"}}
    total = evaluate(["d1"], gold, {})[-1]
    assert (total["evaluated"], total["omitted"], total["execution_errors"]) == (10, 1, 1)


@pytest.mark.xfail(strict=True, reason="una plantilla sin llenar se acepta como anotada")
def test_rechaza_filas_del_gold_sin_anotar(tmp_path):
    fila = {"doc_id": "d1", **VACIO, "title": "A"}
    archivos = {
        "gold_standard/sample_50.csv": fila,
        "gold_standard/gold_extraction.csv": {"doc_id": "d1", **VACIO},
        "processed/books_classical.csv": fila,
        "processed/books_llm.csv": fila,
    }
    for ruta, datos in archivos.items():
        atomic_write(tmp_path / ruta, csv_bytes([datos], ["doc_id", *CAMPOS]))
    with pytest.raises(ValueError):
        run(tmp_path)


@pytest.mark.xfail(strict=True, reason="cita la primera línea que contenga el número")
def test_la_evidencia_de_un_error_corresponde_al_campo(tmp_path):
    html = '<meta content="width=320">\n<p class="star-rating Three">\n<td>3</td>\n'
    atomic_write(tmp_path / "raw" / "books" / "d1.html", html.encode())
    assert "width" not in _html_line(tmp_path, "d1", "3")
