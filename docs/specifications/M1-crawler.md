# M1. Crawler

**Desarrolla:** José Luis · **Revisa:** Dany · **Estado:** propuesta, pendiente de acuerdo entre los dos

## Propósito
Descubrir las URLs de las fichas recorriendo la paginación desde la página principal, sin
construirlas a partir de identificadores.

## Entradas
- URL inicial: `https://books.toscrape.com/`.
- Pausa entre solicitudes (mínimo y valor por defecto: 1 s), `timeout` de 15 s y hasta 3 intentos.

## Salidas
| Archivo | Contenido |
|---|---|
| `data/processed/urls.csv` | `doc_id`, `source_url`, `catalogue_url`, `discovered_at` (UTC, ISO 8601) |
| `data/raw/catalogue/page-NNN.html` | Bytes originales de cada página del catálogo |
| `data/processed/crawl_report.json` | Páginas recorridas, URLs, duplicados descartados y errores |

`doc_id` son los primeros 16 caracteres del SHA-256 de la URL normalizada.

## Comportamiento
- Cola de páginas pendientes y conjunto de visitadas; cada página se pide una vez.
- Enlaces relativos resueltos contra la URL final de la página. Se normalizan esquema y host a
  minúsculas y se quita el fragmento; la consulta (`?…`) se conserva.
- Solo se siguen la paginación y las fichas del mismo esquema y host.
- Se consulta `robots.txt`: si responde 4xx (salvo 429) no hay restricciones; si no se puede leer,
  el recorrido no empieza.
- Errores de red, HTTP 429 y 5xx se reintentan con espera creciente, respetando `Retry-After` en
  segundos. Otros códigos no se reintentan.
- Una página con error o que no es HTML no se guarda; queda en el informe.

## Selectores (ver [arquitectura](../architecture.md))
| Elemento | Selector |
|---|---|
| Enlace a la ficha | `article.product_pod h3 a` |
| Página siguiente | `li.next a` |

Fallo probable: si cambia la clase `product_pod`, el crawler no encontraría fichas. Por eso una
página sin fichas se registra como error.

## Criterios de aceptación
- [ ] El catálogo se recorre hasta la página sin enlace siguiente.
- [ ] Las fichas son únicas, válidas y del mismo sitio.
- [ ] Termina aunque la paginación tenga un ciclo.
- [ ] En una ejecución real se justifica cualquier diferencia frente a las 1.000 fichas.

## Casos de prueba previstos
Enlaces relativos, última página, duplicado, ciclo, enlace externo, respuesta fallida, 429 con
`Retry-After`, contenido no HTML y `robots.txt`. Dany añade los suyos al revisar.

## Interfaz con M2
M2 lee `urls.csv` y usa `doc_id` y `source_url`.
