import csv
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from pydantic import ValidationError

from src import llm_scraper as m4
from src.llm_scraper import (
    EnrichmentResponse,
    ExtractionResponse,
    OllamaClient,
    OllamaExtractionResponse,
    OllamaTimeoutError,
    OllamaUnavailableError,
    clean_html,
    normalize_fields,
    run,
    verificar,
)

BOOK_HTML = """<!DOCTYPE html><html><head><title>omitido</title></head><body>
<!-- comentario omitido --><script>script omitido</script><style>.x{}</style>
<h1>Test Book</h1><a href="category.html">Poetry</a>
<div id="product_description"><h2>Product Description</h2></div>
<p>A &#39;fine&#39; book.</p>
<p class="price_color">£12.50</p><p class="star-rating Three"></p>
<p>In stock (4 available)</p><td>001234</td><td>0</td>
<img src="../../media/book.jpg" alt="Portada"></body></html>""".encode()

BASE_URL = "https://books.toscrape.com/catalogue/"


def campos_factuales():
    return {
        field: {"value": f"valor-{field}", "evidence": f"evidencia-{field}"}
        for field in (
            "book_id",
            "title",
            "category",
            "description",
            "price",
            "rating",
            "available_stock",
            "number_of_reviews",
            "image_url",
        )
    }


def respuesta_extraccion(title="Test Book", title_evidence="<h1>Test Book</h1>"):
    fields = {
        "book_id": {"value": "001234", "evidence": "<td>001234</td>"},
        "title": {"value": title, "evidence": title_evidence},
        "category": {"value": "Poetry", "evidence": '<a href="category.html">Poetry</a>'},
        "description": {
            "value": "A 'fine' book.",
            "evidence": "<p>A &#39;fine&#39; book.</p>",
        },
        "price": {"value": "£12.50", "evidence": '<p class="price_color">£12.50</p>'},
        "rating": {"value": "Three", "evidence": "star-rating Three"},
        "available_stock": {
            "value": "(4 available)",
            "evidence": "(4 available)",
        },
        "number_of_reviews": {"value": "0", "evidence": "<td>0</td>"},
        "image_url": {
            "value": "../../media/book.jpg",
            "evidence": 'src="../../media/book.jpg"',
        },
    }
    return ExtractionResponse.model_validate(fields)


def inferencia(valor, cita):
    return {"value": valor, "evidence": cita}


def error_esquema():
    with pytest.raises(ValidationError) as error:
        ExtractionResponse.model_validate({})
    return error.value


