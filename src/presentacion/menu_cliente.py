from calendar import monthrange
from dataclasses import replace
from datetime import date, timedelta
import json
from uuid import uuid4

from src.dominio import (
    ActividadPaquete,
    PaqueteDestino,
    PaqueteTuristico,
    Pasajero,
    Reserva,
    Usuario,
)
from src.persistencia import (
    ActividadPaqueteDAO,
    DestinoDAO,
    PaqueteDestinoDAO,
    PaqueteTuristicoDAO,
    PasajeroDAO,
    ReservaDAO,
    RepositorioSQLite,
    UsuarioDAO,
)
from .menu_base import (
    ejecutar_accion,
    limpiar_terminal,
    mostrar_entidades,
    pausar,
    pedir_booleano,
    pedir_entero,
    pedir_fecha,
    pedir_texto,
)


class MenuCliente:
    def __init__(
        self,
        repositorio: RepositorioSQLite,
        usuario_actual: Usuario | None = None,
    ) -> None:
        self.repositorio = repositorio
        self.actividades = ActividadPaqueteDAO(repositorio)
        self.destinos = DestinoDAO(repositorio)
        self.paquete_destinos = PaqueteDestinoDAO(repositorio)
        self.paquetes = PaqueteTuristicoDAO(repositorio)
        self.reservas = ReservaDAO(repositorio)
        self.pasajeros = PasajeroDAO(repositorio)
        self.usuarios = UsuarioDAO(repositorio)
        self.usuario_actual = usuario_actual

    def ejecutar(self) -> None:
        acciones = {
            "1": ("Consultar destinos", self._listar_destinos),
            "2": ("Consultar paquetes", self._listar_paquetes),
            "3": ("Ver avance de paquete", self._consultar_avance),
            "4": ("Crear reserva", self._crear_reserva),
            "5": ("Mis paquetes reservados", self._listar_paquetes_reservados),
            "6": ("Cancelar una reserva", self._cancelar_reserva),
        }
        while True:
            limpiar_terminal()
            print("\n--- Menú Cliente ---")
            if self.usuario_actual is None:
                print("Cliente activo: ninguno")
            else:
                print(f"Cliente activo: {self.usuario_actual.nombre_completo}")
            for opcion, (etiqueta, _) in acciones.items():
                print(f"{opcion}. {etiqueta}")
            print("0. Volver al menú principal")
            opcion = input("Selecciona una opción: ").strip()
            if opcion == "0":
                return
            accion = acciones.get(opcion)
            if accion is None:
                print("Opción no válida.")
                pausar()
            else:
                limpiar_terminal()
                ejecutar_accion(accion[1])
                pausar()


    def _listar_destinos(self) -> None:
        disponibles = [destino for destino in self.destinos.listar() if destino.disponible]
        mostrar_entidades(disponibles)

    def _listar_paquetes(self) -> None:
        self._mostrar_paquetes_por_destino()

    @staticmethod
    def _sumar_meses(fecha: date, meses: int) -> date:
        indice_mes = fecha.month - 1 + meses
        anio = fecha.year + indice_mes // 12
        mes = indice_mes % 12 + 1
        dia = min(fecha.day, monthrange(anio, mes)[1])
        return date(anio, mes, dia)

    @classmethod
    def _rango_fechas_reservables(
        cls,
        fecha_actual: date | None = None,
    ) -> tuple[date, date]:
        hoy = fecha_actual or date.today()
        return hoy + timedelta(days=1), cls._sumar_meses(hoy, 2)

    def _paquetes_disponibles(
        self,
        fecha_inicio_minima: date | None = None,
        fecha_inicio_maxima: date | None = None,
    ) -> list[PaqueteTuristico]:
        destinos = {
            destino.id_destino: destino for destino in self.destinos.listar()
        }
        asignaciones_por_paquete: dict[int, list[PaqueteDestino]] = {}
        for asignacion in self.paquete_destinos.listar():
            asignaciones_por_paquete.setdefault(
                asignacion.id_paquete,
                [],
            ).append(asignacion)

        return [
            paquete
            for paquete in self.paquetes.listar()
            if paquete.estado.casefold() == "disponible"
            and paquete.cupos_disponibles > 0
            and paquete.fecha_inicio > date.today()
            and (
                fecha_inicio_minima is None
                or paquete.fecha_inicio >= fecha_inicio_minima
            )
            and (
                fecha_inicio_maxima is None
                or paquete.fecha_inicio <= fecha_inicio_maxima
            )
            and bool(asignaciones_por_paquete.get(paquete.id_paquete))
            and all(
                asignacion.id_destino in destinos
                and destinos[asignacion.id_destino].disponible
                for asignacion in asignaciones_por_paquete[paquete.id_paquete]
            )
        ]

    def _mostrar_paquetes_por_destino(
        self,
        para_reserva: bool = False,
    ) -> list[PaqueteTuristico]:
        if para_reserva:
            fecha_inicio_minima, fecha_inicio_maxima = (
                self._rango_fechas_reservables()
            )
            paquetes = self._paquetes_disponibles(
                fecha_inicio_minima,
                fecha_inicio_maxima,
            )
            print(
                "\nSe permiten viajes con inicio entre "
                f"{fecha_inicio_minima:%d/%m/%Y} y "
                f"{fecha_inicio_maxima:%d/%m/%Y}."
            )
        else:
            paquetes = self._paquetes_disponibles()
        if not paquetes:
            if para_reserva:
                print("No hay paquetes reservables dentro de ese rango.")
            else:
                print("No hay paquetes disponibles.")
            return []

        destinos = {destino.id_destino: destino for destino in self.destinos.listar()}
        paquetes_por_destino: dict[int, dict[int, PaqueteTuristico]] = {}
        for paquete in paquetes:
            asignaciones = sorted(
                self.paquete_destinos.listar_por_paquete(paquete.id_paquete),
                key=lambda asignacion: asignacion.orden_itinerario,
            )
            for asignacion in asignaciones:
                if asignacion.id_destino not in destinos:
                    continue
                paquetes_por_destino.setdefault(asignacion.id_destino, {})[
                    paquete.id_paquete
                ] = paquete

        print(f"\nPaquetes disponibles: {len(paquetes)}")
        for id_destino in sorted(
            paquetes_por_destino,
            key=lambda identificador: destinos[identificador].nombre.casefold(),
        ):
            destino = destinos[id_destino]
            estado_destino = "" if destino.disponible else " (no disponible)"
            print(
                f"\n{destino.nombre} — {destino.ciudad}, {destino.pais}"
                f"{estado_destino}"
            )
            if destino.descripcion:
                print(f"  {destino.descripcion}")
            for paquete in sorted(
                paquetes_por_destino[id_destino].values(),
                key=lambda elemento: elemento.fecha_inicio,
            ):
                self._mostrar_paquete_disponible(paquete)

        return paquetes

    def _mostrar_paquete_disponible(self, paquete: PaqueteTuristico) -> None:
        print(f"  ID {paquete.id_paquete} — {paquete.nombre_paquete}")
        print(
            f"    Fechas: {paquete.fecha_inicio:%d/%m/%Y} al "
            f"{paquete.fecha_fin:%d/%m/%Y} | "
            f"Costo por persona: {paquete.costo_total} | "
            f"Cupos: {paquete.cupos_disponibles}"
        )
        if paquete.descripcion:
            print(f"    {paquete.descripcion}")
        actividades = sorted(
            self.actividades.listar_por_paquete(paquete.id_paquete),
            key=lambda actividad: actividad.dia_relativo,
        )
        if actividades:
            resumen = ", ".join(
                f"Día {actividad.dia_relativo}: {actividad.nombre}"
                for actividad in actividades
            )
            print(f"    Actividades: {resumen}")

    def _consultar_avance(self) -> None:
        if self.usuario_actual is None:
            raise ValueError("Inicia sesión para consultar tus paquetes reservados.")

        reservas_activas = [
            reserva
            for reserva in self.reservas.listar_por_usuario(
                self.usuario_actual.id_usuario
            )
            if reserva.estado_reserva.strip().casefold()
            not in {"cancelada", "anulada"}
        ]
        for reserva in reservas_activas:
            paquete = self.paquetes.obtener_por_id(reserva.id_paquete)
            if paquete is None:
                raise LookupError(
                    f"No existe el paquete asociado a la reserva "
                    f"{reserva.codigo_reserva}."
                )
            snapshot = self._leer_snapshot(reserva)
            nombre = snapshot.get("nombre", paquete.nombre_paquete)
            inicio = snapshot.get("fecha_inicio", paquete.fecha_inicio.isoformat())
            fin = snapshot.get("fecha_fin", paquete.fecha_fin.isoformat())
            print(
                f"ID de reserva {reserva.id_reserva} — {nombre} | "
                f"{date.fromisoformat(inicio):%d/%m/%Y} al "
                f"{date.fromisoformat(fin):%d/%m/%Y}"
            )

        if not reservas_activas:
            print("No tienes paquetes reservados activos para consultar.")
            return

        identificador = pedir_entero("ID de la reserva", minimo=1)
        reserva = next(
            (item for item in reservas_activas if item.id_reserva == identificador),
            None,
        )
        if reserva is None:
            raise ValueError(
                "Solo puedes consultar reservas de tu propia cuenta."
            )
        paquete = self.paquetes.obtener_por_id(reserva.id_paquete)
        if paquete is None:
            raise LookupError(
                f"No existe el paquete asociado a la reserva "
                f"{reserva.codigo_reserva}."
            )
        snapshot = self._leer_snapshot(reserva)
        if snapshot:
            paquete = replace(
                paquete,
                nombre_paquete=snapshot["nombre"],
                fecha_inicio=date.fromisoformat(snapshot["fecha_inicio"]),
                fecha_fin=date.fromisoformat(snapshot["fecha_fin"]),
            )
            actividades = [
                ActividadPaquete(
                    id_paquete=paquete.id_paquete,
                    nombre=actividad["nombre"],
                    descripcion=actividad["descripcion"],
                    dia_relativo=actividad["dia_relativo"],
                )
                for actividad in snapshot["actividades"]
            ]
            avance = paquete.calcular_avance(actividades)
        else:
            avance = self.paquetes.obtener_avance(paquete.id_paquete)
        print(
            f"\nAvance de {paquete.nombre_paquete} "
            f"(reserva {reserva.codigo_reserva}): "
            f"{avance.porcentaje_completado:.1f}%"
        )
        print("Etapa actual:")
        mostrar_entidades([actividad.actividad for actividad in avance.etapa_actual])
        print("Próxima actividad:")
        if avance.proxima_actividad is None:
            print("No hay actividades pendientes.")
        else:
            mostrar_entidades([avance.proxima_actividad.actividad])
        for programada in avance.actividades:
            print(
                f"{programada.fecha_programada} - "
                f"{programada.actividad.nombre}: {programada.estado.value}"
            )

    def _crear_reserva(self) -> None:
        if self.usuario_actual is None:
            raise ValueError("Registra o selecciona un cliente antes de reservar.")
        paquetes_disponibles = self._mostrar_paquetes_por_destino(
            para_reserva=True
        )
        if not paquetes_disponibles:
            return
        id_paquete = pedir_entero("ID del paquete", minimo=1)
        paquete = self.paquetes.obtener_por_id(id_paquete)
        if paquete is None:
            raise LookupError(f"No existe paquete con ID {id_paquete}.")
        if not any(
            disponible.id_paquete == id_paquete
            for disponible in paquetes_disponibles
        ):
            raise LookupError(
                f"El paquete con ID {id_paquete} no está disponible para reservar."
            )
        cantidad = pedir_entero("Cantidad de personas", minimo=1)
        if (
            paquete.estado.casefold() != "disponible"
            or not paquete.verificar_disponibilidad(cantidad)
        ):
            raise ValueError("El paquete no tiene suficientes cupos disponibles.")

        datos_pasajeros = []
        for numero in range(cantidad):
            print(f"Datos del pasajero {numero + 1}:")
            autocompletar = numero == 0 and pedir_booleano(
                "¿Autocompletar con los datos de tu cuenta?",
                False,
            )
            if autocompletar:
                print("Se usarán tus datos de cuenta para el pasajero titular.")
                datos_pasajeros.append(
                    {
                        "nombre_completo": self.usuario_actual.nombre_completo,
                        "documento_identidad": self.usuario_actual.documento_identidad,
                        "fecha_nacimiento": pedir_fecha("Fecha de nacimiento"),
                        "telefono_contacto": self.usuario_actual.telefono,
                    }
                )
            else:
                datos_pasajeros.append(
                    {
                        "nombre_completo": pedir_texto("Nombre completo"),
                        "documento_identidad": pedir_texto("Documento de identidad"),
                        "fecha_nacimiento": pedir_fecha("Fecha de nacimiento"),
                        "telefono_contacto": pedir_texto("Teléfono de contacto", ""),
                    }
                )

        with self.repositorio.transaccion():
            fecha_inicio_minima, fecha_inicio_maxima = (
                self._rango_fechas_reservables()
            )
            paquete = self.paquetes.obtener_por_id(id_paquete)
            if paquete is None:
                raise LookupError(f"No existe paquete con ID {id_paquete}.")
            if not (
                paquete.estado.casefold() == "disponible"
                and paquete.verificar_disponibilidad(cantidad)
                and fecha_inicio_minima
                <= paquete.fecha_inicio
                <= fecha_inicio_maxima
            ):
                raise ValueError(
                    "El paquete ya no está disponible para las fechas o "
                    "la cantidad solicitada."
                )
            asignaciones = self.paquete_destinos.listar_por_paquete(id_paquete)
            destinos_actuales = {
                destino.id_destino: destino
                for destino in self.destinos.listar()
            }
            if not asignaciones or any(
                asignacion.id_destino not in destinos_actuales
                or not destinos_actuales[asignacion.id_destino].disponible
                for asignacion in asignaciones
            ):
                raise ValueError(
                    "El paquete necesita destinos asociados que estén disponibles."
                )

            reserva = Reserva(
                codigo_reserva=uuid4().hex[:12].upper(),
                id_usuario=self.usuario_actual.id_usuario,
                id_paquete=id_paquete,
                cantidad_personas=cantidad,
                monto_total=paquete.costo_total * cantidad,
                estado_reserva="confirmada",
                snapshot_paquete=self._crear_snapshot_paquete(paquete),
            )
            creada = self.reservas.crear(reserva)
            paquete.descontar_cupos(cantidad)
            self.paquetes.actualizar(paquete)
            for numero, datos in enumerate(datos_pasajeros):
                self.pasajeros.crear(
                    Pasajero(
                        id_reserva=creada.id_reserva,
                        **datos,
                        es_titular=numero == 0,
                    )
                )
        print(f"Reserva confirmada. Código: {creada.codigo_reserva}.")

    def _crear_snapshot_paquete(self, paquete: PaqueteTuristico) -> str:
        destinos = {
            destino.id_destino: destino for destino in self.destinos.listar()
        }
        asignaciones = sorted(
            self.paquete_destinos.listar_por_paquete(paquete.id_paquete),
            key=lambda asignacion: asignacion.orden_itinerario,
        )
        actividades = sorted(
            self.actividades.listar_por_paquete(paquete.id_paquete),
            key=lambda actividad: actividad.dia_relativo,
        )
        contenido = {
            "nombre": paquete.nombre_paquete,
            "descripcion": paquete.descripcion,
            "fecha_inicio": paquete.fecha_inicio.isoformat(),
            "fecha_fin": paquete.fecha_fin.isoformat(),
            "costo_por_persona": str(paquete.costo_total),
            "destinos": [
                {
                    "nombre": destinos[asignacion.id_destino].nombre,
                    "ciudad": destinos[asignacion.id_destino].ciudad,
                    "pais": destinos[asignacion.id_destino].pais,
                    "orden_itinerario": asignacion.orden_itinerario,
                    "dias_estadia": asignacion.dias_estadia,
                }
                for asignacion in asignaciones
            ],
            "actividades": [
                {
                    "nombre": actividad.nombre,
                    "descripcion": actividad.descripcion,
                    "dia_relativo": actividad.dia_relativo,
                }
                for actividad in actividades
            ],
        }
        return json.dumps(contenido, ensure_ascii=False)

    @staticmethod
    def _leer_snapshot(reserva: Reserva) -> dict:
        if reserva.snapshot_paquete is None:
            return {}
        contenido = json.loads(reserva.snapshot_paquete)
        if not isinstance(contenido, dict):
            raise ValueError("El detalle guardado de la reserva no es válido.")
        return contenido

    def _listar_paquetes_reservados(self) -> None:
        if self.usuario_actual is None:
            raise ValueError("Registra o selecciona un cliente primero.")
        reservas = self.reservas.listar_por_usuario(self.usuario_actual.id_usuario)
        if not reservas:
            print("No tienes paquetes reservados.")
            return

        destinos = {
            destino.id_destino: destino for destino in self.destinos.listar()
        }
        for reserva in reservas:
            paquete = self.paquetes.obtener_por_id(reserva.id_paquete)
            if paquete is None:
                raise LookupError(
                    f"No existe el paquete asociado a la reserva "
                    f"{reserva.codigo_reserva}."
                )

            snapshot = self._leer_snapshot(reserva)
            nombre_paquete = snapshot.get("nombre", paquete.nombre_paquete)
            fecha_inicio = date.fromisoformat(
                snapshot.get("fecha_inicio", paquete.fecha_inicio.isoformat())
            )
            fecha_fin = date.fromisoformat(
                snapshot.get("fecha_fin", paquete.fecha_fin.isoformat())
            )
            print(f"\nRESERVA {reserva.codigo_reserva} (ID {reserva.id_reserva})")
            print(f"  Estado de la reserva: {reserva.estado_reserva}")
            print(f"  Fecha de reserva: {reserva.fecha_reserva:%d/%m/%Y}")
            print(f"  Viaje: {nombre_paquete}")
            print(
                f"  Fechas del viaje: {fecha_inicio:%d/%m/%Y} al "
                f"{fecha_fin:%d/%m/%Y}"
            )
            if "costo_por_persona" in snapshot:
                print(
                    "  Costo por persona al reservar: "
                    f"{snapshot['costo_por_persona']}"
                )
            print(f"  Estado del paquete: {paquete.estado}")
            print(f"  Total: {reserva.monto_total}")

            destinos_snapshot = snapshot.get("destinos")
            print("  Destinos:")
            if destinos_snapshot is not None:
                if not destinos_snapshot:
                    print("    Sin destinos asociados.")
                for destino in destinos_snapshot:
                    print(
                        f"    - {destino['nombre']} "
                        f"({destino['ciudad']}, {destino['pais']})"
                    )
            else:
                asignaciones = sorted(
                    self.paquete_destinos.listar_por_paquete(paquete.id_paquete),
                    key=lambda asignacion: asignacion.orden_itinerario,
                )
                if not asignaciones:
                    print("    Sin destinos asociados.")
                for asignacion in asignaciones:
                    destino = destinos.get(asignacion.id_destino)
                    if destino is not None:
                        print(
                            f"    - {destino.nombre} "
                            f"({destino.ciudad}, {destino.pais})"
                        )

            actividades_snapshot = snapshot.get("actividades")
            if actividades_snapshot is not None:
                if actividades_snapshot:
                    print("  Itinerario:")
                    for actividad in actividades_snapshot:
                        fecha = fecha_inicio + timedelta(
                            days=actividad["dia_relativo"] - 1
                        )
                        print(f"    - {fecha:%d/%m/%Y}: {actividad['nombre']}")
            else:
                actividades = sorted(
                    self.actividades.listar_por_paquete(paquete.id_paquete),
                    key=lambda actividad: actividad.dia_relativo,
                )
                if actividades:
                    print("  Itinerario:")
                    for actividad in actividades:
                        fecha = actividad.fecha_programada(paquete.fecha_inicio)
                        print(f"    - {fecha:%d/%m/%Y}: {actividad.nombre}")

            pasajeros = self.pasajeros.listar_por_reserva(reserva.id_reserva)
            print(f"  Pasajeros incluidos ({len(pasajeros)}):")
            for pasajero in pasajeros:
                tipo = "titular" if pasajero.es_titular else "acompañante"
                print(f"    - {pasajero.nombre_completo} ({tipo})")

    def _cancelar_reserva(self) -> None:
        if self.usuario_actual is None:
            raise ValueError("Inicia sesión para cancelar una reserva.")
        reservas_activas = [
            reserva
            for reserva in self.reservas.listar_por_usuario(
                self.usuario_actual.id_usuario
            )
            if reserva.estado_reserva.strip().casefold()
            not in {"cancelada", "anulada"}
        ]
        if not reservas_activas:
            print("No tienes reservas activas para cancelar.")
            return

        print("Reservas que pueden cancelarse:")
        cancelables = []
        hoy = date.today()
        for reserva in reservas_activas:
            paquete = self.paquetes.obtener_por_id(reserva.id_paquete)
            if paquete is None:
                continue
            snapshot = self._leer_snapshot(reserva)
            fecha_inicio = date.fromisoformat(
                snapshot.get("fecha_inicio", paquete.fecha_inicio.isoformat())
            )
            if fecha_inicio > hoy:
                cancelables.append(reserva)
                print(
                    f"  ID {reserva.id_reserva} — {reserva.codigo_reserva} | "
                    f"{snapshot.get('nombre', paquete.nombre_paquete)} | "
                    f"inicio {fecha_inicio:%d/%m/%Y}"
                )
        if not cancelables:
            print("No tienes reservas cancelables antes del inicio del viaje.")
            return

        identificador = pedir_entero("ID de la reserva", minimo=1)
        reserva = next(
            (item for item in cancelables if item.id_reserva == identificador),
            None,
        )
        if reserva is None:
            raise ValueError("Solo puedes cancelar una de tus reservas futuras.")
        if not pedir_booleano(
            "¿Confirmas la cancelación? No se calculará un reembolso",
            False,
        ):
            print("Cancelación descartada.")
            return
        self.repositorio.cancelar_reserva(identificador)
        print("Reserva cancelada. El sistema no calcula reembolsos.")
