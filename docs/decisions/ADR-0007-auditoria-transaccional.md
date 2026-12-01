# ADR-0007 — Auditoría de acciones sensibles: eventos seudonimizados en la misma transacción

- Estado: Aceptado (B-08, FR-018)

## Contexto

FR-018 exige un registro persistente de las acciones sensibles. Dos riesgos opuestos: perder eventos (operación confirmada sin evento) y filtrar datos personales a través del propio registro.

## Decisión

1. **Evento en la misma transacción.** `AuditRecorder` solo prepara el evento en la sesión del servicio (`session.add`), sin `commit`. El servicio lo añade antes de su `commit()`. Si el evento falla, la operación se revierte. Se descarta confirmar la operación y abrir luego otra transacción para el evento.
2. **Seudónimos, no identidades.** `actor_ref` y `resource_ref` son HMAC-SHA256 con clave del servidor y separación por tipo. Sin claves foráneas a `users`: borrar una cuenta o un perfil no obliga a tocar la auditoría, y la auditoría sola no identifica a nadie.
3. **Sin texto libre por construcción.** Cada acción tiene un esquema de detalles (Pydantic estricto, `extra="forbid"`) cuyos campos solo pueden ser enums, booleanos o enteros acotados. Se descarta filtrar cadenas con expresiones regulares: una cadena que cumple un patrón no es segura por ello.
4. **Vocabularios cerrados también en la base de datos** (`CHECK`), con copia congelada en la migración y un test que la compara con el modelo.
5. **Solo inserción en tres capas** (código, listeners del ORM, triggers de PostgreSQL).
6. **Operaciones fallidas:** se audita el login fallido y la proyección no compartida, con commit propio y sin el texto que escribió el cliente. Los `403` por rol no se auditan (sin sesión en el manejador global).
7. **Dependencias:** `audit` es un módulo hoja; el resto lo importa por su raíz. Su vocabulario de roles y estados replica el de otros módulos (con tests de coherencia) para no depender de ellos.

## Consecuencias

- Cada servicio modificado hace un `flush` previo al `commit` en las creaciones (para conocer el id).
- Añadir una acción exige: enum, esquema de detalles, migración y pruebas.
- Los eventos de lectura (`projection.viewed`, `audit.read`) hacen que un `GET` escriba.
- Rotar la clave HMAC rompe la correlación entre eventos antiguos y nuevos.
- Sin política de retención por ahora.
