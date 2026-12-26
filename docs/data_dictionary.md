# Diccionario de datos

| Campo | Tipo | Nulo | Descripción |
|---|---|---|---|
| `doc_id` (`urls.csv`) | texto | No | Primeros 16 caracteres del SHA-256 de la URL normalizada |
| `source_url` (`urls.csv`) | texto | No | URL absoluta de la ficha |
| `catalogue_url` (`urls.csv`) | texto | No | Página del catálogo donde apareció por primera vez |
| `discovered_at` (`urls.csv`) | fecha y hora UTC | No | Momento del descubrimiento (ISO 8601) |

## `books_classical.csv`

Un valor ausente o no interpretable queda vacío.

| Campo | Tipo | Descripción |
|---|---|---|
| `doc_id`, `source_url` | texto | Los de `crawl_log.csv` |
| `book_id` | texto | UPC de la ficha |
| `title`, `category`, `description` | texto | Como aparecen en la ficha |
| `price` | decimal | Sin símbolo |
| `currency` | texto | ISO 4217 |
| `rating` | entero | De 1 a 5 |
| `available_stock`, `number_of_reviews` | entero | Los de la ficha |
| `image_url` | texto | URL absoluta; la imagen no se descarga |
| `scraped_at` | fecha y hora UTC | `fetched_at` de M2 |

## `books_llm.csv`

Mismo esquema y orden que `books_classical.csv`. Los campos factuales extraídos por M4 se escriben
solo cuando su evidencia se verifica contra el HTML original.

## `llm_evidence.jsonl`

Una línea JSON por ficha y campo factual. Las entidades HTML se decodifican antes de comprobar la
presencia literal de la evidencia y del valor de origen en el fragmento.

| Campo | Tipo | Descripción |
|---|---|---|
| `doc_id` | texto | Identificador de la ficha |
| `field` | texto | Campo factual extraído |
| `source_value`, `evidence` | texto | Candidato original y fragmento citado, también cuando no se verifica |
| `value` | texto | Valor normalizado; queda vacío si la evidencia no se verifica |
| `verified` | booleano | Resultado de la comprobación por código |
| `model`, `prompt_version` | texto | Modelo local y versión del prompt |
| `attempts` | entero | Intentos empleados |
| `temperature`, `seed`, `num_ctx`, `timeout` | número | Parámetros de generación y solicitud |
| `input_sha256` | texto | Hash del HTML original, usado para validar la reanudación |
| `status`, `error` | texto | Estado y razón específica de rechazo de la evidencia del campo |

## `books_enriched.jsonl`

Una línea JSON por ficha con datos inferidos, separados de los hechos de `books_llm.csv`.

| Campo | Tipo | Descripción |
|---|---|---|
| `doc_id` | texto | Identificador de la ficha |
| `topics`, `keywords`, `audience` | lista de textos | Temas, palabras clave y público lector inferidos |
| `model`, `prompt_version`, `extraction_prompt_version` | texto | Modelo y versiones de los prompts usados |
| `input_sha256` | texto | Hash del HTML original para reanudar |
| `attempts` | entero | Intentos empleados |
| `status`, `error` | texto | Estado y motivo si falla el enriquecimiento |
| `temperature`, `seed`, `num_ctx`, `timeout` | número | Parámetros de generación y solicitud |
