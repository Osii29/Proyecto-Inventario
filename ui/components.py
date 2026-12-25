"""Reusable unslopped UI components for the inventory desktop application."""

from __future__ import annotations

import calendar
import datetime
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

import customtkinter as ctk

from ui.icons import get_icon
from ui.theme import (
    CONTROL_HEIGHT,
    PALETTES,
    RADIUS_LG,
    RADIUS_MD,
    RADIUS_SM,
    SPACE_1,
    SPACE_2,
    SPACE_3,
    SPACE_4,
    SPACE_5,
    SPACE_6,
    color_for,
    font_body,
    font_body_medium,
    font_kpi,
    font_meta,
    font_mono,
    font_section,
    font_small,
    format_currency,
    mono_family,
    token,
    ui_family,
)

MESES_ES = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)

UNIDADES = ["pz", "kg", "g", "l", "ml", "m", "cm"]


def make_primary_button(
    master: Any,
    text: str,
    command: Callable[[], None],
    icon_name: str | None = None,
    width: int = 0,
    height: int = CONTROL_HEIGHT,
) -> ctk.CTkButton:
    icon = (
        get_icon(
            icon_name,
            size=16,
            light_color=PALETTES["light"]["btn_primary_text"],
            dark_color=PALETTES["dark"]["btn_primary_text"],
        )
        if icon_name
        else None
    )
    kwargs: dict[str, Any] = dict(
        text=text,
        command=command,
        height=height,
        corner_radius=RADIUS_MD,
        fg_color=token("btn_primary_bg"),
        hover_color=token("btn_primary_hover"),
        text_color=token("btn_primary_text"),
        font=font_body_medium(),
        image=icon,
        compound="left",
    )
    if width > 0:
        kwargs["width"] = width
    return ctk.CTkButton(master, **kwargs)


def make_secondary_button(
    master: Any,
    text: str,
    command: Callable[[], None],
    icon_name: str | None = None,
    width: int = 0,
    height: int = CONTROL_HEIGHT,
) -> ctk.CTkButton:
    icon = get_icon(icon_name, size=16, role="text_secondary") if icon_name else None
    kwargs: dict[str, Any] = dict(
        text=text,
        command=command,
        height=height,
        corner_radius=RADIUS_MD,
        fg_color=token("raised"),
        hover_color=token("hover"),
        border_width=1,
        border_color=token("border"),
        text_color=token("text_primary"),
        font=font_small(),
        image=icon,
        compound="left",
    )
    if width > 0:
        kwargs["width"] = width
    return ctk.CTkButton(master, **kwargs)


def make_danger_button(
    master: Any,
    text: str,
    command: Callable[[], None],
    icon_name: str | None = None,
    width: int = 0,
    height: int = CONTROL_HEIGHT,
) -> ctk.CTkButton:
    icon = get_icon(icon_name, size=16, role="negative") if icon_name else None
    kwargs: dict[str, Any] = dict(
        text=text,
        command=command,
        height=height,
        corner_radius=RADIUS_MD,
        fg_color=token("negative_soft"),
        hover_color=token("hover"),
        border_width=1,
        border_color=token("border"),
        text_color=token("negative"),
        font=font_small(),
        image=icon,
        compound="left",
    )
    if width > 0:
        kwargs["width"] = width
    return ctk.CTkButton(master, **kwargs)


def make_input(
    master: Any,
    placeholder: str = "",
    width: int = 0,
    height: int = CONTROL_HEIGHT,
    mono: bool = False,
) -> ctk.CTkEntry:
    kwargs: dict[str, Any] = dict(
        placeholder_text=placeholder,
        height=height,
        corner_radius=RADIUS_MD,
        fg_color=token("raised"),
        border_width=1,
        border_color=token("border"),
        text_color=token("text_primary"),
        placeholder_text_color=token("text_muted"),
        font=font_mono(13) if mono else font_body(),
    )
    if width > 0:
        kwargs["width"] = width
    return ctk.CTkEntry(master, **kwargs)


