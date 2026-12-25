# Design: Performance & Core Upgrades

## Architecture Overview

Se mantiene la arquitectura limpia de dos capas (`main.py` como núcleo de datos/negocio y `gui.py` + `ui/` como presentación) preservando compatibilidad total con las firmas públicas existentes en `main.py` y con el empaquetado de `PyInstaller` (`gui.spec`).

### 1. Backend & SQLite (`main.py`)

- **Resolución determinista de BD**:
  - `resolver_ruta_db()`: si `sys.frozen` es True, usa `Path(sys.executable).parent / "inventario.db"`; de lo contrario, `Path(__file__).resolve().parent / "inventario.db"`.
  - Variable de módulo `DB_PATH` configurable (permite inyectar una BD temporal en `tests/` sin tocar la real).
- **Helper `_conectar()`**:
  - Abre conexión con `DB_PATH`, ejecuta `PRAGMA foreign_keys = ON` y `PRAGMA busy_timeout = 5000`.
  - En `inicializar_db()`, configura `PRAGMA journal_mode = WAL` y crea índices:
    - `idx_productos_isdeleted ON Productos(IsDeleted)`
    - `idx_historial_fecha ON Historial(Fecha)`
    - `idx_historial_producto ON Historial(ID_Producto)`
- **Migraciones seguras (idempotentes)**:
  - `Productos`: añadir columna `Stock_Minimo REAL NOT NULL DEFAULT 0` si no existe.
  - `Historial`: añadir columna `Nota TEXT NOT NULL DEFAULT ''` si no existe.
  - `Configuracion`: nueva tabla `CREATE TABLE IF NOT EXISTS Configuracion (Clave TEXT PRIMARY KEY, Valor TEXT NOT NULL)`.
- **Nuevas funciones y firmas compatibles**:
  - `CrearProducto(id_visible, nombre, cantidad, precio, costo, tipo_unidad, stock_minimo=0.0)`
  - `ActualizarProducto(id_producto, nuevo_id_producto, nombre, cantidad, precio, costo, tipo_unidad, stock_minimo=0.0)`
  - `RegistrarMovimiento(id_producto, tipo_operacion, cantidad_operacion, nota="")`
  - `ObtenerConfiguracion(clave, defecto=None)` / `GuardarConfiguracion(clave, valor)`
  - `ExportarInformeExcel(fecha_inicio, fecha_fin, nombre_archivo)` — usa `JOIN` con `Productos` para incluir `ID_Visible`, `Nombre` y `Nota`, e importa `pandas` localmente dentro de la función.
  - `ExportarInventarioExcel(nombre_archivo)` — exporta catálogo activo con `Código`, `Nombre`, `Cantidad`, `Stock_Minimo`, `Precio`, `Costo`, `Unidad`.
  - `CrearRespaldoDB(ruta_destino)` / `RestaurarRespaldoDB(ruta_origen)` — utiliza `sqlite3.Connection.backup()` y valida integridad (`PRAGMA integrity_check`) y esquema esperado antes de sobrescribir.
- **Compatibilidad de tuplas**:
  - `ConsultarInventario()` devuelve `(ID_Visible, Nombre, Cantidad, Precio, Costo, Tipo_unidad, IsDeleted, Stock_Minimo)`.
  - `ConsultarTodosLosProductos()` devuelve `(ID_Producto, ID_Visible, Nombre, Cantidad, Precio, Costo, Tipo_unidad, IsDeleted, Stock_Minimo)`.
  - `ConsultarHistorial()` devuelve `(ID_Operacion, ID_Visible, Nombre, Fecha, Tipo_operacion, Cantidad_involucrada, Monto_operacion, Nota)`.
  - `CrearInforme(fecha_inicio, fecha_fin)` devuelve `(ID_Operacion, ID_Producto, Fecha, Tipo_operacion, Cantidad_involucrada, Monto_operacion, Nota)`.

### 2. Rendimiento de la UI (`gui.py`, `ui/theme.py`, `ui/components.py`, `ui/views/*`)

- **Caché de vistas en `gui.py`**:
  - `self._views: dict[str, ctk.CTkFrame] = {}`
  - Al navegar a `key`: si ya existe en `self._views`, oculta la vista anterior con `.grid_remove()`, muestra la nueva con `.grid()` y llama `.refresh()` solo si los datos cambiaron (o un refresh ligero de datos sin reconstruir widgets).
  - Al cambiar de tema (`set_theme_mode`): persiste `"theme"` en SQLite y aplica `apply_theme(mode)` a todas las vistas cacheadas.
- **Caché de fuentes en `ui/theme.py`**:
  - `_CTK_FONT_CACHE: dict[tuple, ctk.CTkFont]` para evitar crear cientos de fuentes Tcl/Tk.
- **Debounce y filtrado en memoria**:
  - En `InventarioView` y `MovimientosView`: separar `refresh()` (carga de SQLite a memoria) de `_render_filtered()` (filtra en memoria y actualiza el `Treeview`), disparando `_render_filtered()` con `after(120, ...)` en `<KeyRelease>`.
  - En `CashflowChart`: debounce de `30ms` en `<Configure>`.

### 3. Dependency Decisions

- **Net-new third-party dependencies**: Ninguna. Todo se implementa con la biblioteca estándar de Python (`sqlite3`, `pathlib`, `sys`, `unittest`, `tempfile`) y paquetes ya instalados (`customtkinter`, `pillow`, `pandas`, `openpyxl`).