def crear_entrada(data_dir: Path, *doc_ids):
    raw_dir = data_dir / "raw" / "books"
    processed_dir = data_dir / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for doc_id in doc_ids:
        path = raw_dir / f"{doc_id}.html"
        path.write_bytes(BOOK_HTML)
        rows.append(
            {
                "doc_id": doc_id,
                "source_url": f"{BASE_URL}{doc_id}/index.html",
                "final_url": f"{BASE_URL}{doc_id}/index.html",
                "status": "ok",
                "fetched_at": "2026-12-25T22:00:00+00:00",
                "html_path": path.as_posix(),
                "sha256": hashlib.sha256(BOOK_HTML).hexdigest(),
            }
        )
    with open(processed_dir / "crawl_log.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


class FakeClient:
    def __init__(self, *responses, model="qwen2.5:3b"):
        self.responses = list(responses)
        self.model = model
        self.timeout = 120
        self.seed = 42
        self.num_ctx = 8192
        self.last_usage = None
        self.calls = []

    def generate(self, prompt, response_model):
        self.calls.append((prompt, response_model))
        if not self.responses and response_model is EnrichmentResponse:
            return EnrichmentResponse()
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        if callable(response):
            return response(response_model)
        if isinstance(response, ExtractionResponse):
            return response_model.model_validate(
                response.model_dump(include=set(response_model.model_fields))
            )
        return response


def llamadas_de_tipo(cliente, response_model):
    if response_model in (ExtractionResponse, OllamaExtractionResponse):
        return sum(model_type is not EnrichmentResponse for _, model_type in cliente.calls)
    return sum(model_type is response_model for _, model_type in cliente.calls)


class FakeHttpResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


def test_valida_salida_estructurada_con_evidencia_por_campo():
    resultado = ExtractionResponse.model_validate(campos_factuales())

    assert resultado.title.value == "valor-title"
    assert resultado.title.evidence == "evidencia-title"
    assert set(resultado.model_fields_set) == set(campos_factuales())


def test_rechaza_campo_factual_ausente_o_con_clave_extra():
    incompleto = campos_factuales()
    del incompleto["title"]
    with pytest.raises(ValidationError):
        ExtractionResponse.model_validate(incompleto)

    extra = campos_factuales() | {"invented": {"value": "x", "evidence": "y"}}
    with pytest.raises(ValidationError):
        ExtractionResponse.model_validate(extra)


def test_rechaza_valores_no_textuales():
    datos = campos_factuales()
    datos["price"] = {"value": 12.5, "evidence": "£12.50"}

    with pytest.raises(ValidationError):
        ExtractionResponse.model_validate(datos)


def test_esquema_ollama_no_solicita_description():
    datos = campos_factuales()
    datos.pop("description")

    respuesta = OllamaExtractionResponse.model_validate(datos)

    assert "description" not in OllamaExtractionResponse.model_fields
    assert "description" not in respuesta.model_dump()


def test_enriquecimiento_ausente_se_representa_con_listas_vacias():
    resultado = EnrichmentResponse.model_validate({})

    assert resultado.main_topic is None
    assert resultado.secondary_topics == []
    assert resultado.keywords == []
    assert resultado.audience == []


def test_rechaza_elementos_no_textuales_en_el_enriquecimiento():
    with pytest.raises(ValidationError):
        EnrichmentResponse.model_validate({"keywords": [{"value": 7, "evidence": "Poetry"}]})


def test_limpia_secciones_sin_reserializar_ni_perder_atributos():
    html = (
        "<head><title>head</title></head><body><!-- comentario -->"
        "<script>const x = 1;</script><style>.x { color: red; }</style>"
        '<div class="product_main" data-key="v">'
        '<meta content="meta-value"><a href="../book.html" title="Libro">'
        'D&#39;Arcy</a><img src="cover.jpg" alt="Portada"></div>'
        "</body>"
    )

    resultado = clean_html(html)

    assert "<head>" not in resultado and "<script>" not in resultado
    assert "<style>" not in resultado and "<!--" not in resultado
    assert (
        '<div class="product_main" data-key="v"><meta content="meta-value">'
        '<a href="../book.html" title="Libro">D&#39;Arcy</a>'
        '<img src="cover.jpg" alt="Portada"></div>'
    ) in resultado


def test_limpieza_es_idempotente():
    html = "<html><head>x</head><body><p class='title'>Libro</p></body></html>"

    una = clean_html(html)

    assert clean_html(una) == una


def test_extrae_descripcion_local_con_evidencia_literal_completa():
    page = BOOK_HTML.decode().replace(
        "<p>A &#39;fine&#39; book.</p>",
        '<p class="description">A &#39;fine&#39; book.</p>',
    )

    resultado = m4._extract_description(page)

    assert resultado == (
        "A 'fine' book.",
        '<p class="description">A &#39;fine&#39; book.</p>',
    )


def test_no_extrae_descripcion_si_falta_el_bloque_de_producto():
    page = BOOK_HTML.decode().replace(
        '<div id="product_description">',
        '<div id="other_section">',
    )

    assert m4._extract_description(page) is None


def test_descripcion_ausente_no_reintenta_ollama(tmp_path):
    crear_entrada(tmp_path, "book-1")
    html_path = tmp_path / "raw" / "books" / "book-1.html"
    html = html_path.read_bytes().replace(
        b'<div id="product_description">',
        b'<div id="missing_description">',
    )
    html_path.write_bytes(html)
    log_path = tmp_path / "processed" / "crawl_log.csv"
    with log_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    rows[0]["sha256"] = hashlib.sha256(html).hexdigest()
    with log_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    cliente = FakeClient(respuesta_extraccion())
    total, failures = run(tmp_path, cliente)

    assert total == 1 and not failures
    assert llamadas_de_tipo(cliente, OllamaExtractionResponse) == 1
    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    description = next(item for item in evidence if item["field"] == "description")
    assert not description["verified"]
    assert description["status"] == "absent"
    assert description["attempts"] == 0


def test_prompt_exige_citas_html_literales_y_valores_de_origen():
    prompt = m4._prompt("book-1", f"{BASE_URL}book-1/index.html", BOOK_HTML.decode())

    instructions = prompt.split("HTML reducido:", 1)[0]
    assert "Los campos requeridos son book_id, title, category, price" in instructions
    assert "description" not in instructions
    assert "texto visible del enlace de categoría más profundo" in prompt
    assert "No devuelvas el href" in prompt
    retry_prompt = m4._prompt(
        "book-1",
        f"{BASE_URL}book-1/index.html",
        BOOK_HTML.decode(),
        "title: el valor no aparece dentro de la evidencia",
    )
    assert "En el intento anterior" in retry_prompt
    assert "title" in retry_prompt
    assert "price incluye el símbolo de moneda" in prompt
    assert "rating es la palabra" in prompt
    assert "exactamente el valor relativo" in prompt


def test_verifica_evidencia_con_entidades_y_saltos_de_linea():
    pagina = "<p>D&#39;Arcy\r\nBook</p>"

    assert verificar("D'Arcy", "D&#39;Arcy\r\nBook", pagina)


def test_rechaza_evidencia_ausente_o_que_no_contiene_el_valor():
    pagina = "<p>Available (22 items)</p>"

    assert not verificar("23", "(22 items)", pagina)
    assert not verificar("22", "(22 items)", "<p>Sin existencias</p>")


def test_rechaza_valor_o_evidencia_vacios():
    assert not verificar("", "cita", "<p>cita</p>")
    assert not verificar("cita", "", "<p>cita</p>")


def test_normaliza_campos_y_resuelve_imagen_contra_url_final():
    datos = campos_factuales()
    datos.update(
        price={"value": "£51.77", "evidence": "£51.77"},
        rating={"value": "Three", "evidence": "Three"},
        available_stock={"value": "(22 available)", "evidence": "(22 available)"},
        number_of_reviews={"value": "0", "evidence": "0"},
        image_url={"value": "../../media/cover.jpg", "evidence": 'src="../../media/cover.jpg"'},
    )

    valores = normalize_fields(
        ExtractionResponse.model_validate(datos),
        "https://books.toscrape.com/catalogue/book/index.html",
    )

    assert (valores["price"], valores["currency"]) == ("51.77", "GBP")
    assert valores["rating"] == "3"
    assert valores["available_stock"] == "22"
    assert valores["number_of_reviews"] == "0"
    assert valores["image_url"] == "https://books.toscrape.com/media/cover.jpg"


def test_campos_no_interpretables_quedan_vacios():
    datos = campos_factuales()
    datos.update(
        price={"value": "gratis", "evidence": "gratis"},
        rating={"value": "Six", "evidence": "Six"},
        available_stock={"value": "stock disponible", "evidence": "stock disponible"},
        number_of_reviews={"value": "varias", "evidence": "varias"},
        image_url={"value": "", "evidence": ""},
    )

    valores = normalize_fields(
        ExtractionResponse.model_validate(datos),
        "https://books.toscrape.com/catalogue/book/index.html",
    )

    assert (valores["price"], valores["currency"]) == ("", "")
    assert valores["rating"] == ""
    assert valores["available_stock"] == ""
    assert valores["number_of_reviews"] == ""
    assert valores["image_url"] == ""


def test_no_asigna_moneda_no_soportada():
    datos = campos_factuales()
    datos["price"] = {"value": "$12.50", "evidence": "$12.50"}

    valores = normalize_fields(
        ExtractionResponse.model_validate(datos),
        "https://books.toscrape.com/catalogue/book/index.html",
    )

    assert (valores["price"], valores["currency"]) == ("", "")


def test_cliente_ollama_envia_json_schema_y_opciones(monkeypatch):
    datos = campos_factuales()
    datos.pop("description")
    contenido = json.dumps(datos).encode()
    respuesta = json.dumps({"message": {"content": contenido.decode()}}).encode()
    llamadas = []

    def fake_urlopen(request, timeout):
        llamadas.append((request, timeout))
        return FakeHttpResponse(respuesta)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    cliente = OllamaClient(
        model="qwen2.5:3b",
        base_url="http://127.0.0.1:11434",
        timeout=120,
    )

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    resultado = cliente.generate("prompt de prueba", OllamaExtractionResponse)

    request, timeout = llamadas[0]
    body = json.loads(request.data)
    assert request.full_url == "http://127.0.0.1:11434/api/chat"
    assert timeout == 120
    assert body["model"] == "qwen2.5:3b"
    assert body["format"] == OllamaExtractionResponse.model_json_schema()
    assert body["options"] == {
        "temperature": 0,
        "seed": 42,
        "num_ctx": 8192,
        "num_predict": m4.MAX_OUTPUT_TOKENS,
    }
    assert resultado.title.value == "valor-title"


def test_cliente_ollama_rechaza_endpoint_remoto():
    with pytest.raises(ValueError, match="local"):
        OllamaClient("qwen2.5:3b", "https://ollama.example")


def test_cliente_ollama_expone_error_de_conexion(monkeypatch):
    def unavailable(*args, **kwargs):
        raise urllib.error.URLError("sin servidor")

    monkeypatch.setattr(urllib.request, "urlopen", unavailable)
    cliente = OllamaClient("qwen2.5:3b", "http://localhost:11434")

    with pytest.raises(OllamaUnavailableError, match="Ollama"):
        cliente.generate("prompt", OllamaExtractionResponse)


def test_cliente_ollama_valida_json_con_pydantic(monkeypatch):
    respuesta = json.dumps({"message": {"content": '{"title": "mal formado"}'}}).encode()
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda *args, **kwargs: FakeHttpResponse(respuesta)
    )
    cliente = OllamaClient("qwen2.5:3b", "http://localhost:11434")

    with pytest.raises(ValidationError):
        cliente.generate("prompt", OllamaExtractionResponse)


