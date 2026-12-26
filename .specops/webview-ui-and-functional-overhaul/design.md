# Design: WebView2 UI & Functional Overhaul

## Architecture

```text
gui.py (Native desktop launcher: Uvicorn background thread + pywebview Edge WebView2 window)
  └── server.py (FastAPI REST API + static asset serving + native file dialogs)
        ├── main.py (SQLite business logic, migrations, Kardex, Adjustments, Categories, Excel, Backup)
        └── web/
              ├── index.html (App shell, modals, slide-over Kardex drawer)
              ├── styles.css (Unslopped graphite dark/light tokens, 4px grid, GPU transitions)
              └── app.js (State, instant client-side sorting/filtering, SVG CashflowChart, shortcuts)
```

### 1. Backend Enhancements (`main.py`)
- **Schema migrations (idempotent)**:
  - `Productos.Categoria TEXT NOT NULL DEFAULT 'General'`
  - Index `idx_productos_categoria ON Productos(Categoria)`
- **Default minimum stock in units**:
  - Persisted key `stock_minimo_defecto` (default `"5"`).
- **Movement type `ajuste`**:
  - `RegistrarMovimiento(id_producto, tipo_operacion, cantidad_operacion, nota="")`
  - For `tipo_operacion == "ajuste"`: accepts non-zero positive or negative `cantidad_operacion` (validating resulting stock >= 0), sets `Monto_operacion = 0.0` (so adjustments never distort sales/purchase financials), and logs `Tipo_operacion = 'ajuste'`.
- **New query helpers**:
  - `ConsultarKardexProducto(id_visible, limite=30)`: returns movement history for a specific SKU.
  - `ConsultarCategorias()`: returns distinct non-empty categories sorted alphabetically.
  - `ObtenerResumenInforme(fecha_inicio, fecha_fin)`: returns enriched report rows, daily series, totals (`ventas`, `compras`, `ajustes`, `utilidad_estimada`), top products by sales volume, and restock candidates.

### 2. Local REST API (`server.py`)
- Mounted on `127.0.0.1` on a free ephemeral port (never exposed to LAN).
- Endpoints:
  - `GET /api/bootstrap` — returns config (`theme`, `stock_minimo_defecto`), products (active + deleted), categories, recent history.
  - `POST /api/products`, `PUT /api/products/{id_visible}`, `DELETE /api/products/{id_visible}`, `POST /api/products/{id_visible}/restore`, `DELETE /api/products/{id_visible}/purge`
  - `GET /api/products/{id_visible}/kardex`
  - `GET /api/movements`, `POST /api/movements`
  - `GET /api/reports?start=YYYY-MM-DD&end=YYYY-MM-DD`
  - `POST /api/exports/report`, `POST /api/exports/catalog` (triggers native save dialog via `pywebview` or tkinter fallback, or downloads `.xlsx` directly)
  - `PUT /api/settings`, `POST /api/maintenance/backup`, `POST /api/maintenance/restore`, `POST /api/maintenance/reset-ids`
- Static files served from `web/` (PyInstaller-aware via `sys._MEIPASS`).

### 3. Dependency Decisions
- **`pywebview` (`6.2.1`)**: **Decision: Approved** — User explicitly selected native WebView2 + FastAPI local UI for GPU-accelerated 60 FPS desktop rendering. Uses Windows' built-in Edge WebView2 runtime; prebuilt Python 3.14 wheels verified.
- All other packages (`fastapi`, `uvicorn`, `pandas`, `openpyxl`, `sqlite3`) are already installed.
