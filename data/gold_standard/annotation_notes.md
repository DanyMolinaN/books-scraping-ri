# Notas de anotación del gold standard

Se llena a mano mientras se anota y se verifica. Ningún agente completa las tablas.

## Reparto previsto

Las 50 fichas van en el orden de `sample_50.csv`.

| Persona | Anota | Verifica |
|---|---|---|
| José Luis | 1 a 25 | 26 a 50 |
| Dany | 26 a 50 | 1 a 25 |

Fuente: la ficha original (la página de `source_url` o su copia en `data/raw/books/`), sin mirar las
salidas de M3 ni de M4.

## Fechas y dificultades

- **2026-12-26 (José Luis):** Revisión y verificación de las filas 1 a 25 (`sample_50.csv`). Sin discrepancias detectadas al contrastar contra cada página de `source_url`.
- **2026-12-26 (Dany):** Anotación de las filas 26 a 50 y verificación de las 1 a 25 contra cada página. Todo concuerda, sin desacuerdos.
- **Pendiente (José Luis):** verificación cruzada de las filas 26 a 50.

## Desacuerdos y resolución

| doc_id | campo | anotado | observado al verificar | resolución |
|---|---|---|---|---|

Sin desacuerdos en las filas 1 a 25. Las filas 26 a 50 están por verificar.

## Formato de los valores

Se fija antes de anotar, igual para las dos personas. El archivo lleva las columnas `doc_id` y los diez
campos.

| Campo | Cómo se anota |
|---|---|
| `book_id` | El UPC completo, como texto (conserva los ceros) |
| `title`, `category` | Como se ven en la ficha; la categoría es la del breadcrumb |
| `description` | El párrafo completo, incluido `...more` si aparece; vacío si no hay |
| `price` | Sin símbolo, por ejemplo `51.77` |
| `currency` | `GBP` |
| `rating` | De 1 a 5 |
| `available_stock`, `number_of_reviews` | Solo el número |
| `image_url` | URL absoluta de la imagen |
