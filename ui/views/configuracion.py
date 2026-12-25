"""Configuracion view: stock threshold, appearance switch, and full catalog management."""

from __future__ import annotations

import datetime
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk

import main
from ui.components import (
    DataTable,
    ProductModal,
    SegmentedFilter,
    ToastBanner,
    make_danger_button,
    make_input,
    make_primary_button,
    make_secondary_button,
)
from ui.theme import (
    RADIUS_LG,
    SPACE_1,
    SPACE_2,
    SPACE_3,
    SPACE_4,
    SPACE_5,
    font_body_medium,
    font_meta,
    font_small,
    font_title,
    format_currency,
    format_qty,
    format_sku,
    token,
)
from ui.views import parse_float, parse_int


class ConfiguracionView(ctk.CTkFrame):
    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._catalog_filter = "all"
        self._rows_by_id: dict[str, tuple[Any, ...]] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        self._build_header()
        self._build_settings_row()

        self.toast = ToastBanner(self)
        self.toast.grid(row=2, column=0, sticky="ew", pady=(0, SPACE_3))
        self.toast.grid_remove()

        self._build_catalog_toolbar()
        self._build_catalog_table()
        self.refresh()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, SPACE_5))

        ctk.CTkLabel(
            header,
            text="Configuración",
            font=font_title(),
            text_color=token("text_primary"),
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Parámetros de alerta, apariencia y mantenimiento del catálogo",
            font=font_small(),
            text_color=token("text_secondary"),
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

    def _build_settings_row(self) -> None:
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", pady=(0, SPACE_4))
        row.grid_columnconfigure((0, 1), weight=1, uniform="cfg")

        # Card 1: Stock alert threshold
        card_umbral = ctk.CTkFrame(
            row,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        card_umbral.grid(row=0, column=0, sticky="nsew", padx=(0, SPACE_3))
        card_umbral.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card_umbral,
            text="Umbral de alerta de stock",
            font=font_body_medium(),
            text_color=token("text_primary"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=SPACE_5, pady=(SPACE_4, SPACE_1))

        ctk.CTkLabel(
            card_umbral,
            text="Porcentaje sobre el stock máximo para marcar un producto como bajo",
            font=font_meta(),
            text_color=token("text_muted"),
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=SPACE_5, pady=(0, SPACE_3))

        controls = ctk.CTkFrame(card_umbral, fg_color="transparent")
        controls.grid(row=2, column=0, sticky="ew", padx=SPACE_5, pady=(0, SPACE_4))

        self.entry_umbral = make_input(controls, placeholder="5", width=108, mono=True)
        self.entry_umbral.insert(0, f"{self.app.umbral_stock:g}")
        self.entry_umbral.pack(side="left", padx=(0, SPACE_2))
        self.entry_umbral.bind("<Return>", lambda _e: self._save_threshold())

        ctk.CTkLabel(
            controls, text="%", font=font_small(), text_color=token("text_muted")
        ).pack(side="left", padx=(0, SPACE_3))

        make_primary_button(controls, "Guardar", self._save_threshold, width=104).pack(side="left")

        # Card 2: Appearance & maintenance
        card_app = ctk.CTkFrame(
            row,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        card_app.grid(row=0, column=1, sticky="nsew")
        card_app.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card_app,
            text="Apariencia y mantenimiento",
            font=font_body_medium(),
            text_color=token("text_primary"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=SPACE_5, pady=(SPACE_4, SPACE_1))

        ctk.CTkLabel(
            card_app,
            text="Tema visual, respaldo de base de datos y reinicio de códigos",
            font=font_meta(),
            text_color=token("text_muted"),
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=SPACE_5, pady=(0, SPACE_3))

        app_controls = ctk.CTkFrame(card_app, fg_color="transparent")
        app_controls.grid(row=2, column=0, sticky="ew", padx=SPACE_5, pady=(0, SPACE_4))

        current_mode = "light" if ctk.get_appearance_mode().lower() == "light" else "dark"
        self.theme_segment = SegmentedFilter(
            app_controls,
            options=[("dark", "Oscuro"), ("light", "Claro")],
            initial=current_mode,
            on_change=self._on_theme_select,
        )
        self.theme_segment.pack(side="left", padx=(0, SPACE_2))

        make_secondary_button(
            app_controls,
            "Respaldar",
            self._backup_db,
            icon_name="download",
        ).pack(side="left", padx=(0, SPACE_2))

        make_secondary_button(
            app_controls,
            "Restaurar",
            self._restore_db,
            icon_name="restore",
        ).pack(side="left", padx=(0, SPACE_2))

        make_secondary_button(
            app_controls,
            "Reiniciar IDs",
            self._reset_ids,
        ).pack(side="left")

    def _build_catalog_toolbar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=3, column=0, sticky="ew", pady=(SPACE_1, SPACE_3))
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text="Catálogo completo",
            font=font_body_medium(),
            text_color=token("text_primary"),
        ).grid(row=0, column=0, sticky="w", padx=(0, SPACE_4))

        self.filter_control = SegmentedFilter(
            bar,
            options=[("all", "Todos"), ("active", "Activos"), ("deleted", "Eliminados")],
            initial="all",
            on_change=self._on_filter_change,
        )
        self.filter_control.grid(row=0, column=1, sticky="w")

        actions = ctk.CTkFrame(bar, fg_color="transparent")
        actions.grid(row=0, column=2, sticky="e")

        self.btn_edit = make_secondary_button(
            actions, "Editar", self._edit_selected, icon_name="edit"
        )
        self.btn_edit.pack(side="left", padx=(0, SPACE_2))

        self.btn_restore = make_secondary_button(
            actions, "Restaurar", self._restore_selected, icon_name="restore"
        )
        self.btn_restore.pack(side="left", padx=(0, SPACE_2))

        self.btn_purge = make_danger_button(
            actions, "Eliminar definitivo", self._purge_selected, icon_name="trash"
        )
        self.btn_purge.pack(side="left")

    def _build_catalog_table(self) -> None:
        columns = [
            {"id": "sku", "label": "Código", "width": 96, "anchor": "w", "stretch": False},
            {"id": "nombre", "label": "Producto", "width": 240, "anchor": "w", "stretch": True},
            {"id": "cantidad", "label": "Stock", "width": 120, "anchor": "e", "stretch": False},
            {"id": "precio", "label": "Precio", "width": 116, "anchor": "e", "stretch": False},
            {"id": "costo", "label": "Costo", "width": 116, "anchor": "e", "stretch": False},
            {"id": "estado", "label": "Estado", "width": 116, "anchor": "w", "stretch": False},
        ]
        self.table = DataTable(
            self,
            columns=columns,
            empty_title="Sin productos registrados",
            empty_subtitle="Los productos activos y eliminados se administran desde aquí",
            on_select=self._on_select,
            on_double_click=lambda _iid: self._edit_selected(),
        )
        self.table.grid(row=4, column=0, sticky="nsew")

    def apply_theme(self, mode: str) -> None:
        self.table.apply_theme(mode)
        normalized = "light" if str(mode).lower() == "light" else "dark"
        self.theme_segment.set_value(normalized, notify=False)

    def _on_theme_select(self, mode: str) -> None:
        self.app.set_theme_mode(mode)

    def _on_filter_change(self, mode: str) -> None:
        self._catalog_filter = mode
        self.refresh()

    def _on_select(self, selection: list[str]) -> None:
        if not selection:
            self.btn_edit.configure(state="disabled")
            self.btn_restore.configure(state="disabled")
            self.btn_purge.configure(state="disabled")
            return
        prod = self._rows_by_id.get(selection[0])
        is_deleted = bool(prod and prod[7] == 1)
        self.btn_edit.configure(state="disabled" if is_deleted else "normal")
        self.btn_restore.configure(state="normal" if is_deleted else "disabled")
        self.btn_purge.configure(state="normal")

    def refresh(self) -> None:
        self._rows_by_id.clear()
        rows: list[tuple[str, tuple[Any, ...], tuple[str, ...]]] = []

        for prod in main.ConsultarTodosLosProductos():
            id_real, id_vis, nombre, cantidad, precio, costo, unidad, deleted = prod[:8]
            is_deleted = deleted == 1
            if self._catalog_filter == "active" and is_deleted:
                continue
            if self._catalog_filter == "deleted" and not is_deleted:
                continue

            key = str(id_real)
            self._rows_by_id[key] = prod
            estado = "● Eliminado" if is_deleted else "● Activo"
            tags = ("deleted",) if is_deleted else ()

            rows.append(
                (
                    key,
                    (
                        format_sku(id_vis),
                        nombre,
                        f"{format_qty(cantidad)} {unidad}",
                        format_currency(precio),
                        format_currency(costo),
                        estado,
                    ),
                    tags,
                )
            )

        self.table.set_rows(rows)
        self._on_select([])

    def _save_threshold(self) -> None:
        try:
            val = parse_float(self.entry_umbral.get(), "el porcentaje mínimo")
            if val < 0 or val > 100:
                raise ValueError("El porcentaje debe estar entre 0 y 100")
            self.app.umbral_stock = val
            main.GuardarConfiguracion("umbral_stock", f"{val:g}")
            self.toast.show(f"Umbral de alerta guardado ({val:g}%)", "success")
        except ValueError as err:
            self.toast.show(str(err), "error")

    def _edit_selected(self) -> None:
        sel = self.table.selected_iids()
        if not sel:
            return
        prod = self._rows_by_id.get(sel[0])
        if not prod or prod[7] == 1:
            return
        _id_real, id_vis, nombre, cantidad, precio, costo, unidad, _deleted = prod[:8]
        stock_min_actual = prod[8] if len(prod) > 8 else 0

        def handle_edit(values: dict[str, str]) -> None:
            nuevo_id = parse_int(values["id"], "el código")
            cant_val = parse_float(values["cantidad"], "la cantidad")
            precio_val = parse_float(values["precio"], "el precio")
            costo_val = parse_float(values["costo"], "el costo")
            stock_min_val = parse_float(values.get("stock_minimo") or "0", "el stock mínimo")
            main.ActualizarProducto(
                int(id_vis),
                nuevo_id,
                values["nombre"],
                cant_val,
                precio_val,
                costo_val,
                values["unidad"],
                stock_min_val,
            )
            self.refresh()
            self.toast.show(f"Producto {format_sku(nuevo_id)} actualizado", "success")

        ProductModal(
            self.app,
            title=f"Editar {format_sku(id_vis)}",
            submit_label="Guardar cambios",
            on_submit=handle_edit,
            initial={
                "id": id_vis,
                "nombre": nombre,
                "cantidad": cantidad,
                "precio": precio,
                "costo": costo,
                "unidad": unidad,
                "stock_minimo": stock_min_actual,
            },
        )

    def _restore_selected(self) -> None:
        sel = self.table.selected_iids()
        if not sel:
            return
        prod = self._rows_by_id.get(sel[0])
        if not prod or prod[7] != 1:
            return
        id_vis, nombre = prod[1], prod[2]
        if not messagebox.askyesno(
            "Restaurar producto", f"¿Deseas restaurar '{nombre}' ({format_sku(id_vis)})?"
        ):
            return
        try:
            main.RestaurarProducto(int(id_vis))
            self.refresh()
            self.toast.show(f"Producto {format_sku(id_vis)} restaurado", "success")
        except ValueError as err:
            self.toast.show(str(err), "error")

    def _purge_selected(self) -> None:
        sel = self.table.selected_iids()
        if not sel:
            return
        prod = self._rows_by_id.get(sel[0])
        if not prod:
            return
        id_vis, nombre = prod[1], prod[2]
        if not messagebox.askyesno(
            "Eliminar definitivamente",
            f"Se eliminará '{nombre}' ({format_sku(id_vis)}) junto con su historial. "
            "Esta acción no se puede deshacer. ¿Continuar?",
        ):
            return
        try:
            main.EliminarProductoDefinitivamente(int(id_vis))
            self.refresh()
            self.toast.show(f"Producto {format_sku(id_vis)} eliminado definitivamente", "info")
        except ValueError as err:
            self.toast.show(str(err), "error")

    def _backup_db(self) -> None:
        stamp = datetime.date.today().strftime("%Y%m%d")
        filepath = filedialog.asksaveasfilename(
            title="Guardar respaldo de base de datos",
            defaultextension=".db",
            initialfile=f"respaldo_inventario_{stamp}.db",
            filetypes=[("Base de datos SQLite", "*.db")],
        )
        if not filepath:
            return
        try:
            main.CrearRespaldoDB(filepath)
            self.toast.show(f"Respaldo creado en {filepath}", "success")
        except (ValueError, OSError) as err:
            self.toast.show(str(err), "error")

    def _restore_db(self) -> None:
        filepath = filedialog.askopenfilename(
            title="Seleccionar respaldo de base de datos",
            filetypes=[("Base de datos SQLite", "*.db")],
        )
        if not filepath:
            return
        if not messagebox.askyesno(
            "Restaurar base de datos",
            "Se reemplazará la base de datos actual con el respaldo seleccionado. ¿Deseas continuar?",
        ):
            return
        try:
            main.RestaurarRespaldoDB(filepath)
            self.app.refresh_all_views()
            self.toast.show("Base de datos restaurada correctamente", "success")
        except (ValueError, OSError) as err:
            self.toast.show(str(err), "error")

    def _reset_ids(self) -> None:
        if not messagebox.askyesno(
            "Reiniciar numeración",
            "Esta acción solo es posible con el inventario completamente vacío. ¿Continuar?",
        ):
            return
        try:
            main.ReiniciarIdsProductos()
            self.toast.show("Numeración de productos reiniciada", "success")
        except ValueError as err:
            self.toast.show(str(err), "error")
