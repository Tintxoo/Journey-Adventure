# Planificación ágil

Plan de referencia de cuatro semanas, alineado con la duración indicada en la
guía. El equipo debe reemplazar los roles genéricos por nombres reales y
registrar las fechas efectivas, acuerdos y evidencias de sus reuniones; este
archivo no afirma que esas actividades ya se hayan realizado.

## Roles y responsabilidades

Para un equipo de dos personas, combinar los roles de desarrollo y calidad; con
tres integrantes, asignar una persona a cada responsabilidad.

| Rol | Responsabilidades |
|---|---|
| Líder de proyecto | Priorizar el backlog, facilitar reuniones, dar seguimiento a bloqueos y coordinar entregas. |
| Desarrollo de dominio y persistencia | Entidades, reglas de negocio, DAO, esquema SQLite y transacciones. |
| Desarrollo de interfaz, seguridad y calidad | Menús, validaciones, autenticación, pruebas, documentación y trazabilidad. |

## Product Backlog priorizado

| Prioridad | Historia / resultado | Criterio de aceptación |
|---|---|---|
| P1 | Persistencia y modelo del dominio | Los datos principales se guardan en SQLite y las relaciones usan claves foráneas. |
| P1 | Gestión de destinos | El administrador puede crear, modificar, desactivar y listar destinos. |
| P1 | Gestión de paquetes e itinerarios | El administrador puede crear y modificar paquetes y asociar más de un destino. |
| P1 | Precio y disponibilidad | Se calcula el costo desde las asociaciones y se informa la disponibilidad de cupos. |
| P1 | Registro y autenticación | Un cliente puede registrarse e iniciar sesión con credenciales protegidas. |
| P1 | Reservas y pasajeros | Una reserva guarda sus pasajeros y descuenta cupos de forma atómica. |
| P1 | Historial y cancelación | El cliente consulta solo sus reservas y puede cancelar una reserva futura propia. |
| P2 | Seguridad y validaciones | Se aplican controles de rol, validación de entradas y bloqueo tras intentos fallidos. |
| P2 | Calidad y entrega | Las pruebas, diagramas, decisiones técnicas e instrucciones de ejecución se documentan. |

## Sprint Backlog y entregables

| Sprint | Semana | Objetivo y tareas seleccionadas | Entregable / revisión |
|---|---|---|---|
| 1 | 1 | Levantar y priorizar requisitos; definir roles; diseñar entidades, casos de uso y procesos; acordar el esquema de datos. | Requisitos trazables, primeros diagramas UML/BPMN y plan de trabajo revisado. |
| 2 | 2 | Implementar entidades, SQLite, claves foráneas y CRUD de destinos y paquetes; validar asociaciones de destinos y costos. | Flujos administrativos demostrables y pruebas de persistencia/validación. |
| 3 | 3 | Implementar registro, autenticación por rol, protección de contraseñas y reservas con pasajeros, cupos y transacciones. | Flujos de cliente y administrador demostrables; pruebas de autenticación y reservas. |
| 4 | 4 | Corregir defectos; ejecutar pruebas; revisar seguridad y trazabilidad; terminar informe, instrucciones y preparación de defensa. | Versión revisada, informe técnico, evidencia de pruebas y defensa individual preparada. |

## Seguimiento y definición de terminado

- Reunión breve de seguimiento al menos una vez por semana; registrar acuerdos,
  responsables, bloqueos y decisiones.
- Al cierre de cada sprint, revisar el entregable contra sus criterios de
  aceptación y actualizar el backlog.
- Una tarea se considera terminada cuando el cambio está integrado, las
  validaciones pertinentes pasan y la documentación relacionada está
  actualizada.
- Antes de entregar, cada integrante debe poder explicar su aporte, las
  decisiones técnicas y la validación del uso de herramientas de IA. Completar
  nombres, fechas y evidencia real del equipo antes de adjuntar el informe.