def test_run_escribe_csv_evidencia_y_usa_html_limpiado(tmp_path):
    crear_entrada(tmp_path, "book-1")
    cliente = FakeClient(respuesta_extraccion())

    total, errores = run(tmp_path, cliente)

    assert (total, errores) == (1, [])
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        books = list(csv.DictReader(file))
    assert books[0]["book_id"] == "001234"
    assert books[0]["price"] == "12.50" and books[0]["currency"] == "GBP"
    assert books[0]["image_url"] == "https://books.toscrape.com/media/book.jpg"
    assert books[0]["scraped_at"] == "2026-12-25T22:00:00+00:00"
    assert books[0]["description"] == "A 'fine' book."

    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert {item["field"] for item in evidence} == {
        "book_id",
        "title",
        "category",
        "description",
        "price",
        "currency",
        "rating",
        "available_stock",
        "number_of_reviews",
        "image_url",
    }
    assert all(item["verified"] for item in evidence)
    description = next(item for item in evidence if item["field"] == "description")
    assert description["evidence"] == "<p>A &#39;fine&#39; book.</p>"
    assert description["candidate_evidence"] == ""
    assert description["extraction_method"] == "html-structure"
    assert description["attempts"] == 0
    assert description["model"] == ""
    assert description["temperature"] is None
    prompt, model_type = cliente.calls[0]
    assert model_type is OllamaExtractionResponse
    assert "description" not in prompt.split("HTML reducido:", 1)[0]
    assert "<head>" not in prompt and "<script>" not in prompt
    assert 'src="../../media/book.jpg"' in prompt


def test_run_usa_la_linea_literal_si_el_valor_es_unico(tmp_path):
    crear_entrada(tmp_path, "book-1")
    fields = respuesta_extraccion().model_dump()
    fields["book_id"]["evidence"] = "<tr><th>UPC</th><td>001234</td>"
    cliente = FakeClient(ExtractionResponse.model_validate(fields))

    total, errores = run(tmp_path, cliente)

    assert (total, errores) == (1, [])
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        assert next(csv.DictReader(file))["book_id"] == "001234"
    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    book_id = next(item for item in evidence if item["field"] == "book_id")
    assert book_id["evidence"] == "<p>In stock (4 available)</p><td>001234</td><td>0</td>"
    assert book_id["candidate_evidence"] == "<tr><th>UPC</th><td>001234</td>"
    assert book_id["verified"] and book_id["cleaning_version"] == m4.CLEANING_VERSION


