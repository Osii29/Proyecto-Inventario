"""Movimientos view: purchase/sale registration with live preview and ledger history."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

import main
from ui.components import (
    DataTable,
    SegmentedFilter,
    ToastBanner,
    make_input,
    make_primary_button,
)
from ui.icons import get_icon
from ui.theme import (
    CONTROL_HEIGHT,
    RADIUS_LG,
    RADIUS_MD,
    RADIUS_SM,
    SPACE_1,
    SPACE_2,
    SPACE_3,
    SPACE_4,
    SPACE_5,
    font_body,
    font_body_medium,
    font_meta,
    font_mono,
    font_small,
    font_title,
    format_currency,
    format_qty,
    format_sku,
    token,
)
from ui.views import parse_float


class MovimientosView(ctk.CTkFrame):
    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._productos: list[tuple[Any, ...]] = []
        self._all_history: list[tuple[Any, ...]] = []
        self._selected_product: tuple[Any, ...] | None = None
        self._op_type = "compra"
        self._history_filter = "all"
        self._history_search_after_id: str | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        self._build_header()
        self._build_operation_card()

        self.toast = ToastBanner(self)
        self.toast.grid(row=2, column=0, sticky="ew", pady=(0, SPACE_3))
        self.toast.grid_remove()

        self._build_history_toolbar()
        self._build_history_table()
        self.refresh()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, SPACE_5))

        ctk.CTkLabel(
            header,
            text="Movimientos",
            font=font_title(),
            text_color=token("text_primary"),
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Registro de entradas por compra y salidas por venta",
            font=font_small(),
            text_color=token("text_secondary"),
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

    def _build_operation_card(self) -> None:
        card = ctk.CTkFrame(
            self,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        card.grid(row=1, column=0, sticky="ew", pady=(0, SPACE_4))
        card.grid_columnconfigure(1, weight=1)

        # Row 0: labels
        ctk.CTkLabel(
            card, text="Operación", font=font_meta(), text_color=token("text_muted"), anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=(SPACE_5, SPACE_3), pady=(SPACE_4, SPACE_1))
        ctk.CTkLabel(
            card, text="Producto", font=font_meta(), text_color=token("text_muted"), anchor="w"
        ).grid(row=0, column=1, sticky="w", padx=SPACE_2, pady=(SPACE_4, SPACE_1))
        ctk.CTkLabel(
            card, text="Cantidad", font=font_meta(), text_color=token("text_muted"), anchor="w"
        ).grid(row=0, column=2, sticky="w", padx=SPACE_2, pady=(SPACE_4, SPACE_1))

        # Row 1: controls
        self.op_segment = SegmentedFilter(
            card,
            options=[("compra", "Compra"), ("venta", "Venta")],
            initial="compra",
            on_change=self._on_op_change,
        )
        self.op_segment.grid(row=1, column=0, sticky="w", padx=(SPACE_5, SPACE_3))

        self.product_entry = make_input(card, placeholder="Buscar por código o nombre")
        self.product_entry.grid(row=1, column=1, sticky="ew", padx=SPACE_2)
        self.product_entry.bind("<KeyRelease>", self._on_product_search)

        self.qty_entry = make_input(card, placeholder="0", width=128, mono=True)
        self.qty_entry.grid(row=1, column=2, sticky="w", padx=SPACE_2)
        self.qty_entry.bind("<KeyRelease>", lambda _e: self._update_preview())
        self.qty_entry.bind("<Return>", lambda _e: self._submit_movement())

        make_primary_button(
            card,
            text="Registrar",
            command=self._submit_movement,
            width=128,
        ).grid(row=1, column=3, sticky="e", padx=(SPACE_2, SPACE_5))

        # Row 2: live suggestions container (hidden when empty)
        self.suggestions_frame = ctk.CTkFrame(
            card,
            fg_color=token("raised"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_MD,
        )
        self.suggestions_frame.grid(
            row=2, column=1, columnspan=2, sticky="ew", padx=SPACE_2, pady=(SPACE_2, 0)
        )
        self.suggestions_frame.grid_remove()

        # Row 3: optional note + live calculation preview
        self.note_entry = make_input(card, placeholder="Nota o referencia (opcional)")
        self.note_entry.grid(
            row=3, column=0, columnspan=4, sticky="ew", padx=SPACE_5, pady=(SPACE_3, 0)
        )
        self.note_entry.bind("<Return>", lambda _e: self._submit_movement())

        self.preview_label = ctk.CTkLabel(
            card,
            text="Selecciona un producto y escribe la cantidad para calcular el monto",
            font=font_mono(12),
            text_color=token("text_muted"),
            anchor="w",
        )
        self.preview_label.grid(
            row=4, column=0, columnspan=4, sticky="ew", padx=SPACE_5, pady=(SPACE_2, SPACE_4)
        )

    def _build_history_toolbar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=3, column=0, sticky="ew", pady=(SPACE_1, SPACE_3))
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text="Historial",
            font=font_body_medium(),
            text_color=token("text_primary"),
        ).grid(row=0, column=0, sticky="w", padx=(0, SPACE_4))

        self.history_segment = SegmentedFilter(
            bar,
            options=[("all", "Todos"), ("compra", "Compras"), ("venta", "Ventas")],
            initial="all",
            on_change=self._on_history_filter_change,
        )
        self.history_segment.grid(row=0, column=1, sticky="w")

        search_wrap = ctk.CTkFrame(
            bar,
            fg_color=token("raised"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_MD,
            height=CONTROL_HEIGHT,
            width=240,
        )
        search_wrap.grid(row=0, column=2, sticky="e")
        search_wrap.grid_propagate(False)

        ctk.CTkLabel(
            search_wrap, text="", image=get_icon("search", 16, "text_muted"), width=24
        ).pack(side="left", padx=(SPACE_2, 2))

        self.history_search = ctk.CTkEntry(
            search_wrap,
            placeholder_text="Buscar",
            fg_color="transparent",
            border_width=0,
            text_color=token("text_primary"),
            placeholder_text_color=token("text_muted"),
            font=font_small(),
        )
        self.history_search.pack(side="left", fill="both", expand=True, padx=(0, SPACE_2))
        self.history_search.bind("<KeyRelease>", self._schedule_history_filter)

    def _build_history_table(self) -> None:
        columns = [
            {"id": "sku", "label": "Código", "width": 88, "anchor": "w", "stretch": False},
            {"id": "producto", "label": "Producto", "width": 200, "anchor": "w", "stretch": True},
            {"id": "fecha", "label": "Fecha", "width": 156, "anchor": "w", "stretch": False},
            {"id": "tipo", "label": "Operación", "width": 96, "anchor": "w", "stretch": False},
            {"id": "cantidad", "label": "Cantidad", "width": 96, "anchor": "e", "stretch": False},
            {"id": "monto", "label": "Monto", "width": 112, "anchor": "e", "stretch": False},
            {"id": "nota", "label": "Nota", "width": 180, "anchor": "w", "stretch": True},
        ]
        self.table = DataTable(
            self,
            columns=columns,
            empty_title="Sin movimientos registrados",
            empty_subtitle="Registra una compra o venta en el panel superior",
        )
        self.table.grid(row=4, column=0, sticky="nsew")

    def apply_theme(self, mode: str) -> None:
        self.table.apply_theme(mode)

    def focus_search(self) -> None:
        self.product_entry.focus_set()

    def refresh(self) -> None:
        self._productos = main.ConsultarInventario()
        self._all_history = main.ConsultarHistorial()
        if self._selected_product is not None:
            sel_id = self._selected_product[0]
            match = next((p for p in self._productos if p[0] == sel_id), None)
            self._selected_product = match
        self._update_preview()
        self._render_history()

    def _schedule_history_filter(self, _event: Any = None) -> None:
        if self._history_search_after_id is not None:
            try:
                self.after_cancel(self._history_search_after_id)
            except Exception:
                pass
        self._history_search_after_id = self.after(120, self._render_history)

    def _on_op_change(self, op: str) -> None:
        self._op_type = op
        self._update_preview()

    def _on_history_filter_change(self, mode: str) -> None:
        self._history_filter = mode
        self._render_history()

    def _on_product_search(self, _event: Any = None) -> None:
        text = self.product_entry.get().strip().lower()
        self._selected_product = None
        for child in self.suggestions_frame.winfo_children():
            child.destroy()

        if not text:
            self.suggestions_frame.grid_remove()
            self._update_preview()
            return

        matches = [
            p
            for p in self._productos
            if text in str(p[0]).lower() or text in p[1].lower()
        ][:5]

        if not matches:
            self.suggestions_frame.grid_remove()
            self._update_preview()
            return

        for prod in matches:
            id_vis, nombre, cantidad, _precio, _costo, unidad = prod[:6]
            label = f"{format_sku(id_vis)}   {nombre}   ·   {format_qty(cantidad)} {unidad}"
            ctk.CTkButton(
                self.suggestions_frame,
                text=label,
                anchor="w",
                height=32,
                corner_radius=RADIUS_SM,
                fg_color="transparent",
                hover_color=token("hover"),
                text_color=token("text_primary"),
                font=font_small(),
                command=lambda p=prod: self._pick_product(p),
            ).pack(fill="x", padx=SPACE_1, pady=2)

        self.suggestions_frame.grid()
        self._update_preview()

    def _pick_product(self, prod: tuple[Any, ...]) -> None:
        self._selected_product = prod
        id_vis, nombre = prod[0], prod[1]
        self.product_entry.delete(0, "end")
        self.product_entry.insert(0, f"{format_sku(id_vis)} · {nombre}")
        self.suggestions_frame.grid_remove()
        self._update_preview()
        self.qty_entry.focus_set()

    def _update_preview(self) -> None:
        if self._selected_product is None:
            self.preview_label.configure(
                text="Selecciona un producto y escribe la cantidad para calcular el monto",
                text_color=token("text_muted"),
            )
            return

        _id, _nombre, stock, precio, costo, unidad = self._selected_product[:6]
        unit_price = precio if self._op_type == "venta" else costo
        raw_qty = self.qty_entry.get().strip().replace(",", ".")
        try:
            qty = float(raw_qty) if raw_qty else 0.0
        except ValueError:
            qty = 0.0

        if qty <= 0:
            self.preview_label.configure(
                text=(
                    f"Stock actual: {format_qty(stock)} {unidad}  ·  "
                    f"Valor unitario: {format_currency(unit_price)}"
                ),
                text_color=token("text_secondary"),
            )
            return

        new_stock = stock - qty if self._op_type == "venta" else stock + qty
        total = qty * unit_price
        if new_stock < 0:
            self.preview_label.configure(
                text=(
                    f"Stock insuficiente ({format_qty(stock)} {unidad} disponibles)  ·  "
                    f"Monto estimado: {format_currency(total)}"
                ),
                text_color=token("negative"),
            )
        else:
            self.preview_label.configure(
                text=(
                    f"Stock resultante: {format_qty(new_stock)} {unidad}  ·  "
                    f"Monto de operación: {format_currency(total)}"
                ),
                text_color=token("text_primary"),
            )

    def _submit_movement(self) -> None:
        try:
            if self._selected_product is None:
                raise ValueError("Selecciona un producto de la lista")
            id_producto = int(self._selected_product[0])
            cantidad = parse_float(self.qty_entry.get(), "la cantidad")
            nota = self.note_entry.get().strip()
            main.RegistrarMovimiento(id_producto, self._op_type, cantidad, nota=nota)
            self.qty_entry.delete(0, "end")
            self.note_entry.delete(0, "end")
            self.refresh()
            op_label = "Venta" if self._op_type == "venta" else "Compra"
            self.toast.show(
                f"{op_label} registrada para {format_sku(id_producto)}", "success"
            )
        except (ValueError, TypeError) as err:
            self.toast.show(str(err), "error")

    def _render_history(self) -> None:
        query = self.history_search.get().strip().lower()
        rows: list[tuple[str, tuple[Any, ...], tuple[str, ...]]] = []
        for mov in self._all_history:
            id_op, id_vis, nombre, fecha, tipo, cantidad, monto = mov[:7]
            nota = mov[7] if len(mov) > 7 else ""
            tipo_norm = (tipo or "").strip().lower()
            if self._history_filter != "all" and tipo_norm != self._history_filter:
                continue
            prod_name = nombre or "Producto eliminado"
            if query and (
                query not in str(id_vis or "").lower()
                and query not in prod_name.lower()
                and query not in (fecha or "").lower()
                and query not in (nota or "").lower()
            ):
                continue

            is_sale = tipo_norm == "venta"
            signed_qty = f"-{format_qty(cantidad)}" if is_sale else f"+{format_qty(cantidad)}"
            sku_txt = format_sku(id_vis) if id_vis is not None else "—"
            rows.append(
                (
                    str(id_op),
                    (
                        sku_txt,
                        prod_name,
                        fecha,
                        "Venta" if is_sale else "Compra",
                        signed_qty,
                        format_currency(monto),
                        nota or "—",
                    ),
                    ("sale",) if is_sale else ("purchase",),
                )
            )
        self.table.set_rows(rows)
