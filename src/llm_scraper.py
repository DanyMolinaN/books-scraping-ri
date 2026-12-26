"""M4: extracción factual y enriquecimiento con Ollama local."""

import re
from html import unescape
from urllib.parse import urljoin

from pydantic import BaseModel, ConfigDict, Field, StrictStr

PROMPT_VERSION = "m4-v1"
CLEANING_VERSION = "literal-strip-v1"

_HTML_CLEAN_PATTERN = re.compile(
    r"<!--.*?-->|<(head|script|style)\b[^>]*>.*?</\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
_PRICE_PATTERN = re.compile(r"([^\d\s])(\d+(?:\.\d+)?)")
_RATINGS = {"One": "1", "Two": "2", "Three": "3", "Four": "4", "Five": "5"}
_CURRENCIES = {"£": "GBP"}


def clean_html(original_html: str) -> str:
    """Quita secciones no útiles conservando literalmente el HTML restante."""
    return _HTML_CLEAN_PATTERN.sub("", original_html)


def _norm(texto: str) -> str:
    """Decodifica entidades HTML y unifica los finales de línea."""
    return unescape(texto).replace("\r\n", "\n").replace("\r", "\n")


def verificar(valor: str, evidencia: str, pagina: str) -> bool:
    """Exige que el valor esté en la evidencia y esta en la página original."""
    valor, evidencia = _norm(valor), _norm(evidencia)
    return bool(valor and evidencia) and evidencia in _norm(pagina) and valor in evidencia


class FieldEvidence(BaseModel):
    """Valor de origen y fragmento que lo respalda."""

    model_config = ConfigDict(extra="forbid")

    value: StrictStr
    evidence: StrictStr


class ExtractionResponse(BaseModel):
    """Respuesta factual estructurada del modelo, con evidencia por campo."""

    model_config = ConfigDict(extra="forbid")

    book_id: FieldEvidence
    title: FieldEvidence
    category: FieldEvidence
    description: FieldEvidence
    price: FieldEvidence
    rating: FieldEvidence
    available_stock: FieldEvidence
    number_of_reviews: FieldEvidence
    image_url: FieldEvidence


class EnrichmentResponse(BaseModel):
    """Inferencias que se guardan aparte de los hechos extraídos."""

    model_config = ConfigDict(extra="forbid")

    topics: list[StrictStr] = Field(default_factory=list)
    keywords: list[StrictStr] = Field(default_factory=list)
    audience: list[StrictStr] = Field(default_factory=list)


def normalize_fields(extraction: ExtractionResponse, final_url: str) -> dict[str, str]:
    """Convierte valores de origen al esquema textual compartido con M3."""
    values = {
        field: _norm(getattr(extraction, field).value).strip()
        for field in ExtractionResponse.model_fields
    }

    price_match = _PRICE_PATTERN.fullmatch(values["price"])
    currency = _CURRENCIES.get(price_match[1], "") if price_match else ""
    price = price_match[2] if price_match and currency else ""

    rating = _RATINGS.get(values["rating"], "")
    stock_match = re.search(r"\((\d+)\s+available\)", values["available_stock"])
    if stock_match:
        stock = stock_match[1]
    elif values["available_stock"].isdecimal():
        stock = values["available_stock"]
    else:
        stock = ""

    reviews = values["number_of_reviews"]
    reviews = reviews if reviews.isdecimal() else ""
    image_src = values["image_url"]
    image_url = urljoin(final_url, image_src) if final_url and image_src else ""

    return {
        "book_id": values["book_id"],
        "title": values["title"],
        "category": values["category"],
        "description": values["description"],
        "price": price,
        "currency": currency,
        "rating": rating,
        "available_stock": stock,
        "number_of_reviews": reviews,
        "image_url": image_url,
    }
