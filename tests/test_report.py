from pathlib import Path

import pytest

from src.common import atomic_write, csv_bytes
from src.report import _html_line, build, importar_latencias
from src.validation import CAMPOS

VACIO = dict.fromkeys(CAMPOS, "")


def _escribir(ruta, filas):
    atomic_write(ruta, csv_bytes(filas, ["doc_id", *CAMPOS]))


def _datos(tmp_path):
    bueno = {"doc_id": "d1", **VACIO, "title": "A", "price": "10.00"}
    _escribir(tmp_path / "gold_standard" / "sample_50.csv", [bueno])
    _escribir(tmp_path / "gold_standard" / "gold_extraction.csv", [bueno])
    _escribir(tmp_path / "processed" / "books_classical.csv", [bueno])
    _escribir(tmp_path / "processed" / "books_llm.csv", [{**bueno, "price": ""}])
    atomic_write(tmp_path / "processed" / "latencia_llm.csv", b"doc_id,seconds\nd1,150\n")


def test_informe_resume_metricas_y_errores(tmp_path):
    _datos(tmp_path)

    informe = build(tmp_path)

    assert "| Exactitud global | 100.0% | 90.0% |" in informe
    assert "| LLM | d1 | price | omitted | 10.00 |" in informe
    assert "150.000 (1 fichas)" in informe
    assert "la del LLM cubre 1 de 1 fichas" in informe
    assert "xychart-beta" in informe
    assert "--robustez" in informe


def test_importa_la_latencia_de_cada_ficha_de_la_muestra(tmp_path):
    _datos(tmp_path)
    linea = b'{"doc_id": "d1", "latency_s": 12.5}\n'
    atomic_write(tmp_path / "otra" / "processed" / "llm_evidence.jsonl", linea * 2)

    assert importar_latencias(tmp_path / "otra", tmp_path) == 1

    guardado = (tmp_path / "processed" / "latencia_llm.csv").read_text(encoding="utf-8")
    assert guardado.splitlines() == ["doc_id,seconds", "d1,12.5"]


def test_no_importa_latencias_incompletas(tmp_path):
    _datos(tmp_path)
    atomic_write(tmp_path / "otra" / "processed" / "llm_evidence.jsonl", b'{"doc_id": "d2"}\n')

    with pytest.raises(ValueError, match="1 de 1"):
        importar_latencias(tmp_path / "otra", tmp_path)

    assert "d1,150" in (tmp_path / "processed" / "latencia_llm.csv").read_text(encoding="utf-8")


def test_informe_exige_el_gold(tmp_path):
    with pytest.raises(ValueError):
        build(tmp_path)


@pytest.mark.parametrize("campo", CAMPOS)
def test_la_evidencia_existe_para_cada_campo(tmp_path, campo):
    ficha = (Path(__file__).parent / "fixtures" / "ficha.html").read_bytes()
    atomic_write(tmp_path / "raw" / "books" / "d1.html", ficha)

    assert _html_line(tmp_path, "d1", campo)
