import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from src.dominio import (
    ActividadPaquete,
    Destino,
    PaqueteDestino,
    PaqueteTuristico,
    Pasajero,
    Reserva,
    Rol,
    Usuario,
)
from src.persistencia import RepositorioSQLite, RolDAO, UsuarioDAO
from src.presentacion.menu_administrador import MenuAdministrador
from src.presentacion.menu_cliente import MenuCliente
from src.presentacion.menu_principal import MenuPrincipal


class MenuConsolaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repositorio = RepositorioSQLite(":memory:")

    def tearDown(self) -> None:
        self.repositorio.cerrar()

    def test_menu_inicial_permite_salir(self) -> None:
        salida = StringIO()
        with patch("builtins.input", return_value="0"), redirect_stdout(salida):
            MenuPrincipal(self.repositorio).ejecutar()

        texto = salida.getvalue()
        self.assertIn("0. Salir", texto)
        self.assertIn("Hasta pronto.", texto)

    def test_menu_inicial_exige_autenticacion(self) -> None:
        entrada = [
            "1",
            "cliente-inexistente@example.com",
            "",
            "1",
            "admin@viajesaventura.cl",
            "0",
            KeyboardInterrupt,
        ]
        salida = StringIO()
        with patch("builtins.input", side_effect=entrada), patch(
            "src.presentacion.menu_principal.getpass",
            return_value="Admin123!",
        ), redirect_stdout(salida):
            MenuPrincipal(self.repositorio).ejecutar()

        texto = salida.getvalue()
        self.assertIn("Credenciales inválidas", texto)
        self.assertIn("Menú Administrador", texto)

    def test_registro_cliente_es_publico_y_crea_cuenta(self) -> None:
        entrada = [
            "2",
            "Ana Cliente",
            "ana.cliente@example.com",
            "DOC-PUBLICO",
            "",
            "",
            "1",
            "ana.cliente@example.com",
            "0",
            KeyboardInterrupt,
        ]
        salida = StringIO()
        with patch("builtins.input", side_effect=entrada), patch(
            "src.presentacion.menu_principal.getpass",
            side_effect=[
                "ClaveSegura123!",
                "ClaveSegura123!",
                "ClaveSegura123!",
            ],
        ), redirect_stdout(salida):
            MenuPrincipal(self.repositorio).ejecutar()

        usuario = UsuarioDAO(self.repositorio).obtener_por_email(
            "ana.cliente@example.com"
        )
        rol_cliente = next(
            rol
            for rol in RolDAO(self.repositorio).crear_predeterminados()
            if rol.nombre_rol.casefold() == "cliente"
        )
        self.assertIsNotNone(usuario)
        self.assertEqual(usuario.nombre_completo, "Ana Cliente")
        self.assertEqual(usuario.id_rol, rol_cliente.id_rol)
        self.assertTrue(usuario.verificar_password("ClaveSegura123!"))
        self.assertIn("Usuario registrado", salida.getvalue())
        self.assertIn("Menú Cliente", salida.getvalue())
        self.assertNotIn("Menú Administrador", salida.getvalue())
        self.assertIn(
            "1. Iniciar sesión\n2. Registrarse",
            salida.getvalue(),
        )

    def test_cancelar_registro_no_guarda_usuario_y_vuelve_al_menu(self) -> None:
        email = "ana.cancelada@example.com"
        entrada = [
            "2",
            "Ana Cliente",
            email,
            "DOC-CANCEL",
            "",
            "",
            "0",
        ]
        salida = StringIO()
        with patch("builtins.input", side_effect=entrada), patch(
            "src.presentacion.menu_principal.getpass",
            side_effect=KeyboardInterrupt,
        ), redirect_stdout(salida):
            MenuPrincipal(self.repositorio).ejecutar()

        self.assertIsNone(UsuarioDAO(self.repositorio).obtener_por_email(email))
        self.assertIn("Operación cancelada", salida.getvalue())

    def test_cliente_consulta_destinos_y_paquetes_en_formato_legible(self) -> None:
        destino = self.repositorio.crear(
            Destino(
                nombre="Atacama",
                pais="Chile",
                ciudad="San Pedro",
                descripcion="Desierto y lagunas.",
                costo_base=Decimal("60000"),
            )
        )
        fecha_inicio = date.today() + timedelta(days=30)
        paquete = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Ruta de las lagunas",
                descripcion="Circuito altiplánico.",
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_inicio + timedelta(days=2),
                costo_total=Decimal("180000"),
                cupos_totales=10,
                cupos_disponibles=8,
            )
        )
        self.repositorio.crear(
            PaqueteDestino(
                id_paquete=paquete.id_paquete,
                id_destino=destino.id_destino,
                orden_itinerario=1,
                dias_estadia=3,
                costo_asignado=Decimal("180000"),
            )
        )
        salida = StringIO()
        menu = MenuCliente(self.repositorio)

        with redirect_stdout(salida):
            menu._listar_destinos()
            menu._listar_paquetes()

        texto = salida.getvalue()
        self.assertIn(f"DESTINO #{destino.id_destino} - Atacama", texto)
        self.assertIn("San Pedro, Chile", texto)
        self.assertIn(f"ID {paquete.id_paquete}", texto)
        self.assertIn("Ruta de las lagunas", texto)
        self.assertIn("Ciudad", texto)
        self.assertIn("Costo base", texto)
        self.assertIn("Fechas:", texto)
        self.assertIn(fecha_inicio.strftime("%d/%m/%Y"), texto)

    def test_reservas_solo_muestran_inicios_desde_manana_hasta_dos_meses(self) -> None:
        hoy = date.today()
        fecha_minima = hoy + timedelta(days=1)
        fecha_maxima = MenuCliente._sumar_meses(hoy, 2)
        fechas = (
            ("Desde mañana", fecha_minima),
            ("Hasta el límite", fecha_maxima),
            ("Fuera de rango", fecha_maxima + timedelta(days=1)),
        )
        destino = self.repositorio.crear(
            Destino(nombre="Destino", pais="Chile", ciudad="Ciudad")
        )
        paquetes = [
            self.repositorio.crear(
                PaqueteTuristico(
                    nombre_paquete=nombre,
                    fecha_inicio=fecha_inicio,
                    fecha_fin=fecha_inicio,
                    costo_total=Decimal("100"),
                    cupos_totales=5,
                    cupos_disponibles=5,
                )
            )
            for nombre, fecha_inicio in fechas
        ]
        for paquete in paquetes:
            self.repositorio.crear(
                PaqueteDestino(
                    id_paquete=paquete.id_paquete,
                    id_destino=destino.id_destino,
                    orden_itinerario=1,
                    dias_estadia=1,
                )
            )
        salida = StringIO()
        menu = MenuCliente(self.repositorio)

        with redirect_stdout(salida):
            reservables = menu._mostrar_paquetes_por_destino(para_reserva=True)

        self.assertEqual(
            {paquete.id_paquete for paquete in reservables},
            {paquetes[0].id_paquete, paquetes[1].id_paquete},
        )
        self.assertIn(fecha_minima.strftime("%d/%m/%Y"), salida.getvalue())
        self.assertIn(fecha_maxima.strftime("%d/%m/%Y"), salida.getvalue())
        self.assertNotIn("Fuera de rango", salida.getvalue())
        self.assertEqual(
            MenuCliente._sumar_meses(date(2024, 12, 31), 2),
            date(2025, 2, 28),
        )

    def test_avance_solo_acepta_paquetes_reservados_por_el_usuario(self) -> None:
        rol_cliente = next(
            rol
            for rol in RolDAO(self.repositorio).crear_predeterminados()
            if rol.nombre_rol == "Cliente"
        )
        cliente = UsuarioDAO(self.repositorio).crear(
            Usuario(
                id_rol=rol_cliente.id_rol,
                nombre_completo="Ana",
                email="ana.avance@example.com",
                password_hash="hash",
                documento_identidad="DOC-AVANCE",
            )
        )
        fecha_inicio = date.today() + timedelta(days=30)
        paquete_reservado = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Paquete reservado",
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_inicio + timedelta(days=1),
                costo_total=Decimal("100"),
                cupos_totales=5,
                cupos_disponibles=4,
            )
        )
        self.repositorio.crear(
            ActividadPaquete(
                id_paquete=paquete_reservado.id_paquete,
                nombre="Actividad del viaje",
                dia_relativo=1,
            )
        )
        reserva = self.repositorio.crear(
            Reserva(
                codigo_reserva="RES-AVANCE-1",
                id_usuario=cliente.id_usuario,
                id_paquete=paquete_reservado.id_paquete,
                cantidad_personas=1,
                monto_total=Decimal("100"),
                estado_reserva="confirmada",
            )
        )
        menu = MenuCliente(self.repositorio, cliente)
        entrada = [
            "3",
            "999",
            "",
            "3",
            str(reserva.id_reserva),
            "",
            "0",
        ]
        salida = StringIO()

        with patch("builtins.input", side_effect=entrada), redirect_stdout(salida):
            menu.ejecutar()

        texto = salida.getvalue()
        self.assertIn("ID de reserva", texto)
        self.assertNotIn("Paquete no reservado", texto)
        self.assertIn(
            "Solo puedes consultar reservas de tu propia cuenta.",
            texto,
        )
        self.assertIn("Avance de Paquete reservado (reserva", texto)

    def test_menu_cliente_crea_reserva_pasajeros_y_descuenta_cupos(self) -> None:
        rol_cliente = next(
            rol
            for rol in RolDAO(self.repositorio).crear_predeterminados()
            if rol.nombre_rol == "Cliente"
        )
        cliente = UsuarioDAO(self.repositorio).crear(
            Usuario(
                id_rol=rol_cliente.id_rol,
                nombre_completo="Ana",
                email="ana@example.com",
                password_hash="hash",
                documento_identidad="DOC-1",
            )
        )
        destino = self.repositorio.crear(
            Destino(
                nombre="Cordillera",
                pais="Chile",
                ciudad="San Pedro",
                costo_base=Decimal("125"),
            )
        )
        fecha_inicio = date.today() + timedelta(days=30)
        paquete = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Cordillera",
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_inicio + timedelta(days=1),
                costo_total=Decimal("125"),
                cupos_totales=4,
                cupos_disponibles=4,
            )
        )
        self.repositorio.crear(
            PaqueteDestino(
                id_paquete=paquete.id_paquete,
                id_destino=destino.id_destino,
                orden_itinerario=1,
                dias_estadia=2,
                costo_asignado=Decimal("125"),
            )
        )
        self.repositorio.crear(
            ActividadPaquete(
                id_paquete=paquete.id_paquete,
                nombre="Caminata panorámica",
                dia_relativo=1,
            )
        )
        menu = MenuCliente(self.repositorio)
        menu.usuario_actual = cliente
        entrada = [
            "4",
            str(paquete.id_paquete),
            "2",
            "s",
            "1990-01-01",
            "Luis",
            "DOC-B",
            "1988-02-02",
            "555-222",
            "",
            "0",
        ]
        salida = StringIO()
        with patch("builtins.input", side_effect=entrada), redirect_stdout(salida):
            menu.ejecutar()
            paquete_con_cambios = self.repositorio.obtener(
                PaqueteTuristico,
                paquete.id_paquete,
            )
            paquete_con_cambios.nombre_paquete = "Nombre modificado"
            paquete_con_cambios.fecha_inicio = date.today() + timedelta(days=45)
            paquete_con_cambios.fecha_fin = paquete_con_cambios.fecha_inicio + timedelta(days=1)
            paquete_con_cambios.costo_total = Decimal("999")
            self.repositorio.actualizar(paquete_con_cambios)
            actividad = self.repositorio.listar_por(
                ActividadPaquete,
                id_paquete=paquete.id_paquete,
            )[0]
            actividad.nombre = "Actividad modificada"
            self.repositorio.actualizar(actividad)
            menu._listar_paquetes_reservados()
        reserva_guardada = self.repositorio.listar_por(
            Reserva,
            id_usuario=cliente.id_usuario,
        )[0]
        with patch(
            "builtins.input",
            return_value=str(reserva_guardada.id_reserva),
        ), redirect_stdout(salida):
            menu._consultar_avance()

        reserva = self.repositorio.listar_por(
            Reserva, id_usuario=cliente.id_usuario
        )[0]
        pasajeros = self.repositorio.listar_por(
            Pasajero, id_reserva=reserva.id_reserva
        )
        paquete_actualizado = self.repositorio.obtener(
            PaqueteTuristico, paquete.id_paquete
        )
        self.assertEqual(len(pasajeros), 2)
        self.assertTrue(pasajeros[0].es_titular)
        self.assertEqual(pasajeros[0].nombre_completo, cliente.nombre_completo)
        self.assertEqual(pasajeros[0].documento_identidad, cliente.documento_identidad)
        self.assertFalse(pasajeros[1].es_titular)
        self.assertEqual(reserva.monto_total, Decimal("250"))
        self.assertEqual(paquete_actualizado.cupos_disponibles, 2)
        texto = salida.getvalue()
        self.assertIn("Reserva confirmada", texto)
        self.assertIn("Paquetes disponibles: 1", texto)
        self.assertIn("San Pedro, Chile", texto)
        self.assertIn("5. Mis paquetes reservados", texto)
        self.assertIn("Estado de la reserva: confirmada", texto)
        self.assertIn("Itinerario:", texto)
        self.assertIn("Caminata panorámica", texto)
        self.assertNotIn("Actividad modificada", texto)
        self.assertIn("Viaje: Cordillera", texto)
        self.assertIn(
            f"{fecha_inicio.isoformat()} - Caminata panorámica: pendiente",
            texto,
        )
        self.assertIn("Pasajeros incluidos (2)", texto)
        self.assertIn("Ana (titular)", texto)
        self.assertIn("Luis (acompañante)", texto)
        self.assertIn("Costo por persona al reservar: 125", texto)
        self.assertIn("Cordillera", texto)
        self.assertNotIn("Nombre modificado", texto)
        self.assertNotIn("Ver historial de reservas", texto)
        self.assertNotIn("Ver pasajeros de una reserva", texto)

    def test_cliente_cancela_reserva_futura_y_libera_cupos(self) -> None:
        rol_cliente = next(
            rol
            for rol in RolDAO(self.repositorio).crear_predeterminados()
            if rol.nombre_rol == "Cliente"
        )
        cliente = UsuarioDAO(self.repositorio).crear(
            Usuario(
                id_rol=rol_cliente.id_rol,
                nombre_completo="Ana",
                email="ana.cancelar@example.com",
                password_hash="hash",
                documento_identidad="DOC-CANCELAR",
            )
        )
        paquete = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Viaje futuro",
                fecha_inicio=date.today() + timedelta(days=10),
                fecha_fin=date.today() + timedelta(days=11),
                costo_total=Decimal("100"),
                cupos_totales=3,
                cupos_disponibles=1,
            )
        )
        reserva = self.repositorio.crear(
            Reserva(
                codigo_reserva="RES-CANCELAR",
                id_usuario=cliente.id_usuario,
                id_paquete=paquete.id_paquete,
                cantidad_personas=2,
                monto_total=Decimal("200"),
                estado_reserva="confirmada",
            )
        )
        paquete.cupos_totales = 1
        with self.assertRaisesRegex(ValueError, "reservadas activas"):
            self.repositorio.actualizar(paquete)

        menu = MenuCliente(self.repositorio, cliente)
        salida = StringIO()
        with patch("builtins.input", side_effect=[str(reserva.id_reserva), "s"]), redirect_stdout(salida):
            menu._cancelar_reserva()

        reserva_actualizada = self.repositorio.obtener(Reserva, reserva.id_reserva)
        paquete_actualizado = self.repositorio.obtener(
            PaqueteTuristico,
            paquete.id_paquete,
        )
        self.assertEqual(reserva_actualizada.estado_reserva, "cancelada")
        self.assertEqual(paquete_actualizado.cupos_disponibles, 3)
        self.assertIn("El sistema no calcula reembolsos", salida.getvalue())

    def test_paquetes_sin_destinos_o_con_destinos_inactivos_no_se_ofrecen(self) -> None:
        destino = self.repositorio.crear(
            Destino(nombre="Lago", pais="Chile", ciudad="Pucón")
        )
        fecha_inicio = date.today() + timedelta(days=20)
        sin_destino = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Sin destino",
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_inicio,
                costo_total=Decimal("100"),
                cupos_totales=2,
                cupos_disponibles=2,
            )
        )
        destino_inactivo = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Destino inactivo",
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_inicio,
                costo_total=Decimal("100"),
                cupos_totales=2,
                cupos_disponibles=2,
            )
        )
        self.repositorio.crear(
            PaqueteDestino(
                id_paquete=destino_inactivo.id_paquete,
                id_destino=destino.id_destino,
                orden_itinerario=1,
                dias_estadia=1,
            )
        )
        self.repositorio.eliminar(Destino, destino.id_destino)

        menu = MenuCliente(self.repositorio)
        disponibles = menu._paquetes_disponibles()
        self.assertNotIn(sin_destino, disponibles)
        self.assertNotIn(destino_inactivo, disponibles)

    def test_paquetes_que_ya_comenzaron_no_se_muestran_como_disponibles(self) -> None:
        destino = self.repositorio.crear(
            Destino(nombre="Lago", pais="Chile", ciudad="Pucón")
        )
        paquete = self.repositorio.crear(
            PaqueteTuristico(
                nombre_paquete="Viaje en curso",
                fecha_inicio=date.today() - timedelta(days=1),
                fecha_fin=date.today() + timedelta(days=1),
                costo_total=Decimal("100"),
                cupos_totales=4,
                cupos_disponibles=4,
            )
        )
        self.repositorio.crear(
            PaqueteDestino(
                id_paquete=paquete.id_paquete,
                id_destino=destino.id_destino,
                orden_itinerario=1,
                dias_estadia=3,
            )
        )

        disponibles = MenuCliente(self.repositorio)._paquetes_disponibles()

        self.assertNotIn(paquete, disponibles)

    def test_tres_intentos_bloquean_por_un_minuto_y_se_restituye_acceso(self) -> None:
        menu = MenuPrincipal(self.repositorio)
        rol_cliente = next(
            rol
            for rol in RolDAO(self.repositorio).crear_predeterminados()
            if rol.nombre_rol == "Cliente"
        )
        password = "ClaveSegura123!"
        usuario = UsuarioDAO(self.repositorio).crear(
            Usuario(
                id_rol=rol_cliente.id_rol,
                nombre_completo="Ana",
                email="ana.bloqueo@example.com",
                password_hash=Usuario.crear_password_hash(password),
                documento_identidad="DOC-BLOQUEO",
            )
        )
        salida = StringIO()
        with patch("builtins.input", return_value=usuario.email), patch(
            "src.presentacion.menu_principal.getpass",
            side_effect=["Incorrecta1!", "Incorrecta1!", "Incorrecta1!"],
        ), redirect_stdout(salida):
            for _ in range(3):
                self.assertIsNone(menu._autenticar())

        usuario_bloqueado = UsuarioDAO(self.repositorio).obtener_por_email(
            usuario.email
        )
        self.assertEqual(usuario_bloqueado.intentos_fallidos, 3)
        self.assertIsNotNone(usuario_bloqueado.bloqueado_hasta)
        self.assertIn("bloqueada por un minuto", salida.getvalue())

        momento_despues = usuario_bloqueado.bloqueado_hasta + timedelta(seconds=1)
        with patch(
            "src.presentacion.menu_principal.datetime"
        ) as datetime_mock, patch("builtins.input", return_value=usuario.email), patch(
            "src.presentacion.menu_principal.getpass",
            return_value=password,
        ):
            datetime_mock.now.return_value = momento_despues
            resultado = menu._autenticar()
        self.assertIsNotNone(resultado)

    def test_administrador_no_puede_desactivar_al_ultimo_admin(self) -> None:
        MenuPrincipal(self.repositorio)
        administrador = UsuarioDAO(self.repositorio).obtener_por_email(
            "admin@viajesaventura.cl"
        )
        menu = MenuAdministrador(self.repositorio, administrador)

        with patch(
            "builtins.input",
            side_effect=[str(administrador.id_usuario), "n"],
        ):
            with self.assertRaisesRegex(ValueError, "último administrador"):
                menu._cambiar_estado_usuario()

        self.assertTrue(
            UsuarioDAO(self.repositorio)
            .obtener_por_email("admin@viajesaventura.cl")
            .activo
        )


if __name__ == "__main__":
    unittest.main()
