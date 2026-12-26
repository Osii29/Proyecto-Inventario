"""Local FastAPI server bridging main.py (SQLite) and the GPU-accelerated WebView UI."""

from __future__ import annotations

import datetime
from pathlib import Path
import sys
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import main


def _resolve_web_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "web"
    return Path(__file__).resolve().parent / "web"


WEB_DIR = _resolve_web_dir()

# Reference to the active pywebview window (set by gui.py) for native OS file dialogs
_active_window: Any = None


def set_active_window(window: Any) -> None:
    global _active_window
    _active_window = window


def _ask_save_file(title: str, default_name: str, file_types: tuple[str, ...]) -> str | None:
    if _active_window is not None:
        try:
            import webview

            res = _active_window.create_file_dialog(
                webview.FileDialog.SAVE,
                save_filename=default_name,
                file_types=file_types,
            )
            if isinstance(res, (list, tuple)):
                return res[0] if res else None
            return str(res) if res else None
        except Exception:
            pass

    # Fallback for headless / browser mode
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        ext = Path(default_name).suffix
        path = filedialog.asksaveasfilename(
            title=title,
            initialfile=default_name,
            defaultextension=ext,
        )
        return path or None
    finally:
        root.destroy()


def _ask_open_file(title: str, file_types: tuple[str, ...]) -> str | None:
    if _active_window is not None:
        try:
            import webview

            res = _active_window.create_file_dialog(
                webview.FileDialog.OPEN,
                allow_multiple=False,
                file_types=file_types,
            )
            if isinstance(res, (list, tuple)):
                return res[0] if res else None
            return str(res) if res else None
        except Exception:
            pass

    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        path = filedialog.askopenfilename(title=title)
        return path or None
    finally:
        root.destroy()


def _get_default_min_stock() -> float:
    raw = main.ObtenerConfiguracion("stock_minimo_defecto", "5")
    try:
        return max(0.0, float(raw if raw is not None else "5"))
    except ValueError:
        return 5.0


def _serialize_products() -> list[dict[str, Any]]:
    default_min = _get_default_min_stock()
    result: list[dict[str, Any]] = []
    for row in main.ConsultarTodosLosProductos():
        (
            id_real,
            id_vis,
            nombre,
            cantidad,
            precio,
            costo,
            unidad,
            is_deleted,
            stock_min,
            categoria,
        ) = row
        cantidad_f = float(cantidad)
        precio_f = float(precio)
        costo_f = float(costo)
        stock_min_f = float(stock_min)
        eff_min = stock_min_f if stock_min_f > 0 else default_min
        deleted_b = bool(is_deleted == 1)
        if deleted_b:
            estado = "eliminado"
        elif cantidad_f <= 0:
            estado = "agotado"
        elif cantidad_f <= eff_min:
            estado = "bajo"
        else:
            estado = "normal"

        margen = ((precio_f - costo_f) / precio_f * 100.0) if precio_f > 0 else None
        result.append(
            {
                "id_real": id_real,
                "id_visible": id_vis,
                "nombre": nombre,
                "cantidad": cantidad_f,
                "precio": precio_f,
                "costo": costo_f,
                "unidad": unidad,
                "is_deleted": deleted_b,
                "stock_minimo": stock_min_f,
                "minimo_efectivo": eff_min,
                "categoria": categoria or "General",
                "margen": round(margen, 1) if margen is not None else None,
                "estado": estado,
            }
        )
    return result


def _serialize_history(rows: list[tuple[Any, ...]]) -> list[dict[str, Any]]:
    return [
        {
            "id_operacion": r[0],
            "id_visible": r[1],
            "producto": r[2] or "Producto eliminado",
            "fecha": r[3],
            "tipo": (r[4] or "").strip().lower(),
            "cantidad": float(r[5]),
            "monto": float(r[6]),
            "nota": r[7] if len(r) > 7 else "",
        }
        for r in rows
    ]


class ProductPayload(BaseModel):
    id_visible: int
    nombre: str
    cantidad: float
    precio: float
    costo: float
    unidad: str
    stock_minimo: float = 0.0
    categoria: str = "General"


class MovementPayload(BaseModel):
    id_visible: int
    tipo: str
    cantidad: float
    nota: str = ""


class BatchItemPayload(BaseModel):
    id_visible: int
    cantidad: float


class BatchMovementPayload(BaseModel):
    tipo: str
    items: list[BatchItemPayload]
    nota: str = ""


class SettingsPayload(BaseModel):
    theme: str | None = None
    stock_minimo_defecto: float | None = None


class ReportExportPayload(BaseModel):
    start: str
    end: str


app = FastAPI(title="Almacén Local API", docs_url=None, redoc_url=None)


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/bootstrap")
def get_bootstrap() -> dict[str, Any]:
    theme = (main.ObtenerConfiguracion("theme", "dark") or "dark").lower()
    if theme not in ("dark", "light"):
        theme = "dark"
    return {
        "config": {
            "theme": theme,
            "stock_minimo_defecto": _get_default_min_stock(),
            "db_path": str(main.DB_PATH),
        },
        "products": _serialize_products(),
        "categories": main.ConsultarCategorias(),
        "history": _serialize_history(main.ConsultarHistorial()),
    }


