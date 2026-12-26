import pytest
from pydantic import ValidationError

from src.llm_scraper import EnrichmentResponse, ExtractionResponse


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
