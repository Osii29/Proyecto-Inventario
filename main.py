"""Backend de gestión de inventario sobre SQLite.

Proporciona operaciones CRUD con borrado lógico, movimientos transaccionales
atómicos (compras/ventas con notas), persistencia de configuración, exportación
a Excel con carga perezosa de pandas y respaldo/restauración segura de la BD.
"""

from __future__ import annotations

from contextlib import closing, contextmanager
import datetime
import math
from pathlib import Path
import sqlite3
import sys
from typing import Iterator


def resolver_ruta_db() -> Path:
    """Resuelve la ruta de inventario.db de forma determinista sin depender del cwd."""
    if getattr(sys, "frozen", False):
        base_dir = Path(sys.executable).resolve().parent
    else:
        base_dir = Path(__file__).resolve().parent
    return base_dir / "inventario.db"


DB_PATH: Path = resolver_ruta_db()


@contextmanager
def _conectar(ruta: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    destino = Path(ruta) if ruta is not None else Path(DB_PATH)
    conn = sqlite3.connect(str(destino), timeout=5.0)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        yield conn
    finally:
        conn.close()


def inicializar_db() -> None:
    """Crea tablas, ejecuta migraciones idempotentes, habilita WAL y crea índices."""
    with _conectar() as conn:
        conn.execute("PRAGMA journal_mode = WAL;")
        cur = conn.cursor()

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS Productos (
                ID_Producto INTEGER PRIMARY KEY AUTOINCREMENT,
                Nombre TEXT NOT NULL,
                Cantidad REAL NOT NULL,
                Precio REAL NOT NULL,
                Costo REAL NOT NULL,
                Tipo_unidad TEXT NOT NULL,
                IsDeleted INTEGER NOT NULL DEFAULT 0,
                ID_Visible INTEGER UNIQUE,
                Stock_Minimo REAL NOT NULL DEFAULT 0
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS Historial (
                ID_Operacion INTEGER PRIMARY KEY AUTOINCREMENT,
                ID_Producto INTEGER,
                Fecha TEXT,
                Tipo_operacion TEXT,
                Cantidad_involucrada REAL,
                Monto_operacion REAL,
                Nota TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (ID_Producto) REFERENCES Productos(ID_Producto)
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS Configuracion (
                Clave TEXT PRIMARY KEY,
                Valor TEXT NOT NULL
            );
            """
        )

        # Migraciones idempotentes para bases de datos existentes
        cur.execute("PRAGMA table_info(Productos);")
        columnas_productos = {col[1] for col in cur.fetchall()}
        if "ID_Visible" not in columnas_productos:
            cur.execute("ALTER TABLE Productos ADD COLUMN ID_Visible INTEGER;")
        if "Stock_Minimo" not in columnas_productos:
            cur.execute("ALTER TABLE Productos ADD COLUMN Stock_Minimo REAL NOT NULL DEFAULT 0;")

        cur.execute("UPDATE Productos SET ID_Visible = ID_Producto WHERE ID_Visible IS NULL;")

        cur.execute("PRAGMA table_info(Historial);")
        columnas_historial = {col[1] for col in cur.fetchall()}
        if "Nota" not in columnas_historial:
            cur.execute("ALTER TABLE Historial ADD COLUMN Nota TEXT NOT NULL DEFAULT '';")

        # Índices para consultas frecuentes
        cur.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_productos_id_visible ON Productos(ID_Visible);"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_productos_isdeleted ON Productos(IsDeleted);"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_historial_fecha ON Historial(Fecha);"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_historial_producto ON Historial(ID_Producto);"
        )
        conn.commit()


def _validar_numero(valor, nombre: str) -> float:
    """Comprueba que un valor sea numérico y no sea infinito ni NaN."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{nombre} debe ser un número válido")

    valor_float = float(valor)
    if math.isnan(valor_float) or math.isinf(valor_float):
        raise ValueError(f"{nombre} no puede ser NaN ni infinito")

    return valor_float


def ConvertirFecha(fecha, nombre: str) -> datetime.datetime:
    """Convierte una fecha en texto, date o datetime a un objeto datetime válido."""
    if isinstance(fecha, datetime.datetime):
        return fecha

    if isinstance(fecha, datetime.date):
        return datetime.datetime.combine(fecha, datetime.time.min)

    if not isinstance(fecha, str) or not fecha.strip():
        raise ValueError(f"{nombre} es obligatoria")

    fecha_str = fecha.strip()
    formatos = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%Y/%m/%d",
    )

    for formato in formatos:
        try:
            return datetime.datetime.strptime(fecha_str, formato)
        except ValueError:
            continue

    raise ValueError(
        f"{nombre} debe tener un formato válido (YYYY-MM-DD o YYYY-MM-DD HH:MM:SS)"
    )


def ObtenerConfiguracion(clave: str, defecto: str | None = None) -> str | None:
    """Obtiene un valor persistido en la tabla Configuracion."""
    if not isinstance(clave, str) or not clave.strip():
        raise ValueError("La clave de configuración es obligatoria")
    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute("SELECT Valor FROM Configuracion WHERE Clave = ?;", (clave.strip(),))
        fila = cur.fetchone()
        return fila[0] if fila is not None else defecto


def GuardarConfiguracion(clave: str, valor: str) -> None:
    """Guarda o actualiza un valor en la tabla Configuracion."""
    if not isinstance(clave, str) or not clave.strip():
        raise ValueError("La clave de configuración es obligatoria")
    with _conectar() as conn:
        conn.execute(
            """
            INSERT INTO Configuracion (Clave, Valor) VALUES (?, ?)
            ON CONFLICT(Clave) DO UPDATE SET Valor = excluded.Valor;
            """,
            (clave.strip(), str(valor)),
        )
        conn.commit()


def CrearProducto(
    id_visible: int,
    nombre: str,
    cantidad: float,
    precio: float,
    costo: float,
    tipo_unidad: str,
    stock_minimo: float = 0.0,
) -> None:
    """Crea un producto nuevo y lo guarda en la base de datos."""
    if not isinstance(id_visible, int) or isinstance(id_visible, bool) or id_visible <= 0:
        raise ValueError("El ID visible debe ser un número entero positivo")

    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("El nombre es obligatorio")

    cantidad_val = _validar_numero(cantidad, "La cantidad")
    precio_val = _validar_numero(precio, "El precio")
    costo_val = _validar_numero(costo, "El costo")
    stock_min_val = _validar_numero(stock_minimo, "El stock mínimo")

    if cantidad_val < 0:
        raise ValueError("La cantidad no puede ser negativa")

    if precio_val < 0 or costo_val < 0:
        raise ValueError("El precio y el costo no pueden ser negativos")

    if stock_min_val < 0:
        raise ValueError("El stock mínimo no puede ser negativo")

    if not isinstance(tipo_unidad, str) or not tipo_unidad.strip():
        raise ValueError("El tipo de unidad es obligatorio")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute("SELECT ID_Producto FROM Productos WHERE ID_Visible = ?;", (id_visible,))
        if cur.fetchone() is not None:
            raise ValueError("El ID visible ya está asignado a otro producto")
        cur.execute(
            """
            INSERT INTO Productos
                (Nombre, Cantidad, Precio, Costo, Tipo_unidad, IsDeleted, ID_Visible, Stock_Minimo)
            VALUES (?, ?, ?, ?, ?, 0, ?, ?);
            """,
            (
                nombre.strip(),
                cantidad_val,
                precio_val,
                costo_val,
                tipo_unidad.strip(),
                id_visible,
                stock_min_val,
            ),
        )
        conn.commit()


def ConsultarInventario():
    """Devuelve todos los productos activos ordenados por ID_Visible."""
    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ID_Visible, Nombre, Cantidad, Precio, Costo, Tipo_unidad, IsDeleted, Stock_Minimo
            FROM Productos
            WHERE IsDeleted = 0
            ORDER BY ID_Visible;
            """
        )
        return cur.fetchall()


def ConsultarHistorial():
    """Devuelve todos los movimientos registrados, del más reciente al más antiguo."""
    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT h.ID_Operacion, p.ID_Visible, p.Nombre, h.Fecha,
                   h.Tipo_operacion, h.Cantidad_involucrada, h.Monto_operacion,
                   COALESCE(h.Nota, '')
            FROM Historial h
            LEFT JOIN Productos p ON p.ID_Producto = h.ID_Producto
            ORDER BY h.ID_Operacion DESC;
            """
        )
        return cur.fetchall()


