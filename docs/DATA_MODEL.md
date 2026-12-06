# Modelo de datos lógico (base inicial)

No es un esquema SQL definitivo; el esquema físico debe seguir a la auditoría y documentarse con migraciones Alembic.

## Entidades

- `users`: id, email normalizado, password hash o subject de proveedor de identidad, status, created_at, last_login_at.
- `roles` / `user_roles`: roles globales y permisos específicos, con restricciones explícitas.
- `candidate_profiles`: user_id, nombre público/pseudónimo, ciudad/ubicación opcional, modalidad, idiomas, resumen confirmado, estado, consent timestamps.
  - **Implementado en B-03** (migración `5d1e7a3c9b24`): `user_id` único, `display_name` (pseudónimo), `summary`, `city`, `languages`, preferencias (`work_modes`, `contract_types`, `preferred_locations`, `interests`) y flags de visibilidad (`discoverable`, `show_location`, ambos `false` por defecto). Pendiente: estado y consent timestamps (B-05). Ver [CANDIDATE_PROFILE.md](CANDIDATE_PROFILE.md).
- `candidate_skills`: candidate_id, skill canonical, nivel auto-declarado/evaluado, source/evidence refs, confidence, updated_at.
  - **Implementado en B-03**: skills **declaradas** (`name`, `name_key` único por candidato, `level` autodeclarado).
  - **Evolución prevista**: integración con la taxonomía canónica de S-01 mediante `skill_canonical_id`, `observed_raw_term` y `taxonomy_version`, además de referencias a evidencias y `confidence`. Estos campos no forman parte todavía de la migración B-03.
- `candidate_cross_functional_declarations` (**S-10**, migración `8ba2f83be565`): `id`, `candidate_id` (único, FK a `candidate_profiles.id`), `situation_response`, `collaboration_response`, `created_at` y `updated_at`. Almacena las dos respuestas guiadas aportadas por la persona candidata como declaraciones independientes. Se pueden consultar y actualizar desde la API autenticada. No se asocian automáticamente a la taxonomía S-01, no constituyen evidencia observada y quedan excluidas de `CandidateMatchData`, `CandidateSnapshot` y `evidence_coverage`. Se eliminan al borrar el perfil.
- `candidate_documents`: owner_id, private storage key, MIME, hash, state, retention deadline, extracted text ref (si se guarda), parser version, deleted_at.
- `projects`: owner_id, URL GitHub/portfolio, repo ID, description, evidence refs, ingestion time, consent/source, repo visibility.
- `companies`: id, name, approved domains/verification state, public facts source.
- `company_members`: company_id, user_id, role; autorización por empresa.
- `jobs`: company_id nullable para importadas, source_id, external_id, URL, title, description, skills/requirements, location, mode, contract type, salary fields with currency/range, published/expiry/last_seen, content hash, status.
- `job_sources`: source name, source URL, access type, ToS review, polling interval, last run, status, contact, permitted fields and policy review date.
- `embeddings_index_state`: entity ref, model id/version, text/content hash, vector collection/id, status/time. Vector payload vive en Qdrant.
- `match_runs`: **implemented in M-02** (migrations `d7e8f9a0b1c2`, `e2f3a4b5c6d7`): `candidate_id`, `vacancy_id`, `rule_version`, SHA-256 `input_fingerprint`, nullable unique `idempotency_key`, immutable JSON result snapshot and `run_at`. Foreign keys cascade on candidate/vacancy deletion; lookup indexes support history queries. Ordinary requests reuse a result with the same effective inputs; the database uniqueness constraint and conflict recovery prevent concurrent duplicate runs. `recompute=true` appends a historical run without an idempotency key. Responses mark snapshots stale when current inputs or vacancy state differ; they contain requirement-level explanations and evidence coverage, not a hiring score or decision.
- `match_results`: run_id, candidate_id, job_id/company_id, score scale version, factors/evidence references, uncertainty, review status. Not a hiring decision.
- `interests`: actor_type/id, target_type/id, action, created_at, revoked_at; unique active interest constraints.
  - **Implementado en B-07** (migración `f6a7b8c9d0e1`): `company_id`, `candidate_id`, `vacancy_id`, `actor` (`company`/`candidate`), `state` (`active`/`withdrawn`), `created_at`, `updated_at`, `withdrawn_at`. Único por `(company_id, candidate_id, vacancy_id, actor)`, de modo que expresar el mismo interés dos veces reutiliza la fila y no mueve `created_at` (`FR-011`). El `actor` es lo que impide que la empresa y el candidato compartan fila: sin él, la segunda expresión del mismo lado haría match consigo misma, y el candidato vería el interés de la empresa antes de que sea mutuo (`US-09`).
- `mutual_matches`: candidate_id, company_id/job_id, state, unlocked_at, created_at; only service can create after mutual interest.
  - **Implementado en B-07 y F-09** (migraciones `f6a7b8c9d0e1`, `c7d8e9f0a1b2`): `candidate_id`, `company_id`, `vacancy_id`, `state` (`active`/`closed`), `contact_released`, `created_at`, `updated_at`, `closed_at`; único por `(candidate_id, vacancy_id)`. Solo lo crea el servidor al detectar un interés activo de cada lado. `contact_released` permanece falso hasta que la persona candidata autoriza compartir contacto para ese match; retirar un interés cierra el match y revoca el acceso en la misma transacción (`FR-013`).
