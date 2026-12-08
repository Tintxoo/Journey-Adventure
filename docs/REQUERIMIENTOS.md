# Requerimientos y trazabilidad

## Requerimientos funcionales

| ID | Requerimiento | Prioridad |
|---|---|---|
| RF-01 | Registrar, modificar, desactivar y listar destinos. | Alta |
| RF-02 | Crear, modificar, eliminar y listar paquetes turísticos. | Alta |
| RF-03 | Asociar múltiples destinos a un paquete y calcular su costo. | Alta |
| RF-04 | Registrar y autenticar usuarios por rol. | Alta |
| RF-05 | Crear reservas, agregar pasajeros y descontar cupos. | Alta |
| RF-06 | Consultar historial propio y cancelar reservas. | Alta |
| RF-07 | Consultar disponibilidad y avance de paquetes. | Media |

## Trazabilidad de requisitos

| Requisito | Evidencia en el sistema |
|---|---|
| RF-01 | Menú de destinos del administrador; eliminación lógica para conservar relaciones históricas. |
| RF-02 | Menú de paquetes del administrador con creación, actualización, eliminación y listado. |
| RF-03 | Relación `PaqueteDestino`, orden del itinerario y cálculo del costo a partir de sus costos asignados. |
| RF-04 | Registro público de clientes e inicio de sesión que enruta según el rol guardado. |
| RF-05 | Flujo de reserva que registra pasajeros y descuenta cupos dentro de una transacción SQLite. |
| RF-06 | Menú de paquetes reservados y cancelación de reservas futuras propias; los cupos se restauran. |
| RF-07 | Catálogo de paquetes filtrado por estado, cupos, fechas y destinos disponibles; avance desde reservas propias. |
| RNF-01 | PBKDF2-HMAC-SHA256 con salt aleatorio; la contraseña original no se almacena. |
| RNF-02 | Menús separados por rol y operaciones administrativas solo accesibles desde el menú Administrador. |
| RNF-03 | SQLite persistente con claves foráneas habilitadas al abrir la conexión. |
| RNF-04 | Validaciones de dominio e interfaz; errores de validación se informan sin mostrar trazas. |
| RNF-05 | Creación/cancelación de reservas y actualización de cupos mediante transacciones. |
| RNF-06 | Tres intentos fallidos activan un bloqueo temporal de un minuto; el administrador también puede desbloquear la cuenta. |

## Requerimientos no funcionales

| ID | Requerimiento | Criterio |
|---|---|---|
| RNF-01 | Contraseñas protegidas con PBKDF2-SHA256 y salt aleatorio. | Sin texto plano. |
| RNF-02 | Acceso restringido por rol. | Solo Administrador accede a gestión. |
| RNF-03 | Datos persistidos en SQLite con claves foráneas. | Operaciones reinician sin pérdida. |
| RNF-04 | Validación y manejo controlado de entradas inválidas. | Sin trazas técnicas al usuario. |
| RNF-05 | Operaciones de reserva y cupos realizadas en transacción. | Consistencia ante fallos. |
| RNF-06 | Bloqueo después de tres intentos fallidos. | La cuenta queda bloqueada durante un minuto o hasta que un administrador la desbloquee. |