def test_rechaza_href_como_valor_de_categoria_aunque_sea_literal():
    fields = respuesta_extraccion().model_dump()
    href = "../category/books_1/index.html"
    fields["category"] = {"value": href, "evidence": href}
    extraction = ExtractionResponse.model_validate(fields)

    normalized, verified, errors, _ = m4._verified_values(
        extraction, BOOK_HTML.decode(), f"{BASE_URL}book-1/index.html"
    )

    assert normalized["category"] == ""
    assert not verified["category"]
    assert errors["category"] == "category debe ser texto visible, no un href"


def test_rechaza_descripcion_que_solo_cubre_el_inicio_del_parrafo():
    fields = respuesta_extraccion().model_dump()
    fields["description"] = {
        "value": "A 'fine' book.",
        "evidence": "A 'fine' book.",
    }
    page = BOOK_HTML.decode().replace(
        "<p>A &#39;fine&#39; book.</p>",
        "<p>A &#39;fine&#39; book. Additional description.</p>",
    )

    normalized, verified, errors, _ = m4._verified_values(
        ExtractionResponse.model_validate(fields), page, f"{BASE_URL}book-1/index.html"
    )

    assert normalized["description"] == ""
    assert not verified["description"]
    assert errors["description"].startswith("description solo cubre 14 de ")


def test_rechaza_evidencia_de_descripcion_sin_el_elemento_p_completo():
    fields = respuesta_extraccion().model_dump()
    fields["description"]["evidence"] = "A &#39;fine&#39; book."

    normalized, verified, errors, _ = m4._verified_values(
        ExtractionResponse.model_validate(fields),
        BOOK_HTML.decode(),
        f"{BASE_URL}book-1/index.html",
    )

    assert normalized["description"] == ""
    assert not verified["description"]
    assert errors["description"] == "evidence debe ser el elemento <p> completo"


def test_reintenta_solo_el_campo_llm_invalido_y_conserva_descripcion_local(tmp_path):
    crear_entrada(tmp_path, "book-1")
    fields = respuesta_extraccion().model_dump()
    fields["title"] = {"value": "Wrong title", "evidence": "<h1>Test Book</h1>"}

    def reparar(response_model):
        assert set(response_model.model_fields) == {"title"}
        return response_model.model_validate(
            {"title": {"value": "Test Book", "evidence": "<h1>Test Book</h1>"}}
        )

    cliente = FakeClient(ExtractionResponse.model_validate(fields), reparar)

    assert run(tmp_path, cliente) == (1, [])
    assert llamadas_de_tipo(cliente, ExtractionResponse) == 2
    assert set(cliente.calls[1][1].model_fields) == {"title"}
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        book = next(csv.DictReader(file))
    assert book["description"] == "A 'fine' book."
    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert all(item["verified"] for item in evidence)
    description = next(item for item in evidence if item["field"] == "description")
    title = next(item for item in evidence if item["field"] == "title")
    assert description["attempts"] == 0
    assert title["attempts"] == 2


def test_run_limita_fichas_y_reintenta_respuesta_invalida(tmp_path):
    crear_entrada(tmp_path, "book-1", "book-2")
    invalida = error_esquema()
    cliente = FakeClient(invalida, respuesta_extraccion())
    esperas = []

    total, errores = run(tmp_path, cliente, limit=1, sleep=esperas.append)

    assert (total, errores) == (1, [])
    assert llamadas_de_tipo(cliente, ExtractionResponse) == 2
    assert esperas == [1]
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        assert [row["doc_id"] for row in csv.DictReader(file)] == ["book-1"]


def test_run_reintenta_evidencia_invalida_y_solo_guarda_la_valida(tmp_path):
    crear_entrada(tmp_path, "book-1")
    cliente = FakeClient(
        respuesta_extraccion(title="Libro inventado", title_evidence="<h1>Test Book</h1>"),
        respuesta_extraccion(),
    )
    esperas = []

    total, errores = run(tmp_path, cliente, sleep=esperas.append)

    assert (total, errores) == (1, [])
    assert llamadas_de_tipo(cliente, ExtractionResponse) == 2 and esperas == [1]
    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    title = next(item for item in evidence if item["field"] == "title")
    assert title["source_value"] == "Test Book"
    assert title["attempts"] == 2 and title["verified"]
    second_prompt = cliente.calls[1][0]
    assert "En el intento anterior" in second_prompt
    assert "title" in second_prompt
    assert "el valor no aparece dentro de la evidencia" in second_prompt


def test_run_agota_tres_intentos_y_continua_con_la_siguiente_ficha(tmp_path):
    crear_entrada(tmp_path, "book-1", "book-2")
    cliente = FakeClient(error_esquema(), error_esquema(), error_esquema(), respuesta_extraccion())
    esperas = []

    total, errores = run(tmp_path, cliente, sleep=esperas.append)

    assert total == 1
    assert [doc_id for doc_id, _ in errores] == ["book-1"]
    assert esperas == [1, 2]
    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    failed = [item for item in evidence if item["doc_id"] == "book-1"]
    assert all(item["status"] == "error" for item in failed)
    assert all(item["attempts"] == (0 if item["field"] == "description" else 3) for item in failed)


