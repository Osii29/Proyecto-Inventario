# Tasks: Performance & Core Upgrades

## Task 1: Optimize SQLite backend, schema migrations, and config persistence
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** None
- **IssueID:** None
- **Description:** Refactor `main.py` to use deterministic `DB_PATH`, WAL mode, `PRAGMA foreign_keys = ON`, SQLite indexes, lazy `pandas` import, `Configuracion` table, `Stock_Minimo` column on `Productos`, and `Nota` column on `Historial`.
- **Files to Modify:**
  - `main.py`
- **Acceptance Criteria:**
  - [x] `DB_PATH` resolves deterministically without relying on `cwd`
  - [x] `PRAGMA foreign_keys = ON`, WAL mode, and indexes are applied
  - [x] `pandas` is not imported at module top level
  - [x] `Configuracion`, `Productos.Stock_Minimo`, and `Historial.Nota` migrate safely on existing DBs

## Task 2: Add enriched Excel exports and SQLite backup/restore
- **Status:** Completed
- **Priority:** High
- **Effort:** S
- **Dependencies:** Task 1
- **IssueID:** None
- **Description:** Upgrade `ExportarInformeExcel` to include `ID_Visible`, `Nombre`, and `Nota`; add `ExportarInventarioExcel`, `CrearRespaldoDB`, and `RestaurarRespaldoDB` with integrity verification.
- **Files to Modify:**
  - `main.py`
- **Acceptance Criteria:**
  - [x] `ExportarInformeExcel` includes visible SKU, product name, and note
  - [x] `ExportarInventarioExcel` exports active inventory including `Stock_Minimo`
  - [x] `CrearRespaldoDB` and `RestaurarRespaldoDB` use SQLite backup API and validate integrity

## Task 3: Optimize UI rendering performance (font cache, view cache, debounce)
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** Task 1
- **IssueID:** None
- **Description:** Cache `CTkFont` objects in `ui/theme.py`, cache instantiated views in `gui.py` (`grid()`/`grid_remove()`), restore persisted theme & stock threshold on startup, and debounce `CashflowChart` redraws.
- **Files to Modify:**
  - `ui/theme.py`
  - `ui/components.py`
  - `gui.py`
- **Acceptance Criteria:**
  - [x] Switching views reuses existing instances without destroying widgets
  - [x] `CTkFont` instances are cached by role
  - [x] Theme and stock threshold persist across restarts
  - [x] `CashflowChart` debounces `<Configure>` redraws

## Task 4: Upgrade Inventario and Movimientos views (in-memory search, min stock, notes, catalog export)
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** Task 2, Task 3
- **IssueID:** None
- **Description:** Update `ProductModal` and `InventarioView` to support `Stock_Minimo`, in-memory debounced search (`120ms`), and catalog Excel export; update `MovimientosView` to support optional `Nota`, in-memory debounced history search, and display notes in the table.
- **Files to Modify:**
  - `ui/components.py`
  - `ui/views/inventario.py`
  - `ui/views/movimientos.py`
- **Acceptance Criteria:**
  - [x] Products can set individual `Stock_Minimo` and alerts respect it
  - [x] Search filters in memory with `120ms` debounce
  - [x] Movements accept and display optional `Nota`
  - [x] Catalog can be exported to Excel from `Inventario`

## Task 5: Upgrade Informes and Configuracion views (notes, backup/restore, persisted settings)
- **Status:** Completed
- **Priority:** Medium
- **Effort:** S
- **Dependencies:** Task 2, Task 3
- **IssueID:** None
- **Description:** Display `Nota` in `InformesView`, persist threshold/theme changes in `ConfiguracionView`, and add `Respaldar BD` / `Restaurar BD` controls with confirmation and full UI refresh.
- **Files to Modify:**
  - `ui/views/informes.py`
  - `ui/views/configuracion.py`
- **Acceptance Criteria:**
  - [x] `InformesView` shows notes in report table and uses enriched Excel export
  - [x] `ConfiguracionView` persists threshold & theme to SQLite
  - [x] Users can back up and restore `inventario.db` safely from `Configuración`

## Task 6: Add automated unittest suite and run full verification
- **Status:** Completed
- **Priority:** High
- **Effort:** M
- **Dependencies:** Task 1, Task 2, Task 3, Task 4, Task 5
- **IssueID:** None
- **Description:** Create `tests/test_backend.py` covering CRUD, min stock, movements with notes, legacy DB migration, config persistence, Excel exports, and backup/restore; run unit tests, `py_compile`, and UI smoke + navigation timing check.
- **Files to Modify:**
  - `tests/test_backend.py`
- **Acceptance Criteria:**
  - [x] `python -m unittest discover -s tests` passes with 0 failures
  - [x] `py_compile` passes across all Python files
  - [x] GUI smoke test confirms cached navigation and theme persistence
