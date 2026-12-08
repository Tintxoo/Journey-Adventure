# Modelos UML y procesos BPMN

Estos modelos describen la aplicación de consola y sus entidades actuales. Las
reglas de negocio y los nombres se contrastaron con `src/dominio`,
`src/persistencia` y `src/presentacion`.

## Diagrama de clases UML

```plantuml
@startuml
skinparam classAttributeIconSize 0

class Rol {
  +id_rol: int
  +nombre_rol: str
  +descripcion: str
  +obtener_permisos(): list[str]
  +tiene_permiso(permiso: str): bool
}

class Usuario {
  +id_usuario: int
  +id_rol: int
  +nombre_completo: str
  +email: str
  -password_hash: str
  +documento_identidad: str
  +telefono: str
  +activo: bool
  +crear_password_hash(contrasena): str
  +verificar_password(contrasena): bool
}

class Destino {
  +id_destino: int
  +nombre: str
  +pais: str
  +ciudad: str
  +costo_base: Decimal
  +disponible: bool
  +validar(): bool
  +eliminar_logico(): None
}

class PaqueteTuristico {
  +id_paquete: int
  +nombre_paquete: str
  +fecha_inicio: date
  +fecha_fin: date
  +costo_total: Decimal
  +cupos_totales: int
  +cupos_disponibles: int
  +verificar_disponibilidad(personas): bool
  +descontar_cupos(personas): None
  +calcular_avance(actividades, fecha): AvancePaquete
}

class PaqueteDestino {
  +id_paquete_destino: int
  +id_paquete: int
  +id_destino: int
  +orden_itinerario: int
  +dias_estadia: int
  +costo_asignado: Decimal
}

class ActividadPaquete {
  +id_actividad: int
  +id_paquete: int
  +nombre: str
  +dia_relativo: int
  +fecha_programada(fecha_inicio): date
  +validar_para_paquete(inicio, fin): bool
}

class Reserva {
  +id_reserva: int
  +codigo_reserva: str
  +id_usuario: int
  +id_paquete: int
  +cantidad_personas: int
  +monto_total: Decimal
  +estado_reserva: str
  +snapshot_paquete: str
}

class Pasajero {
  +id_pasajero: int
  +id_reserva: int
  +nombre_completo: str
  +documento_identidad: str
  +fecha_nacimiento: date
  +es_titular: bool
  +validar_datos(): bool
}

class RepositorioSQLite {
  +crear(entidad): Entidad
  +obtener(tipo, id): Entidad
  +listar(tipo): list[Entidad]
  +actualizar(entidad): Entidad
  +eliminar(tipo, id): bool
  +transaccion(): ContextManager
  +cancelar_reserva(id): Reserva
}

Usuario "*" --> "1" Rol : pertenece a
Reserva "*" --> "1" Usuario : titular de
Reserva "*" --> "1" PaqueteTuristico : reserva
Reserva "1" *-- "1..*" Pasajero : incluye
PaqueteTuristico "1" *-- "1..*" PaqueteDestino : itinerario
PaqueteDestino "*" --> "1" Destino : selecciona
PaqueteTuristico "1" *-- "*" ActividadPaquete : programa
RepositorioSQLite ..> Rol
RepositorioSQLite ..> Usuario
RepositorioSQLite ..> Destino
RepositorioSQLite ..> PaqueteTuristico
RepositorioSQLite ..> Reserva
RepositorioSQLite ..> Pasajero
@enduml
```

La aplicación y la persistencia permiten paquetes en construcción sin destinos
y reservas creadas desde la interfaz con uno o más pasajeros. La multiplicidad
mínima del diagrama representa la regla del flujo de reserva: solo se ofrecen
paquetes con destinos disponibles y se guardan todos los pasajeros dentro de
una misma transacción.

## Diagrama de casos de uso

```plantuml
@startuml
left to right direction
actor Cliente
actor Administrador

rectangle "Journey Adventure" {
  usecase "Registrarse" as U1
  usecase "Autenticarse" as U2
  usecase "Consultar destinos" as U3
  usecase "Consultar paquetes y disponibilidad" as U4
  usecase "Reservar paquete" as U5
  usecase "Consultar mis reservas" as U6
  usecase "Cancelar reserva propia" as U7
  usecase "Consultar avance de viaje reservado" as U8
  usecase "Gestionar destinos" as U9
  usecase "Gestionar paquetes e itinerarios" as U10
  usecase "Gestionar reservas y pasajeros" as U11
  usecase "Gestionar cuentas y desbloqueos" as U12
}

Cliente --> U1
Cliente --> U2
Cliente --> U3
Cliente --> U4
Cliente --> U5
Cliente --> U6
Cliente --> U7
Cliente --> U8
Administrador --> U2
Administrador --> U9
Administrador --> U10
Administrador --> U11
Administrador --> U12
@enduml
```

## Proceso BPMN: reservar un paquete

Representación conceptual con eventos, tareas, compuertas exclusivas y carriles
para conservar la trazabilidad del flujo implementado.

```mermaid
flowchart LR
  subgraph Cliente
    A((Inicio)) --> B[Autenticarse]
    B --> C[Seleccionar paquete y pasajeros]
  end
  subgraph Sistema
    D{¿Credenciales válidas?}
    E[Mostrar error y permitir reintento]
    F[Validar fechas, destinos y cupos]
    G{¿Datos válidos y cupos suficientes?}
    H[Crear reserva, pasajeros y descontar cupos en una transacción]
    I((Reserva confirmada))
    J[Revertir la transacción e informar el error]
    K((Fin sin reserva))
  end
  B --> D
  D -- No --> E --> B
  D -- Sí --> C --> F --> G
  G -- Sí --> H --> I
  G -- No --> J --> K
```

## Proceso BPMN: gestionar un paquete

```mermaid
flowchart LR
  subgraph Administrador
    A((Inicio)) --> B[Crear o seleccionar paquete]
    B --> C[Asociar destinos y definir estadías]
  end
  subgraph Sistema
    D{¿Destino activo y relación válida?}
    E[Guardar itinerario]
    F[Sumar los costos asignados a los destinos asociados]
    G((Paquete actualizado))
    H[Rechazar cambios e informar validación]
    I((Fin sin cambios))
  end
  C --> D
  D -- Sí --> E --> F --> G
  D -- No --> H --> I
```

Los diagramas Mermaid de procesos expresan el flujo BPMN de forma conceptual;
para una entrega formal, el equipo debe exportarlos o recrearlos en un
modelador BPMN 2.0 y revisar la notación y los participantes.
