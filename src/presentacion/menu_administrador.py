from decimal import Decimal
from collections.abc import Callable

from src.dominio import (
    ActividadPaquete,
    Destino,
    PaqueteDestino,
    PaqueteTuristico,
    Rol,
    Usuario,
)
from src.persistencia import (
    ActividadPaqueteDAO,
    DestinoDAO,
    PaqueteDestinoDAO,
    PaqueteTuristicoDAO,
    ReservaDAO,
    PasajeroDAO,
    RepositorioSQLite,
    UsuarioDAO,
)
from .menu_base import (
    ejecutar_accion,
    limpiar_terminal,
    mostrar_entidades,
    pausar,
    pedir_booleano,
    pedir_decimal,
    pedir_entero,
    pedir_fecha,
    pedir_texto,
)


class MenuAdministrador:
    def __init__(
        self,
        repositorio: RepositorioSQLite,
        usuario_actual: Usuario | None = None,
    ) -> None:
        self.destinos = DestinoDAO(repositorio)
        self.paquetes = PaqueteTuristicoDAO(repositorio)
        self.paquete_destinos = PaqueteDestinoDAO(repositorio)
        self.actividades = ActividadPaqueteDAO(repositorio)
        self.reservas = ReservaDAO(repositorio)
        self.pasajeros = PasajeroDAO(repositorio)
        self.usuarios = UsuarioDAO(repositorio)
        self.repositorio = repositorio
        self.usuario_actual = usuario_actual

    def ejecutar(self) -> None:
        while True:
            limpiar_terminal()
            print("\n--- Menú Administrador ---")
            print("1. Gestionar destinos")
            print("2. Gestionar paquetes")
            print("3. Gestionar reservas")
            print("4. Gestionar usuarios")
            print("0. Volver al menú principal")
            opcion = input("Selecciona una opción: ").strip()
            if opcion == "1":
                self._menu_destinos()
            elif opcion == "2":
                self._menu_paquetes()
            elif opcion == "3":
                self._menu_reservas()
            elif opcion == "4":
                self._menu_usuarios()
            elif opcion == "0":
                return
            else:
                print("Opción no válida.")
                pausar()

    def _menu_destinos(self) -> None:
        acciones = {
            "1": ("Listar destinos", self._listar_destinos),
            "2": ("Crear destino", self._crear_destino),
            "3": ("Actualizar destino", self._actualizar_destino),
            "4": ("Desactivar destino", self._eliminar_destino),
        }
        self._menu_operaciones("Destinos", acciones)

    def _menu_paquetes(self) -> None:
        acciones = {
            "1": ("Listar paquetes", self._listar_paquetes),
            "2": ("Crear paquete", self._crear_paquete),
            "3": ("Actualizar paquete", self._actualizar_paquete),
            "4": ("Eliminar paquete", self._eliminar_paquete),
            "5": ("Agregar destino a paquete", self._agregar_destino),
            "6": ("Eliminar destino de paquete", self._eliminar_destino_paquete),
            "7": ("Listar destinos de paquete", self._listar_destinos_paquete),
            "8": ("Calcular costo del paquete", self._calcular_costo_paquete),
            "9": ("Agregar actividad", self._agregar_actividad),
            "10": ("Actualizar actividad", self._actualizar_actividad),
            "11": ("Eliminar actividad", self._eliminar_actividad),
            "12": ("Consultar avance", self._consultar_avance),
        }
        self._menu_operaciones("Paquetes e itinerarios", acciones)

    def _menu_reservas(self) -> None:
        acciones = {
            "1": ("Listar reservas", self._listar_reservas),
            "2": ("Cancelar reserva", self._cancelar_reserva),
            "3": ("Listar pasajeros de una reserva", self._listar_pasajeros),
        }
        self._menu_operaciones("Reservas", acciones)

    def _menu_usuarios(self) -> None:
        acciones = {
            "1": ("Listar usuarios", self._listar_usuarios),
            "2": ("Activar o desactivar usuario", self._cambiar_estado_usuario),
            "3": ("Desbloquear usuario", self._desbloquear_usuario),
        }
        self._menu_operaciones("Usuarios", acciones)

    def _listar_reservas(self) -> None:
        mostrar_entidades(self.reservas.listar())

    def _cancelar_reserva(self) -> None:
        identificador = pedir_entero("ID de la reserva", minimo=1)
        self.repositorio.cancelar_reserva(identificador)
        print("Reserva cancelada y cupos restaurados.")

    def _listar_pasajeros(self) -> None:
        identificador = pedir_entero("ID de la reserva", minimo=1)
        mostrar_entidades(self.pasajeros.listar_por_reserva(identificador))

    def _listar_usuarios(self) -> None:
        mostrar_entidades(self.usuarios.listar())

    def _cambiar_estado_usuario(self) -> None:
        identificador = pedir_entero("ID del usuario", minimo=1)
        usuario = self.usuarios.obtener_por_id(identificador)
        if usuario is None:
            raise LookupError(f"No existe usuario con ID {identificador}.")
        nuevo_estado = pedir_booleano("Cuenta activa", usuario.activo)
        if usuario.activo and not nuevo_estado:
            rol = self.repositorio.obtener(Rol, usuario.id_rol)
            if rol is not None and rol.nombre_rol.strip().casefold() == "administrador":
                total_administradores_activos = 0
                for cuenta in self.usuarios.listar():
                    rol_cuenta = self.repositorio.obtener(Rol, cuenta.id_rol)
                    if (
                        cuenta.activo
                        and rol_cuenta is not None
                        and rol_cuenta.nombre_rol.strip().casefold()
                        == "administrador"
                    ):
                        total_administradores_activos += 1
                if total_administradores_activos <= 1:
                    raise ValueError(
                        "No puedes desactivar el último administrador activo."
                    )
        if (
            self.usuario_actual is not None
            and usuario.id_usuario == self.usuario_actual.id_usuario
            and not nuevo_estado
        ):
            raise ValueError("No puedes desactivar tu propia cuenta.")
        usuario.activo = nuevo_estado
        self.usuarios.actualizar(usuario)
        print("Estado del usuario actualizado.")

    def _desbloquear_usuario(self) -> None:
        identificador = pedir_entero("ID del usuario", minimo=1)
        usuario = self.usuarios.obtener_por_id(identificador)
        if usuario is None:
            raise LookupError(f"No existe usuario con ID {identificador}.")
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
        self.usuarios.actualizar(usuario)
        print("Usuario desbloqueado.")

    def _menu_operaciones(
        self,
        titulo: str,
        acciones: dict[str, tuple[str, Callable[[], None]]],
    ) -> None:
        while True:
            limpiar_terminal()
            print(f"\n--- {titulo} ---")
            for opcion, (etiqueta, _) in acciones.items():
                print(f"{opcion}. {etiqueta}")
            print("0. Volver")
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
        mostrar_entidades(self.destinos.listar())

    def _crear_destino(self) -> None:
        destino = Destino(
            nombre=pedir_texto("Nombre"),
            pais=pedir_texto("País"),
            ciudad=pedir_texto("Ciudad"),
            descripcion=pedir_texto("Descripción", ""),
            costo_base=pedir_decimal("Costo base", Decimal("0")),
        )
        creado = self.destinos.crear(destino)
        print(f"Destino creado con ID {creado.id_destino}.")

    def _actualizar_destino(self) -> None:
        identificador = pedir_entero("ID del destino", minimo=1)
        destino = self.destinos.obtener_por_id(identificador)
        if destino is None:
            raise LookupError(f"No existe destino con ID {identificador}.")
        destino.nombre = pedir_texto("Nombre", destino.nombre)
        destino.pais = pedir_texto("País", destino.pais)
        destino.ciudad = pedir_texto("Ciudad", destino.ciudad)
        destino.descripcion = pedir_texto("Descripción", destino.descripcion)
        destino.costo_base = pedir_decimal("Costo base", destino.costo_base)
        destino.disponible = pedir_booleano("Disponible", destino.disponible)
        self.destinos.actualizar(destino)
        print("Destino actualizado.")

    def _eliminar_destino(self) -> None:
        identificador = pedir_entero("ID del destino", minimo=1)
        if self.destinos.eliminar(identificador):
            print("Destino desactivado.")
        else:
            print("No se encontró el destino.")

    def _listar_paquetes(self) -> None:
        mostrar_entidades(self.paquetes.listar())

    def _crear_paquete(self) -> None:
        cupos = pedir_entero("Cupos totales", minimo=0)
        paquete = PaqueteTuristico(
            nombre_paquete=pedir_texto("Nombre del paquete"),
            descripcion=pedir_texto("Descripción", ""),
            fecha_inicio=pedir_fecha("Fecha de inicio"),
            fecha_fin=pedir_fecha("Fecha de término"),
            costo_total=pedir_decimal("Costo por persona"),
            cupos_totales=cupos,
            cupos_disponibles=cupos,
            estado=self._pedir_estado_paquete("disponible"),
        )
        creado = self.paquetes.crear(paquete)
        print(f"Paquete creado con ID {creado.id_paquete}.")

    def _actualizar_paquete(self) -> None:
        identificador = pedir_entero("ID del paquete", minimo=1)
        paquete = self.paquetes.obtener_por_id(identificador)
        if paquete is None:
            raise LookupError(f"No existe paquete con ID {identificador}.")
        paquete.nombre_paquete = pedir_texto("Nombre", paquete.nombre_paquete)
        paquete.descripcion = pedir_texto("Descripción", paquete.descripcion)
        paquete.fecha_inicio = pedir_fecha("Fecha de inicio", paquete.fecha_inicio)
        paquete.fecha_fin = pedir_fecha("Fecha de término", paquete.fecha_fin)
        paquete.costo_total = pedir_decimal(
            "Costo por persona",
            paquete.costo_total,
        )
        cupos_reservados = self.repositorio.cupos_reservados(identificador)
        paquete.cupos_totales = pedir_entero(
            "Cupos totales",
            paquete.cupos_totales,
            minimo=cupos_reservados,
        )
        paquete.cupos_disponibles = paquete.cupos_totales - cupos_reservados
        paquete.estado = self._pedir_estado_paquete(paquete.estado)
        self.paquetes.actualizar(paquete)
        print("Paquete actualizado.")

    def _eliminar_paquete(self) -> None:
        identificador = pedir_entero("ID del paquete", minimo=1)
        if self.paquetes.eliminar(identificador):
            print("Paquete eliminado.")
        else:
            print("No se encontró el paquete.")

    def _agregar_destino(self) -> None:
        id_paquete = pedir_entero("ID del paquete", minimo=1)
        paquete = self.paquetes.obtener_por_id(id_paquete)
        if paquete is None:
            raise LookupError(f"No existe paquete con ID {id_paquete}.")
        id_destino = pedir_entero("ID del destino", minimo=1)
        destino = self.destinos.obtener_por_id(id_destino)
        if destino is None or not destino.disponible:
            raise LookupError(f"No existe destino con ID {id_destino}.")
        dias_estadia = pedir_entero("Días de estadía", minimo=1)
        asignacion = PaqueteDestino(
            id_paquete=id_paquete,
            id_destino=id_destino,
            orden_itinerario=pedir_entero("Orden en el itinerario", minimo=1),
            dias_estadia=dias_estadia,
            costo_asignado=destino.costo_base * dias_estadia,
        )
        with self.repositorio.transaccion():
            creado = self.paquete_destinos.crear(asignacion)
            paquete.costo_total = self.repositorio.calcular_costo_paquete(
                id_paquete
            )
            self.paquetes.actualizar(paquete)
        print(f"Destino agregado al paquete (ID {creado.id_paquete_destino}).")

    def _eliminar_destino_paquete(self) -> None:
        identificador = pedir_entero("ID de la relación paquete-destino", minimo=1)
        relacion = self.paquete_destinos.obtener_por_id(identificador)
        if relacion is None:
            raise LookupError(
                f"No existe relación paquete-destino con ID {identificador}."
            )
        with self.repositorio.transaccion():
            eliminado = self.paquete_destinos.eliminar(identificador)
            paquete = self.paquetes.obtener_por_id(relacion.id_paquete)
            if eliminado and paquete is not None:
                paquete.costo_total = self.repositorio.calcular_costo_paquete(
                    relacion.id_paquete
                )
                self.paquetes.actualizar(paquete)
        if eliminado:
            print("Destino eliminado del paquete.")
        else:
            print("No se encontró la relación.")

    def _listar_destinos_paquete(self) -> None:
        id_paquete = pedir_entero("ID del paquete", minimo=1)
        mostrar_entidades(
            self.paquete_destinos.listar_por_paquete(id_paquete)
        )

    def _calcular_costo_paquete(self) -> None:
        id_paquete = pedir_entero("ID del paquete", minimo=1)
        costo = self.repositorio.calcular_costo_paquete(id_paquete)
        paquete = self.paquetes.obtener_por_id(id_paquete)
        if paquete is not None:
            paquete.costo_total = costo
            self.paquetes.actualizar(paquete)
        print(f"Costo por persona calculado: {costo}")

    def _agregar_actividad(self) -> None:
        actividad = ActividadPaquete(
            id_paquete=pedir_entero("ID del paquete", minimo=1),
            nombre=pedir_texto("Nombre de la actividad"),
            descripcion=pedir_texto("Descripción", ""),
            dia_relativo=pedir_entero("Día relativo al inicio", minimo=1),
        )
        creado = self.actividades.crear(actividad)
        print(f"Actividad creada con ID {creado.id_actividad}.")

    def _actualizar_actividad(self) -> None:
        identificador = pedir_entero("ID de la actividad", minimo=1)
        actividad = self.actividades.obtener_por_id(identificador)
        if actividad is None:
            raise LookupError(f"No existe actividad con ID {identificador}.")
        actividad.nombre = pedir_texto("Nombre", actividad.nombre)
        actividad.descripcion = pedir_texto(
            "Descripción",
            actividad.descripcion,
        )
        actividad.dia_relativo = pedir_entero(
            "Día relativo al inicio",
            actividad.dia_relativo,
            minimo=1,
        )
        self.actividades.actualizar(actividad)
        print("Actividad actualizada.")

    def _eliminar_actividad(self) -> None:
        identificador = pedir_entero("ID de la actividad", minimo=1)
        if self.actividades.eliminar(identificador):
            print("Actividad eliminada.")
        else:
            print("No se encontró la actividad.")

    @staticmethod
    def _pedir_estado_paquete(estado_actual: str) -> str:
        estados = {"disponible", "no disponible", "cancelado"}
        while True:
            estado = pedir_texto(
                "Estado (disponible/no disponible/cancelado)",
                estado_actual,
            ).casefold()
            if estado in estados:
                return estado
            print("Elige disponible, no disponible o cancelado.")

    def _consultar_avance(self) -> None:
        identificador = pedir_entero("ID del paquete", minimo=1)
        avance = self.paquetes.obtener_avance(identificador)
        print(f"Avance: {avance.porcentaje_completado:.1f}%")
        print("Etapa actual:")
        mostrar_entidades([actividad.actividad for actividad in avance.etapa_actual])
        print("Próxima actividad:")
        if avance.proxima_actividad is None:
            print("No hay actividades pendientes.")
        else:
            mostrar_entidades([avance.proxima_actividad.actividad])
        print("Actividades:")
        for programada in avance.actividades:
            print(
                f"{programada.fecha_programada} - "
                f"{programada.actividad.nombre}: {programada.estado.value}"
            )