@app.post("/api/products")
def create_product(payload: ProductPayload) -> dict[str, Any]:
    try:
        main.CrearProducto(
            payload.id_visible,
            payload.nombre,
            payload.cantidad,
            payload.precio,
            payload.costo,
            payload.unidad,
            payload.stock_minimo,
            payload.categoria,
        )
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.put("/api/products/{id_visible}")
def update_product(id_visible: int, payload: ProductPayload) -> dict[str, Any]:
    try:
        main.ActualizarProducto(
            id_visible,
            payload.id_visible,
            payload.nombre,
            payload.cantidad,
            payload.precio,
            payload.costo,
            payload.unidad,
            payload.stock_minimo,
            payload.categoria,
        )
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.delete("/api/products/{id_visible}")
def soft_delete_product(id_visible: int) -> dict[str, Any]:
    try:
        main.EliminarProducto(id_visible)
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/products/{id_visible}/restore")
def restore_product(id_visible: int) -> dict[str, Any]:
    try:
        main.RestaurarProducto(id_visible)
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.delete("/api/products/{id_visible}/purge")
def purge_product(id_visible: int) -> dict[str, Any]:
    try:
        main.EliminarProductoDefinitivamente(id_visible)
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.get("/api/products/{id_visible}/kardex")
def get_kardex(id_visible: int) -> dict[str, Any]:
    try:
        rows = main.ConsultarKardexProducto(id_visible, limite=40)
        return {"kardex": _serialize_history(rows)}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/movements")
def create_movement(payload: MovementPayload) -> dict[str, Any]:
    try:
        main.RegistrarMovimiento(
            payload.id_visible,
            payload.tipo,
            payload.cantidad,
            nota=payload.nota,
        )
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/movements/batch")
def create_batch_movement(payload: BatchMovementPayload) -> dict[str, Any]:
    try:
        items = [item.model_dump() for item in payload.items]
        result = main.RegistrarMovimientoLote(
            payload.tipo,
            items,
            nota=payload.nota,
        )
        return {"ok": True, **result}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.get("/api/reports")
def get_reports(
    start: str = Query(...),
    end: str = Query(...),
) -> dict[str, Any]:
    try:
        return main.ObtenerResumenInforme(start, end, stock_minimo_defecto=_get_default_min_stock())
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/exports/catalog")
def export_catalog() -> dict[str, Any]:
    stamp = datetime.date.today().strftime("%Y%m%d")
    path = _ask_save_file(
        "Exportar catálogo a Excel",
        f"catalogo_inventario_{stamp}.xlsx",
        ("Libro de Excel (*.xlsx)",),
    )
    if not path:
        return {"cancelled": True}
    try:
        main.ExportarInventarioExcel(path)
        return {"ok": True, "path": path}
    except (ValueError, OSError) as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/exports/report")
def export_report(payload: ReportExportPayload) -> dict[str, Any]:
    default_name = f"informe_{payload.start.replace('-', '')}_{payload.end.replace('-', '')}.xlsx"
    path = _ask_save_file(
        "Exportar informe a Excel",
        default_name,
        ("Libro de Excel (*.xlsx)",),
    )
    if not path:
        return {"cancelled": True}
    try:
        main.ExportarInformeExcel(payload.start, payload.end, path)
        return {"ok": True, "path": path}
    except (ValueError, OSError) as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.put("/api/settings")
def update_settings(payload: SettingsPayload) -> dict[str, Any]:
    if payload.theme is not None:
        theme = payload.theme.strip().lower()
        if theme not in ("dark", "light"):
            raise HTTPException(status_code=400, detail="Tema inválido")
        main.GuardarConfiguracion("theme", theme)
    if payload.stock_minimo_defecto is not None:
        if payload.stock_minimo_defecto < 0:
            raise HTTPException(status_code=400, detail="El stock mínimo no puede ser negativo")
        main.GuardarConfiguracion("stock_minimo_defecto", f"{payload.stock_minimo_defecto:g}")
    return {
        "ok": True,
        "theme": main.ObtenerConfiguracion("theme", "dark"),
        "stock_minimo_defecto": _get_default_min_stock(),
    }


@app.post("/api/maintenance/backup")
def backup_database() -> dict[str, Any]:
    stamp = datetime.date.today().strftime("%Y%m%d")
    path = _ask_save_file(
        "Guardar respaldo de base de datos",
        f"respaldo_inventario_{stamp}.db",
        ("Base de datos SQLite (*.db)",),
    )
    if not path:
        return {"cancelled": True}
    try:
        main.CrearRespaldoDB(path)
        return {"ok": True, "path": path}
    except (ValueError, OSError) as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/maintenance/restore")
def restore_database() -> dict[str, Any]:
    path = _ask_open_file(
        "Seleccionar respaldo de base de datos",
        ("Base de datos SQLite (*.db)",),
    )
    if not path:
        return {"cancelled": True}
    try:
        main.RestaurarRespaldoDB(path)
        return {"ok": True, "path": path}
    except (ValueError, OSError) as err:
        raise HTTPException(status_code=400, detail=str(err))


@app.post("/api/maintenance/reset-ids")
def reset_ids() -> dict[str, Any]:
    try:
        main.ReiniciarIdsProductos()
        return {"ok": True}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))


if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
