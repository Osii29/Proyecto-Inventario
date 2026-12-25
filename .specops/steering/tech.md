---
name: "Technology Stack"
description: "Core languages, frameworks, storage, packaging, and testing tools"
inclusion: always
---

# Technology Stack

## Core Stack

- **Language**: Python 3.14
- **Desktop UI**: `customtkinter` 6.0 + `tkinter.ttk` (`Treeview`) + `tk.Canvas`
- **Icons & Graphics**: `Pillow` 12.2 (supersampled 16px/18px vector line icons for dual dark/light mode)
- **Database**: `sqlite3` (archivo local `inventario.db`)
- **Excel Export**: `pandas` 3.0 + `openpyxl` 3.1

## Packaging & Distribution

- **Bundler**: `PyInstaller` 6.22 con [gui.spec](file:///c:/Users/osiel/Desktop/Proyectos/VSCODE/Proyecto%20Inventario/gui.spec) generando `dist/gui.exe`.

## Quality & Testing

- Compilación estática con `python -m py_compile`.
- Pruebas unitarias pendientes de implementar (`unittest` / `pytest`) para reglas de negocio, migraciones y exportación.

## Performance Constraints

- CustomTkinter dibuja widgets sobre Canvas de Tkinter; destruir/recrear vistas completas o instanciar `CTkFont` repetidamente degrada la fluidez.
- Importar `pandas` al arranque añade latencia perceptible; debe cargarse de forma perezosa.
