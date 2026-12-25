"""Crisp supersampled line icons rendered with Pillow for CTk widgets.

Zero emojis, uniform 1.5px visual stroke, dual light/dark images.
"""

from __future__ import annotations

from functools import lru_cache
import customtkinter as ctk
from PIL import Image, ImageDraw

from ui.theme import PALETTES


def _draw_icon(name: str, color: str, size: int = 16) -> Image.Image:
    scale = 4
    dim = size * scale
    img = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    w = max(2, int(round(1.5 * scale)))

    def p(x: float, y: float) -> tuple[float, float]:
        return (x * dim / 24.0, y * dim / 24.0)

    def line(x1: float, y1: float, x2: float, y2: float) -> None:
        draw.line([p(x1, y1), p(x2, y2)], fill=color, width=w, joint="curve")

    def poly(pts: list[tuple[float, float]], closed: bool = False) -> None:
        scaled = [p(x, y) for x, y in pts]
        if closed:
            scaled.append(scaled[0])
        draw.line(scaled, fill=color, width=w, joint="curve")

    def rect(x1: float, y1: float, x2: float, y2: float, r: float = 2.0) -> None:
        draw.rounded_rectangle(
            [p(x1, y1), p(x2, y2)],
            radius=r * dim / 24.0,
            outline=color,
            width=w,
        )

    def circle(cx: float, cy: float, r: float) -> None:
        draw.ellipse([p(cx - r, cy - r), p(cx + r, cy + r)], outline=color, width=w)

    if name == "brand":
        # Minimal flat isometric crate / ledger mark
        poly([(12, 3), (20, 7.5), (20, 16.5), (12, 21), (4, 16.5), (4, 7.5)], closed=True)
        poly([(4, 7.5), (12, 12), (20, 7.5)])
        line(12, 12, 12, 21)
    elif name == "package":
        poly([(12, 3), (20, 7.5), (20, 16.5), (12, 21), (4, 16.5), (4, 7.5)], closed=True)
        poly([(4, 7.5), (12, 12), (20, 7.5)])
        line(12, 12, 12, 21)
        line(8, 5.25, 16, 9.75)
    elif name == "arrows":
        line(4, 8, 20, 8)
        poly([(16, 4), (20, 8), (16, 12)])
        line(20, 16, 4, 16)
        poly([(8, 12), (4, 16), (8, 20)])
    elif name == "chart":
        line(4, 20, 20, 20)
        rect(6, 12, 9.5, 20, r=1)
        rect(11.5, 6, 15, 20, r=1)
        rect(17, 10, 20.5, 20, r=1)
    elif name == "sliders":
        line(4, 7, 20, 7)
        line(4, 17, 20, 17)
        circle(9, 7, 2.3)
        circle(15, 17, 2.3)
    elif name == "search":
        circle(10.5, 10.5, 6.2)
        line(15.2, 15.2, 20.5, 20.5)
    elif name == "plus":
        line(12, 5, 12, 19)
        line(5, 12, 19, 12)
    elif name == "trash":
        line(4, 6, 20, 6)
        line(9, 6, 9, 4)
        line(15, 6, 15, 4)
        line(9, 4, 15, 4)
        poly([(6, 6), (7, 20), (17, 20), (18, 6)])
        line(10, 10, 10, 16)
        line(14, 10, 14, 16)
    elif name == "edit":
        poly([(4, 20), (5.5, 14.5), (16.5, 3.5), (20.5, 7.5), (9.5, 18.5), (4, 20)])
    elif name == "restore":
        poly([(4, 9), (4, 4), (9, 4)])
        draw.arc([p(4.5, 4.5), p(19.5, 19.5)], start=-145, end=140, fill=color, width=w)
    elif name == "download":
        line(12, 4, 12, 15)
        poly([(7.5, 11), (12, 15.5), (16.5, 11)])
        poly([(4, 16), (4, 19.5), (20, 19.5), (20, 16)])
    elif name == "calendar":
        rect(4, 5.5, 20, 20, r=2.5)
        line(4, 10, 20, 10)
        line(8, 3.5, 8, 7)
        line(16, 3.5, 16, 7)
    elif name == "sun":
        circle(12, 12, 4)
        for dx, dy in [
            (0, -8), (0, 8), (-8, 0), (8, 0),
            (-5.8, -5.8), (5.8, 5.8), (-5.8, 5.8), (5.8, -5.8),
        ]:
            line(12 + dx * 0.72, 12 + dy * 0.72, 12 + dx, 12 + dy)
    elif name == "moon":
        draw.arc([p(5, 5), p(19, 19)], start=25, end=275, fill=color, width=w)
        draw.arc([p(9.5, 4.5), p(19.5, 14.5)], start=70, end=220, fill=color, width=w)
    elif name == "chevron-left":
        poly([(15, 6), (9, 12), (15, 18)])
    elif name == "chevron-right":
        poly([(9, 6), (15, 12), (9, 18)])
    elif name == "x":
        line(6, 6, 18, 18)
        line(18, 6, 6, 18)

    return img.resize((size, size), Image.Resampling.LANCZOS)


@lru_cache(maxsize=128)
def get_icon(
    name: str,
    size: int = 16,
    role: str = "text_muted",
    light_color: str | None = None,
    dark_color: str | None = None,
) -> ctk.CTkImage:
    """Return a cached dual-theme CTkImage for the requested icon."""
    l_col = light_color or PALETTES["light"][role]
    d_col = dark_color or PALETTES["dark"][role]
    return ctk.CTkImage(
        light_image=_draw_icon(name, l_col, size),
        dark_image=_draw_icon(name, d_col, size),
        size=(size, size),
    )
