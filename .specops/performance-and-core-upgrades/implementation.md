# Implementation Journal: performance-and-core-upgrades

## Phase 1 Context Summary

- **Config**: `.specops.json` loaded (`specsDir: ".specops"`, `vertical: "builder"`, `autoCommit: false`, `createPR: false`)
- **Context recovery**: Fresh spec (no prior incomplete specs)
- **Steering files loaded**: `product.md`, `tech.md`, `structure.md`
- **Memory loaded**: `context.md`, `decisions.json`, `patterns.json` (empty baseline)
- **Detected vertical**: `builder`
- **Project state**: Brownfield (10 Python source files)
- **Depth**: `standard`
- **Affected files**: `main.py`, `gui.py`, `ui/theme.py`, `ui/components.py`, `ui/views/inventario.py`, `ui/views/movimientos.py`, `ui/views/informes.py`, `ui/views/configuracion.py`, `tests/test_backend.py`
- **Coherence check**: Pass

## Phase 3 Completion Summary

- **Tasks completed**: 6 / 6
- **Verification**:
  - `python -m unittest discover -s tests -v`: 5/5 tests passed in 1.88s (zero warnings).
  - `python -m py_compile`: all 12 Python files compiled cleanly.
  - `import main`: `85.6 ms` with `pandas` lazily deferred (`pandas loaded: False`).
  - Cached tab navigation benchmark: `60.7 ms` average across all 4 views.

## Decision Log

| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-12-25 | Use `@contextmanager` closing `sqlite3.Connection` explicitly in `_conectar()` | Python's `with sqlite3.connect(...)` only manages transactions and leaks open file handles on Windows (`WinError 32`), discovered during `unittest` execution. |
| 2026-12-25 | Cache view instances with `grid()` / `grid_remove()` and cache `CTkFont` singletons | Eliminates full CustomTkinter widget tree destruction/recreation on every tab switch. |
| 2026-12-25 | Lazy-import `pandas` only inside Excel export functions | Cuts startup import latency significantly while keeping full `.xlsx` export functionality. |
