# M4. Extractor LLM

**Desarrolla:** Dany Molina · **Revisa:** José Luis · **Estado:** cambio híbrido implementado por
Dany, pendiente de revisión cruzada

## Propósito

Extraer los campos factuales con un modelo local (Ollama), salvo `description`, que se obtiene
determinísticamente del HTML por su estructura conocida. Cada campo conserva evidencia comprobada
por código; el enriquecimiento inferencial se genera aparte.

## Entradas

- `data/processed/crawl_log.csv` (M2): filas con `status` igual a `ok`.
- El HTML local de `data/raw/books/`. Si falta o su SHA-256 no coincide, se informa y no se procesa.
- Modelo `qwen2.5:3b` y endpoint local `http://127.0.0.1:11434`, configurados mediante `LLM_MODEL`
  y `LLM_BASE_URL` en `.env`. `LLM_TIMEOUT` permite ajustar el timeout (120 s por defecto).

M4 no visita Books to Scrape ni envía HTML a servicios remotos.

## Salidas en `data/processed/`

| Archivo | Contenido |
|---|---|
| `books_llm.csv` | Mismo esquema y orden que `books_classical.csv` |
| `llm_evidence.jsonl` | Una línea por ficha y campo: `doc_id`, `field`, `source_value`, `value`, `evidence`, `candidate_evidence`, `extraction_method`, `verified`, `model`, `prompt_version`, `cleaning_version`, `attempts`, `input_sha256`, `status`, `error` |
| `books_enriched.jsonl` | Inferencias separadas: `doc_id`, `main_topic`, `secondary_topics`, `keywords`, `audience`, `evidence`, `model`, `prompt_version`, `extraction_prompt_version`, `extraction_cleaning_version`, `input_sha256`, `status`, `attempts` |

`llm_evidence.jsonl` también registra `temperature`, `seed` y `num_ctx` para reproducir la
configuración del modelo en los campos de Ollama; para la descripción determinista, los parámetros
quedan nulos y `model` vacío.

Ambos JSONL registran `latency_s`, `prompt_tokens` y `output_tokens` por ficha. La latencia es de
reloj, incluye preparación, reintentos, esperas y validación, y excluye la descarga. Los tokens suman
los intentos (`prompt_eval_count` y `eval_count` de Ollama) y quedan nulos si falta alguno. En
`llm_evidence.jsonl` son los de la extracción y se repiten en las diez líneas de la ficha, así que no
se suman por línea; en `books_enriched.jsonl` son los del enriquecimiento. Las líneas de corridas
anteriores no tienen estas claves: no se midió y no se rellena.

`books_llm.csv` contiene hechos extraídos. `books_enriched.jsonl` contiene inferencias y no se
mezcla con los campos factuales.

## Reparto entre modelo y código

| Columna | El modelo devuelve | El código hace |
|---|---|---|
| `doc_id`, `source_url`, `scraped_at` | Nada | Los toma del registro de M2 |
| `book_id`, `title`, `category` | El texto de origen con evidencia | Decodifica entidades y valida la evidencia |
| `description` | Nada | Lee el párrafo `#product_description + p` del HTML original; guarda su texto y el `<p>` literal completo como evidencia |
| `price`, `currency` | El precio como aparece, con evidencia | Separa el número y convierte `£` en `GBP` |
| `rating` | La palabra de la clase (`Three`), con evidencia | La convierte en entero |
| `available_stock`, `number_of_reviews` | El texto de origen, con evidencia | Extrae el entero |
| `image_url` | El valor de `src`, con evidencia | Resuelve la ruta contra `final_url` |

Solo `description` usa la estructura `#product_description + p`, igual que M3; su texto se extrae
del HTML de M2, no se copia del CSV de M3 ni se envía al modelo. Los demás campos factuales se
extraen con Ollama. Un campo ausente o sin evidencia válida queda vacío; no se completa con
conocimiento externo.

## Modelo y validación

- Usar Ollama local en `LLM_BASE_URL` y `qwen2.5:3b` de `LLM_MODEL`; registrar el nombre y versión
  del modelo.
- Solicitar salida JSON estructurada para los campos de Ollama y validarla con modelos Pydantic
  antes de escribir los archivos. `description` no forma parte del esquema enviado al modelo.
- Usar `temperature=0`, `seed=42` y `num_ctx=8192`.
- Aplicar timeout configurable (120 segundos por defecto), hasta 3 intentos para los campos de
  Ollama y esperas de 1 y 2 segundos entre reintentos ante JSON, esquema o evidencia inválidos.
  Los reintentos indican qué campos deben corregirse y usan un esquema Pydantic parcial para
  solicitar solo esos campos; si no se pudo validar la primera respuesta, se conserva el esquema
  completo.
