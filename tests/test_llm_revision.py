"""Casos aportados en la revisión de M4 (José Luis). Los xfail son defectos por corregir."""

import json
import urllib.request

import pytest
from test_llm_scraper import FakeClient, crear_entrada, respuesta_extraccion

from src.common import read_csv
from src.llm_scraper import OllamaClient, OllamaResponseError, OllamaUnavailableError, run


def test_un_html_alterado_se_informa_y_no_llega_al_modelo(tmp_path):
    crear_entrada(tmp_path, "d1")
    (tmp_path / "raw" / "books" / "d1.html").write_bytes(b"<html>otro</html>")
    cliente = FakeClient()

    total, fallos = run(tmp_path, cliente, sleep=lambda _: None)

    assert (total, fallos, cliente.calls) == (0, [("d1", "el SHA-256 no coincide")], [])


def test_el_upc_conserva_los_ceros_al_reanudar(tmp_path):
    crear_entrada(tmp_path, "d1")
    run(tmp_path, FakeClient(respuesta_extraccion()), sleep=lambda _: None)

    run(tmp_path, FakeClient(), sleep=lambda _: None)

    assert read_csv(tmp_path / "processed" / "books_llm.csv")[0]["book_id"] == "001234"


@pytest.mark.xfail(strict=True, reason="enunciado §10: una fila por ficha aunque falle")
def test_una_ficha_fallida_conserva_su_fila(tmp_path):
    crear_entrada(tmp_path, "d1")
    errores = [OllamaResponseError("sin JSON")] * 3

    run(tmp_path, FakeClient(*errores), sleep=lambda _: None)

    filas = read_csv(tmp_path / "processed" / "books_llm.csv")
    assert [fila["doc_id"] for fila in filas] == ["d1"]


@pytest.mark.xfail(strict=True, reason="el timeout de una ficha detiene toda la corrida")
def test_un_timeout_no_se_trata_como_ollama_apagado(monkeypatch):
    def agotar(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(urllib.request, "urlopen", agotar)
    cliente = OllamaClient("qwen2.5:3b", "http://127.0.0.1:11434")

    with pytest.raises(Exception) as error:
        cliente.generate("x", type(respuesta_extraccion()))

    assert not isinstance(error.value, OllamaUnavailableError)


@pytest.mark.xfail(strict=True, reason="enunciado §10: el enriquecimiento guarda evidencias")
def test_el_enriquecimiento_guarda_evidencias(tmp_path):
    crear_entrada(tmp_path, "d1")

    run(tmp_path, FakeClient(respuesta_extraccion()), sleep=lambda _: None)

    texto = (tmp_path / "processed" / "books_enriched.jsonl").read_text(encoding="utf-8")
    assert any("evidence" in clave for clave in json.loads(texto.splitlines()[0]))


@pytest.mark.xfail(strict=True, reason="enunciado §10: registrar la latencia por documento")
def test_se_registra_la_latencia_por_ficha(tmp_path):
    crear_entrada(tmp_path, "d1")

    run(tmp_path, FakeClient(respuesta_extraccion()), sleep=lambda _: None)

    texto = (tmp_path / "processed" / "llm_evidence.jsonl").read_text(encoding="utf-8")
    assert any("latency" in clave for clave in json.loads(texto.splitlines()[0]))
