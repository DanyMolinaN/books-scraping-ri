# M6. Construcción del corpus

**Desarrolla:** Dany Molina · **Revisa:** José Luis · **Issue:** #23 · **Estado:** especificación
aprobada por José Luis con las decisiones de [Acordado](#acordado). Falta contrastarla con el
enunciado (§4, §10 y §12).

## Propósito

Construir tres representaciones de las mismas fichas para medir cuánto cambia el ranking de M7
según la extracción: A (texto de la página), B (campos de M3) y C (B más inferencias de M4).

## Entradas

| Archivo | Se usa | Para |
|---|---|---|
| `data/processed/crawl_log.csv` (M2) | `doc_id`, `status`, `html_path`, `sha256` | A |
| `data/raw/books/*.html` (M2) | Bytes originales, en UTF-8 | A |
| `data/processed/books_classical.csv` (M3) | `doc_id`, `title`, `category`, `description`; el resto, como metadatos | B, C |
| `data/processed/books_enriched.jsonl` (M4) | `doc_id`, `main_topic`, `secondary_topics`, `keywords`, `audience`, `status`, `prompt_version` | C50 |
| `data/gold_standard/sample_50.csv` (M5) | `doc_id` | Selección de A50, B50 y C50 |

M6 no accede a Internet, no llama a ningún modelo y no modifica sus entradas.

## Precondiciones

- M2 descargó el catálogo y el HTML local coincide con su SHA-256. `data/raw/` no está en Git.
- M3 tiene una fila por cada ficha `ok` de `crawl_log.csv`, con los mismos `doc_id`.
- M4 enriqueció la muestra con `m4-enrichment-v3`. Las salidas `v1` y `v2` se rechazan: `v1` no
  tiene evidencias y `v2` dejó `main_topic` nulo en todas las fichas.
- `sample_50.csv` tiene 50 `doc_id` distintos y todos están en el catálogo.

## Corpus

| Corpus | Documentos | Contenido de `text`, en este orden |
|---|---|---|
| A | Catálogo | Texto visible del `body`, sin `script`, `style`, `noscript` ni comentarios |
| B | Catálogo | `title`, `category` y `description` de M3 |
| C | No se genera completo | — |
| A50 | Muestra | Las filas de A de la muestra |
| B50 | Muestra | Las filas de B de la muestra |
| C50 | Muestra | `text` de B50 más `main_topic`, `secondary_topics`, `keywords` y `audience` |

A50, B50 y C50 tienen los mismos 50 `doc_id` en el mismo orden. C solo existe para la muestra, porque
M4 solo procesó esas fichas.

C toma las listas ya publicadas por M4, que son las que superaron la comprobación de la cita. No lee
la lista `evidence` ni añade inferencias rechazadas.

## Reglas del texto

Las reglas 1, 2, 4 y 5 son iguales para los tres corpus; la 3 y la 6 solo se aplican a B y C.

1. Unicode NFC, entidades HTML decodificadas, sin caracteres invisibles (guion opcional, espacio de
   ancho cero, BOM) y con espacios colapsados. Las partes se unen con un salto de línea; en A, cada
   fragmento de texto del HTML es una parte. No se cambian mayúsculas ni se quitan acentos: el preprocesamiento es de M7.
2. Sin etiquetas añadidas (`Título:`, `Categoría:`) y sin marcadores de ausencia (`N/A`, `null`,
   `None`). Un dato ausente no aporta nada.
3. En B y C se omiten las categorías `Default` y `Add a comment`: son marcadores del sitio (219 de 1.000).
   Siguen en los metadatos.
4. Nunca se añaden al texto `doc_id`, `book_id`, precios, URLs ni fechas de captura.
5. Se eliminan del texto, en los tres corpus: el UPC de la ficha, los números de 13 dígitos, las URLs
   (con esquema, con `www.` o con una ruta), los importes con símbolo de moneda y las fechas completas
   (día, mes y año, o ISO; los meses, en inglés). Un año suelto se conserva, porque forma parte de
   títulos como `Tuesday Nights in 1980`. Un nombre como `NPR.org` también se conserva.
6. Descripción, en B y C: se quita `...more` del final y, solo si estaba, el adelanto que se repite
   a continuación (comparado sin espacios y con al menos 8 caracteres). En la salida de M3, 943 de 1.000 terminan en `...more` y unas
   920 repiten su comienzo.

A conserva el resto del texto visible, incluidos los menús, el aviso del sitio, las etiquetas de la
tabla y los títulos de «Products you recently viewed».

## Salidas en `data/processed/corpus/`

| Archivo | Columnas y tipos |
|---|---|
| `A.csv`, `B.csv`, `A50.csv`, `B50.csv`, `C50.csv` | `doc_id` (texto), `text` (texto, puede ser vacío) |
| `metadata.csv` | `doc_id`, `book_id`, `title`, `category`, `source_url`, `scraped_at` (texto, como en M3), `in_sample` (`0` o `1`), `has_enrichment` (`0` o `1`: aporta al menos una inferencia a C50) |
| `report.csv` | Una fila por corpus, ver abajo |
| `empty_text.csv` | `corpus`, `doc_id` (texto): una fila por cada documento con `text` vacío |

CSV en UTF-8 con encabezado, escrito de forma atómica y ordenado por `doc_id`. La misma entrada
produce los mismos bytes.

### `report.csv`

| Columna | Tipo | Significado |
|---|---|---|
| `corpus` | texto | `A`, `B`, `A50`, `B50` o `C50` |
| `documents`, `bytes` | entero | Tamaño en filas y en bytes del archivo |
| `empty_text` | entero | Filas con `text` vacío |
| `coverage` | decimal | Proporción de filas con `text` no vacío |
| `null_title`, `null_category`, `null_description` | entero | Campos de M3 ausentes en esas fichas; `null_category` incluye las categorías omitidas |
| `with_enrichment` | entero o vacío | Fichas con al menos una inferencia; solo en C50 |
| `duplicate_doc_id`, `duplicate_text` | entero | Filas que sobran respecto a los valores distintos |
| `chars_min`, `chars_median`, `chars_mean`, `chars_max` | número | Longitud en caracteres |
| `words_min`, `words_median`, `words_mean`, `words_max` | número | Longitud en palabras separadas por espacios |

### `empty_text.csv`

Identifica los documentos vacíos que `report.csv` solo cuenta. `corpus` toma los valores de
`report.csv` y las filas se ordenan en ese orden de corpus y después por `doc_id`. Un documento vacío
en varios corpus tiene una fila por cada uno. Si no hay ninguno, el archivo lleva solo el encabezado.

Un documento está vacío cuando su `text`, después de aplicar las reglas del texto, es la cadena vacía.
Para cada corpus, sus filas en `empty_text.csv` son exactamente las que suma `empty_text` en
`report.csv`. El documento no se elimina del corpus.

## Errores

| Situación | Resultado |
|---|---|
| Falta un archivo o una columna, o hay `doc_id` repetidos en una entrada | Se detiene e indica cuál |
| Los `doc_id` de M2 y M3 no coinciden | Se detiene e indica cuántos sobran o faltan |
| Falta un HTML, cambió su SHA-256 o no es UTF-8 | Se detiene: omitirlo cambiaría el tamaño de A |
| La muestra no tiene 50 `doc_id` distintos o alguno no está en el catálogo | Se detiene |
| `books_enriched.jsonl` tiene otra `prompt_version` | Se detiene y pide regenerar M4 |
| Una ficha de la muestra sin enriquecimiento o con `status` `error` | Su fila de C50 es la de B50, con `has_enrichment` `0` |

Ante un error no se escribe ningún archivo. Nunca se eliminan filas: una ficha sin texto queda con
`text` vacío.

## Interfaces

- **M3 → M6:** `books_classical.csv` con el esquema del README.
- **M4 → M6:** `books_enriched.jsonl` según la [especificación de M4](M4-llm.md). Depende del cambio
  que introduce `m4-enrichment-v3` (PR #27). M6 no usa `books_llm.csv`.
- **M6 → M7:** los cinco archivos de corpus con `doc_id` y `text`. M7 indexa todas las filas,
  también las vacías, y obtiene los metadatos de `metadata.csv` si los necesita.

Ejecución prevista:

```bash
uv run python -m src.corpus               # lee y escribe en data/
uv run python -m src.corpus --data-dir X  # otra carpeta con la misma forma
```

## Ejemplo

Ficha inventada con `doc_id` `d1`, categoría `Default`, título `Test Book` y descripción
`A fine boo A fine book about 1984. ...more`. M4 devuelve `main_topic` `Friendship`,
`secondary_topics` vacío, `keywords` `["book"]` y `audience` vacío.

| Corpus | `text` (`\n` es un salto de línea) |
|---|---|
| B50 | `Test Book\nA fine book about 1984.` |
| C50 | `Test Book\nA fine book about 1984.\nFriendship\nbook` |

Sin descripción ni enriquecimiento, B50 y C50 serían `Test Book`.

Para A, `<body><h1>Test Book</h1><script>x()</script><td>£12.50</td></body>` produce `Test Book`.

## Criterios de aceptación

- [ ] A y B tienen una fila por ficha del catálogo, con los mismos `doc_id`.
- [ ] A50, B50 y C50 tienen los mismos 50 `doc_id`, los de `sample_50.csv`.
- [ ] Ningún `text` contiene `script`, `style`, el UPC de su ficha, URLs, importes, fechas completas
      ni marcadores de ausencia.
- [ ] No se pierde ninguna fila, aunque falten la descripción o el enriquecimiento.
- [ ] `report.csv` coincide con los valores calculados a mano sobre un ejemplo pequeño.
- [ ] `empty_text.csv` lista cada `doc_id` con `text` vacío y coincide con `empty_text` de cada corpus.
- [ ] Dos ejecuciones con las mismas entradas producen archivos idénticos.
- [ ] Las pruebas pasan sin red ni Ollama.

## Pruebas previstas

Con *fixtures*: `script`, `style` y comentarios fuera de A; UPC, precio, URL y fecha completa
eliminados; año suelto conservado; categoría `Default` omitida; adelanto repetido y `...more`; párrafo
sin adelanto intacto; descripción y enriquecimiento ausentes; `doc_id` repetido; conjuntos de M2 y M3
distintos; documento con `text` vacío en B pero no en A, y ningún vacío; HTML alterado; muestra de
49; `prompt_version` antigua; informe calculado a mano; dos ejecuciones iguales. Antes de pedir revisión, contrastar a mano cinco fichas reales.

## Acordado

Decisiones de José Luis al aprobar la especificación:

- A conserva «Products you recently viewed»: es ruido de la página.
- A, B y C eliminan UPC, URLs, importes y fechas completas. Los años sueltos se conservan.
- La limpieza de `...more` y del adelanto repetido se aplica a B y C, no a A.
- B omite las categorías `Default` y `Add a comment`; siguen en los metadatos.
- C solo se genera para la muestra (C50).

## Limitaciones conocidas

- El título `11/22/63` es una fecha completa: esa ficha queda sin título en B (no está en la muestra).
- El enriquecimiento de M4 pide inglés, pero M6 no comprueba ni traduce el idioma.
- M4 puede repetir un valor en dos listas; C50 no lo deduplica.
- En una descripción (`d340d9cfb1e321c3`) el adelanto difiere del texto por un error de codificación
  del sitio y no se quita.
