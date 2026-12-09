# Journey-Adventure

## Requisitos

Se requiere Python 3.10 o posterior. Instala las dependencias con
`python -m pip install -r requirements.txt`.

SQLite sigue disponible como motor predeterminado. Para conectar MySQL, inicia
un servidor MySQL local, copia `.env_example` a `.env` y ajusta las credenciales
de `MYSQL_*`. En WampServer selecciona el motor activo y usa el puerto mostrado
por WAMP (MariaDB suele usar `3307`; MySQL suele usar `3306`). El usuario
configurado debe poder crear la base de datos
`journey_adventure`; el programa crea el esquema al iniciar. Después ejecuta
`python -m src.main`. Las credenciales de ejemplo son solo para desarrollo:
cámbialas y no compartas el archivo `.env`.

`DB_ENGINE=sqlite` selecciona SQLite (por defecto) y `DB_ENGINE=mysql` selecciona
MySQL. Para SQLite se puede cambiar la ruta mediante `SQLITE_PATH`.

## Dominio y persistencia

Las entidades del diagrama UML están en `src/dominio` y sus operaciones CRUD
se realizan mediante `RepositorioSQLite` o `RepositorioMySQL`, en
`src/persistencia`. El esquema SQLite está definido en
`src/persistencia/crear_db.py`; también se puede crear por separado con
`python -m src.persistencia.crear_db`. El repositorio SQLite inicializa el
esquema automáticamente y guarda por defecto en
`data/journey_adventure.sqlite3`. Se puede proporcionar otra ruta o usar
`":memory:"` para una base temporal. MySQL crea la base de datos y su esquema
al iniciar si las credenciales tienen permiso para hacerlo.

```python
from src.dominio import Rol
from src.persistencia import RepositorioSQLite

with RepositorioSQLite() as repositorio:
    rol = repositorio.crear(Rol(nombre_rol="Cliente", descripcion="Cliente"))
    encontrado = repositorio.obtener(Rol, rol.id_rol)
    encontrado.descripcion = "Cliente registrado"
    repositorio.actualizar(encontrado)
    repositorio.eliminar(Rol, rol.id_rol)
```

`eliminar` desactiva destinos (eliminación lógica) y elimina las demás entidades
físicamente. Las claves foráneas impiden eliminar entidades que aún tienen
registros relacionados.

Los DAO tipados están directamente en `src/persistencia` y reutilizan el CRUD de
`RepositorioSQLite`: `RolDAO`, `UsuarioDAO`, `DestinoDAO`,
`PaqueteTuristicoDAO`, `PaqueteDestinoDAO`, `ActividadPaqueteDAO`,
`ReservaDAO` y `PasajeroDAO`. Por ejemplo:

```python
from src.persistencia import RepositorioSQLite
from src.persistencia import RolDAO

with RepositorioSQLite() as repositorio:
    rol_dao = RolDAO(repositorio)
    rol = rol_dao.crear_predeterminados()[0]
    permisos = rol.obtener_permisos()
```

Para insertar los roles iniciales una sola vez, llama
`RolDAO(repositorio).crear_predeterminados()`. El cliente puede registrarse,
autenticarse, consultar destinos y paquetes disponibles, crear reservas y
consultar sus propias reservas y pasajeros. El administrador puede
autenticarse, gestionar destinos y crear paquetes. Los permisos se consultan
con `rol.obtener_permisos()` o `rol.tiene_permiso("destino.crear")`.

Las actividades se asocian a un paquete usando `dia_relativo` (el día 1 es la
fecha de inicio). `repositorio.obtener_avance_paquete(id_paquete)` devuelve el
porcentaje completado, las actividades por estado (`pendiente`, `en_curso`,
`realizada`), la etapa actual y la próxima actividad. El cálculo usa la fecha
actual; se puede pasar otra fecha para consultar el avance a una fecha concreta.
El permiso `paquete.consultar_avance` queda habilitado para el rol Cliente.

```python
from datetime import date, timedelta
from decimal import Decimal

from src.dominio import ActividadPaquete, PaqueteTuristico
from src.persistencia import RepositorioSQLite

with RepositorioSQLite() as repositorio:
    paquete = repositorio.crear(
        PaqueteTuristico(
            nombre_paquete="Aventura",
            fecha_inicio=date.today(),
            fecha_fin=date.today() + timedelta(days=2),
            costo_total=Decimal("300"),
            cupos_totales=10,
            cupos_disponibles=10,
        )
    )
    repositorio.crear(
        ActividadPaquete(
            id_paquete=paquete.id_paquete,
            nombre="Excursión",
            dia_relativo=2,
        )
    )
    avance = repositorio.obtener_avance_paquete(paquete.id_paquete)
```

