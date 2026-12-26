import hashlib
import shutil
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from src.classical_scraper import run as run_classical
from src.common import atomic_write, csv_bytes, read_csv
from src.robustness import RUIDO, compare, perturb, prepare
from src.validation import CAMPOS, run_robustness

FICHA = (Path(__file__).parent / "fixtures" / "ficha.html").read_bytes()
LOG = ["doc_id", "source_url", "final_url", "status", "fetched_at", "bytes", "html_path", "sha256"]


def _textos(html):
    return sorted(BeautifulSoup(html, "html.parser").stripped_strings)


def test_perturb_cambia_la_estructura_y_conserva_los_datos():
    modificado = perturb(FICHA)

    assert _textos(modificado) == sorted([*_textos(FICHA), RUIDO])
    assert b"price_color" not in modificado
    assert b"valoracion Three" in modificado
    assert modificado == perturb(FICHA)


def _datos(tmp_path, ids):
    filas = []
    for doc_id in ids:
        atomic_write(tmp_path / "raw" / "books" / f"{doc_id}.html", FICHA)
        filas.append(
            {
                "doc_id": doc_id,
                "source_url": "https://x/a",
                "final_url": "https://x/catalogue/a/index.html",
                "status": "ok",
                "fetched_at": "2026-01-01T00:00:00Z",
                "bytes": len(FICHA),
                "html_path": f"data/raw/books/{doc_id}.html",
                "sha256": hashlib.sha256(FICHA).hexdigest(),
            }
        )
    atomic_write(tmp_path / "processed" / "crawl_log.csv", csv_bytes(filas, LOG))
    muestra = csv_bytes([{"doc_id": d} for d in ids], ["doc_id"])
    atomic_write(tmp_path / "gold_standard" / "sample_50.csv", muestra)


def test_prepare_deja_carpetas_que_m3_puede_procesar(tmp_path):
    _datos(tmp_path, [f"d{i:02}" for i in range(12)])

    assert prepare(tmp_path, seed=42) == (12, 10)

    assert run_classical(tmp_path / "muestra") == (12, [])
    assert run_classical(tmp_path / "variantes") == (10, [])


def test_prepare_exige_toda_la_muestra_descargada(tmp_path):
    _datos(tmp_path, ["d1"])
    (tmp_path / "raw" / "books" / "d1.html").unlink()

    with pytest.raises(ValueError):
        prepare(tmp_path, seed=42)


def test_compare_calcula_la_diferencia():
    antes = [{"field": "price", "accuracy": 1.0}]
    despues = [{"field": "price", "accuracy": 0.6}]

    assert compare(antes, despues)[0]["delta"] == pytest.approx(-0.4)


def test_robustez_de_principio_a_fin(tmp_path):
    _datos(tmp_path, ["d1"])
    prepare(tmp_path, seed=42)
    # Como en un clon limpio: data/muestra no se versiona.
    shutil.rmtree(tmp_path / "muestra")
    for carpeta in (tmp_path, tmp_path / "variantes"):
        run_classical(carpeta)
        salida = carpeta / "processed"
        atomic_write(salida / "books_llm.csv", (salida / "books_classical.csv").read_bytes())
    gold = read_csv(tmp_path / "processed" / "books_classical.csv")
    atomic_write(
        tmp_path / "gold_standard" / "gold_extraction.csv",
        csv_bytes(gold, ["doc_id", *CAMPOS]),
    )

    filas = run_robustness(tmp_path)

    precio = next(f for f in filas if f["extractor"] == "classical" and f["field"] == "price")
    assert precio["delta"] == -1
