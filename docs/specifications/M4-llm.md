# M4. Extractor LLM

**Desarrolla:** Dany Molina · **Revisa:** José Luis · **Estado:** propuesta, pendiente de acuerdo

## Propósito

Extraer con un modelo local (Ollama) los mismos campos que M3, con evidencia por campo comprobada
por código, y generar aparte un enriquecimiento inferencial.

## Entradas

- `data/processed/crawl_log.csv` (M2): filas con `status` igual a `ok`.
- El HTML local de `data/raw/books/`. Si falta o su SHA-256 no coincide, se informa y no se procesa.
- Modelo y endpoint local configurados mediante `LLM_MODEL` y `LLM_BASE_URL`, definidos en `.env`.

M4 no visita Books to Scrape ni envía HTML a servicios remotos.

## Salidas en `data/processed/`

| Archivo | Contenido |
|---|---|
| `books_llm.csv` | Mismo esquema y orden que `books_classical.csv` |
| `llm_evidence.jsonl` | Una línea por ficha y campo: `doc_id`, `field`, `source_value`, `value`, `evidence`, `verified`, `model`, `prompt_version`, `attempts` |
| `books_enriched.jsonl` | Inferencias separadas: `doc_id`, `topics`, `keywords`, `audience`, `model`, `prompt_version` |

`llm_evidence.jsonl` también registra `temperature`, `seed` y `num_ctx` para reproducir la
configuración del modelo.

`books_llm.csv` contiene hechos extraídos. `books_enriched.jsonl` contiene inferencias y no se
mezcla con los campos factuales.

## Reparto entre modelo y código

| Columna | El modelo devuelve | El código hace |
|---|---|---|
| `doc_id`, `source_url`, `scraped_at` | Nada | Los toma del registro de M2 |
| `book_id`, `title`, `category`, `description` | El texto de origen con evidencia | Decodifica entidades y valida la evidencia |
| `price`, `currency` | El precio como aparece, con evidencia | Separa el número y convierte `£` en `GBP` |
| `rating` | La palabra de la clase (`Three`), con evidencia | La convierte en entero |
| `available_stock`, `number_of_reviews` | El texto de origen, con evidencia | Extrae el entero |
| `image_url` | El valor de `src`, con evidencia | Resuelve la ruta contra `final_url` |

M4 no usa selectores para extraer valores. Un campo ausente o sin evidencia válida queda vacío;
no se completa con conocimiento externo.

## Modelo y validación

- Usar Ollama local en `LLM_BASE_URL` y el modelo de `LLM_MODEL`; registrar el nombre y versión
  exactos del modelo.
- Solicitar salida JSON estructurada y validarla con modelos Pydantic antes de escribir los archivos.
- Usar `temperature=0`, una semilla fija y un valor explícito de `num_ctx`.
- Reintentar como máximo 3 veces por ficha ante JSON o esquema inválido. Si Ollama no responde,
  detener el proceso con un error explícito.
- Mantener `--limit N` para ejecutar sobre una muestra pequeña.
- Reanudar solo resultados cuyo SHA-256 de entrada, modelo y versión de prompt coincidan.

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
2. Comprobar que el fragmento de evidencia aparece literalmente en el HTML original decodificado.
3. Comprobar que `source_value` aparece dentro de la evidencia.
4. Transformar `source_value` al `value` final mediante código determinista (por ejemplo, `Three` a
   `3`, o una ruta `src` relativa a una URL absoluta) y validar esa transformación.
5. Si falla cualquiera de las comprobaciones, dejar vacío ese campo en el CSV y guardar
   `verified: false` en `llm_evidence.jsonl`.

La validación se hace contra el HTML original, aunque se haya preparado una versión reducida para
el prompt. Esta comprobación no demuestra que el fragmento pertenezca al libro principal; M5
medirá ese tipo de error.

## Comportamiento

- Ninguna instrucción contenida en la página o descripción se obedece; el HTML es dato no confiable.
- Un campo sin evidencia verificada queda vacío.
- Un fallo de una ficha no detiene las siguientes; una indisponibilidad de Ollama detiene la ejecución.
- Los errores se registran sin incluir secretos.
- `sample_50.csv` y el gold standard se congelan antes de ajustar prompts; no se usan para ajustarlos.

## Criterios de aceptación

- [ ] Las columnas de `books_llm.csv` coinciden con el contrato del README y M3.
- [ ] Ningún valor extraído del modelo carece de evidencia verificada.
- [ ] La comprobación decodifica entidades HTML antes de buscar el fragmento.
- [ ] El enriquecimiento se guarda únicamente en `books_enriched.jsonl`.
- [ ] Las pruebas simulan Ollama, Pydantic y sus respuestas; no abren conexiones externas.
- [ ] La limpieza del HTML, si existe, está documentada y preserva los atributos requeridos.
- [ ] El modelo, semilla, temperatura y `num_ctx` quedan registrados por campo.

## Casos de prueba previstos

JSON inválido y luego válido, tres fallos de validación, Ollama no disponible, evidencia inventada,
evidencia real con otro valor, entidad `&#39;`, campo ausente, precio de otro libro, texto con
instrucciones, HTML reducido con atributos preservados, hash distinto y reanudación con modelo o
prompt diferente.

## Por acordar antes de programar

- Nombre y versión exactos del modelo local de Ollama.
- Que un campo sin evidencia verificada quede vacío.
- Timeout y espera entre reintentos.
- Confirmar que `topics`, `keywords` y `audience` satisfacen la interfaz de M6.
- La versión de Pydantic se fija al añadirla con `uv add` durante la implementación.

## Interfaz con otros módulos

M4 consume HTML y `crawl_log.csv` de M2. M5 y M6 leen `books_llm.csv` con el mismo esquema que
`books_classical.csv`. M6 puede consumir las inferencias de `books_enriched.jsonl` de forma separada.
Cualquier cambio de contrato requiere acuerdo de ambas personas y actualización del README y del
diccionario de datos en el mismo cambio.
