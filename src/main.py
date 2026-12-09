import os

from dotenv import load_dotenv

from src.persistencia import RepositorioMySQL, RepositorioSQLite, sembrar_datos_demo
from src.presentacion.menu_principal import MenuPrincipal


def crear_repositorio() -> RepositorioSQLite:
    motor = os.getenv("DB_ENGINE", "sqlite").strip().casefold()
    if motor == "sqlite":
        ruta = os.getenv("SQLITE_PATH", "data/journey_adventure.sqlite3")
        return RepositorioSQLite(ruta)
    if motor == "mysql":
        password = os.getenv("MYSQL_PASSWORD")
        if password is None:
            raise ValueError(
                "Configura MYSQL_PASSWORD en .env antes de usar MySQL."
            )
        return RepositorioMySQL(
            host=os.getenv("MYSQL_HOST", "127.0.0.1"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=password,
            database=os.getenv("MYSQL_DATABASE", "journey_adventure"),
        )
    raise ValueError("DB_ENGINE debe ser 'sqlite' o 'mysql'.")


def main() -> None:
    load_dotenv()
    with crear_repositorio() as repositorio:
        menu_principal = MenuPrincipal(repositorio)
        sembrar_datos_demo(repositorio)
        menu_principal.ejecutar()


if __name__ == "__main__":
    main()