def ConsultarTodosLosProductos():
    """Devuelve productos activos y eliminados para tareas de administración."""
    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ID_Producto, ID_Visible, Nombre, Cantidad, Precio, Costo,
                   Tipo_unidad, IsDeleted, Stock_Minimo
            FROM Productos
            ORDER BY IsDeleted, ID_Visible;
            """
        )
        return cur.fetchall()


def RestaurarProducto(id_producto: int) -> None:
    """Restaura un producto eliminado lógicamente."""
    if not isinstance(id_producto, int) or isinstance(id_producto, bool) or id_producto <= 0:
        raise ValueError("El ID del producto es inválido")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE Productos SET IsDeleted = 0 WHERE ID_Visible = ? AND IsDeleted = 1;",
            (id_producto,),
        )
        if cur.rowcount == 0:
            raise ValueError("El producto no existe o ya está activo")
        conn.commit()


def EliminarProductoDefinitivamente(id_producto: int) -> None:
    """Elimina permanentemente un producto y sus movimientos históricos."""
    if not isinstance(id_producto, int) or isinstance(id_producto, bool) or id_producto <= 0:
        raise ValueError("El ID del producto es inválido")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute("SELECT ID_Producto FROM Productos WHERE ID_Visible = ?;", (id_producto,))
        producto = cur.fetchone()
        if producto is None:
            raise ValueError("El producto no existe")

        id_producto_real = producto[0]
        cur.execute("DELETE FROM Historial WHERE ID_Producto = ?;", (id_producto_real,))
        cur.execute("DELETE FROM Productos WHERE ID_Producto = ?;", (id_producto_real,))
        conn.commit()


def ReiniciarIdsProductos() -> None:
    """Reinicia la numeración cuando no quedan productos en la tabla."""
    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Productos;")
        if cur.fetchone()[0] != 0:
            raise ValueError("Elimina definitivamente todos los productos antes de reiniciar los IDs")

        cur.execute("DELETE FROM sqlite_sequence WHERE name = 'Productos';")
        conn.commit()


def ActualizarProducto(
    id_producto: int,
    nuevo_id_producto: int,
    nombre: str,
    cantidad: float,
    precio: float,
    costo: float,
    tipo_unidad: str,
    stock_minimo: float = 0.0,
) -> None:
    """Actualiza los datos editables de un producto activo."""
    if not isinstance(id_producto, int) or isinstance(id_producto, bool) or id_producto <= 0:
        raise ValueError("El ID del producto es inválido")
    if (
        not isinstance(nuevo_id_producto, int)
        or isinstance(nuevo_id_producto, bool)
        or nuevo_id_producto <= 0
    ):
        raise ValueError("El nuevo ID debe ser un número entero positivo")

    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError("El nombre es obligatorio")

    cantidad_val = _validar_numero(cantidad, "La cantidad")
    precio_val = _validar_numero(precio, "El precio")
    costo_val = _validar_numero(costo, "El costo")
    stock_min_val = _validar_numero(stock_minimo, "El stock mínimo")

    if cantidad_val < 0:
        raise ValueError("La cantidad no puede ser negativa")

    if precio_val < 0 or costo_val < 0:
        raise ValueError("El precio y el costo no pueden ser negativos")

    if stock_min_val < 0:
        raise ValueError("El stock mínimo no puede ser negativo")

    if not isinstance(tipo_unidad, str) or not tipo_unidad.strip():
        raise ValueError("El tipo de unidad es obligatorio")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT ID_Producto FROM Productos WHERE ID_Visible = ? AND IsDeleted = 0;",
            (id_producto,),
        )
        producto = cur.fetchone()
        if producto is None:
            raise ValueError("El producto no existe o ya fue eliminado")
        id_producto_real = producto[0]
        if nuevo_id_producto != id_producto:
            cur.execute(
                "SELECT ID_Producto FROM Productos WHERE ID_Visible = ?;", (nuevo_id_producto,)
            )
            if cur.fetchone() is not None:
                raise ValueError("El nuevo ID ya está asignado a otro producto")
        cur.execute(
            """
            UPDATE Productos
            SET ID_Visible = ?, Nombre = ?, Cantidad = ?, Precio = ?, Costo = ?,
                Tipo_unidad = ?, Stock_Minimo = ?
            WHERE ID_Producto = ? AND IsDeleted = 0;
            """,
            (
                nuevo_id_producto,
                nombre.strip(),
                cantidad_val,
                precio_val,
                costo_val,
                tipo_unidad.strip(),
                stock_min_val,
                id_producto_real,
            ),
        )
        if cur.rowcount == 0:
            raise ValueError("El producto no existe o ya fue eliminado")
        conn.commit()


def EliminarProducto(id_producto: int) -> None:
    """Marca un producto como eliminado sin borrarlo físicamente de la base de datos."""
    if not isinstance(id_producto, int) or isinstance(id_producto, bool) or id_producto <= 0:
        raise ValueError("El ID del producto es inválido")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT ID_Producto FROM Productos WHERE ID_Visible = ? AND IsDeleted = 0;",
            (id_producto,),
        )
        if cur.fetchone() is None:
            raise ValueError("El producto no existe o ya fue eliminado")

        cur.execute("UPDATE Productos SET IsDeleted = 1 WHERE ID_Visible = ?;", (id_producto,))
        conn.commit()


def RegistrarMovimiento(
    id_producto: int,
    tipo_operacion: str,
    cantidad_operacion: float,
    nota: str = "",
) -> None:
    """Registra una compra o venta y actualiza el stock del producto atómicamente."""
    if not isinstance(id_producto, int) or isinstance(id_producto, bool) or id_producto <= 0:
        raise ValueError("El ID del producto es inválido")

    if not isinstance(tipo_operacion, str):
        raise ValueError("El tipo de operación es inválido")

    tipo_operacion = tipo_operacion.strip().lower()
    if tipo_operacion not in ("venta", "compra"):
        raise ValueError("Tipo de operación inválido")

    cantidad_operacion_val = _validar_numero(cantidad_operacion, "La cantidad")
    if cantidad_operacion_val <= 0:
        raise ValueError("La cantidad debe ser mayor que cero")

    nota_limpia = (nota or "").strip()[:240]

    with _conectar() as conn:
        cur = conn.cursor()
        conn.execute("BEGIN IMMEDIATE;")
        cur.execute(
            """
            SELECT ID_Producto, Precio, Costo, Cantidad
            FROM Productos
            WHERE ID_Visible = ? AND IsDeleted = 0;
            """,
            (id_producto,),
        )
        resultado = cur.fetchone()

        if resultado is None:
            conn.rollback()
            raise ValueError("No se encontró el producto")

        id_producto_real, precio, costo, cantidad_actual = resultado

        if tipo_operacion == "venta":
            if cantidad_operacion_val > cantidad_actual:
                conn.rollback()
                raise ValueError("No hay suficiente stock")
            cambio_stock = -cantidad_operacion_val
            monto_operacion = precio * cantidad_operacion_val
        else:
            cambio_stock = cantidad_operacion_val
            monto_operacion = costo * cantidad_operacion_val

        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            cur.execute(
                "UPDATE Productos SET Cantidad = Cantidad + ? WHERE ID_Producto = ? AND IsDeleted = 0;",
                (cambio_stock, id_producto_real),
            )
            cur.execute(
                """
                INSERT INTO Historial
                    (ID_Producto, Fecha, Tipo_operacion, Cantidad_involucrada, Monto_operacion, Nota)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (
                    id_producto_real,
                    fecha,
                    tipo_operacion,
                    cantidad_operacion_val,
                    monto_operacion,
                    nota_limpia,
                ),
            )
            conn.commit()
        except sqlite3.Error:
            conn.rollback()
            raise ValueError("No se pudo guardar el movimiento. Inténtalo de nuevo.")


