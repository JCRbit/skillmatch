# ADR-0008 — Borrado y retirada: invalidación inmediata, outbox transaccional y destinos verificables

- Estado: Aceptado (B-08, FR-019). Complementa ADR-0003 y ADR-0004.

## Contexto

Borrar un perfil o retirar un consentimiento debe alcanzar los datos originales y los derivados. Los derivados externos (índice vectorial, búsqueda) no pueden entrar en la transacción de la base de datos. ADR-0004 propone Redis + ARQ, que no está desplegado; ADR-0003 prevé Qdrant, que tampoco existe.

## Decisión

1. **Tres niveles separados:** invalidación inmediata (en la transacción de la petición), borrado efectivo (`purge` del destino) y confirmación (`verify` del destino por inspección).
2. **Borrado explícito** de dependientes (hijo → padre), sin depender de `ON DELETE CASCADE`.
3. **Outbox transaccional:** el trabajo (`deletion_jobs`) se escribe en la misma transacción que la solicitud. Estados `pending → processing → completed | dead`, una fila de confirmación por destino (`deletion_job_targets`), reintentos con espera exponencial, *lease* para recuperar trabajos de procesos caídos.
4. **`completed` solo con confirmación de todos los destinos registrados.** El procesador no se construye sin destinos: un registro vacío no confirma nada.
5. **Claim con compare-and-set** (`UPDATE … WHERE`), no `SKIP LOCKED`, para que funcione igual en PostgreSQL y en las pruebas con SQLite.
6. **Procesamiento operativo mediante un comando** (`skillmatch-lifecycle`) como servicio de `compose.yaml`, sin Redis. Un endpoint administrativo solo monitoriza y reintenta; no es el mecanismo de procesamiento. Se descartan el bucle dentro del proceso de la API (se pierde al reiniciar y compite entre réplicas) y ARQ (requiere infraestructura inexistente). Si ADR-0004 se acepta, el contrato `DerivedIndexPort` y la tabla se conservan; solo cambia quién invoca al procesador.
7. **Destino real único hoy:** `CandidateResidueAdapter`, en el módulo `candidates`, que implementa el contrato definido por `lifecycle`. Así `lifecycle` solo depende de `audit` y no hay ciclos. No se escribe ningún adaptador para un índice que no existe.
8. Los trabajos y los logs guardan **códigos** de fallo, no mensajes de excepción. `candidate_id` es un entero sin clave foránea (el perfil ya no existe cuando el trabajo se ejecuta) y no se expone en la API.

## Consecuencias

- Mientras no haya índice externo, la garantía de borrado cubre las tablas de la aplicación y no se afirma nada más.
- Los ids de perfil pueden reutilizarse en SQLite; el adaptador no limpia un id que vuelve a ser un perfil vivo (`superseded`).
- Los trabajos completados no se purgan (sin política de retención definida).
- Una futura integración con un índice añade un adaptador y lo registra en `build_adapters`; los trabajos pendientes se procesarán contra él.