class KpiCard(ctk.CTkFrame):
    """Quiet stat card: label, tabular figure, and one context line."""

    def __init__(
        self,
        master: Any,
        label: str,
        value: str = "0",
        subtitle: str = "",
        accent_value: bool = False,
    ) -> None:
        super().__init__(
            master,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        self.grid_columnconfigure(0, weight=1)

        self._label = ctk.CTkLabel(
            self,
            text=label,
            font=font_meta(),
            text_color=token("text_muted"),
            anchor="w",
        )
        self._label.grid(row=0, column=0, sticky="ew", padx=SPACE_5, pady=(SPACE_4, SPACE_2))

        self._value = ctk.CTkLabel(
            self,
            text=value,
            font=font_kpi(),
            text_color=token("accent_text") if accent_value else token("text_primary"),
            anchor="w",
        )
        self._value.grid(row=1, column=0, sticky="ew", padx=SPACE_5, pady=(0, SPACE_1))

        self._subtitle = ctk.CTkLabel(
            self,
            text=subtitle,
            font=font_meta(),
            text_color=token("text_secondary"),
            anchor="w",
        )
        self._subtitle.grid(row=2, column=0, sticky="ew", padx=SPACE_5, pady=(0, SPACE_4))

    def set_data(self, value: str, subtitle: str, highlight_role: str | None = None) -> None:
        self._value.configure(
            text=value,
            text_color=token(highlight_role) if highlight_role else token("text_primary"),
        )
        self._subtitle.configure(text=subtitle)


class ToastBanner(ctk.CTkFrame):
    """Quiet inline feedback bar that auto-hides."""

    def __init__(self, master: Any) -> None:
        super().__init__(
            master,
            fg_color=token("raised"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_MD,
            height=36,
        )
        self._after_id: str | None = None
        self.grid_columnconfigure(0, weight=1)
        self._label = ctk.CTkLabel(
            self,
            text="",
            font=font_small(),
            text_color=token("text_primary"),
            anchor="w",
        )
        self._label.grid(row=0, column=0, sticky="ew", padx=SPACE_3, pady=SPACE_2)

    def show(self, message: str, kind: str = "info", duration_ms: int = 4200) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

        if kind == "success":
            bg, fg = token("positive_soft"), token("positive")
        elif kind == "error":
            bg, fg = token("negative_soft"), token("negative")
        else:
            bg, fg = token("raised"), token("text_primary")

        self.configure(fg_color=bg, border_color=token("border"))
        self._label.configure(text=message, text_color=fg)
        self.grid()
        if duration_ms > 0:
            self._after_id = self.after(duration_ms, self.hide)

    def hide(self) -> None:
        self._after_id = None
        self.grid_remove()


class SegmentedFilter(ctk.CTkFrame):
    """Quiet pill-free segmented control on a 4px grid."""

    def __init__(
        self,
        master: Any,
        options: list[tuple[str, str]],
        initial: str,
        on_change: Callable[[str], None],
    ) -> None:
        super().__init__(
            master,
            fg_color=token("raised"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_MD,
        )
        self._value = initial
        self._on_change = on_change
        self._buttons: dict[str, ctk.CTkButton] = {}

        for idx, (key, label) in enumerate(options):
            btn = ctk.CTkButton(
                self,
                text=label,
                height=28,
                width=0,
                corner_radius=RADIUS_SM,
                font=font_small(),
                command=lambda k=key: self.set_value(k),
            )
            btn.grid(row=0, column=idx, padx=3, pady=3)
            self._buttons[key] = btn

        self._render_states()

    @property
    def value(self) -> str:
        return self._value

    def set_value(self, key: str, notify: bool = True) -> None:
        if key == self._value or key not in self._buttons:
            return
        self._value = key
        self._render_states()
        if notify:
            self._on_change(key)

    def _render_states(self) -> None:
        for key, btn in self._buttons.items():
            active = key == self._value
            btn.configure(
                fg_color=token("card") if active else "transparent",
                hover_color=token("card") if active else token("hover"),
                text_color=token("text_primary") if active else token("text_muted"),
            )


class DataTable(ctk.CTkFrame):
    """Theme-synchronized Treeview wrapper with proper alignments and empty state."""

    _style_counter = 0

    def __init__(
        self,
        master: Any,
        columns: list[dict[str, Any]],
        empty_title: str = "Sin registros",
        empty_subtitle: str = "Los elementos aparecerán aquí cuando los agregues",
        on_select: Callable[[list[str]], None] | None = None,
        on_double_click: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(
            master,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        DataTable._style_counter += 1
        self._style_name = f"Unslop{DataTable._style_counter}.Treeview"
        self._columns = columns
        self._on_select = on_select
        self._on_double_click = on_double_click

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        col_ids = [c["id"] for c in columns]
        self.tree = ttk.Treeview(
            self,
            columns=col_ids,
            show="headings",
            style=self._style_name,
            selectmode="browse",
        )
        for col in columns:
            anchor = col.get("anchor", "w")
            self.tree.heading(col["id"], text=col["label"], anchor=anchor)
            self.tree.column(
                col["id"],
                width=col.get("width", 120),
                minwidth=col.get("minwidth", 60),
                anchor=anchor,
                stretch=col.get("stretch", True),
            )

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(SPACE_2, 0), pady=SPACE_2)

        self.scrollbar = ctk.CTkScrollbar(
            self,
            orientation="vertical",
            command=self.tree.yview,
            fg_color="transparent",
            button_color=token("border_strong"),
            button_hover_color=token("text_muted"),
            width=12,
        )
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=(SPACE_1, SPACE_2), pady=SPACE_2)
        self.tree.configure(yscrollcommand=self.scrollbar.set)

        self._empty_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._empty_title = ctk.CTkLabel(
            self._empty_frame,
            text=empty_title,
            font=font_body_medium(),
            text_color=token("text_secondary"),
        )
        self._empty_title.pack(pady=(0, SPACE_1))
        self._empty_subtitle = ctk.CTkLabel(
            self._empty_frame,
            text=empty_subtitle,
            font=font_small(),
            text_color=token("text_muted"),
        )
        self._empty_subtitle.pack()

        if on_select:
            self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        if on_double_click:
            self.tree.bind("<Double-1>", self._handle_double_click)

        self.apply_theme(ctk.get_appearance_mode())

    def apply_theme(self, mode: str) -> None:
        bg = color_for(mode, "card")
        fg = color_for(mode, "text_primary")
        muted = color_for(mode, "text_muted")
        border = color_for(mode, "border")
        select_bg = color_for(mode, "table_select")
        alt_bg = color_for(mode, "table_alt")
        positive = color_for(mode, "positive")
        negative = color_for(mode, "negative")
        warning = color_for(mode, "warning")

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(
            self._style_name,
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=(ui_family(), 10),
        )
        style.map(
            self._style_name,
            background=[("selected", select_bg)],
            foreground=[("selected", fg)],
        )
        style.configure(
            f"{self._style_name}.Heading",
            background=alt_bg,
            foreground=muted,
            borderwidth=0,
            relief="flat",
            padding=(10, 9),
            font=(ui_family(), 9),
        )
        style.map(
            f"{self._style_name}.Heading",
            background=[("active", select_bg)],
            foreground=[("active", fg)],
        )
        style.layout(
            self._style_name,
            [("Treeview.treearea", {"sticky": "nswe"})],
        )

        self.tree.tag_configure("even", background=bg)
        self.tree.tag_configure("odd", background=alt_bg)
        self.tree.tag_configure("low", foreground=warning)
        self.tree.tag_configure("out", foreground=negative)
        self.tree.tag_configure("deleted", foreground=muted)
        self.tree.tag_configure("sale", foreground=positive)
        self.tree.tag_configure("purchase", foreground=fg)

    def set_rows(self, rows: list[tuple[str, tuple[Any, ...], tuple[str, ...]]]) -> None:
        self.tree.delete(*self.tree.get_children())
        if not rows:
            self._empty_frame.place(relx=0.5, rely=0.54, anchor="center")
            return
        self._empty_frame.place_forget()
        for idx, (iid, values, extra_tags) in enumerate(rows):
            stripe = "even" if idx % 2 == 0 else "odd"
            self.tree.insert("", "end", iid=iid, values=values, tags=(stripe, *extra_tags))

    def selected_iids(self) -> list[str]:
        return list(self.tree.selection())

    def get_values(self, iid: str) -> tuple[Any, ...]:
        return self.tree.item(iid, "values")

    def _handle_select(self, _event: Any) -> None:
        if self._on_select:
            self._on_select(self.selected_iids())

    def _handle_double_click(self, _event: Any) -> None:
        sel = self.selected_iids()
        if sel and self._on_double_click:
            self._on_double_click(sel[0])


class CashflowChart(ctk.CTkFrame):
    """Primary visual moment: grouped bar chart of Ventas (accent) vs Compras (neutral)."""

    def __init__(self, master: Any) -> None:
        super().__init__(
            master,
            fg_color=token("card"),
            border_width=1,
            border_color=token("border"),
            corner_radius=RADIUS_LG,
        )
        self._series: list[dict[str, Any]] = []
        self._bar_hitboxes: list[tuple[float, float, float, float, dict[str, Any]]] = []
        self._mode = ctk.get_appearance_mode()
        self._redraw_after_id: str | None = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=SPACE_5, pady=(SPACE_4, SPACE_2))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Flujo por fecha",
            font=font_body_medium(),
            text_color=token("text_primary"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._hover_label = ctk.CTkLabel(
            header,
            text="Ventas en ámbar · Compras en grafito",
            font=font_mono(11),
            text_color=token("text_muted"),
            anchor="e",
        )
        self._hover_label.grid(row=0, column=1, sticky="e")

        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, height=220)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=SPACE_4, pady=(0, SPACE_4))
        self.canvas.bind("<Configure>", self._schedule_redraw)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)
        self.apply_theme(self._mode)

    def _schedule_redraw(self, _event: Any = None) -> None:
        if self._redraw_after_id is not None:
            try:
                self.after_cancel(self._redraw_after_id)
            except Exception:
                pass
        self._redraw_after_id = self.after(30, self.redraw)

    def apply_theme(self, mode: str) -> None:
        self._mode = mode
        self.canvas.configure(bg=color_for(mode, "card"))
        self.redraw()

    def set_data(self, series: list[dict[str, Any]]) -> None:
        self._series = series
        self.redraw()

    def redraw(self) -> None:
        c = self.canvas
        c.delete("all")
        self._bar_hitboxes.clear()

        w = c.winfo_width()
        h = c.winfo_height()
        if w < 80 or h < 80:
            return

        mode = self._mode
        grid_col = color_for(mode, "chart_grid")
        muted = color_for(mode, "text_muted")
        accent = color_for(mode, "accent")
        neutral_bar = color_for(mode, "chart_secondary")

        if not self._series:
            c.create_text(
                w / 2,
                h / 2,
                text="Consulta un rango con movimientos para ver el flujo",
                fill=muted,
                font=(ui_family(), 10),
            )
            return

        pad_l, pad_r, pad_t, pad_b = 64, 16, 16, 28
        plot_w = max(1, w - pad_l - pad_r)
        plot_h = max(1, h - pad_t - pad_b)

        max_val = max(
            (max(item["ventas"], item["compras"]) for item in self._series),
            default=0.0,
        )
        if max_val <= 0:
            max_val = 100.0

        # Horizontal grid (4 steps)
        steps = 4
        for i in range(steps + 1):
            frac = i / steps
            y = pad_t + plot_h * (1 - frac)
            c.create_line(pad_l, y, w - pad_r, y, fill=grid_col, width=1)
            val = max_val * frac
            label = f"${val:,.0f}" if val >= 10 else f"${val:,.2f}"
            c.create_text(
                pad_l - 8,
                y,
                text=label,
                fill=muted,
                anchor="e",
                font=(mono_family(), 8),
            )

        n = len(self._series)
        group_w = plot_w / max(n, 1)
        bar_w = max(6, min(22, (group_w - 14) / 2))
        gap = 4

        label_step = max(1, n // 7)

        for idx, item in enumerate(self._series):
            cx = pad_l + group_w * (idx + 0.5)
            ventas_h = (item["ventas"] / max_val) * plot_h
            compras_h = (item["compras"] / max_val) * plot_h

            x1_c = cx - gap / 2 - bar_w
            x2_c = cx - gap / 2
            y_base = pad_t + plot_h
            if compras_h > 0:
                c.create_rectangle(
                    x1_c, y_base - compras_h, x2_c, y_base, fill=neutral_bar, outline=""
                )

            x1_v = cx + gap / 2
            x2_v = cx + gap / 2 + bar_w
            if ventas_h > 0:
                c.create_rectangle(
                    x1_v, y_base - ventas_h, x2_v, y_base, fill=accent, outline=""
                )

            self._bar_hitboxes.append((cx - group_w / 2, pad_t, cx + group_w / 2, y_base, item))

            if idx % label_step == 0 or idx == n - 1:
                c.create_text(
                    cx,
                    y_base + 14,
                    text=item["label"],
                    fill=muted,
                    font=(mono_family(), 8),
                )

    def _on_motion(self, event: Any) -> None:
        for x1, y1, x2, y2, item in self._bar_hitboxes:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self._hover_label.configure(
                    text=(
                        f"{item['fecha']}  ·  Ventas {format_currency(item['ventas'])}"
                        f"  ·  Compras {format_currency(item['compras'])}"
                    ),
                    text_color=token("text_primary"),
                )
                return
        self._on_leave(None)

    def _on_leave(self, _event: Any) -> None:
        self._hover_label.configure(
            text="Ventas en ámbar · Compras en grafito",
            text_color=token("text_muted"),
        )


class DatePickerDialog(ctk.CTkToplevel):
    """Clean, on-grid modal calendar picker."""

    def __init__(
        self,
        master: Any,
        initial_date: datetime.date,
        on_select: Callable[[datetime.date], None],
    ) -> None:
        super().__init__(master)
        self.title("Seleccionar fecha")
        self.geometry("312x324")
        self.resizable(False, False)
        self.configure(fg_color=token("card"))
        self.transient(master)
        self.grab_set()
        self.bind("<Escape>", lambda _e: self.destroy())

        self._on_select = on_select
        self._selected = initial_date
        self._month_start = initial_date.replace(day=1)

        self._render()
        self._center_on_parent(master)

    def _center_on_parent(self, parent: Any) -> None:
        self.update_idletasks()
        px = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(40, px)}+{max(40, py)}")

    def _render(self) -> None:
        for child in self.winfo_children():
            child.destroy()

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACE_4, pady=(SPACE_4, SPACE_3))
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            header,
            text="",
            image=get_icon("chevron-left", 16, "text_secondary"),
            width=32,
            height=32,
            corner_radius=RADIUS_SM,
            fg_color=token("raised"),
            hover_color=token("hover"),
            command=self._prev_month,
        ).grid(row=0, column=0)

        month_title = f"{MESES_ES[self._month_start.month - 1]} {self._month_start.year}"
        ctk.CTkLabel(
            header,
            text=month_title,
            font=font_body_medium(),
            text_color=token("text_primary"),
        ).grid(row=0, column=1)

        ctk.CTkButton(
            header,
            text="",
            image=get_icon("chevron-right", 16, "text_secondary"),
            width=32,
            height=32,
            corner_radius=RADIUS_SM,
            fg_color=token("raised"),
            hover_color=token("hover"),
            command=self._next_month,
        ).grid(row=0, column=2)

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=SPACE_4, pady=(0, SPACE_4))

        for col, day_name in enumerate(("Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do")):
            grid.grid_columnconfigure(col, weight=1)
            ctk.CTkLabel(
                grid,
                text=day_name,
                font=font_meta(),
                text_color=token("text_muted"),
                width=36,
            ).grid(row=0, column=col, pady=(0, SPACE_2))

        today = datetime.date.today()
        weeks = calendar.monthcalendar(self._month_start.year, self._month_start.month)
        for r_idx, week in enumerate(weeks, start=1):
            for c_idx, day in enumerate(week):
                if day == 0:
                    continue
                date_val = self._month_start.replace(day=day)
                is_selected = date_val == self._selected
                is_today = date_val == today
                fg = token("btn_primary_bg") if is_selected else (
                    token("raised") if is_today else "transparent"
                )
                txt = token("btn_primary_text") if is_selected else token("text_primary")
                ctk.CTkButton(
                    grid,
                    text=str(day),
                    width=36,
                    height=32,
                    corner_radius=RADIUS_SM,
                    fg_color=fg,
                    hover_color=token("btn_primary_hover") if is_selected else token("hover"),
                    text_color=txt,
                    font=font_mono(12, bold=is_selected),
                    command=lambda d=date_val: self._pick(d),
                ).grid(row=r_idx, column=c_idx, padx=2, pady=2)

    def _pick(self, date_val: datetime.date) -> None:
        self._on_select(date_val)
        self.destroy()

    def _prev_month(self) -> None:
        if self._month_start.month == 1:
            self._month_start = self._month_start.replace(year=self._month_start.year - 1, month=12)
        else:
            self._month_start = self._month_start.replace(month=self._month_start.month - 1)
        self._render()

    def _next_month(self) -> None:
        if self._month_start.month == 12:
            self._month_start = self._month_start.replace(year=self._month_start.year + 1, month=1)
        else:
            self._month_start = self._month_start.replace(month=self._month_start.month + 1)
        self._render()


