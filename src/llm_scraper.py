"""M4: extracción factual y enriquecimiento con Ollama local."""

import re
from html import unescape

from pydantic import BaseModel, ConfigDict, Field, StrictStr

PROMPT_VERSION = "m4-v1"
CLEANING_VERSION = "literal-strip-v1"

_HTML_CLEAN_PATTERN = re.compile(
    r"<!--.*?-->|<(head|script|style)\b[^>]*>.*?</\1\s*>",
    re.IGNORECASE | re.DOTALL,
)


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