def CrearInforme(fecha_inicio, fecha_fin):
    """Devuelve todos los registros de historial dentro de un rango de fechas."""
    inicio = ConvertirFecha(fecha_inicio, "La fecha de inicio")
    fin = ConvertirFecha(fecha_fin, "La fecha de fin")

    if inicio > fin:
        raise ValueError("La fecha de inicio no puede ser mayor que la fecha final")

    inicio_texto = inicio.strftime("%Y-%m-%d 00:00:00")
    fin_texto = fin.strftime("%Y-%m-%d 23:59:59")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ID_Operacion, ID_Producto, Fecha, Tipo_operacion,
                   Cantidad_involucrada, Monto_operacion, COALESCE(Nota, '')
            FROM Historial
            WHERE Fecha BETWEEN ? AND ?
            ORDER BY Fecha ASC, ID_Operacion ASC;
            """,
            (inicio_texto, fin_texto),
        )
        return cur.fetchall()


def ConsultarStockInsuficiente(cantidad_minima: float):
    """Muestra los productos cuyo stock es menor o igual a una cantidad dada."""
    cantidad_minima_val = _validar_numero(cantidad_minima, "La cantidad mínima")
    if cantidad_minima_val < 0:
        raise ValueError("La cantidad mínima no puede ser negativa")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM Productos WHERE Cantidad <= ? AND IsDeleted = 0;",
            (cantidad_minima_val,),
        )
        return cur.fetchall()


def ExportarInformeExcel(fecha_inicio, fecha_fin, nombre_archivo: str) -> None:
    """Exporta el informe enriquecido (con código visible, nombre y nota) a Excel."""
    inicio = ConvertirFecha(fecha_inicio, "La fecha de inicio")
    fin = ConvertirFecha(fecha_fin, "La fecha de fin")
    if inicio > fin:
        raise ValueError("La fecha de inicio no puede ser mayor que la fecha final")

    inicio_texto = inicio.strftime("%Y-%m-%d 00:00:00")
    fin_texto = fin.strftime("%Y-%m-%d 23:59:59")

    with _conectar() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT h.ID_Operacion, p.ID_Visible, COALESCE(p.Nombre, 'Producto eliminado'),
                   h.Fecha, h.Tipo_operacion, h.Cantidad_involucrada, h.Monto_operacion,
                   COALESCE(h.Nota, '')
            FROM Historial h
            LEFT JOIN Productos p ON p.ID_Producto = h.ID_Producto
            WHERE h.Fecha BETWEEN ? AND ?
            ORDER BY h.Fecha ASC, h.ID_Operacion ASC;
            """,
            (inicio_texto, fin_texto),
        )
        registros = cur.fetchall()

    if not registros:
        raise ValueError("No hay registros en el rango de fechas especificado")

    import pandas as pd  # Importación perezosa para no penalizar el arranque

    df = pd.DataFrame(
        registros,
        columns=[
            "ID_Operacion",
            "Codigo",
            "Producto",
            "Fecha",
            "Tipo_operacion",
            "Cantidad",
            "Monto",
            "Nota",
        ],
    )
    df.to_excel(nombre_archivo, index=False)


