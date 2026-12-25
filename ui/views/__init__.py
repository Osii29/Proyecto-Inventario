"""Shared helpers for view modules."""

from __future__ import annotations


def parse_float(value: str, label: str) -> float:
    text = value.strip().replace(",", ".")
    if not text:
        raise ValueError(f"Escribe {label}")
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{label.capitalize()} debe ser un número válido")


def parse_int(value: str, label: str) -> int:
    text = value.strip()
    if not text:
        raise ValueError(f"Escribe {label}")
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"{label.capitalize()} debe ser un número entero")
