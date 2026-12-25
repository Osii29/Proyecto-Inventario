# Project Memory

## Completed Specs

- **performance-and-core-upgrades** (`2026-12-25`): Optimized CustomTkinter UI fluidity (view caching, `CTkFont` cache, 120ms debounced in-memory search, 30ms chart resize debounce, lazy `pandas` import), hardened SQLite (`DB_PATH` resolution, WAL, `foreign_keys`, indexes, explicit connection closing), added `Configuracion` persistence, per-product `Stock_Minimo`, movement `Nota`, enriched Excel exports, DB backup/restore, and `tests/test_backend.py`.
