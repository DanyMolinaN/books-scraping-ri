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

## Pendiente

- Inspeccionar en el navegador al menos cinco fichas de distintas categorías y documentar los
  selectores de cada atributo (ambos, con el HTML de M2).
- Comparar el HTML recibido con el DOM inspeccionado en esas fichas.

## Exploración del sitio: fichas

Observado el 2026-12-25 en 5 fichas de categorías distintas. Los selectores están en la
[especificación de M3](specifications/M3-classical.md).

- La sección «Products you recently viewed» aparece según la sesión y repite `p.price_color` y
  `p.star-rating` de otros libros.
- Las 5 descripciones terminan en `...more` y repiten su primer fragmento. M3 las conserva tal como
  vienen; hay que decidir cómo tratarlas al construir el corpus (M6).
