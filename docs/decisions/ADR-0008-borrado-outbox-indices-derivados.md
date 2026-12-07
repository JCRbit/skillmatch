# ADR-0008 — Borrado y retirada: invalidación inmediata, outbox transaccional y destinos verificables

- Estado: Aceptado (B-08, P-08, FR-019). Complementa ADR-0003 y ADR-0004.

## Contexto

Borrar un perfil o retirar un consentimiento debe alcanzar los datos originales y los derivados. Los derivados externos (índice vectorial, búsqueda) no pueden entrar en la transacción de la base de datos. ADR-0004 propone Redis + ARQ, que no está desplegado; ADR-0003 prevé Qdrant, que tampoco existe.

## Decisión

1. **Tres niveles separados:** invalidación inmediata (en la transacción de la petición), borrado efectivo (`purge` del destino) y confirmación (`verify` del destino por inspección).
2. **Borrado explícito** de dependientes (hijo → padre), sin depender de `ON DELETE CASCADE`.
3. **Outbox transaccional:** el trabajo (`deletion_jobs`) se escribe en la misma transacción que la solicitud. Estados `pending → processing → completed | dead`, una fila de confirmación por destino (`deletion_job_targets`), reintentos con espera exponencial, *lease* para recuperar trabajos de procesos caídos.
4. **`completed` solo con confirmación de todos los destinos registrados.** El procesador no se construye sin destinos: un registro vacío no confirma nada.
5. **Claim con compare-and-set** (`UPDATE … WHERE`), no `SKIP LOCKED`, para que funcione igual en PostgreSQL y en las pruebas con SQLite.
6. **Procesamiento integrado en la API, sin worker requerido.** Después del `commit` de un borrado o retirada, FastAPI programa una pasada acotada del procesador como tarea de respuesta. El `lifespan` ejecuta otra pasada al arrancar para recuperar trabajos pendientes tras un fallo o suspensión. La fila del outbox sigue siendo atómica con el cambio local; si la API se detiene o falla la pasada, el trabajo persiste hasta el siguiente disparo. Se conserva `skillmatch-lifecycle` como herramienta opcional de operación/recuperación. Varias instancias de API o el comando pueden competir con seguridad gracias al claim atómico y a los pasos idempotentes. Si ADR-0004 se acepta, `DerivedIndexPort` y las tablas se conservan.
7. **Destino real único hoy:** `CandidateResidueAdapter`, en el módulo `candidates`, que implementa el contrato definido por `lifecycle`. Así `lifecycle` solo depende de `audit` y no hay ciclos. No se escribe ningún adaptador para un índice que no existe.
8. Los trabajos y los logs guardan **códigos** de fallo, no mensajes de excepción. `candidate_id` es un entero sin clave foránea (el perfil ya no existe cuando el trabajo se ejecuta) y no se expone en la API.

## Consecuencias

- Mientras no haya índice externo, la garantía de borrado cubre las tablas de la aplicación y no se afirma nada más.
- El procesamiento es oportunista: si la API se duerme justo después de una solicitud y la tarea no llega a ejecutarse, el trabajo queda pendiente hasta el siguiente arranque o solicitud con trabajo de borrado. Es un retraso, no una pérdida.
- Los ids de perfil pueden reutilizarse en SQLite; el adaptador no limpia un id que vuelve a ser un perfil vivo (`superseded`).
- Los trabajos completados no se purgan (sin política de retención definida).
- Una futura integración con un índice añade un adaptador y lo registra en `build_adapters`; los trabajos pendientes se procesarán contra él.
