# Registro de revisión y uso de IA

| Módulo | Issue | PR | Revisión | Pruebas | Commit | Responsable |
|---|---|---|---|---|---|---|
| M1. Crawler | | | Pendiente (Dany) | `tests/test_crawler.py` | | José Luis |

## Uso de IA fuera de los módulos

| Qué | Herramienta | Verificación | Revisión humana |
|---|---|---|---|
| README, CI, plantillas y `AGENTS.md` | Claude | `ruff` y `pytest` en un entorno limpio | Pendiente |

### M1. Crawler: uso de IA
- **Pedido:** especificación, pruebas e implementación del crawler.
- **Herramienta:** Claude.
- **Verificado:** pruebas con un sitio simulado (fallaban antes de implementar) y `ruff`.
- **Ejecución real (José Luis, 2026-12-25, Windows):** 50 páginas, 1.000 URLs, 0 duplicados y 0 errores.
- **Comprobado sobre el sitio:** `robots.txt` responde 404, paginación relativa y última página sin «next».
- **Aceptado o rechazado, y errores detectados:** pendiente de la revisión de José Luis y Dany.

### M1. Crawler: incidencia de revisión
El [PR #3](https://github.com/DanyMolinaN/books-scraping-ri/pull/3) (Issue #2) lo integró José Luis
el 2026-12-25 sin ninguna revisión. La revisión de Dany se hace en el
[PR #4](https://github.com/DanyMolinaN/books-scraping-ri/pull/4) sobre M1 completo. M1 sigue «En
revisión» hasta que la apruebe.