def ExportarInventarioExcel(nombre_archivo: str) -> None:
    """Exporta el catálogo activo de inventario a un archivo Excel."""
    productos = ConsultarInventario()
    if not productos:
        raise ValueError("No hay productos activos para exportar")

    import pandas as pd  # Importación perezosa

    filas = [
        (p[0], p[1], p[2], p[7], p[5], p[3], p[4], p[2] * p[3])
        for p in productos
    ]
    df = pd.DataFrame(
        filas,
        columns=[
            "Codigo",
            "Producto",
            "Cantidad",
            "Stock_Minimo",
            "Unidad",
            "Precio_Venta",
            "Costo_Compra",
            "Valor_Inventario",
        ],
    )
    df.to_excel(nombre_archivo, index=False)


def CrearRespaldoDB(ruta_destino: str | Path) -> None:
    """Crea un respaldo consistente de inventario.db usando la API nativa de SQLite."""
    destino = Path(ruta_destino)
    if destino.resolve() == Path(DB_PATH).resolve():
        raise ValueError("El archivo de respaldo debe ser distinto a la base de datos activa")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with _conectar() as origen, closing(sqlite3.connect(str(destino))) as respaldo:
        origen.backup(respaldo)


def RestaurarRespaldoDB(ruta_origen: str | Path) -> None:
    """Valida integridad y esquema del respaldo antes de restaurarlo sobre la BD activa."""
    origen_path = Path(ruta_origen)
    if not origen_path.is_file():
        raise ValueError("El archivo de respaldo no existe")
    if origen_path.resolve() == Path(DB_PATH).resolve():
        raise ValueError("Selecciona un archivo de respaldo distinto a la base de datos activa")

    try:
        with closing(sqlite3.connect(str(origen_path))) as prueba:
            check = prueba.execute("PRAGMA integrity_check;").fetchone()
            if not check or check[0] != "ok":
                raise ValueError("El archivo de respaldo está dañado")
            tablas = {
                row[0]
                for row in prueba.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table';"
                ).fetchall()
            }
            if "Productos" not in tablas or "Historial" not in tablas:
                raise ValueError("El archivo seleccionado no es una base de datos de inventario válida")
    except sqlite3.DatabaseError:
        raise ValueError("El archivo seleccionado no es una base de datos SQLite válida")

    with closing(sqlite3.connect(str(origen_path))) as origen, _conectar() as destino:
        origen.backup(destino)

    inicializar_db()


# Se ejecuta al importar el archivo para asegurar que la base de datos exista y esté migrada.
inicializar_db()
