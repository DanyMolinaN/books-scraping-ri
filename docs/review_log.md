# Registro de revisión y uso de IA

| Módulo | Issue | PR | Revisión | Pruebas | Commit | Responsable |
|---|---|---|---|---|---|---|
| M1. Crawler | #2 | #3, #4 | Aprobado por Dany (integró el #4) | `tests/test_crawler.py` | `1a03500` | José Luis |
| M2. Downloader | | #9 | Integrado sin *review* de José Luis registrada | `tests/test_downloader.py`: 10 pruebas | | Dany Molina |
| M3. Extractor clásico | #6 | #7 | Integrado por Dany, sin *review* registrada | `tests/test_classical_scraper.py` | `3f16e49` | José Luis |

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
- **Resultado de la revisión:** Dany aprobó M1 e integró el PR #4 el 2026-12-25. No pidió cambios ni añadió
  casos de prueba propios, y la aprobación no quedó registrada como *review* en GitHub.

### M1. Crawler: incidencia de revisión
El [PR #3](https://github.com/DanyMolinaN/books-scraping-ri/pull/3) (Issue #2) lo integró José Luis
el 2026-12-25 sin ninguna revisión. La revisión de Dany se hizo en el
[PR #4](https://github.com/DanyMolinaN/books-scraping-ri/pull/4) sobre M1 completo, ya integrado.

## M2 Downloader

| Aspecto | Registro |
|---|---|
| Solicitud a la IA | Ejecutar las pruebas preparadas, completar la especificación M2 y marcar el estado de Dany Molina. |
| Cambios aceptados | Especificación del módulo, estado En curso, utilidades compartidas y integración del archivo de pruebas con pytest. |
| Errores detectados | Python 3.10 en lugar de 3.12, `bs4` ausente en el entorno temporal y nombre de archivo incompatible con el descubrimiento de pytest. |
| Verificación | Python 3.12, `tests/test_downloader.py` 10/10 y suite completa con mocks sin red. |
| Pendiente | Revisión humana de José Luis y ejecución real fuera de la suite de mocks. |

### M2. Downloader: casos de revisión
- **Pedido:** revisar M2 y proponer casos propios para José Luis.
- **Herramienta:** Claude.
- **Verificado:** `tests/test_downloader_revision.py` con mocks, sin red: 2 casos pasan y 4 quedan como
  `xfail`. No se ejecutó la descarga real.
- **Decisión:** pendiente de José Luis.

### M3. Extractor clásico: uso de IA
- **Pedido:** especificación, pruebas e implementación del extractor.
- **Herramienta:** Claude.
- **Verificado:** 8 pruebas sin red (fallaban antes de implementar), `ruff` y extracción de 5 fichas
  reales con SHA-256 coincidente: 5 extraídas, 0 fallos.
- **Resultado:** Dany integró el PR #7 el 2026-12-25. No dejó comentarios, casos de prueba propios ni una
  aprobación registrada en GitHub.

### M4. Extractor LLM: propuesta de especificación
- **Pedido:** preparar la especificación de M4 porque no se encontró `0001-especificacion-m4.patch`.
- **Herramienta:** Copilot.
- **Propuesta:** contrato para `books_llm.csv`, evidencia JSONL, lectura local de HTML validado y pruebas
  simuladas sin red; proveedor, modelo y enriquecimiento quedan pendientes de acuerdo entre Dany y José Luis.
- **Verificación:** revisión del README, `.env.example`, configuración de pruebas y contratos de M3.
- **Estado:** propuesta pendiente de acuerdo; no se implementó código.
