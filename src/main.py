from src.persistencia import RepositorioSQLite, sembrar_datos_demo
from src.presentacion.menu_principal import MenuPrincipal


def main() -> None:
    with RepositorioSQLite() as repositorio:
        menu_principal = MenuPrincipal(repositorio)
        sembrar_datos_demo(repositorio)
        menu_principal.ejecutar()


if __name__ == "__main__":
    main()
