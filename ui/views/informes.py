"""Informes view: date filters, CashflowChart visual moment, summary card, and Excel export."""

from __future__ import annotations

from collections import defaultdict
import datetime
from tkinter import filedialog
from typing import Any

import customtkinter as ctk

import main
from ui.components import (
    CashflowChart,
    DataTable,
    DatePickerDialog,
    SegmentedFilter,
    ToastBanner,
    make_primary_button,
    make_secondary_button,
)
from ui.icons import get_icon
from ui.theme import (
    CONTROL_HEIGHT,
    RADIUS_LG,
    RADIUS_MD,
    SPACE_1,
    SPACE_2,
    SPACE_3,
    SPACE_4,
    SPACE_5,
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


class InformesView(ctk.CTkFrame):
    def __init__(self, master: Any, app: Any) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app

        today = datetime.date.today()
        self._start_date = today - datetime.timedelta(days=29)
        self._end_date = today

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        self._build_header()
        self._build_filter_bar()

        self.toast = ToastBanner(self)
        self.toast.grid(row=2, column=0, sticky="ew", pady=(0, SPACE_3))
        self.toast.grid_remove()

        self._build_analytics_band()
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
            text="Informes",
            font=font_title(),
            text_color=token("text_primary"),
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            left,
            text="Flujo operativo por periodo y exportación a Excel",
            font=font_small(),
            text_color=token("text_secondary"),
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        make_primary_button(
            header,
            text="Exportar Excel",
            icon_name="download",
            command=self._export_excel,
        ).grid(row=0, column=1, sticky="e")

    def _build_filter_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(0, SPACE_4))
        bar.grid_columnconfigure(0, weight=1)

        self.preset_control = SegmentedFilter(
            bar,
            options=[
                ("today", "Hoy"),
                ("7d", "7 días"),
                ("30d", "30 días"),
                ("month", "Este mes"),
            ],
            initial="30d",
            on_change=self._apply_preset,
        )
        self.preset_control.grid(row=0, column=0, sticky="w")

        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e")

        self.btn_start = self._date_button(right, self._start_date, self._pick_start)
        self.btn_start.pack(side="left", padx=(0, SPACE_2))

        ctk.CTkLabel(
            right, text="a", font=font_small(), text_color=token("text_muted")
        ).pack(side="left", padx=(0, SPACE_2))

        self.btn_end = self._date_button(right, self._end_date, self._pick_end)
        self.btn_end.pack(side="left", padx=(0, SPACE_3))

        make_secondary_button(right, "Consultar", self.refresh).pack(side="left")

    def _date_button(self, master: Any, date_val: datetime.date, command: Any) -> ctk.CTkButton:
        return ctk.CTkButton(
            master,
            text=date_val.strftime("%Y-%m-%d"),
            image=get_icon("calendar", 16, "text_muted"),
            compound="left",
            height=CONTROL_HEIGHT,
            width=136,
            corner_radius=RADIUS_MD,
            fg_color=token("raised"),
            hover_color=token("hover"),
            border_width=1,
            border_color=token("border"),
            text_color=token("text_primary"),
            font=font_mono(12),
            command=command,
        )

    def _build_analytics_band(self) -> None:
        band = ctk.CTkFrame(self, fg_color="transparent")
        band.grid(row=3, column=0, sticky="ew", pady=(0, SPACE_4))
        band.grid_columnconfigure(0, weight=2)
        band.grid_columnconfigure(1, weight=1)

        self.chart = CashflowChart(band)
        self.chart.grid(row=0, column=0, sticky="nsew", padx=(0, SPACE_3))

        summary = ctk.CTkFrame(
            band,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        summary.grid(row=0, column=1, sticky="nsew")
        summary.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            summary,
            text="Resumen del periodo",
            font=font_body_medium(),
            text_color=token("text_primary"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=SPACE_5, pady=(SPACE_4, SPACE_3))

        self._metric_ventas = self._metric_row(summary, 1, "Ventas", "$0.00", "accent_text")
        self._metric_compras = self._metric_row(summary, 2, "Compras", "$0.00", "text_primary")
        self._metric_balance = self._metric_row(summary, 3, "Balance neto", "$0.00", "text_primary")
        self._metric_ops = self._metric_row(
            summary, 4, "Operaciones", "0", "text_secondary", last=True
        )

    def _metric_row(
        self,
        parent: Any,
        row: int,
        label: str,
        initial: str,
        role: str,
        last: bool = False,
    ) -> ctk.CTkLabel:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(
            row=row,
            column=0,
            sticky="ew",
            padx=SPACE_5,
            pady=(0, SPACE_4 if last else SPACE_2),
        )
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame,
            text=label,
            font=font_small(),
            text_color=token("text_secondary"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        val = ctk.CTkLabel(
            frame,
            text=initial,
            font=font_mono(15, bold=True),
            text_color=token(role),
            anchor="e",
        )
        val.grid(row=0, column=1, sticky="e")

        if not last:
            sep = ctk.CTkFrame(frame, fg_color=token("border"), height=1)
            sep.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(SPACE_2, 0))
        return val

    def _build_table(self) -> None:
        columns = [
            {"id": "sku", "label": "Código", "width": 88, "anchor": "w", "stretch": False},
            {"id": "producto", "label": "Producto", "width": 200, "anchor": "w", "stretch": True},
            {"id": "fecha", "label": "Fecha", "width": 156, "anchor": "w", "stretch": False},
            {"id": "tipo", "label": "Operación", "width": 96, "anchor": "w", "stretch": False},
            {"id": "cantidad", "label": "Cantidad", "width": 96, "anchor": "e", "stretch": False},
            {"id": "monto", "label": "Monto", "width": 112, "anchor": "e", "stretch": False},
            {"id": "nota", "label": "Nota", "width": 160, "anchor": "w", "stretch": True},
        ]
        self.table = DataTable(
            self,
            columns=columns,
            empty_title="Sin movimientos en este rango",
            empty_subtitle="Amplía las fechas o registra operaciones en Movimientos",
        )
        self.table.grid(row=4, column=0, sticky="nsew")

    def apply_theme(self, mode: str) -> None:
        self.table.apply_theme(mode)
        self.chart.apply_theme(mode)

    def _apply_preset(self, preset: str) -> None:
        today = datetime.date.today()
        if preset == "today":
            self._start_date = today
            self._end_date = today
        elif preset == "7d":
            self._start_date = today - datetime.timedelta(days=6)
            self._end_date = today
        elif preset == "30d":
            self._start_date = today - datetime.timedelta(days=29)
            self._end_date = today
        elif preset == "month":
            self._start_date = today.replace(day=1)
            self._end_date = today
        self._sync_date_labels()
        self.refresh()

    def _sync_date_labels(self) -> None:
        self.btn_start.configure(text=self._start_date.strftime("%Y-%m-%d"))
        self.btn_end.configure(text=self._end_date.strftime("%Y-%m-%d"))

    def _pick_start(self) -> None:
        def on_pick(d: datetime.date) -> None:
            self._start_date = d
            self._sync_date_labels()
            self.refresh()

        DatePickerDialog(self.app, self._start_date, on_pick)

    def _pick_end(self) -> None:
        def on_pick(d: datetime.date) -> None:
            self._end_date = d
            self._sync_date_labels()
            self.refresh()

        DatePickerDialog(self.app, self._end_date, on_pick)

    def refresh(self) -> None:
        try:
            registros = main.CrearInforme(
                self._start_date.strftime("%Y-%m-%d"),
                self._end_date.strftime("%Y-%m-%d"),
            )
        except ValueError as err:
            self.toast.show(str(err), "error")
            return

        # Map internal ID_Producto -> (ID_Visible, Nombre)
        prod_map: dict[int, tuple[int, str]] = {}
        for p in main.ConsultarTodosLosProductos():
            prod_map[int(p[0])] = (int(p[1]), str(p[2]))

        total_ventas = 0.0
        total_compras = 0.0
        daily: dict[str, dict[str, float]] = defaultdict(lambda: {"ventas": 0.0, "compras": 0.0})
        rows: list[tuple[str, tuple[Any, ...], tuple[str, ...]]] = []

        for reg in reversed(registros):
            id_op, id_prod_real, fecha, tipo, cantidad, monto = reg[:6]
            nota = reg[6] if len(reg) > 6 else ""
            tipo_norm = (tipo or "").strip().lower()
            is_sale = tipo_norm == "venta"
            day_key = str(fecha)[:10]
            if is_sale:
                total_ventas += float(monto)
                daily[day_key]["ventas"] += float(monto)
            else:
                total_compras += float(monto)
                daily[day_key]["compras"] += float(monto)

            info = prod_map.get(int(id_prod_real)) if id_prod_real is not None else None
            sku_txt = format_sku(info[0]) if info else "—"
            prod_name = info[1] if info else "Producto eliminado"
            signed_qty = f"-{format_qty(cantidad)}" if is_sale else f"+{format_qty(cantidad)}"

            rows.append(
                (
                    str(id_op),
                    (
                        sku_txt,
                        prod_name,
                        fecha,
                        "Venta" if is_sale else "Compra",
                        signed_qty,
                        format_currency(float(monto)),
                        nota or "—",
                    ),
                    ("sale",) if is_sale else ("purchase",),
                )
            )

        balance = total_ventas - total_compras
        self._metric_ventas.configure(text=format_currency(total_ventas))
        self._metric_compras.configure(text=format_currency(total_compras))
        balance_role = "positive" if balance > 0 else ("negative" if balance < 0 else "text_primary")
        self._metric_balance.configure(
            text=f"{'+' if balance > 0 else ''}{format_currency(balance)}",
            text_color=token(balance_role),
        )
        self._metric_ops.configure(text=f"{len(registros):,}")

        series = [
            {
                "fecha": day,
                "label": day[5:],
                "ventas": vals["ventas"],
                "compras": vals["compras"],
            }
            for day, vals in sorted(daily.items())
        ]
        self.chart.set_data(series)
        self.table.set_rows(rows)

    def _export_excel(self) -> None:
        default_name = (
            f"informe_{self._start_date.strftime('%Y%m%d')}_{self._end_date.strftime('%Y%m%d')}.xlsx"
        )
        filepath = filedialog.asksaveasfilename(
            title="Exportar informe a Excel",
            defaultextension=".xlsx",
            initialfile=default_name,
            filetypes=[("Libro de Excel", "*.xlsx")],
        )
        if not filepath:
            return
        try:
            main.ExportarInformeExcel(
                self._start_date.strftime("%Y-%m-%d"),
                self._end_date.strftime("%Y-%m-%d"),
                filepath,
            )
            self.toast.show(f"Informe guardado en {filepath}", "success")
        except (ValueError, OSError) as err:
            self.toast.show(str(err), "error")
