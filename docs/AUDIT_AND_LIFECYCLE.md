# Auditoría de acciones y ciclo de vida de datos derivados (B-08)

Estado: implementado en la rama `feat/B-08-audit-lifecycle` | Requisitos: `FR-018`, `FR-019` | Decisiones: [ADR-0007](decisions/ADR-0007-auditoria-transaccional.md), [ADR-0008](decisions/ADR-0008-borrado-outbox-indices-derivados.md)

Este documento describe lo que el código **hace hoy**, no lo que se pretende. Lo que depende de infraestructura que no existe está en la sección 11.

## 1. Resumen

- Cada acción sensible escribe un **evento de auditoría** persistente, en la **misma transacción** que la operación.
- Los eventos no contienen identidades ni texto del cliente: solo **seudónimos** y valores de **vocabularios cerrados**.
- El borrado de un perfil y la retirada de un consentimiento actúan **de inmediato** sobre las tablas de la aplicación y encolan un **trabajo de borrado** (outbox transaccional) para los datos derivados.
- La API ejecuta una pasada tras cada borrado/retirada confirmada y al arrancar; marca los trabajos `completed` **solo cuando cada destino registrado verifica, inspeccionando, que no queda nada**.
- Hoy el único destino real es la propia base de datos de candidatos. **No existe ningún índice externo** (Qdrant, búsqueda): no se promete nada sobre ellos.

## 2. Eventos y matriz de cobertura

Prefijo de rutas: `/api/v1`. Las pruebas están en `backend/tests/` (`api/test_audit_trail.py` salvo que se indique otra cosa).

| ID | Operación | Endpoint | Servicio | Evento (`action`) | Actor | Recurso | Resultados | Prueba |
|---|---|---|---|---|---|---|---|---|
| A-01 | Registro | `POST /auth/register` | `AuthService.register` | `auth.registered` | usuario nuevo | `user` | success | `test_registration_is_audited_without_the_email` |
| A-02 | Login correcto | `POST /auth/login` | `AuthService.login` | `auth.login` | usuario | `user` | success | `test_a_successful_login_is_audited_with_the_account_pseudonym` |
| A-03 | Login fallido | `POST /auth/login` | `AuthService._deny_login` | `auth.login_failed` | usuario si existe, si no ninguno | `user` | denied | `test_a_failed_login_is_audited_and_the_client_still_sees_one_generic_error` |
| A-04 | Crear perfil | `POST /candidates/me` | `CandidateService.create_profile` | `profile.created` | talento | `candidate_profile` | success | `test_profile_creation_and_deletion_are_audited_and_survive_the_profile` |
| A-05 | Borrar perfil | `DELETE /candidates/me` | `CandidateService.delete_profile` | `profile.deleted` | talento | `candidate_profile` | success | ídem; `test_lifecycle_erasure.py` |
| A-06 | Cambiar visibilidad | `PUT /candidates/me/visibility` | `replace_visibility` | `visibility.changed` | talento | `candidate_profile` | success (solo si cambia) | `test_a_visibility_change_is_audited_only_when_something_changes` |
| A-07 | Conceder / retirar consentimiento | `PUT /candidates/me/consents/{purpose}` | `set_consent` | `consent.granted` / `consent.withdrawn` | talento | `candidate_profile` | success (solo si cambia) | `test_granting_and_withdrawing_consent_are_audited_with_the_purpose` |
| A-08 | Borrar proyecto | `DELETE /candidates/me/projects/{id}` | `delete_project` | `project.deleted` | talento | `project` | success | `test_deleting_a_project_is_audited_without_its_content` |
| A-09 | Revisar evidencia | `PATCH /candidates/me/projects/{id}/evidences/{id}` | `review_evidence` | `evidence.reviewed` | talento | `evidence` | success | `test_an_evidence_review_is_audited_without_the_note_or_the_correction` |
| A-10 | Leer proyección B-06 | `GET /candidates/{id}` | `get_projection` | `projection.viewed` | empresa | `candidate_profile` | success, denied | `test_reading_a_projection_is_audited_for_the_company`, `test_a_refused_projection_is_audited_and_answers_like_a_missing_profile` |
| A-11 | Empresa: crear / editar / borrar | `POST`, `PATCH`, `DELETE /companies/me` | `CompanyService` | `company.created` / `.updated` / `.deleted` | empresa | `company` | success | `test_company_operations_are_audited` |
| A-12 | Oferta: crear / editar / borrar | `POST /jobs`, `PATCH`, `DELETE /jobs/{id}` | `VacancyService` | `vacancy.created` / `.updated` / `.deleted` | empresa | `vacancy` | success | `test_vacancy_operations_are_audited` |
| A-13 | Leer la auditoría | `GET /admin/audit-events` | `AuditQueryService.read_page` | `audit.read` | admin | `audit_log` | success | `test_reading_the_trail_is_itself_audited` |
| L-01 | Trabajo de borrado completado | API / CLI opcional | `DeletionProcessor` | `deletion.completed` | sistema | `deletion_job` | success | `unit/test_lifecycle_processor.py::test_completion_is_audited_in_the_same_transaction` |
| L-02 | Trabajo de borrado agotado | API / CLI opcional | `DeletionProcessor` | `deletion.failed` | sistema | `deletion_job` | failed | `unit/test_lifecycle_processor.py::test_a_job_out_of_attempts_is_dead_audited_and_never_completed` |
| L-03 | Reintento manual | `POST /admin/lifecycle/jobs/{id}/retry` | `LifecycleAdminService.retry` | `deletion.retried` | admin | `deletion_job` | success | `test_admin_lifecycle_api.py::test_a_dead_job_can_be_retried_and_the_retry_is_audited` |

