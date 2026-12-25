"""Inventario view: KPI summary, search/filter bar, clean product table, and modals."""

from __future__ import annotations

from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk

import main
from ui.components import (
    DataTable,
    KpiCard,
    ProductModal,
    SegmentedFilter,
    ToastBanner,
    make_danger_button,
    make_input,
    make_primary_button,
    make_secondary_button,
)
from ui.icons import get_icon
from ui.theme import (
    RADIUS_MD,
    SPACE_2,
    SPACE_3,
    SPACE_4,
    SPACE_5,
    SPACE_6,
    font_meta,
    font_small,
    font_title,
    format_currency,
    format_qty,
    format_sku,
    token,
)
from ui.views import parse_float, parse_int


class InventarioView(ctk.CTkFrame):
    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._all_products: list[tuple[Any, ...]] = []
        self._products_by_id: dict[str, tuple[Any, ...]] = {}
        self._filter_mode = "all"
        self._search_after_id: str | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        self._build_header()
        self._build_kpis()
        self._build_toolbar()

        self.toast = ToastBanner(self)
        self.toast.grid(row=3, column=0, sticky="ew", pady=(0, SPACE_3))
        self.toast.grid_remove()

        self._build_table()
        self.refresh()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, SPACE_5))
        header.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            left,
            text="Inventario",
            font=font_title(),
            text_color=token("text_primary"),
            anchor="w",
        ).pack(anchor="w")

        self.subtitle_label = ctk.CTkLabel(
            left,
            text="Catálogo activo y nivel de existencias",
            font=font_small(),
            text_color=token("text_secondary"),
            anchor="w",
        )
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.grid(row=0, column=1, sticky="e")

        make_secondary_button(
            header_actions,
            text="Exportar Excel",
            icon_name="download",
            command=self.export_catalog_excel,
        ).pack(side="left", padx=(0, SPACE_2))

        make_primary_button(
            header_actions,
            text="Nuevo producto",
            icon_name="plus",
            command=self.open_create_modal,
        ).pack(side="left")

    def _build_kpis(self) -> None:
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="ew", pady=(0, SPACE_5))
        row.grid_columnconfigure((0, 1, 2), weight=1, uniform="kpi")

        self.kpi_total = KpiCard(row, "Productos activos", "0", "0 unidades en stock")
        self.kpi_total.grid(row=0, column=0, sticky="nsew", padx=(0, SPACE_3))

        self.kpi_valor = KpiCard(row, "Valor en inventario", "$0.00", "Calculado a precio de venta")
        self.kpi_valor.grid(row=0, column=1, sticky="nsew", padx=SPACE_2)

        self.kpi_alertas = KpiCard(row, "Alertas de stock", "0", "Umbral actual: 5%")
        self.kpi_alertas.grid(row=0, column=2, sticky="nsew", padx=(SPACE_3, 0))

    def _build_toolbar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", pady=(0, SPACE_3))
        bar.grid_columnconfigure(1, weight=1)

        search_wrap = ctk.CTkFrame(
            bar,
            fg_color=token("raised"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_MD,
            height=36,
        )
        search_wrap.grid(row=0, column=0, sticky="w", padx=(0, SPACE_3))
        search_wrap.grid_propagate(False)
        search_wrap.configure(width=280)

        ctk.CTkLabel(
            search_wrap,
            text="",
            image=get_icon("search", 16, "text_muted"),
            width=24,
        ).pack(side="left", padx=(SPACE_2, 2))

        self.search_entry = ctk.CTkEntry(
            search_wrap,
            placeholder_text="Buscar",
            fg_color="transparent",
            border_width=0,
            text_color=token("text_primary"),
            placeholder_text_color=token("text_muted"),
            font=font_small(),
        )
        self.search_entry.pack(side="left", fill="both", expand=True, padx=(0, SPACE_2))
        self.search_entry.bind("<KeyRelease>", self._schedule_filter)

        self.filter_control = SegmentedFilter(
            bar,
            options=[("all", "Todos"), ("low", "Stock bajo")],
            initial="all",
            on_change=self._on_filter_change,
        )
        self.filter_control.grid(row=0, column=1, sticky="w")

        actions = ctk.CTkFrame(bar, fg_color="transparent")
        actions.grid(row=0, column=2, sticky="e")

        self.btn_edit = make_secondary_button(
            actions, "Editar", self.open_edit_selected, icon_name="edit"
        )
        self.btn_edit.pack(side="left", padx=(0, SPACE_2))
        self.btn_edit.configure(state="disabled")

        self.btn_delete = make_danger_button(
            actions, "Eliminar", self.delete_selected, icon_name="trash"
        )
        self.btn_delete.pack(side="left")
        self.btn_delete.configure(state="disabled")

    def _build_table(self) -> None:
        columns = [
            {"id": "sku", "label": "Código", "width": 96, "anchor": "w", "stretch": False},
            {"id": "nombre", "label": "Producto", "width": 260, "anchor": "w", "stretch": True},
            {"id": "cantidad", "label": "Stock", "width": 120, "anchor": "e", "stretch": False},
            {"id": "precio", "label": "Precio", "width": 116, "anchor": "e", "stretch": False},
            {"id": "costo", "label": "Costo", "width": 116, "anchor": "e", "stretch": False},
            {"id": "margen", "label": "Margen", "width": 96, "anchor": "e", "stretch": False},
            {"id": "estado", "label": "Estado", "width": 116, "anchor": "w", "stretch": False},
        ]
        self.table = DataTable(
            self,
            columns=columns,
            empty_title="No hay productos para mostrar",
            empty_subtitle="Agrega tu primer producto con el botón Nuevo producto",
            on_select=self._on_row_select,
            on_double_click=lambda _iid: self.open_edit_selected(),
        )
        self.table.grid(row=4, column=0, sticky="nsew")

    def apply_theme(self, mode: str) -> None:
        self.table.apply_theme(mode)

    def focus_search(self) -> None:
        self.search_entry.focus_set()

    def _schedule_filter(self, _event: Any = None) -> None:
        if self._search_after_id is not None:
            try:
                self.after_cancel(self._search_after_id)
            except Exception:
                pass
        self._search_after_id = self.after(120, self._render_filtered)

    def _on_filter_change(self, mode: str) -> None:
        self._filter_mode = mode
        self._render_filtered()

    def _on_row_select(self, selection: list[str]) -> None:
        state = "normal" if selection else "disabled"
        self.btn_edit.configure(state=state)
        self.btn_delete.configure(state=state)

    def refresh(self) -> None:
        self._all_products = main.ConsultarInventario()
        self._products_by_id = {str(p[0]): p for p in self._all_products}
        self._render_filtered()

    def _render_filtered(self) -> None:
        productos = self._all_products
        query = self.search_entry.get().strip().lower()
        umbral = float(self.app.umbral_stock)

        stock_maximo = max((p[2] for p in productos), default=0.0)
        limite_alerta = stock_maximo * umbral / 100.0

        total_unidades = sum(p[2] for p in productos)
        valor_venta = sum(p[2] * p[3] for p in productos)
        valor_costo = sum(p[2] * p[4] for p in productos)
        bajos = 0
        agotados = 0

        rows: list[tuple[str, tuple[Any, ...], tuple[str, ...]]] = []

        for prod in productos:
            id_vis, nombre, cantidad, precio, costo, unidad, _deleted = prod[:7]
            stock_min = float(prod[7]) if len(prod) > 7 else 0.0
            is_out = cantidad <= 0
            if stock_min > 0:
                is_low = (not is_out) and cantidad <= stock_min
            else:
                is_low = (not is_out) and stock_maximo > 0 and cantidad <= limite_alerta
            if is_out:
                agotados += 1
            elif is_low:
                bajos += 1

            if query and (query not in str(id_vis).lower() and query not in nombre.lower()):
                continue
            if self._filter_mode == "low" and not (is_low or is_out):
                continue

            if precio > 0:
                margen_pct = ((precio - costo) / precio) * 100.0
                margen_txt = f"{margen_pct:+.0f}%"
            else:
                margen_txt = "—"

            if is_out:
                estado_txt = "● Agotado"
                tags = ("out",)
            elif is_low:
                estado_txt = "● Bajo"
                tags = ("low",)
            else:
                estado_txt = "● Normal"
                tags = ()

            rows.append(
                (
                    str(id_vis),
                    (
                        format_sku(id_vis),
                        nombre,
                        f"{format_qty(cantidad)} {unidad}",
                        format_currency(precio),
                        format_currency(costo),
                        margen_txt,
                        estado_txt,
                    ),
                    tags,
                )
            )

        count = len(productos)
        self.subtitle_label.configure(
            text=f"{count} {'producto activo' if count == 1 else 'productos activos'} en catálogo"
        )
        self.kpi_total.set_data(
            f"{count:,}",
            f"{format_qty(total_unidades)} unidades en existencias",
        )
        self.kpi_valor.set_data(
            format_currency(valor_venta),
            f"Costo acumulado {format_currency(valor_costo)}",
        )
        alert_total = bajos + agotados
        self.kpi_alertas.set_data(
            f"{alert_total:,}",
            f"{agotados} agotados · umbral {umbral:g}%",
            highlight_role="accent_text" if alert_total > 0 else None,
        )

        self.table.set_rows(rows)
        self._on_row_select([])

    def export_catalog_excel(self) -> None:
        filepath = filedialog.asksaveasfilename(
            title="Exportar catálogo a Excel",
            defaultextension=".xlsx",
            initialfile="catalogo_inventario.xlsx",
            filetypes=[("Libro de Excel", "*.xlsx")],
        )
        if not filepath:
            return
        try:
            main.ExportarInventarioExcel(filepath)
            self.toast.show(f"Catálogo guardado en {filepath}", "success")
        except (ValueError, OSError) as err:
            self.toast.show(str(err), "error")

    def open_create_modal(self) -> None:
        def handle_create(values: dict[str, str]) -> None:
            unidad = values["unidad"].strip()
            if not unidad:
                raise ValueError("La unidad de medida es obligatoria")
            id_vis = parse_int(values["id"], "el código")
            cantidad = parse_float(values["cantidad"], "la cantidad")
            precio = parse_float(values["precio"], "el precio")
            costo = parse_float(values["costo"], "el costo")
            stock_min = parse_float(values.get("stock_minimo") or "0", "el stock mínimo")
            main.CrearProducto(
                id_vis, values["nombre"], cantidad, precio, costo, unidad, stock_min
            )
            self.refresh()
            self.toast.show(f"Producto {format_sku(id_vis)} registrado", "success")

        ProductModal(
            self.app,
            title="Nuevo producto",
            submit_label="Guardar producto",
            on_submit=handle_create,
        )

    def open_edit_selected(self) -> None:
        sel = self.table.selected_iids()
        if not sel:
            return
        prod = self._products_by_id.get(sel[0])
        if not prod:
            return
        id_actual, nombre, cantidad, precio, costo, unidad, _deleted = prod[:7]
        stock_min_actual = prod[7] if len(prod) > 7 else 0

        def handle_edit(values: dict[str, str]) -> None:
            nuevo_id = parse_int(values["id"], "el código")
            cant_val = parse_float(values["cantidad"], "la cantidad")
            precio_val = parse_float(values["precio"], "el precio")
            costo_val = parse_float(values["costo"], "el costo")
            stock_min_val = parse_float(values.get("stock_minimo") or "0", "el stock mínimo")
            main.ActualizarProducto(
                int(id_actual),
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
            title=f"Editar {format_sku(id_actual)}",
            submit_label="Guardar cambios",
            on_submit=handle_edit,
            initial={
                "id": id_actual,
                "nombre": nombre,
                "cantidad": cantidad,
                "precio": precio,
                "costo": costo,
                "unidad": unidad,
                "stock_minimo": stock_min_actual,
            },
        )

    def delete_selected(self) -> None:
        sel = self.table.selected_iids()
        if not sel:
            return
        prod = self._products_by_id.get(sel[0])
        if not prod:
            return
        id_vis, nombre = prod[0], prod[1]
        if not messagebox.askyesno(
            "Eliminar producto",
            f"¿Deseas mover '{nombre}' ({format_sku(id_vis)}) a la papelera?",
        ):
            return
        try:
            main.EliminarProducto(int(id_vis))
            self.refresh()
            self.toast.show(f"Producto {format_sku(id_vis)} eliminado", "info")
        except ValueError as err:
            self.toast.show(str(err), "error")
