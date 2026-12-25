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