- Si Ollama no acepta la conexión o la corta, detener el proceso con un error explícito. Si está en
  marcha pero agota el timeout leyendo la respuesta, la ficha falla sin reintento en esa corrida y se
  continúa con las demás. Lo mismo al enriquecer.
- Pedir valores de origen sin normalizar y una cita literal corta con la etiqueta que los rodea.
  El prompt especifica que el precio
  incluye el símbolo, la calificación se devuelve como palabra (`Three`), la imagen conserva el
  valor relativo original de `src` y la categoría es el texto visible del enlace más profundo del
  breadcrumb, no su `href` ni el enlace raíz.
- Mantener `--limit N` para ejecutar sobre una muestra pequeña.
- Reanudar solo resultados cuyo SHA-256 de entrada, modelo, versión del prompt y versión de limpieza
  coincidan.

## Reanudación

Una ficha ya respondida por el modelo no se vuelve a enviar, aunque tenga campos fallidos, mientras
no cambien el HTML, el modelo, el prompt ni la limpieza. Lo mismo vale para una ficha cuya extracción
no dejó ningún valor (sin respuesta válida o con timeout): conserva su fila vacía y su evidencia, se
informa como fallo y solo se vuelve a extraer con `--retry-failed`. Las fichas sin evidencia
registrada (HTML ausente, alterado o no UTF-8, o no procesadas) se revisan en cada corrida. Una ficha
sin bloque de descripción queda con `status` `absent` y no cuenta como fallo.

Un enriquecimiento con `status` `error` sí se vuelve a pedir en la siguiente corrida; no requiere
`--retry-failed` ni repite la extracción.

La respuesta se limita con `num_predict` 2048; una respuesta cortada cuenta como intento inválido.

## Extracción determinista de `description`

Se localiza el `<p>` inmediatamente posterior al bloque `div#product_description`, como en el
selector de M3 `#product_description + p`. BeautifulSoup aplica `get_text(strip=True)` para producir
el valor de texto, pero la evidencia se toma como subcadena del HTML original: no se serializa ni se
reconstruye el elemento. El campo no se solicita a Ollama y registra el método
`html-structure`, cero intentos, `model` vacío, parámetros de generación nulos y
`candidate_evidence` vacío. Si falta el bloque, queda vacío como dato ausente; si el bloque existe sin
párrafo, se informa el fallo. En ningún caso se reintenta con el modelo.

## Limpieza del HTML

Por defecto se utiliza el HTML original. Para reducir tokens se pueden quitar `<head>`, `<script>`,
`<style>` y comentarios recortando el texto original, sin volver a serializarlo. La transformación
debe documentarse y conservar las etiquetas y atributos restantes, en especial `href`, `src`,
`class`, `alt`, `title`, `content` y `data-*`, pues pueden contener datos que se extraen.

La sección de libros vistos recientemente no se elimina: el prompt limita la extracción al libro
principal y M5 medirá posibles errores.

## Verificación de evidencias

La evidencia de cada campo se valida por código:

1. Decodificar entidades HTML con `html.unescape` y unificar saltos de línea en el HTML original,
   la evidencia y el valor de origen (por ejemplo, convertir `&#39;` en `'`).
2. Para los campos de Ollama, comprobar que su fragmento de evidencia aparece literalmente en el
   HTML original decodificado y contiene `source_value`. Para `description`, comprobar que el valor
   extraído coincide con el texto completo del párrafo y que la evidencia es el elemento `<p>`
   literal completo.
3. La cita debe incluir contexto: repetir solo el valor no basta. Si difiere en comillas o
   espacios, se guarda el fragmento literal del HTML que le corresponde. Si no se encuentra y el
   valor aparece una sola vez, se usa la línea literal que lo contiene. La cita original queda en
   `candidate_evidence`.
   El valor debe ser el dato entero: el `src` completo de la imagen o todo el texto entre etiquetas.
4. Transformar `source_value` al `value` final mediante código determinista (por ejemplo, `Three` a
   `3`, o una ruta `src` relativa a una URL absoluta) y validar esa transformación.
5. Si falla la cita y el valor tampoco aparece literalmente en el HTML, dejar vacío ese campo en el
   CSV, conservar `source_value` y `candidate_evidence` para diagnóstico y guardar `verified: false` en
   `llm_evidence.jsonl`.
