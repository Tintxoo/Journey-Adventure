from src.dominio import Usuario
from .base_dao import BaseDAO


class UsuarioDAO(BaseDAO[Usuario]):
    entidad = Usuario

    def obtener_por_email(self, email: str) -> Usuario | None:
        email_normalizado = email.strip().casefold()
        usuarios = [
            usuario
            for usuario in self.listar()
            if usuario.email.strip().casefold() == email_normalizado
        ]
        return usuarios[0] if usuarios else None
