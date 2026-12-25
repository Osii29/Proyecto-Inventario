"""Unit tests for main.py backend, migrations, Excel export, and backup/restore."""

from __future__ import annotations

from contextlib import closing
import datetime
from pathlib import Path
import sqlite3
import tempfile
import unittest

import main


class BackendInventoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._prev_db = main.DB_PATH
        main.DB_PATH = Path(self._tmpdir.name) / "test_inventario.db"
        main.inicializar_db()

    def tearDown(self) -> None:
        main.DB_PATH = self._prev_db
        self._tmpdir.cleanup()

    def test_crud_and_stock_minimo(self) -> None:
        main.CrearProducto(101, "Tornillo M6", 50, 2.5, 1.0, "pz", stock_minimo=15)
        productos = main.ConsultarInventario()
        self.assertEqual(len(productos), 1)
        self.assertEqual(productos[0][0], 101)
        self.assertEqual(productos[0][1], "Tornillo M6")
        self.assertEqual(productos[0][7], 15.0)

        main.ActualizarProducto(101, 102, "Tornillo M6 Acero", 40, 3.0, 1.2, "pz", stock_minimo=20)
        productos = main.ConsultarInventario()
        self.assertEqual(productos[0][0], 102)
        self.assertEqual(productos[0][7], 20.0)

        main.EliminarProducto(102)
        self.assertEqual(len(main.ConsultarInventario()), 0)

        main.RestaurarProducto(102)
        self.assertEqual(len(main.ConsultarInventario()), 1)

        main.EliminarProductoDefinitivamente(102)
        self.assertEqual(len(main.ConsultarTodosLosProductos()), 0)

    def test_movements_with_notes_and_insufficient_stock(self) -> None:
        main.CrearProducto(1, "Pintura Blanca", 10, 250.0, 180.0, "l")
        main.RegistrarMovimiento(1, "compra", 5, nota="Factura #A-42")
        main.RegistrarMovimiento(1, "venta", 3, nota="Cliente mostrador")

        prod = main.ConsultarInventario()[0]
        self.assertEqual(prod[2], 12.0)

        historial = main.ConsultarHistorial()
        self.assertEqual(len(historial), 2)
        self.assertEqual(historial[0][7], "Cliente mostrador")
        self.assertEqual(historial[1][7], "Factura #A-42")

        with self.assertRaises(ValueError):
            main.RegistrarMovimiento(1, "venta", 100)

    def test_config_persistence(self) -> None:
        self.assertEqual(main.ObtenerConfiguracion("theme", "dark"), "dark")
        main.GuardarConfiguracion("theme", "light")
        main.GuardarConfiguracion("umbral_stock", "12.5")
        self.assertEqual(main.ObtenerConfiguracion("theme"), "light")
        self.assertEqual(main.ObtenerConfiguracion("umbral_stock"), "12.5")

    def test_legacy_database_migration(self) -> None:
        legacy_db = Path(self._tmpdir.name) / "legacy.db"
        with closing(sqlite3.connect(str(legacy_db))) as conn:
            conn.execute(
                """
                CREATE TABLE Productos (
                    ID_Producto INTEGER PRIMARY KEY AUTOINCREMENT,
                    Nombre TEXT NOT NULL,
                    Cantidad REAL NOT NULL,
                    Precio REAL NOT NULL,
                    Costo REAL NOT NULL,
                    Tipo_unidad TEXT NOT NULL,
                    IsDeleted INTEGER NOT NULL DEFAULT 0
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE Historial (
                    ID_Operacion INTEGER PRIMARY KEY AUTOINCREMENT,
                    ID_Producto INTEGER,
                    Fecha TEXT,
                    Tipo_operacion TEXT,
                    Cantidad_involucrada REAL,
                    Monto_operacion REAL
                );
                """
            )
            conn.execute(
                "INSERT INTO Productos (Nombre, Cantidad, Precio, Costo, Tipo_unidad) VALUES ('Cable', 20, 15, 8, 'm');"
            )
            conn.commit()

        main.DB_PATH = legacy_db
        main.inicializar_db()
        productos = main.ConsultarInventario()
        self.assertEqual(len(productos), 1)
        self.assertEqual(productos[0][0], 1)
        self.assertEqual(productos[0][7], 0.0)

    def test_excel_exports_and_backup_restore(self) -> None:
        main.CrearProducto(7, "Martillo", 8, 180.0, 110.0, "pz", stock_minimo=3)
        main.RegistrarMovimiento(7, "venta", 2, nota="Orden 99")

        hoy = datetime.date.today().strftime("%Y-%m-%d")
        report_xlsx = Path(self._tmpdir.name) / "informe.xlsx"
        catalog_xlsx = Path(self._tmpdir.name) / "catalogo.xlsx"
        backup_db = Path(self._tmpdir.name) / "backup.db"

        main.ExportarInformeExcel(hoy, hoy, str(report_xlsx))
        main.ExportarInventarioExcel(str(catalog_xlsx))
        self.assertTrue(report_xlsx.is_file())
        self.assertTrue(catalog_xlsx.is_file())

        main.CrearRespaldoDB(backup_db)
        self.assertTrue(backup_db.is_file())

        # Modify DB then restore backup
        main.EliminarProductoDefinitivamente(7)
        self.assertEqual(len(main.ConsultarTodosLosProductos()), 0)

        main.RestaurarRespaldoDB(backup_db)
        restored = main.ConsultarInventario()
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored[0][1], "Martillo")
        self.assertEqual(restored[0][2], 6.0)

        # Reject invalid backup file
        bad_file = Path(self._tmpdir.name) / "not_a_db.db"
        bad_file.write_text("not sqlite", encoding="utf-8")
        with self.assertRaises(ValueError):
            main.RestaurarRespaldoDB(bad_file)


if __name__ == "__main__":
    unittest.main()