- `applications`: candidate_id, job_id, status, date, confirmed_by_user, source_url, notes; manual/confirmed record, not automatic external submission.
- `consents`: user_id, purpose, version, granted_at, withdrawn_at, source; avoid generic all-purpose consent.
- `audit_events`: actor, action, entity type/id, timestamp, correlation_id, outcome, policy/model version if applicable; no CV contents, secrets or unnecessary payload snapshots.
  - **Ampliado en B-07** (migración `a7b8c9d0e1f2`): las vocabularios cerrados de `action` y `resource_type` ganan `interest.expressed`, `interest.withdrawn`, `match.created`, `match.closed`, `contact.released`, `interest` y `match`, con los `CHECK` recreados. Los detalles nuevos (`InterestExpressed`, `InterestWithdrawn`, `MatchCreated`, `MatchClosed`, `ContactReleased`) solo llevan el id acotado del recurso de negocio: ni el id del candidato ni el email aparecen en la traza.
  - **Implementado en B-08** (migración `d4e5f6a7b8c9`): `event_id`, `occurred_at`, `action`, `outcome`, `actor_ref`/`resource_ref` (HMAC-SHA256, sin claves foráneas), `actor_role`, `resource_type`, `request_id` (solo UUID), `schema_version`, `details` (esquema estricto por acción, solo enums/booleanos/enteros acotados). Solo inserción (listeners del ORM + triggers de PostgreSQL). Ver [AUDIT_AND_LIFECYCLE.md](AUDIT_AND_LIFECYCLE.md).
- `deletion_jobs` / `deletion_job_targets` (**B-08**, migración `e5f6a7b8c9d0`): outbox de borrados. `kind`, `scope`, `state` (`pending`/`processing`/`completed`/`dead`), `attempts`, `next_attempt_at`, `locked_until` (lease), `last_failure` (código), `candidate_id` (entero sin clave foránea) y una fila de confirmación por destino.
- `background_jobs`: job type, idempotency key, status, retries, started/completed/error category, not sensitive payload dump.
- `model_registry` / `evaluation_runs`: model and prompt hashes, dataset version, metric, subgroup analysis, run config, artifacts location.


## Important constraints

- Separate `profile data` from `blind review projection`; compute the latter server-side with explicit allowlist of fields.
- Apply company tenancy to every query and audit negative cross-tenant tests.
- Foreign keys and deletion workflows must cover document files, vector points, exports and logs according to retention/legal-hold policy.
- `job_sources` must record source permission/status; scraper can be disabled per source.
- Do not keep arbitrary CV text in vector payloads or logs by default.


## Skills Taxonomy

- The local skills catalog is curated, versioned, and serves as the canonical source of identifiers for normalization.
- Each skill has a `canonical_id`, canonical name, aliases, category, and operational description.
- Aliases are resolved via normalized exact matching to a single `canonical_id`. Collisions between different skills are not permitted.
- The original observed term is preserved separately from the canonical identifier to which it is normalized.
- Each skill may include an optional ESCO reference: label, URI, concept type, and concept status. ESCO serves as an external reference and does not replace the local catalog.
- The absence of a verified ESCO match does not prevent a skill from being part of the local catalog.
- Do not infer expertise from the language used or from the mere presence of a technology.

## Role Profiles — Versioned Role Profiles

- Role profiles are reference archetypes for comparing professional competencies; they do not represent job offers nor define a vacancy's requirements on their own.
- Each profile has a `role_id`, name, description, and demonstration purpose.
- Competencies are organized into three groups:
  - `essential_skills`: essential competencies of the archetype.
  - `desirable_skills`: desirable, non-mandatory competencies.
  - `typical_skill_groups`: informational groups of common technologies associated with the role.
- Typical skill groups do not establish equivalences, mandatory minimums, or substitution rules between technologies. Accepted alternatives and effective requirements are defined per offer.
- `reference_competencies` captures relevant competencies that do not yet have a canonical identifier in the local taxonomy. They are explicitly identified by their status.
- Each technical competency included in the skill lists must use an existing `canonical_id` from the taxonomy.
- The profiles document declares `schema_version`, `profile_version`, and `taxonomy_version` to identify the structure, the version of the profiles, and the version of the taxonomy against which they are validated.
- Current profiles are Backend Developer Junior, Frontend Developer Junior, and QA Automation Junior.
- These profiles are initial archetypes for demonstration and are not intended to exhaustively represent the labor market.

Profiles are stored in `backend/src/skillmatch/modules/role_profiles/data/role_profiles_v1.json`. Their loading and validation are implemented in `backend/src/skillmatch/modules/role_profiles/profiles.py`.

> **Functional boundary:** a role profile does not replace the specific requirements of a job offer nor should it be used as an automatic candidate filter.
