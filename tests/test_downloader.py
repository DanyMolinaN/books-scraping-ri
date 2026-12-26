"""Pruebas de M2 sin acceso a Internet."""

import csv
import hashlib

import pytest

from src import downloader
from src.crawler import Response

BASE = "https://books.toscrape.com/catalogue/"
HTML = "<html><body>£10</body></html>".encode()


def reply(status=200, body=HTML, ctype="text/html", url=BASE + "a.html"):
    return Response(status, url, ctype, body, {})


def fake(*items, robots=None):
    queue, calls = list(items), []

    def fetch(url):
        if url.endswith("robots.txt"):
            return robots or reply(404, url=url)
        calls.append(url)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    fetch.calls = calls
    return fetch


def run(tmp_path, fetch, names=("a",)):
    processed = tmp_path / "processed"
    processed.mkdir(exist_ok=True)
    lines = [f"{n},{BASE}{n}.html" for n in names]
    (processed / "urls.csv").write_text("\n".join(["doc_id,source_url", *lines]), "utf-8")
    downloader.download(tmp_path, fetch=fetch, sleep=lambda s: None)
    with open(processed / "crawl_log.csv", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_guarda_los_bytes_originales(tmp_path):
    row = run(tmp_path, fake(reply()))[0]
    assert row["status"] == "ok"
    assert (tmp_path / "raw" / "books" / "a.html").read_bytes() == HTML
    assert row["sha256"] == hashlib.sha256(HTML).hexdigest()


def test_reintenta_tras_timeout(tmp_path):
    fetch = fake(TimeoutError(), reply())
    assert run(tmp_path, fetch)[0]["status"] == "ok" and len(fetch.calls) == 2


@pytest.mark.parametrize("response", [reply(404), reply(ctype="image/png"), reply(body=b"<html>")])
def test_no_guarda_paginas_invalidas(tmp_path, response):
    assert run(tmp_path, fake(response))[0]["status"] == "error"
    assert not (tmp_path / "raw" / "books" / "a.html").exists()


def test_429_persistente_detiene_todo(tmp_path):
    fetch = fake(*[reply(429)] * 3)
    rows = run(tmp_path, fetch, names=("a", "b"))
    assert [r["http_status"] for r in rows] == ["429"] and len(fetch.calls) == 3


def test_reanuda_sin_descargar(tmp_path):
    run(tmp_path, fake(reply()))
    fetch = fake()
    assert run(tmp_path, fetch)[0]["status"] == "ok" and fetch.calls == []


def test_archivo_alterado_se_vuelve_a_descargar(tmp_path):
    run(tmp_path, fake(reply()))
    (tmp_path / "raw" / "books" / "a.html").write_bytes(b"roto")
    fetch = fake(reply())
    run(tmp_path, fetch)
    assert len(fetch.calls) == 1


def test_fallo_de_escritura(tmp_path, monkeypatch):
    real = downloader.atomic_write

    def write(path, data):
        if path.suffix == ".html":
            raise OSError("disco lleno")
        real(path, data)

    monkeypatch.setattr(downloader, "atomic_write", write)
    assert "disco lleno" in run(tmp_path, fake(reply()))[0]["error"]


def test_respeta_robots(tmp_path):
    fetch = fake(robots=reply(body=b"User-agent: *\nDisallow: /"))
    assert "robots" in run(tmp_path, fetch)[0]["error"] and fetch.calls == []
