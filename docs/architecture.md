# Arquitectura

## Flujo

M1 → M2 → M3/M4 → M5/M6 → M7 → M8. Los módulos se comunican por los archivos descritos en el
[README](../README.md#contratos-entre-módulos).

## Exploración del sitio: catálogo

Observado el 2026-12-25 por José Luis, con `curl` y sobre las páginas guardadas por M1.

| Punto | Evidencia |
|---|---|
| `robots.txt` | `https://books.toscrape.com/robots.txt` responde HTTP 404: no publica restricciones |
| Sin JavaScript | El HTML recibido por HTTP ya contiene las fichas (`article.product_pod`) |
| Paginación | `<li class="next"><a href="catalogue/page-2.html">`, relativo a la página actual |
| Última página | `page-050.html` no tiene `class="next"` |
| Alcance | 50 páginas y 1.000 URLs únicas, sin errores ni duplicados |

### Selectores

| Elemento | Selector | Nota |
|---|---|---|
| Enlace a la ficha | `article.product_pod h3 a` | La imagen también enlaza a la ficha; se usa solo el título |
| Página siguiente | `li.next a` | Su ausencia termina el recorrido |

**Supuesto:** la estructura de clases se mantiene. **Fallo probable:** si cambia `product_pod`,
no se encuentran fichas y cada página queda registrada como «página sin fichas».

### Política de solicitudes

Secuenciales, con al menos 1 s entre ellas, `timeout` de 15 s y hasta 3 intentos ante errores de
red, HTTP 429 o 5xx. Se envía un `User-Agent` que identifica el proyecto.

## HTML recibido frente al DOM

José Luis comparó en el navegador, el 2026-12-27, la respuesta HTTP de cinco fichas de categorías
distintas con su DOM: *Batman: The Long Halloween*, *Thinking, Fast and Slow*, *Eragon*, *The Dinner
Party* y *This Is Where It Ends*. En las cinco coinciden título, *breadcrumb*, descripción, precio,
valoración, disponibilidad, tabla y portada. No hace falta ejecutar JavaScript para extraerlos.

## Equipos

| Equipo | CPU (núcleos / hilos) | GPU | RAM visible | Ollama |
|---|---|---|---|---|
| José Luis | AMD Ryzen 7 5700U (8 / 16) | Radeon Graphics integrada | 12,9 GiB | 0.40.26 |
| Dany | AMD Ryzen 7 7445HS (6 / 12) | NVIDIA RTX 3050 6 GB y Radeon 740M | 15,2 GiB | 0.12.6 |

Ambos con Windows 11 y `qwen2.5:3b` (`357c53fb659c`). La extracción y el enriquecimiento oficiales de
M4 y la medición de latencia de M5 se ejecutaron en el equipo de José Luis. No se comprobó qué
procesador usó Ollama durante esas corridas.

## Exploración del sitio: fichas

Observado el 2026-12-25 en 5 fichas de categorías distintas. Los selectores están en la
[especificación de M3](specifications/M3-classical.md).

- La sección «Products you recently viewed» aparece según la sesión y repite `p.price_color` y
  `p.star-rating` de otros libros.
- Las 5 descripciones terminan en `...more` y repiten su primer fragmento. M3 las conserva tal como
  vienen; hay que decidir cómo tratarlas al construir el corpus (M6).

## Entrega del HTML original

`data/raw/` no se versiona. El HTML original y su manifiesto están en el
[Release entrega-v1](https://github.com/DanyMolinaN/books-scraping-ri/releases/tag/entrega-v1); el comando verificó 1.000 fichas. Se creó así:

Se adjunta `html_original.zip` (HTML y `crawl_log.csv` como manifiesto) a un Release de GitHub. Se crea, tras comprobar los hashes, en el equipo que conserve la descarga:

```bash
uv run python -c "
import csv, hashlib, pathlib, zipfile
log = pathlib.Path('data/processed/crawl_log.csv')
filas = [r for r in csv.DictReader(log.open(encoding='utf-8')) if r['status'] == 'ok']
mal = [r['doc_id'] for r in filas if not pathlib.Path(r['html_path']).is_file() or hashlib.sha256(pathlib.Path(r['html_path']).read_bytes()).hexdigest() != r['sha256']]
assert filas and not mal, f'{len(mal)} de {len(filas)} fichas faltan o cambiaron'
with zipfile.ZipFile(pathlib.Path.home() / 'html_original.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(pathlib.Path('data/raw').rglob('*.html')):
        z.write(p, p.as_posix())
    z.write(log, log.as_posix())
print('verificadas', len(filas), 'fichas')
"
```
