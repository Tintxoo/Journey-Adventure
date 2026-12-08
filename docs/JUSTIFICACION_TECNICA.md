# Justificación técnica

## Alcance

Journey Adventure es una aplicación de consola en Python para la gestión
académica de destinos, paquetes turísticos, usuarios y reservas. La
implementación prioriza reglas de negocio comprobables, persistencia local y
una separación entre dominio, persistencia e interfaz. No constituye por sí
sola una plataforma de producción multiusuario.

## Decisiones de diseño

| Decisión | Justificación y evidencia |
|---|---|
| Programación orientada a objetos | Las entidades `Usuario`, `Destino`, `PaqueteTuristico` y `Reserva` concentran datos y validaciones del dominio; los menús coordinan los casos de uso. |
| Repositorio y DAO sobre SQLite | `RepositorioSQLite` centraliza CRUD, conversión de tipos, claves foráneas y transacciones; los DAO tipados ofrecen operaciones por entidad. SQLite evita un servicio de base de datos adicional para esta aplicación local. |
| Claves foráneas | Mantienen la integridad entre usuarios, roles, paquetes, destinos, reservas y pasajeros. Los destinos se desactivan en vez de borrarse físicamente para conservar referencias. |
| Transacciones para reservas | La reserva, los pasajeros y el descuento de cupos se confirman juntos. Ante una excepción, `RepositorioSQLite.transaccion()` revierte los cambios. La cancelación restaura cupos bajo la misma regla. |
| Precio por persona y detalle histórico | El total de una reserva se calcula como precio por persona por cantidad de viajeros. La reserva guarda un snapshot del paquete para que cambios posteriores del catálogo no reescriban lo contratado. |
| Validación en dominio y entrada | Se comprueban fechas, montos finitos no negativos, cupos, relaciones, pasajeros y credenciales antes de persistir; los parámetros SQL se envían como valores enlazados. |
| Separación por rol | La autenticación consulta el rol persistido y abre el menú correspondiente. El registro público siempre asigna el rol Cliente. |
| Dependencias mínimas | La aplicación usa la biblioteca estándar de Python, incluida `sqlite3`; `requirements.txt` indica Python 3.10 o posterior. Esto reduce instalación y dependencias externas. |

## Seguridad implementada y límites

- Las contraseñas se guardan como PBKDF2-HMAC-SHA256 con salt aleatorio y se
  comparan mediante `hmac.compare_digest`; no se almacenan en texto plano.
- Tres intentos fallidos bloquean temporalmente la cuenta durante un minuto.
  El administrador puede desbloquearla manualmente; también puede desactivar
  cuentas.
- Los formularios validan entradas y las vistas de entidades ocultan
  contraseñas, documentos y teléfonos.
- Las consultas de historial, avance y cancelación del cliente se limitan a
  reservas de su propia cuenta; las reservas canceladas restauran los cupos.
- El archivo SQLite no cifra los datos personales en reposo. El acceso al
  archivo depende de los permisos del sistema operativo; para producción se
  requiere control de acceso y una estrategia de cifrado/gestión de claves
  aprobada por la organización.
- La cuenta inicial del administrador y las cuentas demo tienen credenciales
  de desarrollo documentadas. La semilla demo se ejecuta al iniciar; antes de
  producción se debe cambiar la configuración predeterminada y evitar cargar
  cuentas de demostración.
- La autorización se aplica en el flujo de menús de la aplicación. Una
  plataforma multiusuario debería separar servicios de negocio y autorización
  para proteger también llamadas fuera de la interfaz.
- El sistema no procesa reembolsos por cancelación.

Estas limitaciones se explicitan para no presentar una aplicación local de
curso como un sistema listo para manejar información real de clientes.

## Persistencia y calidad

El esquema habilita claves foráneas y restricciones para evitar cupos
negativos, fechas invertidas y relaciones huérfanas. La suite automatizada se
ejecuta con:

```powershell
py -3 -m unittest discover -s tests -v
```

En la revisión de esta versión, las 29 pruebas automatizadas finalizaron
correctamente. Cubren persistencia, restricciones, transacciones,
autenticación, bloqueo temporal, reservas, cancelación, disponibilidad y datos
demo. La validación no equivale a una auditoría de seguridad ni a una prueba
de carga.

## Uso crítico de herramientas de IA

La guía requiere que el equipo comprenda y valide cualquier recomendación de
IA. Para la revisión técnica del código se contrastaron los flujos con los
requisitos, se ejecutó la suite existente y se revisaron diagnósticos del
editor. El equipo debe completar antes de entregar un registro fiel de las
herramientas utilizadas, las sugerencias aceptadas o descartadas, los cambios
realizados y la evidencia de validación. Cada integrante debe explicar esas
decisiones con sus propias palabras durante la defensa; no se debe declarar
como trabajo propio una contribución que no haya realizado.
