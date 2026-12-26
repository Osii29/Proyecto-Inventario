# Requirements: WebView2 UI & Functional Overhaul

## Overview

Reemplazar la capa de presentación basada en CustomTkinter (limitada a renderizado CPU por software) por una aplicación de escritorio nativa acelerada por GPU con **WebView2 (`pywebview`) + FastAPI local** conectada directamente a `main.py` y `inventario.db`, aplicando `/unslop` con total fidelidad visual y ejecutando el reacomodo funcional completo del sistema de inventario.

---

## User Stories & EARS Acceptance Criteria

### Story 1: Ventana de escritorio fluida a 60 FPS
Como operador, quiero que la aplicación abra como una ventana nativa de escritorio con transiciones fluidas, scroll suave, redimensionado instantáneo y cambio de tema sin parpadeos.

- [x] **R1.1 (Ubiquitous)**: THE SYSTEM SHALL serve the local SPA over `127.0.0.1` via FastAPI/Uvicorn and open it inside a native `pywebview` (Edge WebView2) desktop window (with automatic Edge `--app` fallback).
- [x] **R1.2 (Event-Driven)**: WHEN the user switches between `Inventario`, `Movimientos`, `Informes`, and `Configuración`, or toggles Dark/Light theme, THE SYSTEM SHALL transition smoothly via CSS (`cubic-bezier(0.22, 1, 0.36, 1)`) in under 16 ms without layout stutter.
- [x] **R1.3 (Ubiquitous)**: THE SYSTEM SHALL follow `/unslop` tokens: 4px spacing scale, graphite dark/light ramps, warm amber accent, tabular monospace figures, crisp SVG Lucide line icons (zero emojis), and `#0042` SKU signature.

### Story 2: Reacomodo de Inventario con Papelera, Categorías, Ordenamiento y Drawer de Kardex
Como encargado del almacén, quiero gestionar activos, stock bajo y papelera desde una sola pantalla de Inventario, filtrar por categoría, ordenar columnas y consultar el Kardex o registrar movimientos rápidos desde un panel lateral.

- [x] **R2.1 (Ubiquitous)**: THE SYSTEM SHALL unify active, low-stock, and soft-deleted (`Papelera`) products inside `Inventario` and remove the duplicated catalog table from `Configuración`.
- [x] **R2.2 (Event-Driven)**: WHEN creating or editing a product, THE SYSTEM SHALL allow assigning a `Categoria` (default `"General"`) and `Stock_Minimo` in units, and allow filtering the inventory table by category.
- [x] **R2.3 (Event-Driven)**: WHEN the user clicks any sortable column header (`Código`, `Producto`, `Categoría`, `Stock`, `Precio`, `Costo`, `Margen`), THE SYSTEM SHALL sort the table ascending/descending in memory.
- [x] **R2.4 (Event-Driven)**: WHEN the user selects a product row in `Inventario`, THE SYSTEM SHALL open a slide-over Kardex drawer displaying product details, margin, recent movement history for that SKU, and inline quick actions (`Compra`, `Venta`, `Ajuste`, `Editar`, `Eliminar`/`Restaurar`).

### Story 3: Movimientos con tipo Ajuste, Informes de utilidad y Configuración limpia
Como administrador, quiero registrar ajustes de inventario sin distorsionar las ventas, ver utilidad bruta estimada y alertas de reposición en Informes, y administrar categorías, stock mínimo por defecto y respaldos en Configuración.

- [x] **R3.1 (Event-Driven)**: WHEN registering a movement, THE SYSTEM SHALL support `compra`, `venta`, and `ajuste` (positive or negative delta with optional note), updating stock atomically without counting `ajuste` as sales revenue or purchase spend.
- [x] **R3.2 (Ubiquitous)**: THE SYSTEM SHALL evaluate low-stock alerts against each product's `Stock_Minimo` when `> 0`, falling back to a configurable global default minimum in units (`stock_minimo_defecto`, default `5`).
- [x] **R3.3 (Event-Driven)**: WHEN viewing `Informes`, THE SYSTEM SHALL display a crisp interactive SVG Ventas vs. Compras chart, estimated gross profit (`ingresos - costo estimado`), top-moving products, restock alerts, and enriched Excel export.
- [x] **R3.4 (Event-Driven)**: WHEN using `Configuración`, THE SYSTEM SHALL allow updating default min stock (units), appearance theme, database backup/restore via native file dialogs, and catalog ID reset.
