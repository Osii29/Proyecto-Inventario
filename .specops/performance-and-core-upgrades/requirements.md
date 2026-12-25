# Requirements: Performance & Core Upgrades

## Overview

Mejorar de forma medible la fluidez y el tiempo de arranque de la aplicación de escritorio en CustomTkinter, corregir vulnerabilidades estructurales de almacenamiento en `main.py` (ruta relativa de SQLite, falta de índices y llaves foráneas, carga pesada de `pandas`), persistir la configuración del usuario y añadir capacidades operativas clave (stock mínimo por producto, notas en movimientos, exportación enriquecida de inventario e informes, respaldo/restauración de base de datos y suite de pruebas unitarias).

---

## User Stories & EARS Acceptance Criteria

### Story 1: Navegación y búsqueda fluida en la interfaz
Como operador de almacén, quiero que cambiar entre vistas, buscar productos y redimensionar la ventana se sienta inmediato y sin tirones.

- [x] **R1.1 (Event-Driven)**: WHEN the user navigates between `Inventario`, `Movimientos`, `Informes`, and `Configuración`, THE SYSTEM SHALL reuse cached view instances via `grid()`/`grid_remove()` instead of destroying and recreating widgets.
- [x] **R1.2 (Ubiquitous)**: THE SYSTEM SHALL cache `CTkFont` instances by role in `ui/theme.py` so widget creation does not allocate duplicate Tcl/Tk font resources.
- [x] **R1.3 (Event-Driven)**: WHEN the user types in the search fields of `Inventario` or `Movimientos`, THE SYSTEM SHALL filter in memory over the loaded dataset with a `120ms` debounce rather than querying SQLite on every keystroke.
- [x] **R1.4 (Event-Driven)**: WHEN the window or `CashflowChart` is resized, THE SYSTEM SHALL debounce canvas redraws (`30ms`) to prevent frame drops.
- [x] **R1.5 (Ubiquitous)**: THE SYSTEM SHALL lazily import `pandas` only inside Excel export functions so application startup does not pay the `pandas` import overhead.

### Story 2: Base de datos confiable, rápida y persistente
Como usuario del ejecutable local, quiero que mis datos y preferencias se guarden siempre en la misma base de datos y sobrevivan al cierre de la aplicación.

- [x] **R2.1 (Ubiquitous)**: THE SYSTEM SHALL resolve the SQLite database path deterministically relative to the executable/project root (or an explicit override for testing) rather than relying on the current working directory.
- [x] **R2.2 (Ubiquitous)**: THE SYSTEM SHALL enable `PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL`, and create indexes on `Productos(IsDeleted)` and `Historial(Fecha, ID_Producto)`.
- [x] **R2.3 (Event-Driven)**: WHEN the user changes the appearance theme (`dark`/`light`) or stock alert threshold, THE SYSTEM SHALL persist those values in a `Configuracion` table in SQLite and restore them automatically on next launch.

### Story 3: Control operativo mejorado (stock mínimo, notas, Excel enriquecido y respaldos)
Como encargado del inventario, quiero definir un stock mínimo individual por producto, anotar referencias en cada compra/venta, exportar reportes completos a Excel y respaldar o restaurar mi base de datos.

- [x] **R3.1 (Optional Feature)**: WHERE a product has `Stock_Minimo > 0`, THE SYSTEM SHALL evaluate low-stock alerts against that product's `Stock_Minimo`; otherwise THE SYSTEM SHALL fall back to the global percentage threshold.
- [x] **R3.2 (Event-Driven)**: WHEN registering a `compra` or `venta`, THE SYSTEM SHALL accept an optional `nota` string, store it in `Historial.Nota`, and display it in the movement history table.
- [x] **R3.3 (Event-Driven)**: WHEN exporting a date-range report or the current catalog to Excel, THE SYSTEM SHALL include `ID_Visible` (`Código`), `Nombre`, `Fecha`, `Tipo_operacion`, `Cantidad`, `Monto`, and `Nota` (for reports) or full product columns including `Stock_Minimo` (for catalog export).
- [x] **R3.4 (Event-Driven)**: WHEN the user triggers a database backup or restore from `Configuración`, THE SYSTEM SHALL copy/verify the SQLite database safely using SQLite's backup API and refresh the application state.

### Story 4: Verificación automatizada
Como desarrollador, quiero una suite de pruebas unitarias rápida que valide las reglas de negocio, migraciones, persistencia de configuración, notas, stock mínimo y respaldos.

- [x] **R4.1 (Ubiquitous)**: THE SYSTEM SHALL include a `unittest` test suite under `tests/` covering CRUD, stock validation, atomic movements with notes, schema migration on legacy databases, config persistence, and backup/restore, passing with `python -m unittest discover -s tests`.