### Operaciones sensibles que **no** se auditan, y por qué

- Lecturas del propio usuario, preferencias, habilidades y crear/editar proyectos: datos declarativos propios, de alto volumen y sin efecto sobre terceros ni sobre derivados. Es una decisión revisable: añadir una acción exige ampliar el vocabulario (modelo, migración, esquema de detalles).
- Respuestas `403` por rol: no hay manejador global con sesión de base de datos; auditarlas queda pendiente de decisión (ver sección 11).
- Borrar o editar una oferta o empresa ajena: responde `404` sin cambiar nada; no hay evento.

## 3. Qué contiene un evento y qué se excluye

Tabla `audit_events` (migración `d4e5f6a7b8c9`): `event_id`, `occurred_at`, `action`, `outcome`, `actor_ref`, `actor_role`, `resource_type`, `resource_ref`, `request_id`, `schema_version`, `details`.

- `actor_ref` y `resource_ref` son **HMAC-SHA256** de `tipo:id` con la clave `SKILLMATCH_AUDIT_PSEUDONYM_KEY`. No hay claves foráneas a `users` ni identificadores en claro. Quien tenga la clave puede recalcular la referencia de un id concreto para investigar; sin ella no se puede invertir.
- `details` se valida con un esquema **por acción** (`modules/audit/details.py`): solo enums, booleanos y enteros acotados; **ningún campo `str`, mapa o lista**. Un test recorre todos los esquemas y falla si aparece uno. Una cadena cumpliendo un regex no se considera segura: o pertenece a un vocabulario cerrado o no se guarda.
- Valores del cliente (`policy_version`) se traducen mediante lista permitida; lo desconocido se guarda como `other`.
- `request_id` solo se guarda si es un UUID válido (el servidor acepta el que envía el cliente).
- **Nunca** se guardan: contraseñas, tokens, emails, nombres, texto de proyectos o notas, cuerpos de petición o respuesta, excepciones, IP. En un login fallido no se guarda lo que el cliente escribió.

## 4. Atomicidad

`AuditRecorder` solo hace `session.add(...)`: **no confirma, no revierte ni hace flush**. El servicio de negocio añade el evento justo antes de su `commit()`, de modo que operación y evento son una sola transacción. Si el evento no se puede preparar o persistir, el `commit` falla y la operación se revierte (`test_if_the_event_cannot_be_staged_the_operation_is_not_applied`, `test_if_persisting_the_event_fails_the_whole_transaction_is_rolled_back`).

Las operaciones **fallidas** (login erróneo, proyección no compartida) no tienen cambio de negocio que proteger: el servicio añade el evento, hace `commit` y después lanza el error con la misma respuesta de siempre.

## 5. Quién puede leer la auditoría

Solo el rol `ADMIN` (`GET /admin/audit-events`; `401` sin sesión, `403` para talento y empresa). Filtros por acción, resultado, tipo de recurso y fechas, todos de vocabulario cerrado; paginación por cursor (máx. 100). La respuesta contiene seudónimos y detalles ya validados, nunca identidades. La lectura queda auditada (`audit.read`). No existen rutas de escritura (`405`).

## 6. Inmutabilidad (tres capas)

1. El código no ofrece operaciones de modificación ni borrado de eventos.
2. Listeners de SQLAlchemy rechazan `UPDATE`/`DELETE` del ORM y sentencias masivas contra la tabla (`AuditImmutableError`).
3. En PostgreSQL, triggers (`audit_events_no_update_delete`, `audit_events_no_truncate`) rechazan `UPDATE`, `DELETE` y `TRUNCATE`.

