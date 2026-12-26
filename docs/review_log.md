# Registro de revisión y uso de IA

| Módulo | Issue | PR | Revisión | Pruebas | Commit | Responsable |
|---|---|---|---|---|---|---|
| M1. Crawler | #2 | #3, #4 | Aprobado por Dany (integró el #4) | `tests/test_crawler.py` | `1a03500` | José Luis |
| M2. Downloader | | #9 | Revisado por José Luis tras integrarse: cambios solicitados (#10) | `tests/test_downloader.py`: 10 pruebas | | Dany Molina |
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
- **Decisión (José Luis, 2026-12-25):** solicitar cambios; los cuatro `xfail` se corrigen en el Issue #10.
  La revisión es posterior a la integración del PR #9.
- **Correcciones (Issue #10):** propuestas por Claude; los cuatro casos pasan sin `xfail`, con mocks.

### M3. Extractor clásico: uso de IA
- **Pedido:** especificación, pruebas e implementación del extractor.
- **Herramienta:** Claude.
- **Verificado:** 8 pruebas sin red (fallaban antes de implementar), `ruff` y extracción de 5 fichas
  reales con SHA-256 coincidente: 5 extraídas, 0 fallos.
- **Aceptado o rechazado:** pendiente de la revisión de José Luis y Dany.

### M3. Extractor clásico: casos de revisión de Dany
- **Pedido:** añadir casos de revisión propios basados en la especificación y las pruebas existentes.
- **Casos añadidos:** resolución de imagen contra `final_url` sin alterar `source_url`, reutilización
  de una copia local aunque `html_path` apunte a una ubicación anterior y reseñas no numéricas vacías.
- **Verificación:** `uv run pytest tests/test_classical_scraper.py -q`: 11 aprobadas;
  `uv run pytest`: 28 aprobadas; `uv run ruff check .` y `uv run ruff format --check .`: aprobados.
- **Resultado:** Dany integró el PR #7 el 2026-12-25. No dejó comentarios, casos de prueba propios ni una
  aprobación registrada en GitHub.
