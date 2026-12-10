# ADR-0009 — Interés mutuo: dos filas por par, match explícito y contacto liberado como hecho registrado

- Estado: Aceptado (B-07 y F-09, US-09, US-16, US-17, FR-011, FR-013). F-09 (#62) añade permiso explícito por match. Complementa ADR-0007 (auditoría transaccional) y ADR-0008 (retirada e invalidación inmediata).

## Contexto

Un candidato y una empresa declaran interés cada uno por su lado. El flujo debe ser idempotente (FR-011), hacer visible a cada parte la señal seudonimizada de interés de la otra y reservar la identidad y el contacto hasta que haya match y permiso explícito (FR-013). La visibilidad unilateral permite responder a la oferta, pero no crea un match ni revela identidad o contacto.

La tentación es guardar un único registro de interés por par candidato/vacante y marcar ahí los dos lados, o calcular el match con un `JOIN` cada vez que se lee.

## Decisión

1. **Una fila de interés por actor y par** (`interests`): `company_id`, `candidate_id`, `vacancy_id`, `actor` (`company`/`candidate`), único por los cuatro. Repetir la misma decisión reutiliza la fila y no mueve `created_at`; retirar y volver a expresar reactiva la misma fila, limpiando `withdrawn_at`.
2. **El `actor` es una columna, no una deducción.** Sin ella, "el interés del candidato" y "el interés de la empresa" serían la misma fila: la segunda expresión del mismo lado haría match consigo misma. Cada parte puede consultar la señal activa opuesta en una proyección seudonimizada; esta señal no crea un match ni libera contacto.
3. **El match es una tabla** (`mutual_matches`), única por `(candidate_id, vacancy_id)`, con `state` (`active`/`closed`), `contact_released` y `closed_at`. Guarda el hecho de la liberación y la fecha de cierre; un `JOIN` calculado no podría responder "¿desde cuándo está liberado?" ni servir de punto de auditoría.
4. **Solo el servidor crea el match**, al ver un interés activo de cada lado. Crear un match no libera el contacto. La persona candidata autoriza explícitamente compartirlo para ese match mediante una operación autenticada; el servidor comprueba que es una de las dos partes, activa el match y dueña del perfil. El cliente no puede fijar estados ni campos de liberación al expresar interés.
5. **La retirada y el cierre revocan el acceso.** Retirar un interés cierra el match y deja de servirse el contacto en la misma transacción; repetir la retirada no cambia nada. La autorización se conserva por match y no se reutiliza para otras vacantes.
6. **Un único `404` para "no existe" y "no es tuyo"**, y respuesta idéntica para un interés propio exista o no el otro lado: la ruta no sirve para enumerar candidatos ni matches.
7. **Carrera resuelta por constraints, no por confianza en el lock.** El servicio bloquea la fila (`FOR UPDATE`) y, además, trata la violación de los dos `UNIQUE` (interés y match) como un resultado válido: el que pierde continúa desde la fila que escribió el otro. En SQLite el lock no serializa y la carrera es rara, así que la prueba de la API simula la violación del constraint en lugar de confiar en que ocurra.

## Consecuencias

- Dos filas de interés por par son el doble de filas que la alternativa de una sola, y a cambio el flujo es legible: cada actor tiene su decisión y su fecha.
- El estado `closed` de un match y el `withdrawn` de un interés no se borran nunca: es historia, no basura.
- Un match cerrado se reabre sobre la misma fila cuando los dos vuelven a estar interesados, porque el `UNIQUE` impide una segunda. El contacto vuelve a quedar bloqueado y la persona candidata debe autorizarlo otra vez.
- La prueba de carrera a nivel de API no puede reproducir la interleaving real en SQLite; queda cubierta por la simulación del constraint y, en PostgreSQL, por el lock de fila.
