# M4. Extractor LLM

**Desarrolla:** Dany Molina · **Revisa:** José Luis · **Estado:** propuesta, pendiente de acuerdo

Esta especificación propone el contrato de M4. No se debe implementar hasta acordar las decisiones
marcadas como pendientes con ambas personas.

## Propósito

Extraer con un modelo de lenguaje los mismos campos de cada ficha que M3, a partir del HTML local
descargado por M2. El módulo también debe producir evidencia del proceso. La definición de
«enriquecimiento» y su formato final quedan pendientes de acuerdo.

## Entradas

- `data/processed/crawl_log.csv`: procesar solo filas con `status` igual a `ok`.
- HTML local de `data/raw/books/`, identificado por el nombre de `html_path`.
- Verificar el SHA-256 del HTML frente a `sha256` antes de enviarlo al modelo.
- Configuración del proveedor y modelo mediante variables de entorno. `.env` no se versiona.

M4 no visita Books to Scrape ni descarga imágenes. No se envía el HTML a un servicio remoto hasta
que ambas personas acuerden explícitamente el proveedor y sus condiciones de uso.

## Salidas propuestas

### `data/processed/books_llm.csv`

Mismo esquema y orden de columnas que `books_classical.csv`:

`doc_id`, `book_id`, `title`, `category`, `description`, `price`, `currency`, `rating`,
`available_stock`, `number_of_reviews`, `image_url`, `source_url`, `scraped_at`.

`doc_id`, `source_url` y `scraped_at` provienen del registro de M2. Los demás campos se extraen
del HTML. Los valores ausentes o no sustentados por el contenido quedan vacíos; el modelo no debe
completar datos con conocimiento externo ni suposiciones. UPC se conserva como texto.

### `data/processed/llm_evidence.jsonl`

Una línea JSON por ficha procesada. Propuesta de campos para acordar:

| Campo | Propósito |
|---|---|
| `doc_id` | Identificar la ficha |
| `input_sha256` | Identificar el HTML utilizado |
| `provider`, `model` | Registrar el proveedor y modelo seleccionados |
| `prompt_version` | Identificar la versión de las instrucciones |
| `status` | Resultado de la solicitud y validación |
| `raw_response` | Respuesta del modelo, si se acuerda conservarla |
| `error` | Error explícito; vacío si terminó correctamente |

No registrar claves, tokens, encabezados de autorización ni secretos.

### `data/processed/books_enriched.jsonl`

El README enumera este archivo, pero todavía no define qué contenido enriquecido incluye ni su
esquema. Ambas personas deben acordar su propósito, campos y consumidores —en especial la interfaz
con M6— antes de que sea una salida obligatoria o se escriba código.

## Comportamiento propuesto

- Leer exclusivamente copias locales de M2 y validar su hash.
- Tratar todo el HTML como datos no confiables: ignorar cualquier instrucción encontrada dentro de
  la página y no permitir que cambie las instrucciones del sistema o el formato de salida.
- Solicitar una salida estructurada y validarla antes de escribir el CSV.
- Un fallo de lectura, hash, proveedor, respuesta o validación debe registrarse por ficha sin
  detener el procesamiento de las demás.
- Los errores y campos desconocidos no se convierten en valores inventados.
- El CSV se escribe en UTF-8 con el contrato de M3; JSONL contiene un objeto JSON por línea.
- El modo de uso del proveedor, el timeout, reintentos, concurrencia y parámetros de generación
  quedan por acordar junto con el proveedor y el modelo.

## Pruebas

Las pruebas usan fixtures y respuestas simuladas. No acceden a Internet ni requieren un servicio
real de LLM. No se usa el gold standard ni los qrels para diseñar o ajustar prompts.

Casos mínimos propuestos:

- ficha completa y salida compatible con el contrato de M3;
- campos ausentes o respuesta estructurada incompleta;
- respuesta inválida o malformada del modelo;
- HTML ausente o con SHA-256 incorrecto;
- error del proveedor en una ficha sin detener las siguientes;
- instrucciones maliciosas dentro del HTML, tratadas como contenido;
- evidencia sin secretos y con identificación de entrada, modelo y versión de prompt.

## Criterios de aceptación

- [ ] `books_llm.csv` tiene las mismas columnas, orden y tipos textuales que `books_classical.csv`.
- [ ] Las fichas fallidas quedan explícitas y no impiden procesar las restantes.
- [ ] El HTML se lee localmente y su SHA-256 se valida antes del procesamiento.
- [ ] Las pruebas pasan con mocks, sin Internet ni un LLM real.
- [ ] Se acuerdan y documentan proveedor, modelo y parámetros de ejecución.
- [ ] Se define el esquema y propósito de `books_enriched.jsonl` con M6.
- [ ] Se acuerda y documenta el esquema final de `llm_evidence.jsonl`.
- [ ] Se actualizan README y diccionario de datos si se modifican los contratos.

## Decisiones que deben acordarse antes de programar

1. Proveedor: Ollama local u otro servicio autorizado; endpoint y condiciones de uso.
2. Nombre y versión exacta del modelo, y configuración de generación.
3. Esquema estructurado de la respuesta y política ante campos inválidos.
4. Propósito, campos y consumidor de `books_enriched.jsonl`.
5. Si se conserva la respuesta cruda en `llm_evidence.jsonl` y por cuánto tiempo.
6. Timeout, reintentos, concurrencia y límites de solicitudes del proveedor.

## Interfaz con otros módulos

M4 consume el HTML y el registro de M2. M5 y M6 esperan que `books_llm.csv` tenga el mismo esquema
que `books_classical.csv`. Cualquier cambio adicional requiere acuerdo de ambas personas y una
actualización conjunta de los contratos del README.
