import csv

import pytest

from src import crawler

BASE = "https://books.toscrape.com/"
P2 = BASE + "catalogue/page-2.html"


def pagina(fichas, siguiente=None):
    """HTML mínimo de una página del catálogo."""
    cuerpo = "".join(
        f'<article class="product_pod"><h3><a href="{f}">x</a></h3></article>' for f in fichas
    )
    if siguiente:
        cuerpo += f'<ul class="pager"><li class="next"><a href="{siguiente}">next</a></li></ul>'
    return f"<html><body>{cuerpo}</body></html>".encode()


def html(cuerpo, url):
    return crawler.Response(200, url, "text/html", cuerpo, {})


class Sitio:
    """Sitio simulado: cada URL tiene una lista de respuestas que se consumen en orden."""

    def __init__(self, paginas):
        self.paginas = {url: v if isinstance(v, list) else [v] for url, v in paginas.items()}
        self.pedidas = []

    def __call__(self, url):
        self.pedidas.append(url)
        if url not in self.paginas:
            return crawler.Response(404, url, "text/html", b"", {})
        cola = self.paginas[url]
        r = cola.pop(0) if len(cola) > 1 else cola[0]
        if isinstance(r, Exception):
            raise r
        return r if isinstance(r, crawler.Response) else html(r, url)


def rastrear(sitio, **kwargs):
    esperas = []
    resultado = crawler.crawl(BASE, sitio, sleep=esperas.append, **kwargs)
    return resultado, esperas


def urls(resultado):
    return [libro.source_url for libro in resultado.books]


def test_resuelve_enlaces_relativos_hasta_la_ultima_pagina():
    sitio = Sitio(
        {
            BASE: pagina(["catalogue/a_1/index.html"], "catalogue/page-2.html"),
            P2: pagina(["b_2/index.html"]),
        }
    )
    resultado, _ = rastrear(sitio)
    assert urls(resultado) == [BASE + "catalogue/a_1/index.html", BASE + "catalogue/b_2/index.html"]
    assert resultado.books[1].catalogue_url == P2
    assert resultado.pages == 2
    assert resultado.errors == []


def test_descarta_duplicados():
    sitio = Sitio({BASE: pagina(["a.html", "a.html#top"])})
    resultado, _ = rastrear(sitio)
    assert urls(resultado) == [BASE + "a.html"]
    assert resultado.duplicates == 1


def test_termina_ante_un_ciclo():
    sitio = Sitio(
        {
            BASE: pagina(["a.html"], "catalogue/page-2.html"),
            P2: pagina(["b.html"], BASE),
        }
    )
    resultado, _ = rastrear(sitio)
    assert resultado.pages == 2
    assert sitio.pedidas.count(BASE) == 1


def test_no_sale_del_sitio():
    sitio = Sitio(
        {BASE: pagina(["https://otro.example/x.html", "a.html"], "https://otro.example/")}
    )
    resultado, _ = rastrear(sitio)
    assert urls(resultado) == [BASE + "a.html"]
    assert not any("otro.example" in u for u in sitio.pedidas)
    assert len(resultado.errors) == 2


def test_registra_una_respuesta_http_fallida_sin_reintentar_un_404():
    sitio = Sitio({BASE: pagina(["a.html"], "catalogue/page-2.html")})
    resultado, _ = rastrear(sitio)
    assert sitio.pedidas.count(P2) == 1
    assert resultado.errors == [{"url": P2, "error": "HTTP 404"}]
    assert resultado.pages == 1


def test_respeta_retry_after_ante_un_429():
    limitada = crawler.Response(429, BASE, "text/html", b"", {"retry-after": "7"})
    sitio = Sitio({BASE: [limitada, pagina(["a.html"])]})
    resultado, esperas = rastrear(sitio)
    assert urls(resultado) == [BASE + "a.html"]
    assert 7 in esperas


def test_deja_de_reintentar_tras_tres_errores_de_red():
    sitio = Sitio({BASE: TimeoutError("sin respuesta")})
    resultado, _ = rastrear(sitio)
    assert sitio.pedidas.count(BASE) == 3
    assert "sin respuesta" in resultado.errors[0]["error"]


def test_pausa_al_menos_un_segundo_antes_de_cada_solicitud_tras_la_primera():
    sitio = Sitio({BASE: pagina(["a.html"], "catalogue/page-2.html"), P2: pagina(["b.html"])})
    _, esperas = rastrear(sitio)
    assert len(esperas) == len(sitio.pedidas) - 1
    assert min(esperas) >= 1


def test_rechaza_una_pausa_menor_de_un_segundo():
    with pytest.raises(ValueError):
        crawler.crawl(BASE, Sitio({}), delay=0.5)


def test_no_acepta_contenido_que_no_es_html():
    sitio = Sitio({BASE: crawler.Response(200, BASE, "application/json", b"{}", {})})
    resultado, _ = rastrear(sitio)
    assert resultado.pages == 0
    assert "no es HTML" in resultado.errors[0]["error"]


def test_una_pagina_sin_fichas_es_un_error():
    resultado, _ = rastrear(Sitio({BASE: pagina([])}))
    assert "sin fichas" in resultado.errors[0]["error"]


def test_obedece_robots_txt():
    robots = crawler.Response(
        200, BASE + "robots.txt", "text/plain", b"User-agent: *\nDisallow: /", {}
    )
    sitio = Sitio({BASE + "robots.txt": robots, BASE: pagina(["a.html"])})
    resultado, _ = rastrear(sitio)
    assert BASE not in sitio.pedidas
    assert "robots.txt" in resultado.errors[0]["error"]


def test_no_empieza_si_robots_txt_no_se_puede_leer():
    robots = crawler.Response(503, BASE + "robots.txt", "text/plain", b"", {})
    sitio = Sitio({BASE + "robots.txt": robots, BASE: pagina(["a.html"])})
    resultado, _ = rastrear(sitio)
    assert BASE not in sitio.pedidas
    assert resultado.books == []


def test_doc_id_estable():
    assert crawler.doc_id("HTTPS://Books.ToScrape.com/a.html#x") == crawler.doc_id(BASE + "a.html")
    assert len(crawler.doc_id(BASE)) == 16


def test_guarda_manifiesto_informe_y_bytes_originales(tmp_path):
    cuerpo = pagina(["a.html"])
    resultado, _ = rastrear(Sitio({BASE: cuerpo}))
    crawler.save(resultado, tmp_path)
    with open(tmp_path / "processed" / "urls.csv", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    assert list(filas[0]) == ["doc_id", "source_url", "catalogue_url", "discovered_at"]
    assert (tmp_path / "raw" / "catalogue" / "page-001.html").read_bytes() == cuerpo
    assert (tmp_path / "processed" / "crawl_report.json").exists()