class ProductModal(ctk.CTkToplevel):
    """Modal dialog to create or edit a product cleanly without crowding the main table."""

    def __init__(
        self,
        master: Any,
        title: str,
        submit_label: str,
        on_submit: Callable[[dict[str, str]], None],
        initial: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(master)
        self.title(title)
        self.geometry("460x440")
        self.resizable(False, False)
        self.configure(fg_color=token("card"))
        self.transient(master)
        self.grab_set()

        self._on_submit = on_submit
        data = initial or {}

        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=SPACE_6, pady=(SPACE_5, SPACE_4))
        ctk.CTkLabel(
            header,
            text=title,
            font=font_section(),
            text_color=token("text_primary"),
            anchor="w",
        ).pack(side="left")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=SPACE_6)
        body.grid_columnconfigure((0, 1), weight=1)

        self.entry_id = self._field(body, 0, 0, "Código (ID)", str(data.get("id", "")), mono=True)
        self.entry_unidad = self._combo(
            body, 0, 1, "Unidad de medida", str(data.get("unidad", "pz"))
        )
        self.entry_nombre = self._field(
            body, 1, 0, "Nombre del producto", str(data.get("nombre", "")), colspan=2
        )
        self.entry_cantidad = self._field(
            body, 2, 0, "Cantidad en stock", str(data.get("cantidad", "")), mono=True
        )
        self.entry_precio = self._field(
            body, 2, 1, "Precio de venta", str(data.get("precio", "")), mono=True
        )
        self.entry_costo = self._field(
            body, 3, 0, "Costo de compra", str(data.get("costo", "")), mono=True
        )
        self.entry_stock_min = self._field(
            body,
            3,
            1,
            "Stock mínimo (opcional)",
            str(data.get("stock_minimo", "0")),
            mono=True,
        )

        self.error_label = ctk.CTkLabel(
            self,
            text="",
            font=font_small(),
            text_color=token("negative"),
            anchor="w",
        )
        self.error_label.grid(row=2, column=0, sticky="ew", padx=SPACE_6, pady=(SPACE_3, 0))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=SPACE_6, pady=(SPACE_4, SPACE_5))

        make_primary_button(footer, submit_label, self._submit).pack(side="right", padx=(SPACE_2, 0))
        make_secondary_button(footer, "Cancelar", self.destroy).pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._submit())

        self._center_on_parent(master)
        self.entry_id.focus_set()

    def _center_on_parent(self, parent: Any) -> None:
        self.update_idletasks()
        px = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        py = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(40, px)}+{max(40, py)}")

    def _field(
        self,
        parent: Any,
        row: int,
        col: int,
        label: str,
        value: str,
        colspan: int = 1,
        mono: bool = False,
    ) -> ctk.CTkEntry:
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        padx = (0, SPACE_2) if col == 0 and colspan == 1 else ((SPACE_2, 0) if col == 1 else (0, 0))
        wrap.grid(row=row, column=col, columnspan=colspan, sticky="ew", padx=padx, pady=(0, SPACE_3))
        ctk.CTkLabel(
            wrap,
            text=label,
            font=font_meta(),
            text_color=token("text_secondary"),
            anchor="w",
        ).pack(fill="x", pady=(0, SPACE_1))
        entry = make_input(wrap, mono=mono)
        if value:
            entry.insert(0, value)
        entry.pack(fill="x")
        return entry

    def _combo(self, parent: Any, row: int, col: int, label: str, value: str) -> ctk.CTkComboBox:
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.grid(row=row, column=col, sticky="ew", padx=(SPACE_2, 0), pady=(0, SPACE_3))
        ctk.CTkLabel(
            wrap,
            text=label,
            font=font_meta(),
            text_color=token("text_secondary"),
            anchor="w",
        ).pack(fill="x", pady=(0, SPACE_1))
        combo = ctk.CTkComboBox(
            wrap,
            values=UNIDADES,
            height=CONTROL_HEIGHT,
            corner_radius=RADIUS_MD,
            fg_color=token("raised"),
            border_width=1,
            border_color=token("border"),
            button_color=token("raised"),
            button_hover_color=token("hover"),
            dropdown_fg_color=token("card"),
            dropdown_hover_color=token("hover"),
            dropdown_text_color=token("text_primary"),
            text_color=token("text_primary"),
            font=font_body(),
        )
        combo.set(value if value in UNIDADES else "pz")
        combo.pack(fill="x")
        return combo

    def _submit(self) -> None:
        try:
            self._on_submit(
                {
                    "id": self.entry_id.get(),
                    "nombre": self.entry_nombre.get(),
                    "cantidad": self.entry_cantidad.get(),
                    "precio": self.entry_precio.get(),
                    "costo": self.entry_costo.get(),
                    "unidad": self.entry_unidad.get(),
                    "stock_minimo": self.entry_stock_min.get() or "0",
                }
            )
            self.destroy()
        except ValueError as err:
            self.error_label.configure(text=str(err))
