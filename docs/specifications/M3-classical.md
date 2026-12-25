# M3. Extractor clásico

**Desarrolla:** José Luis · **Revisa:** Dany · **Estado:** propuesta, pendiente de acuerdo entre los dos

## Propósito
Extraer con reglas los campos de cada ficha a partir del HTML local, sin acceso a la red ni LLM.

## Entradas
- `data/processed/crawl_log.csv` (M2): solo filas con `status` igual a `ok`.
- El HTML de `html_path`. Si falta o su SHA-256 no coincide, la ficha no se extrae y se informa.

## Salida
`data/processed/books_classical.csv`, en UTF-8, una fila por ficha y ordenada como el registro.

| Columna | Origen propuesto | Tipo y formato |
|---|---|---|
| `doc_id`, `source_url` | registro de M2 | texto |
| `book_id` | tabla de la ficha, fila `UPC` | texto |
| `title` | `div.product_main h1` | texto |
| `category` | tercer elemento de `ul.breadcrumb` | texto |
| `description` | `#product_description + p` | texto |
| `price` | `div.product_main p.price_color` | decimal con punto, sin símbolo |
| `currency` | símbolo del precio (`£` → `GBP`) | código ISO 4217 |
| `rating` | clase de `div.product_main p.star-rating` | entero de 1 a 5 |
| `available_stock` | texto de `div.product_main p.availability` | entero |
| `number_of_reviews` | tabla de la ficha | entero |
| `image_url` | `#product_gallery img` | URL absoluta, resuelta contra `final_url` |
| `scraped_at` | `fetched_at` del registro de M2 | UTC, ISO 8601 |

Selectores comprobados el 2026-12-25 sobre 5 fichas descargadas con M2. Precio y calificación se limitan
a `div.product_main` porque «Products you recently viewed» repite esos selectores con otros libros.
El HTML se busca en `data/raw/books/` con el nombre que indica `html_path`, así una copia movida sigue
sirviendo.

## Comportamiento
- Un campo ausente o que no se puede interpretar queda vacío; no se supone ningún valor.
- Un fallo en una ficha no detiene las demás.
- La misma entrada produce siempre la misma salida.

## Criterios de aceptación
- [x] Las columnas coinciden con el contrato del README.
- [x] Se informa cuántas fichas se extrajeron y cuántas fallaron.
- [x] Ejecutar dos veces produce archivos idénticos.
- [x] No se abre ninguna conexión de red.

## Casos de prueba previstos
Ficha completa, sin descripción, precio o calificación inválidos, stock sin número, HTML alterado,
fila con `status` de error y caracteres no ASCII. Dany añade los suyos al revisar.

## Por acordar
- Que `book_id` sea el UPC.
- Que `scraped_at` sea la fecha de descarga y no la de extracción.

## Interfaz con M5 y M6
Leen `books_classical.csv`, con el mismo esquema que `books_llm.csv`.
