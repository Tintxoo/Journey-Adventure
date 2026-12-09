import json
import re
from typing import Any


_ESQUEMA = (
    """
    CREATE TABLE IF NOT EXISTS roles (
        id_rol INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        nombre_rol VARCHAR(255) NOT NULL,
        descripcion TEXT NOT NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id_usuario INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        id_rol INT NOT NULL,
        nombre_completo VARCHAR(255) NOT NULL,
        email VARCHAR(255) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        documento_identidad VARCHAR(100) NOT NULL UNIQUE,
        telefono VARCHAR(100) NOT NULL,
        intentos_fallidos INT NOT NULL DEFAULT 0,
        bloqueado_hasta DATETIME NULL,
        activo TINYINT(1) NOT NULL DEFAULT 1,
        fecha_registro DATETIME NOT NULL,
        CONSTRAINT fk_usuarios_rol FOREIGN KEY (id_rol) REFERENCES roles(id_rol),
        CONSTRAINT ck_usuarios_intentos CHECK (intentos_fallidos >= 0),
        CONSTRAINT ck_usuarios_activo CHECK (activo IN (0, 1))
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS destinos (
        id_destino INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        nombre VARCHAR(255) NOT NULL,
        pais VARCHAR(255) NOT NULL,
        ciudad VARCHAR(255) NOT NULL,
        descripcion TEXT NOT NULL,
        costo_base DECIMAL(14, 2) NOT NULL,
        disponible TINYINT(1) NOT NULL DEFAULT 1,
        fecha_creacion DATETIME NOT NULL,
        CONSTRAINT ck_destinos_disponible CHECK (disponible IN (0, 1))
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS paquetes_turisticos (
        id_paquete INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        nombre_paquete VARCHAR(255) NOT NULL,
        descripcion TEXT NOT NULL,
        fecha_inicio DATE NOT NULL,
        fecha_fin DATE NOT NULL,
        costo_total DECIMAL(14, 2) NOT NULL,
        cupos_totales INT NOT NULL,
        cupos_disponibles INT NOT NULL,
        estado VARCHAR(100) NOT NULL,
        CONSTRAINT ck_paquetes_cupos CHECK (
            cupos_totales >= 0
            AND cupos_disponibles >= 0
            AND cupos_disponibles <= cupos_totales
        ),
        CONSTRAINT ck_paquetes_fechas CHECK (fecha_fin >= fecha_inicio)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS paquete_destinos (
        id_paquete_destino INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        id_paquete INT NOT NULL,
        id_destino INT NOT NULL,
        orden_itinerario INT NOT NULL,
        dias_estadia INT NOT NULL,
        costo_asignado DECIMAL(14, 2) NOT NULL,
        CONSTRAINT fk_paquete_destinos_paquete
            FOREIGN KEY (id_paquete) REFERENCES paquetes_turisticos(id_paquete),
        CONSTRAINT fk_paquete_destinos_destino
            FOREIGN KEY (id_destino) REFERENCES destinos(id_destino),
        CONSTRAINT ck_paquete_destinos_orden CHECK (orden_itinerario > 0),
        CONSTRAINT ck_paquete_destinos_dias CHECK (dias_estadia > 0)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS actividades_paquete (
        id_actividad INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        id_paquete INT NOT NULL,
        nombre VARCHAR(255) NOT NULL,
        descripcion TEXT NOT NULL,
        dia_relativo INT NOT NULL,
        CONSTRAINT fk_actividades_paquete
            FOREIGN KEY (id_paquete) REFERENCES paquetes_turisticos(id_paquete)
            ON DELETE CASCADE,
        CONSTRAINT ck_actividades_dia CHECK (dia_relativo >= 1)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS reservas (
        id_reserva INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        codigo_reserva VARCHAR(100) NOT NULL UNIQUE,
        id_usuario INT NOT NULL,
        id_paquete INT NOT NULL,
        fecha_reserva DATETIME NOT NULL,
        cantidad_personas INT NOT NULL,
        monto_total DECIMAL(14, 2) NOT NULL,
        estado_reserva VARCHAR(100) NOT NULL,
        observaciones TEXT NULL,
        snapshot_paquete LONGTEXT NULL,
        CONSTRAINT fk_reservas_usuario
            FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
        CONSTRAINT fk_reservas_paquete
            FOREIGN KEY (id_paquete) REFERENCES paquetes_turisticos(id_paquete),
        CONSTRAINT ck_reservas_personas CHECK (cantidad_personas > 0)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS pasajeros (
        id_pasajero INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
        id_reserva INT NOT NULL,
        nombre_completo VARCHAR(255) NOT NULL,
        documento_identidad VARCHAR(100) NOT NULL,
        fecha_nacimiento DATE NOT NULL,
        telefono_contacto VARCHAR(100) NOT NULL,
        es_titular TINYINT(1) NOT NULL,
        CONSTRAINT fk_pasajeros_reserva
            FOREIGN KEY (id_reserva) REFERENCES reservas(id_reserva),
        CONSTRAINT ck_pasajeros_titular CHECK (es_titular IN (0, 1))
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
)


def crear_base_datos_mysql(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
) -> Any:
    if not re.fullmatch(r"[A-Za-z0-9_]+", database):
        raise ValueError("MYSQL_DATABASE solo puede contener letras, números y '_'.")

    import mysql.connector

    conexion_servidor = mysql.connector.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
    )
    try:
        cursor = conexion_servidor.cursor()
        try:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            conexion_servidor.commit()
        finally:
            cursor.close()
    finally:
        conexion_servidor.close()

    conexion = mysql.connector.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        autocommit=False,
        client_flags=[mysql.connector.ClientFlag.FOUND_ROWS],
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
    )
    try:
        cursor = conexion.cursor()
        try:
            for sentencia in _ESQUEMA:
                cursor.execute(sentencia)
            _asegurar_columna(conexion, "usuarios", "bloqueado_hasta", "DATETIME NULL")
            _asegurar_columna(conexion, "reservas", "snapshot_paquete", "LONGTEXT NULL")
            _completar_snapshots_reservas(conexion)
            conexion.commit()
        finally:
            cursor.close()
    except BaseException:
        conexion.close()
        raise
    return conexion


def _existe_columna(conexion: Any, tabla: str, columna: str) -> bool:
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT COUNT(*) AS cantidad
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = %s
              AND COLUMN_NAME = %s
            """,
            (tabla, columna),
        )
        return cursor.fetchone()["cantidad"] > 0
    finally:
        cursor.close()


