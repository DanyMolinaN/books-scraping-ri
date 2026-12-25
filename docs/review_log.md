# Registro de revisión y uso de IA

| Módulo | Issue | PR | Revisión | Pruebas | Commit | Responsable |
|---|---|---|---|---|---|---|
| M2. Downloader | | | Pendiente de revisión de José Luis | `tests/test_downloader.py`: 10 pruebas | | Dany Molina |

## Uso de IA fuera de los módulos

| Qué | Herramienta | Verificación | Revisión humana |
|---|---|---|---|
| README, CI, plantillas y `AGENTS.md` | Claude | `ruff` y `pytest` en un entorno limpio | Pendiente |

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
