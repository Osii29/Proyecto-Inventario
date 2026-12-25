"""Design tokens and theme helpers for the inventory desktop interface."""

from __future__ import annotations

import tkinter.font as tkfont
import customtkinter as ctk

# 4px spacing scale
SPACE_1 = 4
SPACE_2 = 8
SPACE_3 = 12
SPACE_4 = 16
SPACE_5 = 20
SPACE_6 = 24
SPACE_8 = 32

# Radius scale (nested radius: inner = outer - padding, min 4)
RADIUS_SM = 6
RADIUS_MD = 8
RADIUS_LG = 12
RADIUS_XL = 16

# Layout dimensions
SIDEBAR_WIDTH = 248
NAV_ROW_HEIGHT = 36
CONTROL_HEIGHT = 36
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 780
MIN_WIDTH = 1040
MIN_HEIGHT = 680

# Graphite neutral ramp + warm warehouse amber accent
PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "sidebar": "#0f0f10",
        "bg": "#141415",
        "card": "#19191b",
        "raised": "#232325",
        "hover": "#2a2a2d",
        "border": "#262629",
        "border_strong": "#35353a",
        "text_primary": "#ededed",
        "text_secondary": "#a1a1a6",
        "text_muted": "#85858b",
        "accent": "#d97706",
        "accent_hover": "#b45309",
        "accent_soft": "#2b2114",
        "accent_text": "#f59e0b",
        "btn_primary_bg": "#ededed",
        "btn_primary_hover": "#d4d4d8",
        "btn_primary_text": "#141415",
        "positive": "#4cc38a",
        "positive_soft": "#16261f",
        "negative": "#e5484d",
        "negative_soft": "#291718",
        "negative_hover": "#c7363b",
        "warning": "#e5a00d",
        "warning_soft": "#282012",
        "table_alt": "#161618",
        "table_select": "#26262b",
        "chart_grid": "#242428",
        "chart_secondary": "#52525b",
    },
    "light": {
        "sidebar": "#f4f4f5",
        "bg": "#fafafa",
        "card": "#ffffff",
        "raised": "#f4f4f5",
        "hover": "#e4e4e7",
        "border": "#e4e4e7",
        "border_strong": "#d4d4d8",
        "text_primary": "#171717",
        "text_secondary": "#525252",
        "text_muted": "#737373",
        "accent": "#b45309",
        "accent_hover": "#92400e",
        "accent_soft": "#fef3c7",
        "accent_text": "#b45309",
        "btn_primary_bg": "#171717",
        "btn_primary_hover": "#2e2e32",
        "btn_primary_text": "#ffffff",
        "positive": "#16a34a",
        "positive_soft": "#ecfdf5",
        "negative": "#dc2626",
        "negative_soft": "#fef2f2",
        "negative_hover": "#b91c1c",
        "warning": "#b45309",
        "warning_soft": "#fffbeb",
        "table_alt": "#fafafa",
        "table_select": "#e8e8ec",
        "chart_grid": "#ececef",
        "chart_secondary": "#a1a1aa",
    },
}


def token(key: str) -> tuple[str, str]:
    """Return a (light, dark) tuple for CustomTkinter dynamic appearance mode."""
    return (PALETTES["light"][key], PALETTES["dark"][key])


def color_for(mode: str, key: str) -> str:
    """Return the concrete hex string for 'dark' or 'light' mode."""
    normalized = "light" if str(mode).lower() == "light" else "dark"
    return PALETTES[normalized][key]


_FONT_CACHE: dict[str, str] = {}
_CTK_FONT_CACHE: dict[tuple[str, int, str], ctk.CTkFont] = {}


def _cached_font(family: str, size: int, weight: str = "normal") -> ctk.CTkFont:
    key = (family, size, weight)
    font = _CTK_FONT_CACHE.get(key)
    if font is None:
        font = ctk.CTkFont(family=family, size=size, weight=weight)
        _CTK_FONT_CACHE[key] = font
    return font


def _resolve_family(candidates: tuple[str, ...], fallback: str) -> str:
    cache_key = candidates[0]
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]
    try:
        available = set(tkfont.families())
    except Exception:
        available = set()
    for name in candidates:
        if name in available:
            _FONT_CACHE[cache_key] = name
            return name
    _FONT_CACHE[cache_key] = fallback
    return fallback


def ui_family() -> str:
    return _resolve_family(
        ("Segoe UI Variable Text", "Segoe UI", "Inter", "Helvetica"),
        "Segoe UI",
    )


def mono_family() -> str:
    return _resolve_family(
        ("Cascadia Mono", "Consolas", "JetBrains Mono", "Courier New"),
        "Consolas",
    )


def font_title() -> ctk.CTkFont:
    return _cached_font(ui_family(), 26, "normal")


def font_section() -> ctk.CTkFont:
    return _cached_font(ui_family(), 16, "normal")


def font_wordmark() -> ctk.CTkFont:
    return _cached_font(ui_family(), 16, "bold")


def font_body() -> ctk.CTkFont:
    return _cached_font(ui_family(), 14, "normal")


def font_body_medium() -> ctk.CTkFont:
    return _cached_font(ui_family(), 14, "bold")


def font_small() -> ctk.CTkFont:
    return _cached_font(ui_family(), 13, "normal")


def font_meta() -> ctk.CTkFont:
    return _cached_font(ui_family(), 12, "normal")


def font_mono(size: int = 13, bold: bool = False) -> ctk.CTkFont:
    return _cached_font(mono_family(), size, "bold" if bold else "normal")


def font_kpi() -> ctk.CTkFont:
    return _cached_font(mono_family(), 28, "bold")


def format_sku(id_visible: int | str) -> str:
    """Signature detail: consistent zero-padded monospace SKU code."""
    try:
        return f"#{int(id_visible):04d}"
    except (ValueError, TypeError):
        return f"#{id_visible}"


def format_currency(amount: float) -> str:
    return f"${amount:,.2f}"


def format_qty(qty: float) -> str:
    if float(qty).is_integer():
        return f"{int(qty):,}"
    return f"{qty:,.2f}"