def test_run_tras_agotar_evidencia_invalida_vacia_solo_el_campo_no_verificado(
    tmp_path,
):
    crear_entrada(tmp_path, "book-1")
    invalida = respuesta_extraccion(title="Libro inventado", title_evidence="<h1>Test Book</h1>")
    cliente = FakeClient(invalida, invalida, invalida)

    total, errores = run(tmp_path, cliente, sleep=lambda _: None)

    assert total == 1
    assert [doc_id for doc_id, _ in errores] == ["book-1"]
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        book = next(csv.DictReader(file))
    assert book["title"] == "" and book["book_id"] == "001234"
    evidence = [
        json.loads(line)
        for line in (tmp_path / "processed" / "llm_evidence.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    title = next(item for item in evidence if item["field"] == "title")
    book_id = next(item for item in evidence if item["field"] == "book_id")
    assert title["status"] == "error" and not title["verified"]
    assert title["source_value"] == "Libro inventado"
    assert title["evidence"] == "<h1>Test Book</h1>" and title["value"] == ""
    assert title["candidate_evidence"] == title["evidence"]
    assert title["error"] == "el valor no aparece dentro de la evidencia"
    assert book_id["status"] == "ok" and book_id["verified"]
    assert title["attempts"] == book_id["attempts"] == 3


def test_run_reanuda_sin_llamar_ollama_si_hash_modelo_y_prompt_coinciden(tmp_path, monkeypatch):
    crear_entrada(tmp_path, "book-1")
    primero = FakeClient(respuesta_extraccion())
    assert run(tmp_path, primero) == (1, [])

    reanudacion = FakeClient()
    assert run(tmp_path, reanudacion) == (1, [])
    assert reanudacion.calls == []

    modelo_nuevo = FakeClient(respuesta_extraccion(), model="otro-modelo")
    assert run(tmp_path, modelo_nuevo) == (1, [])
    assert llamadas_de_tipo(modelo_nuevo, ExtractionResponse) == 1

    version_nueva = FakeClient(respuesta_extraccion(), model="otro-modelo")
    monkeypatch.setattr(m4, "PROMPT_VERSION", "m4-distinta")
    assert run(tmp_path, version_nueva) == (1, [])
    assert llamadas_de_tipo(version_nueva, ExtractionResponse) == 1


def test_run_no_reutiliza_si_cambia_el_hash(tmp_path):
    crear_entrada(tmp_path, "book-1")
    primero = FakeClient(respuesta_extraccion())
    run(tmp_path, primero)
    new_html = BOOK_HTML + b" "
    (tmp_path / "raw" / "books" / "book-1.html").write_bytes(new_html)
    log_path = tmp_path / "processed" / "crawl_log.csv"
    with open(log_path, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    rows[0]["sha256"] = hashlib.sha256(new_html).hexdigest()
    with open(log_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    segundo = FakeClient(respuesta_extraccion())

    assert run(tmp_path, segundo) == (1, [])
    assert llamadas_de_tipo(segundo, ExtractionResponse) == 1


def test_run_detiene_si_ollama_no_responde(tmp_path):
    crear_entrada(tmp_path, "book-1")
    cliente = FakeClient(OllamaUnavailableError("Ollama no respondió"))

    with pytest.raises(OllamaUnavailableError):
        run(tmp_path, cliente)


def test_run_preserva_salidas_previas_si_ollama_falla_antes_de_procesar(tmp_path, monkeypatch):
    crear_entrada(tmp_path, "book-1")
    assert run(tmp_path, FakeClient(respuesta_extraccion())) == (1, [])
    processed = tmp_path / "processed"
    previous_outputs = {
        name: (processed / name).read_bytes()
        for name in ("books_llm.csv", "llm_evidence.jsonl", "books_enriched.jsonl")
    }
    monkeypatch.setattr(m4, "PROMPT_VERSION", "m4-distinta")

    with pytest.raises(OllamaUnavailableError):
        run(tmp_path, FakeClient(OllamaUnavailableError("Ollama no respondió")))

    assert {name: (processed / name).read_bytes() for name in previous_outputs} == previous_outputs


def test_run_guarda_enriquecimiento_aparte_de_los_hechos(tmp_path):
    crear_entrada(tmp_path, "book-1")
    enrichment = EnrichmentResponse(
        main_topic=inferencia("Poetry", "book"),
        secondary_topics=[inferencia("Quality", "fine")],
        keywords=[inferencia("friendship", "A 'fine' book")],
        audience=[inferencia("Adults", "book")],
    )
    cliente = FakeClient(respuesta_extraccion(), enrichment)

    assert run(tmp_path, cliente) == (1, [])

    output = tmp_path / "processed" / "books_enriched.jsonl"
    enriched = json.loads(output.read_text(encoding="utf-8"))
    assert enriched["doc_id"] == "book-1"
    assert enriched["main_topic"] == "Poetry"
    assert enriched["secondary_topics"] == ["Quality"]
    assert enriched["keywords"] == ["friendship"]
    assert enriched["audience"] == ["Adults"]
    assert enriched["status"] == "ok" and enriched["attempts"] == 1
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        assert "topics" not in next(csv.DictReader(file))
    assert llamadas_de_tipo(cliente, ExtractionResponse) == 1
    assert llamadas_de_tipo(cliente, EnrichmentResponse) == 1
    enrichment_prompt = next(
        prompt for prompt, response_model in cliente.calls if response_model is EnrichmentResponse
    )
    assert "Test Book" in enrichment_prompt and "A 'fine' book." in enrichment_prompt


def test_run_reintenta_y_reanuda_enriquecimiento_por_hash_modelo_y_prompt(tmp_path, monkeypatch):
    crear_entrada(tmp_path, "book-1")
    esperas = []
    cliente = FakeClient(
        respuesta_extraccion(),
        error_esquema(),
        EnrichmentResponse(main_topic=inferencia("Poetry", "book")),
    )

    assert run(tmp_path, cliente, sleep=esperas.append) == (1, [])
    assert esperas == [1]
    enriched_path = tmp_path / "processed" / "books_enriched.jsonl"
    enriched = json.loads(enriched_path.read_text(encoding="utf-8"))
    assert enriched["main_topic"] == "Poetry" and enriched["attempts"] == 2

    cached = FakeClient()
    assert run(tmp_path, cached) == (1, [])
    assert cached.calls == []

    different_model = FakeClient(
        respuesta_extraccion(),
        EnrichmentResponse(),
        model="otro-modelo",
    )
    assert run(tmp_path, different_model) == (1, [])
    assert llamadas_de_tipo(different_model, EnrichmentResponse) == 1

    new_enrichment_prompt = FakeClient(EnrichmentResponse(), model="otro-modelo")
    monkeypatch.setattr(m4, "ENRICHMENT_PROMPT_VERSION", "m4-enrichment-distinta")
    assert run(tmp_path, new_enrichment_prompt) == (1, [])
    assert llamadas_de_tipo(new_enrichment_prompt, ExtractionResponse) == 0
    assert llamadas_de_tipo(new_enrichment_prompt, EnrichmentResponse) == 1

    new_extraction_prompt = FakeClient(
        respuesta_extraccion(), EnrichmentResponse(), model="otro-modelo"
    )
    monkeypatch.setattr(m4, "PROMPT_VERSION", "m4-distinta")
    assert run(tmp_path, new_extraction_prompt) == (1, [])
    assert llamadas_de_tipo(new_extraction_prompt, ExtractionResponse) == 1
    assert llamadas_de_tipo(new_extraction_prompt, EnrichmentResponse) == 1

    new_cleaning_version = FakeClient(respuesta_extraccion(), EnrichmentResponse())
    monkeypatch.setattr(m4, "CLEANING_VERSION", "literal-strip-v2")
    assert run(tmp_path, new_cleaning_version) == (1, [])
    assert llamadas_de_tipo(new_cleaning_version, ExtractionResponse) == 1
    assert llamadas_de_tipo(new_cleaning_version, EnrichmentResponse) == 1


def test_run_detiene_ollama_si_falla_al_enriquecer_y_conserva_hechos(tmp_path):
    crear_entrada(tmp_path, "book-1")
    cliente = FakeClient(
        respuesta_extraccion(),
        OllamaUnavailableError("Ollama se detuvo"),
    )

    with pytest.raises(OllamaUnavailableError, match="Ollama"):
        run(tmp_path, cliente)

    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        assert next(csv.DictReader(file))["title"] == "Test Book"


def test_cli_usa_timeout_configurado_en_el_entorno(monkeypatch, tmp_path):
    clientes = []

    def crear_cliente(model, base_url, timeout):
        cliente = FakeClient(model=model)
        cliente.timeout = timeout
        clientes.append((base_url, cliente))
        return cliente

    monkeypatch.setenv("LLM_MODEL", "gemma3:latest")
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("LLM_TIMEOUT", "300")
    monkeypatch.setattr(sys, "argv", ["llm_scraper", "--data-dir", str(tmp_path), "--limit", "1"])
    monkeypatch.setattr(m4, "OllamaClient", crear_cliente)
    monkeypatch.setattr(m4, "run", lambda *args, **kwargs: (1, []))

    assert m4.main() == 0
    assert clientes[0][0] == "http://127.0.0.1:11434"
    assert clientes[0][1].timeout == 300


def test_una_cita_inventada_no_valida_un_valor_repetido():
    page = "<td>Tax</td><td>0</td>\n<td>Reviews</td><td>0</td>"

    assert m4._accept_evidence("0", "Number of reviews: 0", page) == ""
    assert m4._accept_evidence("0", "0", page) == ""


def test_recupera_la_cita_con_otras_comillas_y_espacios():
    page = '<li>\n  <a href="poetry.html">Poetry</a>\n</li>\n<p>Poetry</p>'

    cita = m4._accept_evidence("Poetry", "<li><a href='poetry.html'>Poetry</a></li>", page)

    assert cita == '<li>\n  <a href="poetry.html">Poetry</a>\n</li>'


def test_una_interrupcion_conserva_las_fichas_terminadas(tmp_path):
    class ClienteInterrumpido(FakeClient):
        def generate(self, prompt, response_model):
            if "book-2" in prompt:
                raise KeyboardInterrupt
            return super().generate(prompt, response_model)

    crear_entrada(tmp_path, "book-1", "book-2")
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, ClienteInterrumpido(respuesta_extraccion()))

    csv_parcial = (tmp_path / "processed" / "books_llm.csv").read_text(encoding="utf-8")
    assert "book-1" in csv_parcial and "book-2" not in csv_parcial


def test_reanuda_fichas_con_campos_fallidos_y_solo_repite_si_se_pide(tmp_path):
    crear_entrada(tmp_path, "book-1")
    mala = respuesta_extraccion(title="Otro", title_evidence="no existe")
    run(tmp_path, FakeClient(mala, mala, mala), sleep=lambda s: None)

    total, errores = run(tmp_path, FakeClient(), sleep=lambda s: None)
    assert total == 1 and errores[0][0] == "book-1"

    buena = FakeClient(respuesta_extraccion())
    assert run(tmp_path, buena, retry_failed=True, sleep=lambda s: None) == (1, [])


@pytest.mark.parametrize(
    "respuestas",
    [[error_esquema()] * 3, [OllamaTimeoutError("Timeout de 120 s")]],
    ids=["sin-json-valido", "timeout"],
)
def test_una_ficha_sin_ningun_valor_solo_se_reintenta_con_retry_failed(tmp_path, respuestas):
    # Como 2a5a019f5559ce4d en la muestra: falló sin dejar ningún valor de origen.
    crear_entrada(tmp_path, "book-1")
    run(tmp_path, FakeClient(*respuestas), sleep=lambda _: None)
    procesados = tmp_path / "processed"
    salidas = ("books_llm.csv", "llm_evidence.jsonl")
    antes = [(procesados / nombre).read_bytes() for nombre in salidas]

    cliente = FakeClient()
    total, errores = run(tmp_path, cliente, sleep=lambda _: None)

    assert cliente.calls == []
    assert total == 0 and [doc_id for doc_id, _ in errores] == ["book-1"]
    assert [(procesados / nombre).read_bytes() for nombre in salidas] == antes

    reintento = FakeClient(respuesta_extraccion())
    assert run(tmp_path, reintento, retry_failed=True) == (1, [])
    assert llamadas_de_tipo(reintento, OllamaExtractionResponse) == 1


def test_un_valor_que_no_se_puede_normalizar_no_queda_verificado():
    fields = respuesta_extraccion().model_dump()
    fields["rating"] = {"value": "star-rating", "evidence": '<p class="star-rating Three">'}

    _, verified, errors, _ = m4._verified_values(
        ExtractionResponse.model_validate(fields), BOOK_HTML.decode(), BASE_URL
    )

    assert not verified["rating"] and "rating" in errors


@pytest.mark.parametrize(
    ("field", "value"),
    [("image_url", "book.jpg"), ("title", "Test"), ("price", "£12"), ("book_id", "0012")],
)
def test_un_valor_truncado_no_queda_verificado(field, value):
    fields = respuesta_extraccion().model_dump()
    fields[field] = {"value": value, "evidence": value}

    normalized, verified, errors, _ = m4._verified_values(
        ExtractionResponse.model_validate(fields), BOOK_HTML.decode(), BASE_URL
    )

    assert normalized[field] == "" and not verified[field] and field in errors


def test_reanudar_varias_veces_no_pierde_evidencia_ni_vuelve_a_consultar(tmp_path):
    crear_entrada(tmp_path, "book-1")
    run(tmp_path, FakeClient(respuesta_extraccion()))
    evidencia = tmp_path / "processed" / "llm_evidence.jsonl"
    original = evidencia.read_bytes()

    for _ in range(2):
        cliente = FakeClient()
        assert run(tmp_path, cliente) == (1, [])
        assert llamadas_de_tipo(cliente, OllamaExtractionResponse) == 0
        assert evidencia.read_bytes() == original


def test_locate_literal_no_se_dispara_con_espacios_y_etiquetas():
    pagina = "<ul>" + ("\n" + " " * 40 + "<li> </li>") * 30 + " " * 3000 + "</ul>"
    cita = "<ul> " + "<li> </li> " * 30 + "<p>"

    inicio = time.perf_counter()

    assert m4._locate_literal(cita, pagina) == ""
    assert time.perf_counter() - inicio < 2


def test_una_ficha_fallida_no_se_enriquece_y_se_puede_reintentar(tmp_path):
    crear_entrada(tmp_path, "book-1")
    fallida = FakeClient(error_esquema(), error_esquema(), error_esquema())

    total, errores = run(tmp_path, fallida, sleep=lambda _: None)

    assert total == 0 and [doc_id for doc_id, _ in errores] == ["book-1"]
    assert llamadas_de_tipo(fallida, EnrichmentResponse) == 0
    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        fila = next(csv.DictReader(file))
    vacios = set(m4.CSV_FIELDS) - {"doc_id", "source_url", "scraped_at"}
    assert all(fila[campo] == "" for campo in vacios)

    assert run(tmp_path, FakeClient(respuesta_extraccion()), retry_failed=True) == (1, [])


def test_limit_no_borra_la_fila_de_una_ficha_fallida(tmp_path):
    crear_entrada(tmp_path, "book-1", "book-2")
    cliente = FakeClient(respuesta_extraccion(), error_esquema(), error_esquema(), error_esquema())
    run(tmp_path, cliente, sleep=lambda _: None)

    run(tmp_path, FakeClient(), limit=1)

    with open(tmp_path / "processed" / "books_llm.csv", encoding="utf-8", newline="") as file:
        assert [fila["doc_id"] for fila in csv.DictReader(file)] == ["book-1", "book-2"]


def test_un_timeout_no_detiene_las_demas_fichas(tmp_path):
    crear_entrada(tmp_path, "book-1", "book-2")
    cliente = FakeClient(OllamaTimeoutError("Timeout de 120 s"), respuesta_extraccion())

    total, errores = run(tmp_path, cliente)

    assert total == 1 and [doc_id for doc_id, _ in errores] == ["book-1"]
    assert llamadas_de_tipo(cliente, OllamaExtractionResponse) == 2
    assert run(tmp_path, FakeClient(respuesta_extraccion()), retry_failed=True) == (2, [])


def test_un_timeout_al_enriquecer_conserva_los_hechos_y_sigue(tmp_path):
    crear_entrada(tmp_path, "book-1", "book-2")
    cliente = FakeClient(
        respuesta_extraccion(),
        respuesta_extraccion(),
        OllamaTimeoutError("Timeout de 120 s"),
        EnrichmentResponse(),
    )

    total, errores = run(tmp_path, cliente)

    assert total == 2 and [doc_id for doc_id, _ in errores] == ["book-1"]
    assert llamadas_de_tipo(cliente, EnrichmentResponse) == 2


@pytest.mark.parametrize(
    "fallo",
    [
        urllib.error.URLError(ConnectionRefusedError("rechazada")),
        urllib.error.URLError(TimeoutError("sin conexión")),
        ConnectionResetError("cortada"),
    ],
)
def test_sin_conexion_con_ollama_si_detiene_la_corrida(monkeypatch, fallo):
    def fallar(*args, **kwargs):
        raise fallo

    monkeypatch.setattr(urllib.request, "urlopen", fallar)

    with pytest.raises(OllamaUnavailableError):
        OllamaClient("qwen2.5:3b", "http://127.0.0.1:11434").generate("x", OllamaExtractionResponse)


class ClienteConConsumo(FakeClient):
    def generate(self, prompt, response_model):
        self.last_usage = {"prompt_tokens": 100, "output_tokens": 10}
        return super().generate(prompt, response_model)


def leer_jsonl(ruta):
    return [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]


def test_suma_los_tokens_de_todos_los_intentos_de_la_ficha(tmp_path):
    crear_entrada(tmp_path, "book-1")
    cliente = ClienteConConsumo(error_esquema(), respuesta_extraccion())

    run(tmp_path, cliente, sleep=lambda _: None)

    evidencia = leer_jsonl(tmp_path / "processed" / "llm_evidence.jsonl")
    assert {(e["prompt_tokens"], e["output_tokens"]) for e in evidencia} == {(200, 20)}
    assert all(e["latency_s"] >= 0 for e in evidencia)
    enriquecida = leer_jsonl(tmp_path / "processed" / "books_enriched.jsonl")[0]
    assert (enriquecida["prompt_tokens"], enriquecida["output_tokens"]) == (100, 10)


def test_sin_dato_de_consumo_los_tokens_quedan_nulos(tmp_path):
    crear_entrada(tmp_path, "book-1")

    run(tmp_path, FakeClient(respuesta_extraccion()))

    evidencia = leer_jsonl(tmp_path / "processed" / "llm_evidence.jsonl")
    assert {(e["prompt_tokens"], e["output_tokens"]) for e in evidencia} == {(None, None)}


def test_reanudar_no_inventa_metricas_en_evidencia_antigua(tmp_path):
    crear_entrada(tmp_path, "book-1")
    run(tmp_path, FakeClient(respuesta_extraccion()))
    ruta = tmp_path / "processed" / "llm_evidence.jsonl"
    antigua = [
        {k: v for k, v in e.items() if k not in ("latency_s", "prompt_tokens", "output_tokens")}
        for e in leer_jsonl(ruta)
    ]
    ruta.write_text("".join(json.dumps(e) + "\n" for e in antigua), encoding="utf-8")

    run(tmp_path, FakeClient())

    assert leer_jsonl(ruta) == antigua


def test_el_cliente_lee_los_tokens_de_ollama(monkeypatch):
    datos = campos_factuales()
    datos.pop("description")
    cuerpo = {
        "message": {"content": json.dumps(datos)},
        "prompt_eval_count": 1234,
        "eval_count": 56,
    }
    monkeypatch.setattr(
        urllib.request, "urlopen", lambda *a, **k: FakeHttpResponse(json.dumps(cuerpo).encode())
    )
    cliente = OllamaClient("qwen2.5:3b", "http://127.0.0.1:11434")

    cliente.generate("x", OllamaExtractionResponse)

    assert cliente.last_usage == {"prompt_tokens": 1234, "output_tokens": 56}


def test_descarta_las_inferencias_sin_cita_del_titulo_o_la_descripcion(tmp_path):
    crear_entrada(tmp_path, "book-1")
    respuesta = EnrichmentResponse(
        main_topic=inferencia("Romance", "a love story"),
        secondary_topics=[inferencia("Poetry", "Poetry")],  # la categoría no es base
        keywords=[inferencia("test", "Test Book"), inferencia("parcial", "oo")],
    )

    run(tmp_path, FakeClient(respuesta_extraccion(), respuesta))

    salida = leer_jsonl(tmp_path / "processed" / "books_enriched.jsonl")[0]
    assert salida["main_topic"] is None and salida["secondary_topics"] == []
    assert salida["keywords"] == ["test"] and salida["audience"] == []
    assert [(e["field"], e["source"], e["verified"]) for e in salida["evidence"]] == [
        ("main_topic", "", False),
        ("secondary_topics", "", False),
        ("keywords", "title", True),
        ("keywords", "", False),
    ]


def test_limita_cada_lista_y_no_repite_la_tematica_principal(tmp_path):
    crear_entrada(tmp_path, "book-1")
    respuesta = EnrichmentResponse(
        main_topic=inferencia("A", "book"),
        secondary_topics=[inferencia("A", "book"), inferencia("B", "book")],
        keywords=[inferencia(f"k{i}", "book") for i in range(8)],
    )

    run(tmp_path, FakeClient(respuesta_extraccion(), respuesta))

    salida = leer_jsonl(tmp_path / "processed" / "books_enriched.jsonl")[0]
    assert salida["secondary_topics"] == ["B"]
    assert salida["keywords"] == [f"k{i}" for i in range(m4.MAX_INFERENCES)]


def test_el_prompt_de_enriquecimiento_solo_usa_titulo_y_descripcion():
    prompt = m4._enrichment_prompt(
        {"title": "Titulo", "description": "Texto", "category": "Categoria-X"}
    )

    assert "Titulo" in prompt and "Texto" in prompt and "Categoria-X" not in prompt
    assert "value en inglés" in prompt and "sin traducir" in prompt
    assert "main_topic es obligatorio" in prompt and "main_topic es null" not in prompt


def test_el_esquema_no_deja_al_modelo_responder_null_en_main_topic():
    # En la corrida real con v2 devolvió null en las 49 fichas.
    esquema = EnrichmentResponse.model_json_schema()

    assert "main_topic" in esquema["required"]
    assert "null" not in json.dumps(esquema["properties"]["main_topic"].get("anyOf", []))
    assert EnrichmentResponse().main_topic is None  # un intento fallido sigue sin temática