Pruebas: `python -m unittest discover -s tests`

## Menús de consola

Inicia la aplicación con `python -m src.main`. El menú principal ofrece
«Iniciar sesión» y «Registrarse». Después de autenticarte, se detecta el rol y
se abre el menú correspondiente (Administrador o Cliente); los registros
nuevos siempre reciben el rol Cliente. Usa Ctrl+C para salir del menú
principal. Las credenciales iniciales del Administrador son
`admin@viajesaventura.cl` / `Admin123!`; cámbialas en producción. Las
contraseñas usan PBKDF2-SHA256 con 310.000 iteraciones y salt aleatorio. Tres
contraseñas incorrectas bloquean temporalmente la cuenta.
Durante un formulario, presiona Ctrl+C para cancelar y volver al menú sin
guardar los cambios.
Al crear una reserva se muestran los paquetes disponibles agrupados por
destino. La opción «Mis paquetes reservados» reúne el estado del viaje, las
fechas, destinos, itinerario y pasajeros en un solo resumen.
Al reservar se guarda una copia del nombre, fechas, precio por persona,
destinos e itinerario contratado; cambios posteriores del catálogo no alteran
el resumen ni el avance de esa reserva. Las bases existentes se actualizan al
iniciar y reciben una copia inicial de los detalles actualmente disponibles.
Al crear una reserva puedes autocompletar los datos del pasajero titular con
tu perfil; su fecha de nacimiento se ingresa manualmente.
La consulta de avance solo permite elegir paquetes con reservas activas del
usuario autenticado.
Puedes cancelar tus reservas antes del inicio del viaje; la cancelación libera
los cupos, pero el programa no calcula ni procesa reembolsos.
Las reservas solo están habilitadas para viajes cuya fecha de inicio esté entre
mañana y dos meses calendario después de la fecha local del ordenador,
inclusive.
Solo se ofrecen paquetes con al menos un destino asociado y todos sus destinos
activos. El costo mostrado y guardado se interpreta como precio por persona.

Al iniciar la aplicación se carga una semilla de demostración idempotente:
10 cuentas Cliente, 5 destinos y 3 paquetes por destino, con sus itinerarios y
actividades. Las fechas de paquetes demo sin reservas se recalculan respecto
de la fecha local del equipo cada vez que se inicia el programa; las fechas de
paquetes ya reservados se conservan. El administrador
predeterminado se conserva. Las cuentas demo usan correos
`usuario01@journeyadventure.cl` a `usuario10@journeyadventure.cl`
y la contraseña `ViajeDemo123`. Son credenciales solo para desarrollo y deben
cambiarse o eliminarse antes de usar datos reales.
El administrador también puede activar/desactivar y desbloquear usuarios, y
editar o eliminar actividades del itinerario. Tres intentos fallidos bloquean
la cuenta durante un minuto; el administrador puede desbloquearla manualmente.
## Uso crítico de Inteligencia Artificial

Durante el desarrollo del proyecto se utilizaron herramientas de IA generativa como apoyo específico para estructurar los menús de consola (`src/presentacion/`). Cada propuesta sugerida fue auditada línea por línea, aplicando las siguientes mejoras técnicas y de seguridad:

* **Autenticación (`menu_principal.py`):** Se reemplazó la lectura de contraseñas con `input()` por `getpass()`, se unificó el mensaje de error (`"Credenciales inválidas"`) para evitar enumeración de usuarios y se implementó bloqueo temporal de 1 minuto tras 3 intentos fallidos.
* **Validación y protección de datos (`menu_base.py`):** Se incorporaron validadores tipados (`pedir_entero`, `pedir_decimal` con `Decimal` finito, `pedir_fecha`), manejo de cancelación con `Ctrl+C` y ocultamiento automático de campos sensibles (`password_hash`, `documento_identidad`, `telefono`) en los listados.
* **Integridad transaccional e histórica (`menu_cliente.py`):** Se envolvió la creación de reservas y el descuento de cupos en transacciones atómicas (`BEGIN IMMEDIATE`), se restringió el rango reservable (de mañana a 2 meses) y se agregó `snapshot_paquete` en JSON para congelar tarifas e itinerarios contratados.
* **Control de autorización (`menu_cliente.py` y `menu_administrador.py`):** Se restringió la consulta de avance únicamente a reservas activas del cliente autenticado y se protegió la gestión de cuentas para impedir desactivar la propia cuenta o al último administrador activo.
```[cite: 138, 139]
Para producción configura antes de iniciar:

```powershell
$env:VIAJES_AVENTURA_ADMIN_EMAIL="admin@tudominio.cl"
$env:VIAJES_AVENTURA_ADMIN_PASSWORD="UnaClaveSegura123!"
py -m src.main
```
