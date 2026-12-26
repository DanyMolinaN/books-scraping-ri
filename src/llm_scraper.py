"""M4: extracción factual y enriquecimiento con Ollama local."""

from pydantic import BaseModel, ConfigDict, Field, StrictStr

PROMPT_VERSION = "m4-v1"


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
