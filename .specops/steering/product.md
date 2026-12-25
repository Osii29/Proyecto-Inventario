---
name: "Product Context"
description: "What this project builds, for whom, and how it's positioned"
inclusion: always
---

# Product Context

## Product Overview

Aplicación de escritorio local en Python para la gestión de inventario, registro transaccional de compras y ventas, alertas de stock crítico y generación de informes en Excel para pequeños comercios y almacenes.

## Target Users

- Dueños y operadores de pequeños negocios o bodegas que gestionan su catálogo y existencias de forma local (Windows, ejecutable `.exe` sin servidor externo).

## Core Capabilities

- **Inventario**: CRUD de productos con código visible (`ID_Visible`), stock, precio de venta, costo de compra, unidad de medida y borrado lógico (`IsDeleted`).
- **Movimientos**: Registro atómico (`BEGIN IMMEDIATE`) de entradas por compra y salidas por venta con historial y cálculo automático de montos.
- **Informes**: Consulta por rango de fechas, visualización de flujo de compras vs. ventas y exportación a `.xlsx`.
- **Configuración**: Umbral de alerta de stock, alternancia de tema oscuro/claro, restauración y eliminación definitiva de productos.

## Design Direction

- Carácter: preciso, sereno, operativo (rampa grafito neutra con acento ámbar, sin emojis, códigos monoespaciados `#0042` y cifras tabulares).