def _asegurar_columna(
    conexion: Any,
    tabla: str,
    columna: str,
    definicion: str,
) -> None:
    if not _existe_columna(conexion, tabla, columna):
        cursor = conexion.cursor()
        try:
            cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}")
        finally:
            cursor.close()


def _completar_snapshots_reservas(conexion: Any) -> None:
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT r.id_reserva, p.id_paquete, p.nombre_paquete, p.descripcion,
                   p.fecha_inicio, p.fecha_fin, p.costo_total
            FROM reservas AS r
            JOIN paquetes_turisticos AS p ON p.id_paquete = r.id_paquete
            WHERE r.snapshot_paquete IS NULL
            """
        )
        reservas = cursor.fetchall()
    finally:
        cursor.close()

    for reserva in reservas:
        cursor = conexion.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT d.nombre, d.ciudad, d.pais, pd.orden_itinerario,
                       pd.dias_estadia
                FROM paquete_destinos AS pd
                JOIN destinos AS d ON d.id_destino = pd.id_destino
                WHERE pd.id_paquete = %s
                ORDER BY pd.orden_itinerario, pd.id_paquete_destino
                """,
                (reserva["id_paquete"],),
            )
            destinos = cursor.fetchall()
            cursor.execute(
                """
                SELECT nombre, descripcion, dia_relativo
                FROM actividades_paquete
                WHERE id_paquete = %s
                ORDER BY dia_relativo, id_actividad
                """,
                (reserva["id_paquete"],),
            )
            actividades = cursor.fetchall()
        finally:
            cursor.close()

        snapshot = {
            "nombre": reserva["nombre_paquete"],
            "descripcion": reserva["descripcion"],
            "fecha_inicio": reserva["fecha_inicio"],
            "fecha_fin": reserva["fecha_fin"],
            "costo_por_persona": reserva["costo_total"],
            "destinos": destinos,
            "actividades": actividades,
        }
        cursor = conexion.cursor()
        try:
            cursor.execute(
                "UPDATE reservas SET snapshot_paquete = %s WHERE id_reserva = %s",
                (
                    json.dumps(snapshot, ensure_ascii=False, default=str),
                    reserva["id_reserva"],
                ),
            )
        finally:
            cursor.close()