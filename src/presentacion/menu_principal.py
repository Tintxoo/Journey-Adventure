import os
from getpass import getpass
from datetime import datetime, timedelta, timezone

from src.dominio import Rol, Usuario
from src.persistencia import RepositorioSQLite, RolDAO, UsuarioDAO
from .menu_administrador import MenuAdministrador
from .menu_cliente import MenuCliente
from .menu_base import (
    ejecutar_accion,
    limpiar_terminal,
    pausar,
    pedir_texto,
)


class MenuPrincipal:
    def __init__(self, repositorio: RepositorioSQLite) -> None:
        self.repositorio = repositorio
        self.usuarios = UsuarioDAO(repositorio)
        self.roles = RolDAO(repositorio)
        self._crear_administrador_predeterminado()

    def _crear_administrador_predeterminado(self) -> None:
        roles = self.roles.crear_predeterminados()
        administrador = next(
            rol for rol in roles if rol.nombre_rol.casefold() == "administrador"
        )
        email = os.getenv(
            "VIAJES_AVENTURA_ADMIN_EMAIL",
            "admin@viajesaventura.cl",
        ).strip().lower()
        password = os.getenv(
            "VIAJES_AVENTURA_ADMIN_PASSWORD",
            "Admin123!",
        )
        if len(password) < 8:
            raise ValueError(
                "VIAJES_AVENTURA_ADMIN_PASSWORD debe tener al menos 8 caracteres."
            )
        if self.usuarios.obtener_por_email(email) is not None:
            return
        self.usuarios.crear(
            Usuario(
                id_rol=administrador.id_rol,
                nombre_completo="Administrador Viajes Aventura",
                email=email,
                password_hash=Usuario.crear_password_hash(password),
                documento_identidad="ADM-001",
            )
        )

    def _autenticar(self) -> tuple[Usuario, Rol] | None:
        email = input("Correo electrónico: ").strip().lower()
        usuario = self.usuarios.obtener_por_email(email)
        if usuario is None:
            print("Credenciales inválidas.")
            return None
        if not usuario.activo:
            print("La cuenta está desactivada.")
            return None
        ahora = datetime.now(timezone.utc)
        if usuario.intentos_fallidos >= 3:
            if usuario.bloqueado_hasta is None:
                usuario.bloqueado_hasta = ahora + timedelta(minutes=1)
                self.usuarios.actualizar(usuario)
            if usuario.bloqueado_hasta > ahora:
                print("La cuenta está bloqueada. Intenta nuevamente en un minuto.")
                return None
            usuario.intentos_fallidos = 0
            usuario.bloqueado_hasta = None
        contrasena = getpass("Contraseña: ")
        if not usuario.verificar_password(contrasena):
            usuario.intentos_fallidos += 1
            if usuario.intentos_fallidos >= 3:
                usuario.bloqueado_hasta = ahora + timedelta(minutes=1)
                print("Contraseña incorrecta. La cuenta quedó bloqueada por un minuto.")
            else:
                print("Credenciales inválidas.")
            self.usuarios.actualizar(usuario)
            return None
        rol = self.repositorio.obtener(Rol, usuario.id_rol)
        if rol is None:
            print("La cuenta no tiene un rol válido.")
            return None
        if usuario.intentos_fallidos:
            usuario.intentos_fallidos = 0
            usuario.bloqueado_hasta = None
            self.usuarios.actualizar(usuario)
        return usuario, rol

    def _registrar_cliente(self) -> None:
        nombre = pedir_texto("Nombre completo")
        email = pedir_texto("Correo electrónico").strip().lower()
        documento = pedir_texto("Documento de identidad")
        telefono = pedir_texto("Teléfono", "")
        if self.usuarios.obtener_por_email(email) is not None:
            print("Ya existe una cuenta registrada con ese correo.")
            return

        while True:
            contrasena = getpass("Contraseña (mínimo 8 caracteres): ")
            if len(contrasena) < 8:
                print("La contraseña debe tener al menos 8 caracteres.")
                continue
            confirmacion = getpass("Confirmar contraseña: ")
            if contrasena != confirmacion:
                print("Las contraseñas no coinciden.")
                continue
            break

        roles = self.roles.crear_predeterminados()
        rol_cliente = next(
            rol for rol in roles if rol.nombre_rol.casefold() == "cliente"
        )
        usuario = Usuario(
            id_rol=rol_cliente.id_rol,
            nombre_completo=nombre,
            email=email,
            password_hash=Usuario.crear_password_hash(contrasena),
            documento_identidad=documento,
            telefono=telefono,
        )
        creado = self.usuarios.crear(usuario)
        print(
            f"Usuario registrado con ID {creado.id_usuario}. "
            "Ya puedes iniciar sesión."
        )

    def ejecutar(self) -> None:
        while True:
            limpiar_terminal()
            print("\n=== Journey Adventure ===")
            print("1. Iniciar sesión")
            print("2. Registrarse")
            print("0. Salir")
            try:
                opcion = input("Selecciona una opción: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nHasta pronto.")
                return
            if opcion == "0":
                print("Hasta pronto.")
                return
            elif opcion == "1":
                limpiar_terminal()
                try:
                    autenticacion = self._autenticar()
                except KeyboardInterrupt:
                    print("Inicio de sesión cancelado.")
                    pausar()
                    continue
                if autenticacion is None:
                    pausar()
                else:
                    usuario, rol = autenticacion
                    nombre_rol = rol.nombre_rol.strip().casefold()
                    if nombre_rol == "administrador":
                        MenuAdministrador(self.repositorio, usuario).ejecutar()
                    elif nombre_rol == "cliente":
                        MenuCliente(self.repositorio, usuario).ejecutar()
                    else:
                        print("El rol de esta cuenta no tiene un menú asignado.")
                        pausar()
            elif opcion == "2":
                limpiar_terminal()
                ejecutar_accion(self._registrar_cliente)
                pausar()
            else:
                print("Opción no válida.")
                pausar()
