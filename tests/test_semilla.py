import unittest
from datetime import date, timedelta

from src.dominio import (
    ActividadPaquete,
    Destino,
    PaqueteDestino,
    PaqueteTuristico,
    Reserva,
    Rol,
    Usuario,
)
from src.persistencia import RepositorioSQLite, sembrar_datos_demo
from src.presentacion.menu_principal import MenuPrincipal


class SemillaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repositorio = RepositorioSQLite(":memory:")

    def tearDown(self) -> None:
        self.repositorio.cerrar()

    def test_siembra_datos_demo_sin_reemplazar_administrador_y_actualiza_fechas(self) -> None:
        MenuPrincipal(self.repositorio)
        primera_fecha = date(2027, 1, 10)
        sembrar_datos_demo(self.repositorio, primera_fecha)

        usuarios = self.repositorio.listar(Usuario)
        destinos = self.repositorio.listar(Destino)
        paquetes = self.repositorio.listar(PaqueteTuristico)
        roles = {rol.id_rol: rol.nombre_rol for rol in self.repositorio.listar(Rol)}

        self.assertEqual(len(usuarios), 11)
        usuarios_demo = [
            usuario for usuario in usuarios if usuario.email.startswith("usuario")
        ]
        self.assertEqual(len(usuarios_demo), 10)
        self.assertTrue(
            all(roles[usuario.id_rol].casefold() == "cliente" for usuario in usuarios_demo)
        )
        self.assertIsNotNone(
            next(
                (usuario for usuario in usuarios if usuario.email == "admin@viajesaventura.cl"),
                None,
            )
        )
        self.assertEqual(len(destinos), 5)
        self.assertEqual(len(paquetes), 15)
        self.assertEqual(len(self.repositorio.listar(PaqueteDestino)), 15)
        self.assertEqual(len(self.repositorio.listar(ActividadPaquete)), 50)

        paquete = next(
            paquete
            for paquete in paquetes
            if paquete.nombre_paquete == "Atacama: Géiseres y lagunas"
        )
        self.assertEqual(paquete.fecha_inicio, primera_fecha + timedelta(days=3))
        self.assertEqual(
            paquete.fecha_fin,
            paquete.fecha_inicio + timedelta(days=2),
        )
        self.assertTrue(
            next(
                usuario
                for usuario in usuarios_demo
                if usuario.email == "usuario01@journeyadventure.cl"
            ).verificar_password("ViajeDemo123")
        )

        segunda_fecha = date(2027, 2, 10)
        sembrar_datos_demo(self.repositorio, segunda_fecha)

        self.assertEqual(len(self.repositorio.listar(Usuario)), 11)
        self.assertEqual(len(self.repositorio.listar(Destino)), 5)
        self.assertEqual(len(self.repositorio.listar(PaqueteTuristico)), 15)
        self.assertEqual(len(self.repositorio.listar(PaqueteDestino)), 15)
        self.assertEqual(len(self.repositorio.listar(ActividadPaquete)), 50)
        paquete_actualizado = self.repositorio.obtener(
            PaqueteTuristico,
            paquete.id_paquete,
        )
        self.assertEqual(
            paquete_actualizado.fecha_inicio,
            segunda_fecha + timedelta(days=3),
        )

    def test_semilla_no_mueve_paquetes_con_reservas_existentes(self) -> None:
        MenuPrincipal(self.repositorio)
        hoy = date(2027, 1, 10)
        sembrar_datos_demo(self.repositorio, hoy)
        paquete = next(
            paquete
            for paquete in self.repositorio.listar(PaqueteTuristico)
            if paquete.nombre_paquete == "Atacama: Géiseres y lagunas"
        )
        usuario = next(
            usuario
            for usuario in self.repositorio.listar(Usuario)
            if usuario.email == "usuario01@journeyadventure.cl"
        )
        fecha_contratada = paquete.fecha_inicio
        self.repositorio.crear(
            Reserva(
                codigo_reserva="RES-SEED",
                id_usuario=usuario.id_usuario,
                id_paquete=paquete.id_paquete,
                cantidad_personas=1,
                monto_total=paquete.costo_total,
                estado_reserva="confirmada",
            )
        )

        sembrar_datos_demo(self.repositorio, date(2027, 2, 10))

        paquete_actualizado = self.repositorio.obtener(
            PaqueteTuristico,
            paquete.id_paquete,
        )
        self.assertEqual(paquete_actualizado.fecha_inicio, fecha_contratada)


if __name__ == "__main__":
    unittest.main()