Límite: un superusuario de base de datos puede desactivar los triggers; lo cierra la configuración de permisos del despliegue, no el código. Las sentencias SQL directas sobre una conexión saltan la capa 2 y solo las frena la capa 3.

## 7. Retirada de consentimiento y borrado de perfil

Ambas operaciones, **en una sola transacción**: cambian las tablas de la aplicación, encolan un trabajo de borrado y escriben el evento de auditoría.

### Datos y su tratamiento

| Dato | Clase | Borrado de perfil | Retirada de consentimiento |
|---|---|---|---|
| `candidate_profiles` | original | se borra | no cambia (`DISCOVERY` ⇒ `discoverable=false`) |
| `candidate_skills` | original | se borra | no cambia; deja de proyectarse si se retira `skills` |
| `candidate_consents` | original | se borra | se actualiza (no se borra) |
| `candidate_projects`, `…_evidences`, historial de revisión | original / derivado | se borran explícitamente | no cambian (no se comparten con empresas) |
| Proyección B-06 | derivado, se calcula en cada lectura | desaparece (404) | deja de incluir campos o responde 404 al instante |
| `audit_events` | trazabilidad | **se conserva**, seudonimizado | se conserva |
| `deletion_jobs` / `deletion_job_targets` | operativo | se crea el trabajo | se crea el trabajo |
| Índices externos | derivado | **no existen hoy** | **no existen hoy** |

Los borrados son **explícitos**, en orden hijo → padre, sin depender de `ON DELETE CASCADE` (que SQLite de pruebas no aplica). Esto también corrige que `delete_project` dejase evidencias huérfanas en esos entornos.

**Decisión pendiente de revisión humana:** los consentimientos se borran con el perfil; solo queda el evento seudonimizado como prueba. Si la política exige conservar prueba de consentimiento, hay que cambiarlo.

Tres niveles, separados a propósito:

1. **Invalidación inmediata**: en la transacción de la petición; la proyección ya no sirve el dato.
2. **Borrado efectivo**: `purge` de cada destino.
3. **Confirmación**: `verify` de cada destino, por inspección; solo entonces el trabajo pasa a `completed`.

## 8. Outbox y procesamiento

Tablas `deletion_jobs` y `deletion_job_targets` (migración `e5f6a7b8c9d0`). El trabajo se crea en la misma transacción que la solicitud; si esa transacción se revierte, no existe trabajo.

```
pending ──claim──▶ processing ──todos los destinos confirman──▶ completed
   ▲                   │
   │   fallo (con espera exponencial 30 s … 1 h)
   └───────────────────┤
                       └──intentos agotados──▶ dead ──reintento manual──▶ pending
```

- **Claim atómico** (`UPDATE … WHERE state='pending' …`, válido en PostgreSQL y SQLite): dos procesos no pueden tomar el mismo trabajo.
- **Recuperación**: un trabajo en `processing` con el *lease* vencido (5 min) se vuelve a tomar; cada toma cuenta como intento, de modo que un bucle de caídas termina en `dead`.
- **Idempotencia**: `purge` y `verify` deben serlo; un destino ya confirmado no se vuelve a llamar.
- **Errores parciales**: hay una fila de confirmación por destino; el trabajo no se completa mientras alguna esté pendiente.
- **Sin confirmaciones vacías**: el procesador no se puede construir sin destinos.
- Resultado `superseded` (p. ej. el consentimiento se concedió de nuevo antes de ejecutarse): cuenta como confirmado.
- En el trabajo y en los logs solo se guardan **códigos** de fallo, nunca mensajes de excepción.

## 9. Destinos de datos derivados

Contrato: `DerivedIndexPort` (`name`, `purge`, `verify`). Registro único en `cli/lifecycle.py::build_adapters`.

| Destino | Estado | Qué hace |
|---|---|---|
| `candidate_data` (`CandidateResidueAdapter`) | **integrado y verificado** | Barre filas que sobreviven a un perfil borrado y verifica por conteo; en retiradas de consentimiento verifica que la puerta sigue cerrada. |
| Qdrant / índice de búsqueda | **no existe** | `modules/rag` y `modules/matching` están vacíos. Cuando se despliegue, se añade su adaptador junto al anterior y los trabajos existentes seguirán el mismo contrato. |

No se declara ninguna garantía de borrado en un índice externo.

## 10. Operación, monitorización y recuperación

