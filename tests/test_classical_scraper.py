"""Pruebas de M3 con una ficha reducida y sin red."""

import csv
import hashlib
from pathlib import Path

from src import classical_scraper as m3

FICHA = (Path(__file__).parent / "fixtures" / "ficha.html").read_bytes()
URL = "https://books.toscrape.com/catalogue/cancion_1/index.html"
LOG = ["doc_id", "source_url", "final_url", "status", "fetched_at", "html_path", "sha256"]


def fila(data_dir, doc_id="a", contenido=FICHA, status="ok"):
    ruta = data_dir / "raw" / "books" / f"{doc_id}.html"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)
    sha = hashlib.sha256(contenido).hexdigest()
    valores = [doc_id, URL, URL, status, "2026-12-25T22:58:24+00:00", ruta.as_posix(), sha]
    return dict(zip(LOG, valores, strict=True))


def escribir_log(data_dir, *filas):
    ruta = data_dir / "processed" / "crawl_log.csv"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=LOG)
        writer.writeheader()
        writer.writerows(filas)


def salida(data_dir):
    ruta = data_dir / "processed" / "books_classical.csv"
    with open(ruta, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_ficha_completa():
    assert m3.extract(FICHA, URL) == {
        "book_id": "0012e45600000000",
        "title": "Canción de prueba",
        "category": "Poetry",
        "description": "It’s a “test” — ...more",
        "price": "51.77",
        "currency": "GBP",
        "rating": "3",
        "available_stock": "22",
        "number_of_reviews": "0",
        "image_url": "https://books.toscrape.com/media/cache/aa/bb/portada.jpg",
    }


def test_no_toma_datos_de_otros_libros():
    html = FICHA.replace('<p class="price_color">£51.77</p>'.encode(), b"")
    html = html.replace(b'<p class="star-rating Three"></p>', b"")
    datos = m3.extract(html, URL)
    assert (datos["price"], datos["currency"], datos["rating"]) == ("", "", "")


def test_sin_descripcion_queda_vacia():
    html = FICHA.replace(b'id="product_description"', b'id="otra"')
    assert m3.extract(html, URL)["description"] == ""


def test_valores_no_interpretables_quedan_vacios():
    html = FICHA.replace("£51.77".encode(), b"gratis")
    html = html.replace(b"(22 available)", b"").replace(b"Three", b"Seis")
    datos = m3.extract(html, URL)
    assert (datos["price"], datos["available_stock"], datos["rating"]) == ("", "", "")


def test_html_sin_la_estructura_no_inventa():
    assert set(m3.extract(b"<html></html>", URL).values()) == {""}


def test_escribe_el_contrato(tmp_path):
    escribir_log(tmp_path, fila(tmp_path))
    assert m3.run(tmp_path) == (1, [])
    registro = salida(tmp_path)[0]
    assert list(registro) == m3.FIELDS
    assert registro["doc_id"] == "a" and registro["source_url"] == URL
    assert registro["scraped_at"] == "2026-12-25T22:58:24+00:00"


def test_un_fallo_no_detiene_las_demas(tmp_path):
    alterada = fila(tmp_path, "b")
    (tmp_path / "raw" / "books" / "b.html").write_bytes(b"alterado")
    ausente = fila(tmp_path, "c")
    (tmp_path / "raw" / "books" / "c.html").unlink()
    descarga_fallida = fila(tmp_path, "d", status="error")
    escribir_log(tmp_path, alterada, ausente, descarga_fallida, fila(tmp_path, "e"))
    total, fallos = m3.run(tmp_path)
    assert total == 1 and [doc_id for doc_id, _ in fallos] == ["b", "c"]
    assert [r["doc_id"] for r in salida(tmp_path)] == ["e"]


def test_dos_ejecuciones_dan_el_mismo_archivo(tmp_path):
    escribir_log(tmp_path, fila(tmp_path))
    ruta = tmp_path / "processed" / "books_classical.csv"
    m3.run(tmp_path)
    primera = ruta.read_bytes()
    m3.run(tmp_path)
    assert ruta.read_bytes() == primera


def test_usa_url_final_para_resolver_imagen_y_conserva_source_url(tmp_path):
    registro = fila(tmp_path)
    registro["final_url"] = "https://books.toscrape.com/catalogue/redirected/deep/index.html"
    escribir_log(tmp_path, registro)

    assert m3.run(tmp_path) == (1, [])
    libro = salida(tmp_path)[0]
    assert libro["source_url"] == URL
    assert libro["image_url"] == (
        "https://books.toscrape.com/catalogue/media/cache/aa/bb/portada.jpg"
    )


def test_usa_la_copia_local_si_html_path_apunta_a_una_ubicacion_anterior(tmp_path):
    registro = fila(tmp_path)
    registro["html_path"] = str(tmp_path.parent / "copia-anterior" / "books" / "a.html")
    escribir_log(tmp_path, registro)

    assert m3.run(tmp_path) == (1, [])
    assert salida(tmp_path)[0]["title"] == "Canción de prueba"


def test_numero_de_resenas_no_numerico_queda_vacio():
    html = FICHA.replace(b"<td>0</td>", b"<td>cero</td>")

    assert m3.extract(html, URL)["number_of_reviews"] == ""
