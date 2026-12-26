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
| `title`, `category`, `description` | texto | Como aparecen en la ficha; `category` es la etiqueta visible del breadcrumb y `description` es el párrafo completo |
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
presencia literal de la evidencia y del valor de origen en el fragmento. La cita debe incluir
contexto: repetir solo el valor no basta. Si no es literal, el código recupera el fragmento del HTML
que le corresponde o, si el valor aparece una sola vez, la línea que lo contiene.

Para `description`, `source_value` contiene solo el texto interior íntegro del párrafo y `evidence`
debe coincidir con el elemento `<p>` completo del HTML original. Este campo no se obtiene con Ollama.

| Campo | Tipo | Descripción |
|---|---|---|
| `doc_id` | texto | Identificador de la ficha |
| `field` | texto | Campo factual extraído |
| `source_value` | texto | Valor de origen propuesto por el modelo |
| `evidence` | texto | Evidencia aceptada por el verificador; queda vacía si el campo no se verifica |
| `candidate_evidence` | texto | Cita original propuesta por el modelo, incluso cuando no se verifica |
| `extraction_method` | texto | `ollama` para campos del modelo; `html-structure` para la descripción |
| `value` | texto | Valor normalizado; queda vacío si la evidencia no se verifica |
| `verified` | booleano | Resultado de la comprobación por código |
| `model`, `prompt_version` | texto | Modelo local y versión del prompt; `model` queda vacío para `description` |
| `cleaning_version` | texto | Versión de la limpieza del HTML suministrado al modelo |
| `attempts` | entero | Intentos de Ollama; cero para la descripción determinista |
| `temperature`, `seed`, `num_ctx`, `timeout` | número o nulo | Parámetros de generación; nulos para `description` |
| `input_sha256` | texto | Hash del HTML original, usado para validar la reanudación |
| `status`, `error` | texto | `ok`, `error` o `absent` (la ficha no tiene descripción) y el motivo del rechazo |
| `latency_s` | decimal | Segundos de la extracción de la ficha; se repite en sus diez líneas. Sin la clave: no se midió |
| `prompt_tokens`, `output_tokens` | entero o nulo | Tokens de todos los intentos de la ficha; nulo si Ollama no los informó en alguno |

## `books_enriched.jsonl`

Una línea JSON por ficha con datos inferidos, separados de los hechos de `books_llm.csv`.

| Campo | Tipo | Descripción |
|---|---|---|
| `doc_id` | texto | Identificador de la ficha |
| `main_topic` | texto o nulo | Temática principal inferida; nula sin sustento |
| `secondary_topics`, `keywords`, `audience` | lista de textos | Temáticas secundarias, palabras clave y público lector inferidos; máximo cinco |
| `evidence` | lista de objetos | Todo lo propuesto: `field`, `value`, `evidence` (cita), `source` (`title`, `description` o vacío) y `verified` |
| `model`, `prompt_version`, `extraction_prompt_version`, `extraction_cleaning_version` | texto | Modelo y versiones de los prompts y limpieza factual |
| `input_sha256` | texto | Hash del HTML original para reanudar |
| `attempts` | entero | Intentos empleados |
| `status`, `error` | texto | Estado y motivo si falla el enriquecimiento |
| `temperature`, `seed`, `num_ctx`, `timeout` | número | Parámetros de generación y solicitud |
| `latency_s`, `prompt_tokens`, `output_tokens` | número o nulo | Latencia y tokens del enriquecimiento de la ficha |