6. Rechazar una categoría que tenga forma de URL o ruta, aunque aparezca literalmente en el HTML:
   el contrato requiere el texto visible de la categoría.
7. No permitir que un prefijo, resumen o resultado del modelo reemplace la extracción determinista
   completa de `description`.

La validación se hace contra el HTML original, aunque se haya preparado una versión reducida para
el prompt. Esta comprobación no demuestra que el fragmento pertenezca al libro principal; M5
medirá ese tipo de error.

## Enriquecimiento (`m4-enrichment-v3`)

- Base: solo `title` y `description` verificados. Una ficha fallida no se enriquece.
- El modelo propone `main_topic`, `secondary_topics`, `keywords` y `audience`, y cada elemento trae
  `value` y `evidence`.
- El código publica un valor solo si su cita aparece, como palabras completas y con al menos tres
  caracteres, en el título o la descripción (sin distinguir mayúsculas ni espacios repetidos).
- `evidence` guarda todo lo propuesto: `field`, `value`, `evidence`, `source` (`title`,
  `description` o vacío) y `verified`.
- El esquema enviado a Ollama obliga a proponer `main_topic`: con `v2`, que admitía `null`, fue nulo
  en las 49 fichas. Si su cita no se verifica, se publica como nulo.
- Las listas pueden quedar vacías. Máximo cinco por lista.
- La comprobación demuestra que la cita existe, no que sustente la inferencia: eso se revisa a mano.
- Los valores salen en inglés, como el catálogo (acordado con José Luis); la cita no se traduce. El
  prompt lo pide, pero el código no lo comprueba: se revisa a mano.

## Comportamiento

- Ninguna instrucción contenida en la página o descripción se obedece; el HTML es dato no confiable.
- Un campo sin evidencia verificada queda vacío.
- El JSONL conserva la cita original del modelo como `candidate_evidence`; si se usa un fragmento
  recuperado, ambas cadenas quedan registradas. Ningún campo no verificado pasa al CSV.
- `books_llm.csv` tiene una fila por ficha procesada. Si no hubo ninguna extracción (respuesta
  inválida, HTML ausente, alterado o no UTF-8), solo lleva `doc_id`, `source_url` y `scraped_at`. No
  se enriquece y el total de «extraídas» no la cuenta. Cuándo se repite, en *Reanudación*.
- Un fallo de una ficha no detiene las siguientes; una indisponibilidad de Ollama detiene la ejecución.
- Los errores se registran sin incluir secretos.
- `sample_50.csv` y el gold standard se congelan antes de ajustar prompts; no se usan para ajustarlos.

## Criterios de aceptación

- [x] Las columnas de `books_llm.csv` coinciden con el contrato del README y M3.
- [x] Ningún valor extraído del modelo carece de evidencia verificada.
- [x] La comprobación decodifica entidades HTML antes de buscar el fragmento.
- [x] El enriquecimiento se guarda únicamente en `books_enriched.jsonl`.
- [x] Las pruebas simulan Ollama, Pydantic y sus respuestas; no abren conexiones externas.
- [x] La limpieza del HTML, si existe, está documentada y preserva los atributos requeridos.
- [x] Se registra el modelo, semilla, temperatura, `num_ctx` y timeout.

## Casos de prueba previstos

JSON inválido y luego válido, tres fallos de validación, ficha fallida con y sin `--retry-failed`, Ollama no disponible, evidencia inventada,
evidencia real con otro valor, entidad `&#39;`, campo ausente, precio de otro libro, texto con
instrucciones, HTML reducido con atributos preservados, hash distinto y reanudación con modelo o
prompt diferente.

## Acuerdos previos a la implementación

- Dany y José Luis acordaron usar Ollama local y mantener las inferencias separadas para M6.
- Modelo inicial: `qwen2.5:3b`; timeout 120 s; máximo 3 intentos con esperas de 1 y 2 s.
- Un campo sin evidencia verificada queda vacío. Las inferencias se guardan en
  `books_enriched.jsonl` y no se mezclan con los hechos de M3.
- Pydantic se fija a la versión declarada en `pyproject.toml`.

## Interfaz con otros módulos

M4 consume HTML y `crawl_log.csv` de M2. M5 y M6 leen `books_llm.csv` con el mismo esquema que
`books_classical.csv`. M6 puede consumir las inferencias de `books_enriched.jsonl` de forma separada.
Cualquier cambio de contrato requiere acuerdo de ambas personas y actualización del README y del
diccionario de datos en el mismo cambio.
