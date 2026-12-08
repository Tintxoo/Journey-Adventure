from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from src.dominio import (
    ActividadPaquete,
    Destino,
    PaqueteDestino,
    PaqueteTuristico,
    Reserva,
    Rol,
    Usuario,
)
from .repositorio_sqlite import RepositorioSQLite


_CLAVE_DEMO = "ViajeDemo123"


@dataclass(frozen=True)
class _ActividadSemilla:
    nombre: str
    descripcion: str
    dia: int


@dataclass(frozen=True)
class _PaqueteSemilla:
    nombre: str
    descripcion: str
    dias: int
    dias_hasta_inicio: int
    actividades: tuple[_ActividadSemilla, ...]


@dataclass(frozen=True)
class _DestinoSemilla:
    nombre: str
    ciudad: str
    descripcion: str
    costo_base: Decimal
    paquetes: tuple[_PaqueteSemilla, ...]


_DESTINOS = (
    _DestinoSemilla(
        "San Pedro de Atacama",
        "San Pedro de Atacama",
        "Desierto, salares, géiseres y cielos despejados.",
        Decimal("60000"),
        (
            _PaqueteSemilla(
                "Atacama: Géiseres y lagunas",
                "Circuito por el Valle de la Luna, lagunas altiplánicas y El Tatio.",
                3,
                3,
                (
                    _ActividadSemilla("Valle de la Luna", "Atardecer en el desierto.", 1),
                    _ActividadSemilla("Lagunas altiplánicas", "Recorrido por Miscanti y Miñiques.", 2),
                    _ActividadSemilla("Géiseres del Tatio", "Visita al campo geotérmico al amanecer.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Atacama: Ruta astronómica",
                "Experiencia de paisaje y observación astronómica.",
                3,
                18,
                (
                    _ActividadSemilla("Cordillera de la Sal", "Caminata entre formaciones rocosas.", 1),
                    _ActividadSemilla("Observación astronómica", "Lectura del cielo nocturno atacameño.", 2),
                    _ActividadSemilla("Amanecer en el desierto", "Salida fotográfica al amanecer.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Atacama: Expedición altiplánica",
                "Cuatro días de salares, pueblos y termas del altiplano.",
                4,
                33,
                (
                    _ActividadSemilla("Pueblo de Toconao", "Visita al pueblo y su artesanía.", 1),
                    _ActividadSemilla("Salar de Atacama", "Avistamiento de flamencos en la reserva.", 2),
                    _ActividadSemilla("Piedras Rojas", "Circuito panorámico por el altiplano.", 3),
                    _ActividadSemilla("Termas de Puritama", "Baño en pozas termales naturales.", 4),
                ),
            ),
        ),
    ),
    _DestinoSemilla(
        "Valparaíso Patrimonial",
        "Valparaíso",
        "Cerros, ascensores, arte urbano y costa del Pacífico.",
        Decimal("45000"),
        (
            _PaqueteSemilla(
                "Valparaíso: Cerros y ascensores",
                "Recorrido patrimonial por los cerros y miradores de la ciudad.",
                3,
                5,
                (
                    _ActividadSemilla("Ascensor Artillería", "Subida y visita al paseo mirador.", 1),
                    _ActividadSemilla("Cerros Alegre y Concepción", "Paseo por pasajes y murales.", 2),
                    _ActividadSemilla("Paseo costero", "Caminata guiada por el borde de la bahía.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Valparaíso: Arte y sabores",
                "Experiencias de arte local y gastronomía porteña.",
                3,
                20,
                (
                    _ActividadSemilla("Museo a cielo abierto", "Recorrido de murales en Cerro Bellavista.", 1),
                    _ActividadSemilla("Mercado El Cardonal", "Visita y degustación de productos locales.", 2),
                    _ActividadSemilla("Atardecer en Playa Ancha", "Cierre del tour frente al océano.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Valparaíso: Puerto y viñas",
                "Circuito entre la historia portuaria y los valles cercanos.",
                4,
                35,
                (
                    _ActividadSemilla("Muelle Prat", "Paseo por el sector portuario.", 1),
                    _ActividadSemilla("Museo Marítimo Nacional", "Visita guiada por la historia naval.", 2),
                    _ActividadSemilla("Viña de Casablanca", "Recorrido y degustación en una viña local.", 3),
                    _ActividadSemilla("Caleta Portales", "Almuerzo y paseo por la caleta.", 4),
                ),
            ),
        ),
    ),
    _DestinoSemilla(
        "Rapa Nui",
        "Hanga Roa",
        "Patrimonio ancestral, volcanes y costa polinésica.",
        Decimal("95000"),
        (
            _PaqueteSemilla(
                "Rapa Nui: Ruta de los moái",
                "Principales sitios arqueológicos de la isla.",
                3,
                7,
                (
                    _ActividadSemilla("Ahu Akivi", "Visita a la plataforma de los siete moái.", 1),
                    _ActividadSemilla("Rano Raraku", "Recorrido por la cantera de los moái.", 2),
                    _ActividadSemilla("Ahu Tongariki", "Amanecer frente a la plataforma ceremonial.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Rapa Nui: Volcanes y leyendas",
                "Senderos volcánicos con relatos de la cultura Rapa Nui.",
                3,
                22,
                (
                    _ActividadSemilla("Volcán Rano Kau", "Mirador y cráter volcánico.", 1),
                    _ActividadSemilla("Aldea ceremonial Orongo", "Visita al sitio de la cultura tangata manu.", 2),
                    _ActividadSemilla("Puna Pau", "Cantera de los pukao y vista de Hanga Roa.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Rapa Nui: Playas y cultura",
                "Costa, arqueología y actividades culturales de la isla.",
                4,
                37,
                (
                    _ActividadSemilla("Playa Anakena", "Día de playa junto a los ahu.", 1),
                    _ActividadSemilla("Ahu Nau Nau", "Visita a la plataforma restaurada.", 2),
                    _ActividadSemilla("Taller de artesanía", "Encuentro con técnicas locales.", 3),
                    _ActividadSemilla("Danza Rapa Nui", "Presentación cultural en Hanga Roa.", 4),
                ),
            ),
        ),
    ),
    _DestinoSemilla(
        "Lagos y Volcanes",
        "Puerto Varas",
        "Lagos, volcanes y parques del sur de Chile.",
        Decimal("55000"),
        (
            _PaqueteSemilla(
                "Puerto Varas: Volcán Osorno",
                "Paisajes del lago Llanquihue y el volcán Osorno.",
                3,
                9,
                (
                    _ActividadSemilla("Costanera de Puerto Varas", "Paseo junto al lago Llanquihue.", 1),
                    _ActividadSemilla("Centro de montaña Osorno", "Ascenso panorámico en el volcán.", 2),
                    _ActividadSemilla("Saltos del Petrohué", "Caminata por los saltos del río.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Puerto Varas: Chiloé y navegación",
                "Excursión cultural y navegación por el sur.",
                3,
                24,
                (
                    _ActividadSemilla("Canal de Chacao", "Cruce en ferry hacia la isla.", 1),
                    _ActividadSemilla("Iglesias de Chiloé", "Visita a iglesias patrimoniales.", 2),
                    _ActividadSemilla("Mercado de Angelmó", "Recorrido gastronómico en Puerto Montt.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Puerto Varas: Frutillar y lago",
                "Pueblos lacustres, música y paisajes del Llanquihue.",
                4,
                39,
                (
                    _ActividadSemilla("Frutillar Bajo", "Paseo por la costanera y el muelle.", 1),
                    _ActividadSemilla("Teatro del Lago", "Visita al centro cultural.", 2),
                    _ActividadSemilla("Lago Todos los Santos", "Navegación en el lago esmeralda.", 3),
                    _ActividadSemilla("Ensenada", "Parada panorámica al pie del volcán.", 4),
                ),
            ),
        ),
    ),
    _DestinoSemilla(
        "Torres del Paine",
        "Puerto Natales",
        "Montañas, glaciares y senderos de la Patagonia.",
        Decimal("85000"),
        (
            _PaqueteSemilla(
                "Torres del Paine: Miradores",
                "Circuito escénico por los principales miradores del parque.",
                3,
                11,
                (
                    _ActividadSemilla("Cueva del Milodón", "Visita al monumento natural.", 1),
                    _ActividadSemilla("Lago Grey", "Mirador y paseo frente al glaciar.", 2),
                    _ActividadSemilla("Salto Grande", "Caminata al salto y mirador de Cuernos.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Torres del Paine: Senderos patagónicos",
                "Caminatas guiadas por lagos y bosques patagónicos.",
                3,
                26,
                (
                    _ActividadSemilla("Mirador de los Cuernos", "Sendero panorámico junto al lago Nordenskjöld.", 1),
                    _ActividadSemilla("Laguna Amarga", "Avistamiento de fauna y paisaje.", 2),
                    _ActividadSemilla("Puerto Natales", "Recorrido por el paseo costero.", 3),
                ),
            ),
            _PaqueteSemilla(
                "Torres del Paine: Aventura austral",
                "Experiencia extendida entre glaciares, estancias y montaña.",
                4,
                41,
                (
                    _ActividadSemilla("Estancia patagónica", "Encuentro con tradiciones ganaderas.", 1),
                    _ActividadSemilla("Lago Pehoé", "Paseo y miradores del lago.", 2),
                    _ActividadSemilla("Glaciar Grey", "Navegación panorámica según condiciones.", 3),
                    _ActividadSemilla("Cerro Castillo", "Parada de regreso por la ruta austral.", 4),
                ),
            ),
        ),
    ),
)


def sembrar_datos_demo(
    repositorio: RepositorioSQLite,
    fecha_actual: date | None = None,
) -> None:
    """Crea datos de demostración y mueve sus paquetes respecto de la fecha dada."""
    hoy = fecha_actual or date.today()
    roles = {
        rol.nombre_rol.strip().casefold(): rol
        for rol in repositorio.crear_roles_predeterminados()
    }
    rol_cliente = roles["cliente"]

    with repositorio.transaccion():
        usuarios = {
            usuario.email.strip().casefold()
            for usuario in repositorio.listar(Usuario)
        }
        for numero in range(1, 11):
            email = f"usuario{numero:02d}@journeyadventure.cl"
            if email.casefold() in usuarios:
                continue
            repositorio.crear(
                Usuario(
                    id_rol=rol_cliente.id_rol,
                    nombre_completo=f"Usuario Demo {numero:02d}",
                    email=email,
                    password_hash=Usuario.crear_password_hash(_CLAVE_DEMO),
                    documento_identidad=f"DEMO-USER-{numero:03d}",
                    telefono=f"+5690000{numero:04d}",
                )
            )
            usuarios.add(email.casefold())

        destinos = {
            destino.nombre.strip().casefold(): destino
            for destino in repositorio.listar(Destino)
        }
        paquetes = {
            paquete.nombre_paquete.strip().casefold(): paquete
            for paquete in repositorio.listar(PaqueteTuristico)
        }
        paquetes_con_reservas = {
            reserva.id_paquete
            for reserva in repositorio.listar(Reserva)
        }
        relaciones = {
            (relacion.id_paquete, relacion.id_destino)
            for relacion in repositorio.listar(PaqueteDestino)
        }
        actividades = {}
        for actividad in repositorio.listar(ActividadPaquete):
            actividades.setdefault(actividad.id_paquete, set()).add(
                actividad.nombre.strip().casefold()
            )

        for destino_semilla in _DESTINOS:
            clave_destino = destino_semilla.nombre.casefold()
            destino = destinos.get(clave_destino)
            if destino is None:
                destino = repositorio.crear(
                    Destino(
                        nombre=destino_semilla.nombre,
                        pais="Chile",
                        ciudad=destino_semilla.ciudad,
                        descripcion=destino_semilla.descripcion,
                        costo_base=destino_semilla.costo_base,
                    )
                )
                destinos[clave_destino] = destino

            for paquete_semilla in destino_semilla.paquetes:
                clave_paquete = paquete_semilla.nombre.casefold()
                paquete = paquetes.get(clave_paquete)
                fecha_inicio = hoy + timedelta(
                    days=paquete_semilla.dias_hasta_inicio
                )
                duracion = paquete_semilla.dias
                if paquete is None:
                    fecha_fin = fecha_inicio + timedelta(days=duracion - 1)
                    costo = destino.costo_base * duracion
                    paquete = repositorio.crear(
                        PaqueteTuristico(
                            nombre_paquete=paquete_semilla.nombre,
                            descripcion=paquete_semilla.descripcion,
                            fecha_inicio=fecha_inicio,
                            fecha_fin=fecha_fin,
                            costo_total=costo,
                            cupos_totales=20,
                            cupos_disponibles=20,
                            estado="disponible",
                        )
                    )
                    paquetes[clave_paquete] = paquete
                else:
                    duracion_existente = (
                        paquete.fecha_fin - paquete.fecha_inicio
                    ).days + 1
                    duracion = max(duracion, duracion_existente)
                    fecha_fin = fecha_inicio + timedelta(days=duracion - 1)
                    if (
                        paquete.id_paquete not in paquetes_con_reservas
                        and (
                            paquete.fecha_inicio != fecha_inicio
                            or paquete.fecha_fin != fecha_fin
                        )
                    ):
                        paquete.fecha_inicio = fecha_inicio
                        paquete.fecha_fin = fecha_fin
                        repositorio.actualizar(paquete)

                clave_relacion = (paquete.id_paquete, destino.id_destino)
                if clave_relacion not in relaciones:
                    repositorio.crear(
                        PaqueteDestino(
                            id_paquete=paquete.id_paquete,
                            id_destino=destino.id_destino,
                            orden_itinerario=1,
                            dias_estadia=duracion,
                            costo_asignado=destino.costo_base * duracion,
                        )
                    )
                    relaciones.add(clave_relacion)

                nombres_actividades = actividades.setdefault(
                    paquete.id_paquete, set()
                )
                for actividad_semilla in paquete_semilla.actividades:
                    clave_actividad = actividad_semilla.nombre.casefold()
                    if clave_actividad in nombres_actividades:
                        continue
                    repositorio.crear(
                        ActividadPaquete(
                            id_paquete=paquete.id_paquete,
                            nombre=actividad_semilla.nombre,
                            descripcion=actividad_semilla.descripcion,
                            dia_relativo=actividad_semilla.dia,
                        )
                    )
                    nombres_actividades.add(clave_actividad)
