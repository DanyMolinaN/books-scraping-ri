import pytest
from pydantic import ValidationError

from src.llm_scraper import (
    EnrichmentResponse,
    ExtractionResponse,
    clean_html,
    normalize_fields,
    verificar,
)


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


def test_enriquecimiento_ausente_se_representa_con_listas_vacias():
    resultado = EnrichmentResponse.model_validate({})

    assert resultado.topics == []
    assert resultado.keywords == []
    assert resultado.audience == []


def test_rechaza_elementos_no_textuales_en_el_enriquecimiento():
    with pytest.raises(ValidationError):
        EnrichmentResponse.model_validate({"topics": ["Poetry", 7]})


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
