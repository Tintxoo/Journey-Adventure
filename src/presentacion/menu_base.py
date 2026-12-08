import os
import sqlite3
from collections.abc import Callable
from dataclasses import fields
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
import sys


_CAMPOS_SENSIBLES = {
    "password_hash",
    "documento_identidad",
    "telefono",
    "telefono_contacto",
}

_CAMPOS_INTERNOS = {"snapshot_paquete"}

_ETIQUETAS_CAMPOS = {
    "id_rol": "ID del rol",
    "nombre_rol": "Rol",
    "descripcion": "Descripción",
    "id_usuario": "ID del usuario",
    "nombre_completo": "Nombre",
    "email": "Correo",
    "password_hash": "Contraseña",
    "documento_identidad": "Documento",
    "telefono": "Teléfono",
    "intentos_fallidos": "Intentos fallidos",
    "bloqueado_hasta": "Bloqueado hasta",
    "activo": "Cuenta activa",
    "fecha_registro": "Fecha de registro",
    "id_destino": "ID del destino",
    "nombre": "Nombre",
    "pais": "País",
    "ciudad": "Ciudad",
    "costo_base": "Costo base",
    "disponible": "Disponible",
    "fecha_creacion": "Fecha de creación",
    "id_paquete": "ID del paquete",
    "nombre_paquete": "Paquete",
    "fecha_inicio": "Fecha de inicio",
    "fecha_fin": "Fecha de término",
    "costo_total": "Costo total",
    "cupos_totales": "Cupos totales",
    "cupos_disponibles": "Cupos disponibles",
    "estado": "Estado",
    "id_paquete_destino": "ID de la relación",
    "orden_itinerario": "Orden en el itinerario",
    "dias_estadia": "Días de estadía",
    "costo_asignado": "Costo asignado",
    "id_actividad": "ID de la actividad",
    "dia_relativo": "Día del itinerario",
    "id_reserva": "ID de la reserva",
    "codigo_reserva": "Código de reserva",
    "fecha_reserva": "Fecha de reserva",
    "cantidad_personas": "Cantidad de personas",
    "monto_total": "Monto total",
    "estado_reserva": "Estado de la reserva",
    "observaciones": "Observaciones",
    "id_pasajero": "ID del pasajero",
    "fecha_nacimiento": "Fecha de nacimiento",
    "es_titular": "Pasajero titular",
}

_TITULOS_ENTIDADES = {
    "Destino": ("DESTINO", "id_destino", "nombre"),
    "PaqueteTuristico": ("PAQUETE TURÍSTICO", "id_paquete", "nombre_paquete"),
    "PaqueteDestino": ("RELACIÓN PAQUETE-DESTINO", "id_paquete_destino", ""),
    "ActividadPaquete": ("ACTIVIDAD", "id_actividad", "nombre"),
    "Reserva": ("RESERVA", "id_reserva", "codigo_reserva"),
    "Pasajero": ("PASAJERO", "id_pasajero", "nombre_completo"),
    "Usuario": ("USUARIO", "id_usuario", "nombre_completo"),
    "Rol": ("ROL", "id_rol", "nombre_rol"),
}


def _formatear_valor(valor: object) -> str:
    if valor is None:
        return "-"
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, Enum):
        return str(valor.value)
    return str(valor)


def pedir_texto(mensaje: str, valor_actual: str | None = None) -> str:
    while True:
        sufijo = f" [{valor_actual}]" if valor_actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if valor:
            return valor
        if valor_actual is not None:
            return valor_actual
        print("El valor es obligatorio.")


def pedir_entero(
    mensaje: str,
    valor_actual: int | None = None,
    minimo: int | None = None,
) -> int:
    while True:
        sufijo = f" [{valor_actual}]" if valor_actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        try:
            resultado = valor_actual if not valor and valor_actual is not None else int(valor)
        except ValueError:
            print("Ingresa un número entero válido.")
            continue
        if resultado is None or (minimo is not None and resultado < minimo):
            print(f"El valor debe ser mayor o igual a {minimo}.")
            continue
        return resultado


def pedir_decimal(mensaje: str, valor_actual: Decimal | None = None) -> Decimal:
    while True:
        sufijo = f" [{valor_actual}]" if valor_actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        try:
            resultado = (
                valor_actual
                if not valor and valor_actual is not None
                else Decimal(valor)
            )
            if not resultado.is_finite() or resultado < Decimal("0"):
                print("El valor debe ser un número finito mayor o igual a cero.")
                continue
            return resultado
        except (ValueError, ArithmeticError):
            print("Ingresa un valor decimal válido.")


def pedir_fecha(mensaje: str, valor_actual: date | None = None) -> date:
    while True:
        sufijo = f" [{valor_actual.isoformat()}]" if valor_actual is not None else ""
        valor = input(f"{mensaje} (AAAA-MM-DD){sufijo}: ").strip()
        if not valor and valor_actual is not None:
            return valor_actual
        try:
            return date.fromisoformat(valor)
        except ValueError:
            print("Ingresa una fecha válida con formato AAAA-MM-DD.")


def pedir_booleano(mensaje: str, valor_actual: bool) -> bool:
    predeterminado = "s" if valor_actual else "n"
    while True:
        valor = input(f"{mensaje} (s/n) [{predeterminado}]: ").strip().casefold()
        if not valor:
            return valor_actual
        if valor in ("s", "si", "sí"):
            return True
        if valor in ("n", "no"):
            return False
        print("Responde s o n.")


def mostrar_entidades(entidades: list[object]) -> None:
    if not entidades:
        print("No hay registros para mostrar.")
        return
    print(f"\nRegistros encontrados: {len(entidades)}")
    for entidad in entidades:
        nombre_tipo, campo_id, campo_titulo = _TITULOS_ENTIDADES.get(
            type(entidad).__name__,
            ("REGISTRO", "", ""),
        )
        identificador = getattr(entidad, campo_id, None) if campo_id else None
        titulo = f"{nombre_tipo} #{identificador or '-'}"
        valor_titulo = getattr(entidad, campo_titulo, "") if campo_titulo else ""
        if valor_titulo:
            titulo = f"{titulo} - {valor_titulo}"

        detalles = [
            (
                _ETIQUETAS_CAMPOS.get(campo.name, campo.name.replace("_", " ").capitalize()),
                "[oculto]"
                if campo.name in _CAMPOS_SENSIBLES
                else _formatear_valor(getattr(entidad, campo.name)),
            )
            for campo in fields(entidad)
            if campo.name != campo_id and campo.name not in _CAMPOS_INTERNOS
        ]
        ancho_etiqueta = max(len(etiqueta) for etiqueta, _ in detalles)
        print(f"\n{titulo}")
        print("-" * len(titulo))
        for etiqueta, valor in detalles:
            print(f"  {etiqueta:<{ancho_etiqueta}} : {valor}")


def ejecutar_accion(accion: Callable[[], None]) -> None:
    try:
        accion()
    except KeyboardInterrupt:
        print("Operación cancelada.")
    except (ValueError, LookupError, sqlite3.IntegrityError) as error:
        print(f"No se pudo completar la operación: {error}")


def limpiar_terminal() -> None:
    if sys.stdout.isatty():
        os.system("cls" if os.name == "nt" else "clear")


def pausar() -> None:
    input("\nPresiona Enter para continuar...")
