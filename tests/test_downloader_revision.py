"""Casos aportados en la revisión de M2 (José Luis).

Los marcados con `xfail` fallan hoy. Al corregir cada uno se quita su marca; con `strict=True`
la suite avisa si ya pasa y la marca sigue puesta.
"""

import pytest

from src import downloader
from src.common import read_csv
from tests.test_downloader import BASE, fake, reply, run


def pendiente(motivo):
    return pytest.mark.xfail(strict=True, reason=motivo)


def manifiesto(tmp_path, *doc_ids):
    processed = tmp_path / "processed"
    processed.mkdir(exist_ok=True)
    lineas = [f"{d},{BASE}a.html" for d in doc_ids]
    (processed / "urls.csv").write_text("\n".join(["doc_id,source_url", *lineas]), "utf-8")


def bajar(tmp_path, fetch, **opciones):
    return downloader.download(tmp_path, fetch=fetch, sleep=lambda s: None, **opciones)


def test_403_detiene_sin_pedir_la_siguiente(tmp_path):
    fetch = fake(reply(403))
    rows = run(tmp_path, fetch, names=("a", "b"))
    assert [r["http_status"] for r in rows] == ["403"] and len(fetch.calls) == 1


def test_robots_ilegible_no_descarga_fichas(tmp_path):
    manifiesto(tmp_path, "a")
    fetch = fake(robots=reply(500))
    with pytest.raises(OSError):
        bajar(tmp_path, fetch)
    assert fetch.calls == []


@pendiente("doc_id con ../ escribe fuera de data/raw/books")
def test_doc_id_no_sale_de_la_carpeta(tmp_path):
    manifiesto(tmp_path, "../../fuera")
    bajar(tmp_path, fake(reply()))
    assert not (tmp_path / "fuera.html").exists()


@pendiente("un límite negativo recorta el manifiesto y reporta 100 %")
def test_limite_negativo_se_rechaza(tmp_path):
    manifiesto(tmp_path, "a", "b")
    with pytest.raises(ValueError):
        bajar(tmp_path, fake(reply(), reply()), limit=-1)


@pendiente("sin urls.csv termina como 0/0, sin explicar la causa")
def test_sin_manifiesto_falla_con_claridad(tmp_path):
    with pytest.raises(FileNotFoundError):
        bajar(tmp_path, fake())


@pendiente("si --force falla, el log marca error sobre una copia que sigue siendo válida")
def test_force_fallido_conserva_la_copia_valida(tmp_path):
    manifiesto(tmp_path, "a")
    bajar(tmp_path, fake(reply()))
    bajar(tmp_path, fake(reply(404)), force=True)
    fila = read_csv(tmp_path / "processed" / "crawl_log.csv")[0]
    assert downloader.is_valid(fila)
