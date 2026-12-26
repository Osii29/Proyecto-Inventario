# Almacén — Sistema de Gestión de Inventario

Aplicación de escritorio local desarrollada en **Python** para el control de existencias, registro transaccional de ventas, compras y ajustes por lote, análisis operativo y exportación de informes a Excel.

Combina un backend en **SQLite** (`main.py`) y una API REST local en **FastAPI / Uvicorn** (`server.py`) servida dentro de una ventana nativa de **Edge WebView2** (`pywebview`), logrando fluidez acelerada por GPU (60 FPS) sin requerir navegador externo ni servidor remoto.

---

## Características Principales

### 1. Inventario
- **Libro contable abierto**: métricas principales (`Valor en inventario` con costo y margen promedio, `Productos activos` y `Alertas de stock`) dispuestas con divisores finos de `1px`.
- **Barra proporcional de salud del inventario**: muestra en tiempo real la proporción de artículos en estado `Normal`, `Stock bajo` y `Agotado`, con filtros interactivos al hacer clic.
- **Vista unificada**: alterna entre `Activos`, `Stock bajo` y `Papelera` (borrado lógico con `IsDeleted` y restauración o eliminación definitiva), además de filtrado por categoría, búsqueda instantánea y ordenamiento por columna.
- **Medidores lineales de stock**: barra compacta junto a cada cantidad para detectar niveles críticos de un vistazo.
- **Panel lateral de Kardex**: al seleccionar cualquier producto se abre un drawer con su detalle, margen, historial individual de movimientos y **ajuste rápido de stock** (`+` / `−` con motivo).
- **Exportación del catálogo**: genera un archivo `.xlsx` con el inventario activo, categorías y stock mínimo.

### 2. Ventas y Compras (por lote)
- **Flujo de remisión en dos columnas**: catálogo rápido clicable a la izquierda (compatible con lector de código de barras + `Enter`) y lista tipo carrito a la derecha.
- **Tres tipos de operación**: `Venta`, `Compra` y `Ajuste` (conteo físico o merma sin distorsionar ingresos ni egresos).
- **Transacciones atómicas por lote**: `RegistrarMovimientoLote` ejecuta toda la remisión dentro de una sola transacción `BEGIN IMMEDIATE` en SQLite; si un solo producto no existe o carece de stock suficiente, se revierte el lote completo.
- **Controles en vivo**: selectores `− / +`, edición directa de cantidad, validación inline de disponibilidad, nota compartida opcional y cálculo animado del total.

### 3. Historial e Informes
- **Periodos rápidos y personalizados**: `Hoy`, `7 días`, `30 días`, `Este mes` o rango de fechas libre.
- **Gráfica espejo interactiva**: curvas suaves Bézier con `Ventas` arriba del eje `0` (ámbar) y `Compras` abajo (grafito cálido), además de guía vertical y lectura exacta al pasar el cursor.
- **Analítica operativa**: resumen financiero (`Ventas`, `Compras`, `Utilidad estimada`, `Balance neto`, conteo de operaciones y ajustes), lista de **Productos con mayor venta** y lista **Por reabastecer** con cantidad sugerida.
- **Historial unificado**: tabla única filtrable por tipo (`Todos`, `Ventas`, `Compras`, `Ajustes`) y buscador por código, producto, fecha o nota.
- **Exportación enriquecida a Excel**: incluye `ID_Operacion`, `Codigo`, `Producto`, `Fecha`, `Tipo_operacion`, `Cantidad`, `Monto` y `Nota`.

### 4. Ajustes y Persistencia
- **Modal de Ajustes**: configuración de stock mínimo por defecto (en unidades), ruta activa de `inventario.db`, **respaldo y restauración segura** mediante la API nativa `sqlite3.Connection.backup()` (con verificación de integridad y esquema) y reinicio de numeración cuando el catálogo está vacío.
- **Tema Oscuro / Claro persistente**: rampa cálida de grafito (`#161513`) y papel (`#f7f4ee`) con tipografía unificada **IBM Plex Sans** (`tabular-nums`), almacenada en la tabla `Configuracion` de SQLite.
- **SQLite endurecido**: ruta determinista de `inventario.db` (compatible con ejecutable `.exe`), modo `WAL`, `PRAGMA foreign_keys = ON`, índices en columnas clave y migraciones idempotentes para bases existentes.

---

## Tecnologías

- **Lenguaje**: Python 3.14
- **Backend y API local**: `SQLite3`, `FastAPI`, `Uvicorn` (`127.0.0.1` en puerto libre)
- **Ventana nativa de escritorio**: `pywebview` (Edge WebView2, con respaldo automático a `msedge --app`)
- **Interfaz**: HTML5, CSS3 (transiciones GPU `transform`/`opacity`) y JavaScript vanilla
- **Exportación a Excel**: `pandas` (importación perezosa para arranque rápido) y `openpyxl`
- **Empaquetado**: `PyInstaller` (`gui.spec` → `dist/gui.exe`)

---

## Estructura del Proyecto

```text
├── gui.py               # Lanzador nativo: Uvicorn en hilo local + ventana Edge WebView2
├── server.py            # API REST local (FastAPI) y diálogos nativos de archivos
├── main.py              # Lógica de negocio, transacciones SQLite, migraciones, Excel y respaldos
├── web/
│   ├── index.html       # Estructura de las 3 vistas, drawer de Kardex y modales
│   ├── styles.css       # Sistema visual cálido (oscuro/claro), layout abierto y animaciones
│   └── app.js           # Estado, filtros/ordenamiento en memoria, remisión por lote y gráfica SVG
├── tests/
│   └── test_backend.py  # Pruebas unitarias y de endpoints HTTP
├── gui.spec             # Configuración de PyInstaller
├── dist/
│   └── gui.exe          # Ejecutable compilado para Windows
└── inventario.db        # Base de datos SQLite local (se genera y migra automáticamente)
```

---

## Instalación y Uso

### 1. Clonar el repositorio

```bash
git clone https://github.com/Osii29/nombre-de-tu-repo-inventario.git
cd nombre-de-tu-repo-inventario
```

### 2. Instalar dependencias

```bash
pip install pywebview fastapi uvicorn pandas openpyxl requests pyinstaller
```

*(En Windows, `pywebview` utiliza el runtime integrado Microsoft Edge WebView2.)*

### 3. Ejecutar en desarrollo

```bash
python gui.py
```

### 4. Ejecutar pruebas automatizadas

```bash
python -m unittest discover -s tests -v
```

### 5. Generar el ejecutable de Windows (`dist/gui.exe`)

```bash
python -m PyInstaller --clean --noconfirm gui.spec
```

El ejecutable resultante queda en `dist/gui.exe` e incluye los archivos de `web/` y todas las dependencias necesarias. La base de datos `inventario.db` se crea junto al ejecutable.

---

## Autor

**Osiel Carapia Ruiz**  
*Ingeniería en Computación – UNAM (FES Aragón)*  
[LinkedIn](https://www.linkedin.com/in/osielcarapiaruiz) | [GitHub](https://github.com/Osii29)
