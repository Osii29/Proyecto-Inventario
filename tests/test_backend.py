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

    def test_categories_adjustments_kardex_and_report_analytics(self) -> None:
        main.CrearProducto(
            10, "Brocha 2in", 10, 80.0, 45.0, "pz", stock_minimo=4, categoria="Pintura"
        )
        main.CrearProducto(
            11, "Cinta Masking", 2, 40.0, 20.0, "pz", stock_minimo=0, categoria="Ferretería"
        )

        cats = main.ConsultarCategorias()
        self.assertIn("Pintura", cats)
        self.assertIn("Ferretería", cats)

        # Adjustment should update stock without counting as sales/purchase money
        main.RegistrarMovimiento(10, "ajuste", -2, nota="Merma por humedad")
        main.RegistrarMovimiento(10, "venta", 5, nota="Mostrador")
        with self.assertRaises(ValueError):
            main.RegistrarMovimiento(10, "ajuste", -50)

        kardex = main.ConsultarKardexProducto(10)
        self.assertEqual(len(kardex), 2)
        self.assertEqual(kardex[0][4], "venta")
        self.assertEqual(kardex[1][4], "ajuste")
        self.assertEqual(kardex[1][6], 0.0)

        hoy = datetime.date.today().strftime("%Y-%m-%d")
        resumen = main.ObtenerResumenInforme(hoy, hoy, stock_minimo_defecto=5.0)
        self.assertEqual(resumen["totales"]["ventas"], 400.0)
        self.assertEqual(resumen["totales"]["compras"], 0.0)
        self.assertEqual(resumen["totales"]["utilidad_estimada"], 175.0)
        self.assertEqual(resumen["totales"]["ajustes"], 1)
        self.assertEqual(len(resumen["top_productos"]), 1)
        # Both products are now at or below their effective min (Brocha: 3 <= 4, Cinta: 2 <= 5)
        self.assertEqual(len(resumen["reposicion"]), 2)

    def test_fastapi_endpoints(self) -> None:
        import requests
        import gui

        port = gui._find_free_port()
        base = f"http://127.0.0.1:{port}"
        uvi, _thread = gui._start_api_server(port)
        try:
            res = requests.get(f"{base}/", timeout=3)
            self.assertEqual(res.status_code, 200)
            self.assertIn("Almacén", res.text)

            res = requests.post(
                f"{base}/api/products",
                json={
                    "id_visible": 50,
                    "nombre": "Llave Inglesa",
                    "cantidad": 6,
                    "precio": 220.0,
                    "costo": 130.0,
                    "unidad": "pz",
                    "stock_minimo": 2,
                    "categoria": "Herramientas",
                },
                timeout=3,
            )
            self.assertEqual(res.status_code, 200)

            res = requests.post(
                f"{base}/api/movements",
                json={"id_visible": 50, "tipo": "venta", "cantidad": 2, "nota": "Ticket 1"},
                timeout=3,
            )
            self.assertEqual(res.status_code, 200)

            boot = requests.get(f"{base}/api/bootstrap", timeout=3).json()
            self.assertEqual(len(boot["products"]), 1)
            self.assertEqual(boot["products"][0]["cantidad"], 4.0)
            self.assertEqual(boot["products"][0]["categoria"], "Herramientas")

            kardex = requests.get(f"{base}/api/products/50/kardex", timeout=3).json()
            self.assertEqual(len(kardex["kardex"]), 1)

            # Batch endpoint test
            res = requests.post(
                f"{base}/api/products",
                json={
                    "id_visible": 51,
                    "nombre": "Desarmador",
                    "cantidad": 5,
                    "precio": 100.0,
                    "costo": 60.0,
                    "unidad": "pz",
                    "stock_minimo": 1,
                    "categoria": "Herramientas",
                },
                timeout=3,
            )
            self.assertEqual(res.status_code, 200)

            res = requests.post(
                f"{base}/api/movements/batch",
                json={
                    "tipo": "venta",
                    "nota": "Venta mostrador #2",
                    "items": [
                        {"id_visible": 50, "cantidad": 2},
                        {"id_visible": 51, "cantidad": 3},
                    ],
                },
                timeout=3,
            )
            self.assertEqual(res.status_code, 200)
            body = res.json()
            self.assertEqual(body["count"], 2)
            self.assertEqual(body["total"], 740.0)

            # Atomic rollback on batch failure via API
            res = requests.post(
                f"{base}/api/movements/batch",
                json={
                    "tipo": "venta",
                    "items": [
                        {"id_visible": 50, "cantidad": 1},
                        {"id_visible": 51, "cantidad": 99},
                    ],
                },
                timeout=3,
            )
            self.assertEqual(res.status_code, 400)
            boot = requests.get(f"{base}/api/bootstrap", timeout=3).json()
            by_sku = {p["id_visible"]: p["cantidad"] for p in boot["products"]}
            self.assertEqual(by_sku[50], 2.0)
            self.assertEqual(by_sku[51], 2.0)
        finally:
            uvi.should_exit = True

    def test_batch_movements_atomic_rollback(self) -> None:
        main.CrearProducto(20, "Cemento", 10, 200.0, 150.0, "bulto")
        main.CrearProducto(21, "Varilla", 3, 180.0, 130.0, "pz")

        # Duplicate item in batch should aggregate
        res = main.RegistrarMovimientoLote(
            "compra",
            [
                {"id_visible": 20, "cantidad": 4},
                {"id_visible": 20, "cantidad": 1},
                {"id_visible": 21, "cantidad": 2},
            ],
            nota="Pedido #100",
        )
        self.assertEqual(res["count"], 2)
        self.assertEqual(res["total"], 5 * 150.0 + 2 * 130.0)

        # Fail on second item -> first item must remain untouched
        with self.assertRaises(ValueError):
            main.RegistrarMovimientoLote(
                "venta",
                [
                    {"id_visible": 20, "cantidad": 5},
                    {"id_visible": 21, "cantidad": 999},
                ],
            )
        by_sku = {p[0]: p[2] for p in main.ConsultarInventario()}
        self.assertEqual(by_sku[20], 15.0)
        self.assertEqual(by_sku[21], 5.0)

        # Batch adjustment
        adj_res = main.RegistrarMovimientoLote(
            "ajuste",
            [{"id_visible": 20, "cantidad": -3}, {"id_visible": 21, "cantidad": 1}],
            nota="Conteo físico",
        )
        self.assertEqual(adj_res["count"], 2)
        self.assertEqual(adj_res["total"], 0.0)
        by_sku = {p[0]: p[2] for p in main.ConsultarInventario()}
        self.assertEqual(by_sku[20], 12.0)
        self.assertEqual(by_sku[21], 6.0)


if __name__ == "__main__":
    unittest.main()