- **Disparos automáticos**: la API programa una pasada con `BackgroundTasks` después del commit de cada borrado/retirada, y otra al iniciar la aplicación. No hay un servicio worker obligatorio ni sondeos periódicos. Si falla el proceso, el trabajo duradero se recogerá en el siguiente disparo. `skillmatch-lifecycle --once` sigue disponible para recuperación manual.
- **Monitorización**: `GET /admin/lifecycle/summary` (`pending`, `processing`, `completed`, `dead`, `stuck`, `oldest_pending_at`). Un `pending` antiguo puede indicar que la API está dormida o que las pasadas fallan; `dead > 0` requiere intervención humana. `GET /admin/lifecycle/jobs` muestra cada trabajo con el estado de cada destino y sin el candidato.
- **Recuperación**: `POST /admin/lifecycle/jobs/{job_id}/retry` devuelve un trabajo `dead` a `pending` (conserva los destinos ya confirmados); el siguiente arranque o disparo lo procesa.
- **Configuración**: `SKILLMATCH_AUDIT_PSEUDONYM_KEY` (≥ 32 caracteres) es obligatoria en staging y producción; sin ella el procesador no puede auditar y deja los trabajos pendientes para reintento. En local se usa una clave pública de desarrollo: ahí los seudónimos **no** están protegidos. Rotar la clave rompe el vínculo entre referencias antiguas y nuevas.

## 11. Garantías y límites

**Garantizado por el código y probado en SQLite en memoria:** atomicidad evento/operación, ausencia de datos personales en eventos, borrado explícito de dependientes, creación transaccional del trabajo, claim exclusivo, reintentos, idempotencia, recuperación por *lease*, estado `completed` solo con confirmación, protección de la lectura.

**Depende de infraestructura o no está garantizado:**

- Borrado en índices externos y copias de seguridad (FR-019): sin infraestructura, sin garantía. Las copias de seguridad quedan fuera del alcance del código y necesitan una política de retención.
- Triggers de inmutabilidad: en CI solo se comprueba que la migración se aplica y se revierte en PostgreSQL; **no hay prueba automática de que bloqueen**. Pendiente de un test con PostgreSQL.
- Las pruebas usan SQLite (no aplica claves foráneas ni `FOR UPDATE`). El claim es compare-and-set por diseño; la concurrencia real entre procesos contra PostgreSQL no se ha probado.
- Auditar `403` por rol: no implementado. Auditar `projection.denied` permite a cualquier empresa generar eventos enumerando ids (no hay *rate limiting* en la aplicación); lo mismo aplica a los logins fallidos.
- No existe política de retención de `audit_events` ni de trabajos completados: crecen sin límite.
- No hay alta de administradores en la aplicación: el primer `ADMIN` debe provisionarse fuera de ella.
- Borrar una empresa depende de `ON DELETE CASCADE` para sus ofertas (no se cubre en SQLite); no es parte de FR-019.
- La clave de seudonimización no está validada al arrancar la API (solo al auditar), para no alterar el comportamiento de arranque existente.

## 12. Trazabilidad

| Requisito | Criterio | Código | Pruebas |
|---|---|---|---|
| FR-018 | Acción sensible ⇒ evento persistente | `modules/audit/*`, instrumentación en `identity`, `candidates`, `companies`, `jobs` | `api/test_audit_trail.py`, `unit/test_audit_*.py` |
| FR-018 | Sin datos sensibles en eventos | `audit/details.py`, `audit/recorder.py` | `test_no_details_field_can_hold_free_text`, `test_a_policy_version_typed_by_the_client_is_never_stored`, comprobaciones de fuga en `test_audit_trail.py` |
| FR-018 | Atomicidad | `audit/recorder.py` + commits de servicios | `test_if_the_event_cannot_be_staged_…`, `test_if_persisting_the_event_fails_…` |
| FR-018 | Solo admin lee; solo inserción | `api/admin.py`, `audit/models.py`, migración `d4e5f6a7b8c9` | `test_only_an_administrator_can_read_the_audit_trail`, `test_the_audit_trail_has_no_write_endpoints`, `unit/test_audit_models.py` |
| FR-019 | Borrado de perfil alcanza datos dependientes | `candidates/repository.py`, `candidates/service.py` | `api/test_lifecycle_erasure.py` |
| FR-019 | Retirada de consentimiento alcanza derivados | `candidates/service.py::_record_consent_change`, `lifecycle/*` | `test_withdrawing_*`, `test_a_withdrawn_consent_is_confirmed_…` |
| FR-019 | Outbox fiable, idempotente, recuperable | `lifecycle/processor.py`, `lifecycle/outbox.py` | `unit/test_lifecycle_processor.py` |
| FR-019 | Destinos reales y verificables | `candidates/lifecycle.py` | `api/test_candidate_residue_adapter.py` |
| FR-019 | Procesamiento operativo | `cli/lifecycle.py`, `compose.yaml` | `unit/test_lifecycle_cli.py` |
| B-05 / B-06 / S-06 / S-07 | Sin regresiones | — | `api/test_b08_compatibility.py` y las suites de cada tarea, sin modificar |
