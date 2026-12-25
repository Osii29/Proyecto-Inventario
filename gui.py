"""Main desktop entrypoint for the redesigned inventory management application."""

from __future__ import annotations

from typing import Any

import customtkinter as ctk

import main
from ui.icons import get_icon
from ui.theme import (
    MIN_HEIGHT,
    MIN_WIDTH,
    NAV_ROW_HEIGHT,
    RADIUS_MD,
    SIDEBAR_WIDTH,
    SPACE_1,
    SPACE_2,
    SPACE_3,
    SPACE_4,
    SPACE_6,
    SPACE_8,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    font_body,
    font_meta,
    font_mono,
    font_small,
    font_wordmark,
    token,
)
from ui.views.configuracion import ConfiguracionView
from ui.views.informes import InformesView
from ui.views.inventario import InventarioView
from ui.views.movimientos import MovimientosView


class SistemaInventarioGUI(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        saved_theme = (main.ObtenerConfiguracion("theme", "dark") or "dark").lower()
        self._theme_mode = "light" if saved_theme == "light" else "dark"
        ctk.set_appearance_mode("Light" if self._theme_mode == "light" else "Dark")

        try:
            self.umbral_stock = float(main.ObtenerConfiguracion("umbral_stock", "5") or "5")
        except ValueError:
            self.umbral_stock = 5.0

        self.title("Almacén — Gestión de inventario")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)
        self.configure(fg_color=token("bg"))

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(2, weight=1)

        self._nav_items: dict[str, dict[str, Any]] = {}
        self._views: dict[str, Any] = {}
        self._active_key: str | None = None
        self._current_view: Any = None

        self._build_sidebar()
        self._build_divider()
        self._build_content_shell()
        self._bind_shortcuts()
        self._sync_theme_button()

        self.navigate("inventario")

    def _build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(
            self,
            width=SIDEBAR_WIDTH,
            corner_radius=0,
            fg_color=token("sidebar"),
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(8, weight=1)

        # Brand header
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=SPACE_4, pady=(SPACE_6, SPACE_6))

        ctk.CTkLabel(
            brand,
            text="",
            image=get_icon("brand", 20, "accent_text"),
            width=24,
        ).pack(side="left", padx=(0, SPACE_2))

        brand_text = ctk.CTkFrame(brand, fg_color="transparent")
        brand_text.pack(side="left", fill="x")

        ctk.CTkLabel(
            brand_text,
            text="Almacén",
            font=font_wordmark(),
            text_color=token("text_primary"),
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand_text,
            text="Libro de inventario",
            font=font_meta(),
            text_color=token("text_muted"),
            anchor="w",
        ).pack(anchor="w")

        # Section 1: Operación
        self._section_label(1, "Operación", top_pad=0)
        self._add_nav_row(2, "inventario", "Inventario", "package", "1")
        self._add_nav_row(3, "movimientos", "Movimientos", "arrows", "2")
        self._add_nav_row(4, "informes", "Informes", "chart", "3")

        # Section 2: Sistema
        self._section_label(5, "Sistema", top_pad=SPACE_6)
        self._add_nav_row(6, "configuracion", "Configuración", "sliders", "4")

        # Footer: theme switch + keyboard hint
        footer = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        footer.grid(row=9, column=0, sticky="ew", padx=SPACE_4, pady=(SPACE_4, SPACE_4))
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkFrame(footer, fg_color=token("border"), height=1).grid(
            row=0, column=0, sticky="ew", pady=(0, SPACE_3)
        )

        self.theme_button = ctk.CTkButton(
            footer,
            text="Cambiar a tema claro",
            image=get_icon("sun", 16, "text_muted"),
            compound="left",
            anchor="w",
            height=NAV_ROW_HEIGHT,
            corner_radius=RADIUS_MD,
            fg_color="transparent",
            hover_color=token("raised"),
            text_color=token("text_secondary"),
            font=font_small(),
            command=self.toggle_theme,
        )
        self.theme_button.grid(row=1, column=0, sticky="ew")

        ctk.CTkLabel(
            footer,
            text="Ctrl+K buscar  ·  Ctrl+N nuevo",
            font=font_mono(11),
            text_color=token("text_muted"),
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=SPACE_2, pady=(SPACE_2, 0))

    def _section_label(self, row: int, text: str, top_pad: int) -> None:
        ctk.CTkLabel(
            self.sidebar,
            text=text,
            font=font_meta(),
            text_color=token("text_muted"),
            anchor="w",
        ).grid(row=row, column=0, sticky="ew", padx=SPACE_4 + SPACE_2, pady=(top_pad, SPACE_2))

    def _add_nav_row(
        self, row: int, key: str, label: str, icon_name: str, shortcut: str
    ) -> None:
        wrap = ctk.CTkFrame(self.sidebar, fg_color="transparent", height=NAV_ROW_HEIGHT)
        wrap.grid(row=row, column=0, sticky="ew", padx=SPACE_3, pady=2)
        wrap.grid_columnconfigure(1, weight=1)

        indicator = ctk.CTkFrame(wrap, width=3, height=18, corner_radius=2, fg_color="transparent")
        indicator.grid(row=0, column=0, padx=(0, SPACE_1))

        btn = ctk.CTkButton(
            wrap,
            text=f"  {label}",
            image=get_icon(icon_name, 16, "text_muted"),
            compound="left",
            anchor="w",
            height=NAV_ROW_HEIGHT,
            corner_radius=RADIUS_MD,
            fg_color="transparent",
            hover_color=token("raised"),
            text_color=token("text_secondary"),
            font=font_body(),
            command=lambda k=key: self.navigate(k),
        )
        btn.grid(row=0, column=1, sticky="ew")

        self._nav_items[key] = {
            "button": btn,
            "indicator": indicator,
            "icon_name": icon_name,
            "shortcut": shortcut,
        }

    def _build_divider(self) -> None:
        ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=token("border")).grid(
            row=0, column=1, sticky="ns"
        )

    def _build_content_shell(self) -> None:
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color=token("bg"))
        self.content.grid(row=0, column=2, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-Key-1>", lambda _e: self.navigate("inventario"))
        self.bind("<Control-Key-2>", lambda _e: self.navigate("movimientos"))
        self.bind("<Control-Key-3>", lambda _e: self.navigate("informes"))
        self.bind("<Control-Key-4>", lambda _e: self.navigate("configuracion"))
        self.bind("<Control-k>", self._shortcut_search)
        self.bind("<Control-K>", self._shortcut_search)
        self.bind("<Control-n>", self._shortcut_new_product)
        self.bind("<Control-N>", self._shortcut_new_product)

    def _shortcut_search(self, _event: Any = None) -> None:
        if self._current_view is not None and hasattr(self._current_view, "focus_search"):
            self._current_view.focus_search()

    def _shortcut_new_product(self, _event: Any = None) -> None:
        if self._active_key != "inventario":
            self.navigate("inventario")
        if self._current_view is not None and hasattr(self._current_view, "open_create_modal"):
            self._current_view.open_create_modal()

    def navigate(self, key: str) -> None:
        if key == self._active_key and self._current_view is not None:
            self._current_view.refresh()
            return

        if self._current_view is not None:
            self._current_view.grid_remove()

        self._active_key = key
        self._update_nav_styles()

        view = self._views.get(key)
        if view is None:
            view_map = {
                "inventario": InventarioView,
                "movimientos": MovimientosView,
                "informes": InformesView,
                "configuracion": ConfiguracionView,
            }
            view = view_map[key](self.content, self)
            view.grid(
                row=0, column=0, sticky="nsew", padx=SPACE_8, pady=(SPACE_6, SPACE_6)
            )
            self._views[key] = view
        else:
            view.grid()
            view.refresh()

        self._current_view = view

    def refresh_all_views(self) -> None:
        for view in self._views.values():
            if hasattr(view, "refresh"):
                view.refresh()

    def _sync_theme_button(self) -> None:
        if self._theme_mode == "dark":
            self.theme_button.configure(
                text="Cambiar a tema claro",
                image=get_icon("sun", 16, "text_muted"),
            )
        else:
            self.theme_button.configure(
                text="Cambiar a tema oscuro",
                image=get_icon("moon", 16, "text_muted"),
            )

    def _update_nav_styles(self) -> None:
        for key, item in self._nav_items.items():
            active = key == self._active_key
            item["indicator"].configure(
                fg_color=token("accent") if active else "transparent"
            )
            item["button"].configure(
                fg_color=token("raised") if active else "transparent",
                text_color=token("text_primary") if active else token("text_secondary"),
                image=get_icon(
                    item["icon_name"], 16, "text_primary" if active else "text_muted"
                ),
            )

    def toggle_theme(self) -> None:
        self.set_theme_mode("light" if self._theme_mode == "dark" else "dark")

    def set_theme_mode(self, mode: str) -> None:
        normalized = "light" if str(mode).lower() == "light" else "dark"
        self._theme_mode = normalized
        ctk.set_appearance_mode("Light" if normalized == "light" else "Dark")
        main.GuardarConfiguracion("theme", normalized)
        self._sync_theme_button()

        for view in self._views.values():
            if hasattr(view, "apply_theme"):
                view.apply_theme(normalized)


if __name__ == "__main__":
    app = SistemaInventarioGUI()
    app.mainloop()
