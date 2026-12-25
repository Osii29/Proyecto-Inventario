---
name: "Project Structure"
description: "Directory layout, module responsibilities, and key entry points"
inclusion: always
---

# Project Structure

## Directory Layout

- `gui.py`: Punto de entrada de la aplicación de escritorio (`SistemaInventarioGUI`), sidebar, navegación y atajos de teclado.
- `main.py`: Lógica de negocio, validaciones, acceso a SQLite (`inventario.db`) y exportación a Excel.
- `ui/`: Paquete de interfaz modular:
  - `ui/theme.py`: Tokens de color (grafito oscuro/claro), escala de 4px, radios y helpers de fuentes/formato.
  - `ui/icons.py`: Generación y caché de iconos de línea con Pillow.
  - `ui/components.py`: Componentes reutilizables (`DataTable`, `KpiCard`, `CashflowChart`, `DatePickerDialog`, `ProductModal`, `SegmentedFilter`, `ToastBanner`).
  - `ui/views/`: Módulos de vista (`inventario.py`, `movimientos.py`, `informes.py`, `configuracion.py`).
- `gui.spec`: Configuración de PyInstaller para construir el ejecutable de Windows.
- `inventario.db`: Base de datos SQLite local.
- `README.md`: Documentación general del proyecto.

## Architectural Boundaries

- Las vistas en `ui/views/` no ejecutan SQL directo; invocan funciones del backend (`main.py`).
- `ui/components.py` debe mantenerse agnóstico al dominio de SQLite.
