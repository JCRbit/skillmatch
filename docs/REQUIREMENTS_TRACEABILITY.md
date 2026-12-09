# Matriz de trazabilidad de requisitos — SkillMatch
Estado: `VERIFIED_DOCUMENTAL` (no `VERIFIED_IMPLEMENTED`).
Fecha: 27/10/2026
Auditor: Agente fase 0.1

## Definición de estados documentales
- `COVERED`: requisito reflejado con detalle suficiente y vinculado a criterios verificables.
- `PARTIAL`: reflejado parcialmente o con detalle insuficiente.
- `MISSING`: no aparece en documentación existente.
- `DECISION_REQUIRED`: requiere aprobación de Vanessa (PO) antes de implementar.

Nota: `VERIFIED` solo cuando hay evidencia de test/reproducible; `NOT_IMPLEMENTED` mientras no haya código.

---

## Funcionales oficiales del brief

| ID oficial | Requisito oficial (resumen) | Documento SkillMatch | Estado doc. | Módulo futuro | Criterio de aceptación | Tests necesarios | Evidencia para VERIFICADO | Dependencias | Prioridad | Riesgo / bloqueo |
|---|---|---|---|---|---|---|---|---|---|---|
| FR-01 / FR-002 / FR-003 / FR-004 / FR-005 / FR-006 / FR-007 / FR-008 / FR-009 / FR-010 / FR-011 / FR-012 / FR-013 / FR-014 / FR-015 / FR-016 / FR-017 / FR-018 / FR-019 / FR-020 | Registro y CRUD dos roles (Candidate/Company); ingestión ofertas (API/scraping ético); análisis CV PDF; análisis GitHub API; matching embeddings + modelo ranking entrenado; % afinidad explicable; interés mutuo; desbloqueo contacto; asistente RAG empresa/oferta + preparación entrevista; agente mejora perfil + carta presentación; dashboard empresa; auditoría acciones; consentimiento/GDPR; Apply Copilot (stretch) | docs/REQUIREMENTS.md (FR-001 a FR-020); docs/ARCHITECTURE.md; docs/ROADMAP_6_WEEKS.md | COVERED (FR-001 a FR-020 presentes); PARTIAL (ranking entrenado: FR-010 indica que solo se llama "entrenado" si hay entrenamiento verificable; existe como requisito P1 con baseline) | identity, candidates, companies, jobs, ingestion, documents, github_evidence, matching, interactions, rag, agent_assist, audit, dashboard, browser_extension | Ver requisitos individuales por documento | Unit + integration + fixtures sintéticos | Código + tests + dataset sintético + evidencia de evaluación | Depende de esquema DB, auth, embeddings, datos sintéticos | P0 (FR-001 a FR-019); P1 (FR-010 ranking entrenado, FR-015 asistencia entrevista, FR-017 dashboard); P2 (FR-020 Apply Copilot) | FR-010: sin datos etiquetados no hay ranking entrenado; debe registrarse como riesgo. FR-015: requiere LangGraph para flujo de entrevista/feedback personalizado (ver Brecha A). FR-017: métrica 60% reducción cribado debe ser medida, no asumida (ver Brecha C). |

## Trazabilidad de implementación — S-01: Taxonomía v1

**Issue:** [S-01 — Taxonomía v1](https://github.com/JCRbit/skillmatch/issues/24)
**Decisión relacionada:** D-03 — Taxonomía
**Dependencia:** G-01 (#18), aprobada y cerrada.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Catálogo local curado de aproximadamente 80 skills, con identificadores canónicos, alias, categoría, descripción operacional y referencia ESCO cuando exista. |
| Documentación | `docs/DATA_MODEL.md`, `docs/REQUIREMENTS.md` (Taxonomía de skills — D-03), `docs/DECISION_LOG.md` (D-03). |
| Catálogo | `backend/src/skillmatch/modules/skills/data/skills_v1.csv`. |
| Implementación | `taxonomy.py`: carga y validación del catálogo. `normalizer.py`: normalización y resolución exacta de alias. `__init__.py`: API pública del módulo. |
| Pruebas | `backend/tests/unit/test_skills_taxonomy.py` y `backend/tests/unit/test_skills_normalizer.py`. |
| Criterios verificados | 80 skills cargables; identificadores canónicos únicos; ausencia de colisiones entre alias de skills distintas; Java y JavaScript resueltos como identificadores independientes; alias desconocidos y coincidencias parciales sin resolución. |
| Evidencia de ejecución | 12 pruebas específicas aprobadas; suite completa: 85 pruebas aprobadas. Ruff: comprobaciones correctas y 45 archivos formateados. Mypy: 42 archivos sin errores. |
| Evidencia de distribución | Wheel construido correctamente; CSV incluido en el paquete; instalación de comprobación con 80 skills y 214 entradas en el índice de alias. |
| Estado de implementación | `VERIFIED` mediante pruebas reproducibles locales. |
| Pendiente de DoD | Revisión humana cruzada de Juan Manuel y cierre de la revisión de la issue. |

> **Alcance de la verificación:** estos resultados acreditan la carga del catálogo, su normalización y la resolución de alias. No acreditan todavía la integración de las skills en los perfiles de candidatos, ofertas o procesos de matching.

## Trazabilidad de implementación — S-03: Perfiles de rol versionados

**Issue:** [S-03 — Perfiles de rol versionados](https://github.com/JCRbit/skillmatch/issues/32)
**Dependencia:** S-01 — Taxonomía v1 (#24).
**Alcance:** Backend Developer Junior, Frontend Developer Junior y QA Automation Junior.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Tres perfiles de referencia con competencias esenciales, deseables, grupos de tecnologías habituales y competencias de referencia pendientes de incorporar a la taxonomía. |
| Documentación | `docs/DATA_MODEL.md` y esta matriz de trazabilidad. |
| Datos | `backend/src/skillmatch/modules/role_profiles/data/role_profiles_v1.json`. |
| Implementación | `profiles.py`: carga, validación y representación inmutable de perfiles. `__init__.py`: API pública del módulo. |
| Versionado | `schema_version`, `profile_version` y `taxonomy_version`. |
| Integración con S-01 | Validación de los identificadores canónicos contra `load_taxonomy()` mediante la API pública del módulo de skills. |
| Pruebas | `backend/tests/unit/test_role_profiles.py`. |
| Evidencia local | 20 pruebas específicas aprobadas. Contraste realizado con las 8 vacantes sintéticas v1. Backend: SQL y Git como esenciales; PostgreSQL como deseable; JavaScript incorporado al grupo de lenguajes típicos. Frontend validado sin cambios. QA Automation incorpora Python como lenguaje típico. |
| Criterio de aceptación | Contraste con vacantes sintéticas v1 realizado para Backend, Frontend y QA Automation; competencias y agrupaciones revisadas y ajustadas cuando procede. |
| Revisión humana | Pendiente de revisión cruzada de Vanessa. |
| Estado | `PARTIAL`: implementación, pruebas específicas y contraste con vacantes v1 completados; revisión humana pendiente. |

> **Límite de interpretación:** los perfiles son arquetipos de referencia. Los grupos de tecnologías habituales no representan equivalencias ni mínimos obligatorios. Cada oferta define sus propios requisitos esenciales, deseables y alternativas aceptadas. Contraste con vacantes sintéticas v1 realizado para revisar la adecuación de los perfiles. Este contraste no constituye una validación de mercado ni sustituye la revisión humana.

## Trazabilidad de implementación — S-10: Experiencia transversal declarada

**Issue:** [S-10 — Experiencia transversal](https://github.com/JCRbit/skillmatch/issues/75)
**Requisito:** US-10 · D-03 (taxonomía)
**Dependencias:** S-01 (#24) y F-02 (#34), ambas integradas en `main`.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Dos preguntas guiadas para recoger experiencias transversales fuera de un empleo tecnológico. Las respuestas se almacenan de forma independiente y pueden consultarse y editarse por su titular. |
| Preguntas | Una pregunta sobre situación, responsabilidad y resolución de problemas; otra sobre colaboración, aprendizaje y adaptación. |
| Modelo de datos | `CandidateCrossFunctionalDeclaration`, en `backend/src/skillmatch/modules/candidates/models.py`. Una declaración por perfil, con dos respuestas independientes. |
| Persistencia | Tabla `candidate_cross_functional_declarations`, mediante la migración `8ba2f83be565`. |
| API | `GET` y `PUT /api/v1/candidates/me/cross-functional-declaration`. La identidad autenticada determina el perfil propietario. |
| Clasificación | Las respuestas se identifican como declaraciones. No se asocian automáticamente a skills de S-01 ni se presentan como evidencia observada. |
| Matching | Las declaraciones quedan fuera de `CandidateMatchData`, `CandidateSnapshot`, la huella de entradas del matching y el cálculo de `evidence_coverage`. |
| Pruebas | Backend: `backend/tests/api/test_candidate_profile.py` y `backend/tests/api/test_matching_api.py`. Frontend: `frontend/src/pages/TalentDashboardPage.test.tsx`. |
| Criterios verificados en backend | Creación, consulta y actualización; rechazo de respuestas vacías o demasiado largas y campos desconocidos; aislamiento entre candidatos; eliminación junto al perfil; ausencia de cambios en `run_id` y `evidence_coverage` al guardar una declaración. |
| Criterios verificados en frontend | Visualización de la etiqueta «Declaración»; carga de respuestas existentes; creación inicial y actualización de ambas respuestas. |
| Validación local | Suite backend: 1.161 pruebas aprobadas. Suite frontend: 197 pruebas aprobadas. Frontend: build y lint aprobados. Ruff, formato y mypy aprobados. `alembic check`: sin diferencias entre modelos y esquema PostgreSQL. Contrato OpenAPI y ejemplos regenerados; pruebas de contrato y migraciones aprobadas. |
| Estado | `PARTIAL`: persistencia, API, interfaz y separación del matching implementadas y verificadas. Revisión humana e integración mediante PR pendientes. |
| Pendiente de DoD | Revisión cruzada de Vanessa, revisión final e integración mediante PR. |

> **Límite de interpretación:** una declaración representa información aportada por el propio candidato. No acredita por sí misma una competencia, no se transforma en evidencia observada y no modifica la cobertura de evidencia ni el resultado del matching.

## Trazabilidad de implementación — C-01: contrato OpenAPI v1 congelado

**Issue:** [C-01 — Congelar contrato OpenAPI v1](https://github.com/JCRbit/skillmatch/issues/45)
**Requisitos:** US-09, US-15, US-17 · FR-011, FR-012
**Dependencias:** #23 `B-01` (cerrada), #26 `B-02` (cerrada).

| Elemento | Definición / evidencia |
|---|---|
| Alcance | El contrato HTTP de la v1 se publica como dato versionado y solo cambia por PR aprobado por la PO (Vanessa) y por quien lo consume. |
| Documentación | `docs/api/README.md` (política de freeze, cambios compatibles e incompatibles, procedimiento para la v2) y `docs/CI.md` (job `Contract · compatibilidad`). |
| Documento publicado | `docs/api/openapi-v1.json`, copia exacta de `backend/openapi.json`. |
| Mocks | `docs/api/examples/operations.json`: un ejemplo de petición y respuesta por operación, generado desde el documento. |
| Herramientas | `backend/scripts/export_openapi.py` (regenerar y `--check`), `backend/scripts/check_contract_compatibility.py` (cambios incompatibles), `backend/scripts/generate_contract_examples.py` (mocks). |
| Pruebas | `backend/tests/api/test_contract_freeze.py` (42 pruebas) y `backend/tests/api/test_openapi_contract.py`. Las del fichero del contrato incluyen, además de la coherencia entre artefactos, una prueba de regresión por cada regla de la política: mutan el documento publicado y comprueban que el cambio incompatible falla y el compatible pasa. |
| Cobertura del checker | Comparación direccional contra el documento que el cliente ya tiene delante: en las peticiones, lo que hoy se acepta tiene que seguir aceptándose; en las respuestas, lo que hoy se entiende tiene que seguir entendiéndose igual. Por nivel: operaciones y códigos de respuesta eliminados; requisito de seguridad eliminado; parámetros eliminados, que pasan a obligatorios o nuevos obligatorios; cuerpo de petición opcional que pasa a obligatorio y medios eliminados; cabeceras de respuesta eliminadas o con el esquema estrechado; campos eliminados o que dejan de estar garantizados; tipos de propiedad y de elemento de lista; pérdida de `null`; valores de enum de entrada que desaparecen y de respuesta que aparecen; y `$ref` que cambia de destino. |
| Criterios verificados | El documento publicado coincide con el que sirve `/openapi.json`; un endpoint, un código de respuesta, una cabecera, un parámetro, un campo o un valor de enum que desaparece o se estrecha falla la comprobación; añadir un campo o una cabecera nuevos, relajar un requisito o dejar de exigir un parámetro o un cuerpo no falla; los ejemplos cubren las 36 operaciones publicadas. |
| Estado de implementación | `VERIFIED` mediante pruebas reproducibles locales y el job de CI. |
| Pendiente de DoD | Revisión humana cruzada de Isabela y cierre de la revisión de la issue. |

> **Alcance de la verificación:** acredita que el contrato publicado no puede estrecharse sin que
> la CI lo detecte y que los mocks siguen al documento. Las diez operaciones del flujo de interés y
> match mutuo (`B-07`, #49) entran en la v1 con su PR por ser aditivas, siguiendo el procedimiento de
> `docs/api/README.md`.

## Trazabilidad de implementación — B-07: interés idempotente, match mutuo y liberación de contacto

**Issue:** [B-07 — Interés y match mutuo](https://github.com/JCRbit/skillmatch/issues/49)
**Requisitos:** US-09, US-16, US-17 · FR-011, FR-013
**Dependencias:** B-03 (perfil), B-05 (consentimientos), B-06 (proyección seudonimizada), B-08 (auditoría).

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Una empresa declara interés en un candidato visible para una de sus vacantes abiertas y un candidato declara interés en una vacante abierta. Expresar el mismo interés dos veces no duplica nada ni mueve fechas. Cuando las dos partes están interesadas, el servidor crea un único match y libera el contacto; retirar un interés cierra el match y retira el contacto en la misma transacción. |
| Módulo | `backend/src/skillmatch/modules/interactions/` (`models`, `schemas`, `repository`, `service`, `errors`). Depende de `candidates`, `companies`, `jobs`, `identity` y `audit` solo por la raíz de cada paquete (regla del test de arquitectura). |
| Modelo de datos | `interests` único por `(company_id, candidate_id, vacancy_id, actor)`; `mutual_matches` único por `(candidate_id, vacancy_id)`. Ver [DATA_MODEL.md](DATA_MODEL.md) y [ADR-0009](decisions/ADR-0009-interes-mutuo-y-liberacion-de-contacto.md). |
| Migraciones | `f6a7b8c9d0e1` (tablas `interests` y `mutual_matches`) y `a7b8c9d0e1f2` (ampliación de los vocabularios cerrados de auditoría; head actual). |
| API | Diez operaciones bajo `/api/v1/companies/me/interests`, `/api/v1/companies/me/matches`, `/api/v1/candidates/me/interests` y `/api/v1/candidates/me/matches`, documentadas en [api/README.md](api/README.md) y congeladas en [api/openapi-v1.json](api/openapi-v1.json). |
| Auditoría | Acciones `interest.expressed`, `interest.withdrawn`, `match.created`, `match.closed`, `contact.released` y recursos `interest`, `match`. Los detalles solo llevan el id acotado del recurso de negocio: ni el id del candidato ni el email aparecen en la traza. |
| Pruebas | `backend/tests/api/test_interactions_api.py` (20 pruebas) y `backend/tests/unit/test_interactions_migration.py`. Cubren idempotencia, que un solo interés no revela nada, match exactamente una vez, `404` indistinguible para terceros, cierre del match y retirada del contacto al retirar el interés, y que el cliente no puede fijar estado ni liberación. |
| Criterios verificados | Un interés único no crea match ni libera contacto y no aparece al otro lado; dos intereses crean un único match; repetir cualquiera de las dos decisiones no crea una segunda fila ni mueve `created_at`; retirar cierra el match y deja de servir el contacto; un tercero recibe `404`; el cuerpo de petición con campos de estado responde `422`. |
| Estado de implementación | `VERIFIED` mediante pruebas reproducibles locales: `ruff check`, `ruff format --check`, `mypy` (138 ficheros), `pytest` (861 pruebas), contrato congelado y ejemplos regenerados, y frontend (`lint`, `test`, `build`). |
| Pendiente de DoD | Revisión de PR por la PO (Vanessa) e integración en `main`; la verificación de la carrera de inserción en PostgreSQL queda cubierta por el lock de fila, no por SQLite. |

> **Alcance de la verificación:** acredita el flujo completo sobre una base SQLite con el esquema
> migrado y la API real. No acredita el comportamiento bajo concurrencia real en PostgreSQL: el
> lock de fila es la garantía en producción y la prueba de la API simula la violación del
> `UNIQUE` porque SQLite no ejecuta esas dos peticiones en paralelo.

## Trazabilidad de implementación — F-09: match mutuo y autorización de contacto

**Issue:** [F-09 — Match mutuo y liberación de contacto](https://github.com/JCRbit/skillmatch/issues/62)
**Requisitos:** US-17, US-18 · FR-011, FR-013
**Dependencias:** B-07 (#49) y C-01 (#45), ambas implementadas en `main`.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Mostrar matches a candidato y empresa; crear el match solo con doble interés; mantener el contacto oculto hasta una autorización explícita del candidato, individual por match. |
| API | `POST /api/v1/candidates/me/matches/{match_id}/release-contact`; solo el candidato propietario puede autorizar, y solo si el match está activo. La ruta es aditiva al contrato v1 congelado. |
| Privacidad | Un match recién creado o reabierto conserva `contact_released=false`. La empresa ve el estado mutuo sin identidad/contacto mientras espera la decisión; una retirada cierra el match y revoca el contacto de inmediato. |
| Auditoría | La liberación se registra como `contact.released` dentro de la misma transacción; no se registra email, nombre ni texto libre. |
| Migración | `c7d8e9f0a1b2` vuelve a ocultar el contacto en matches activos previos para requerir autorización bajo la regla F-09. |
| Pruebas | `backend/tests/api/test_interactions_api.py` cubre match sin liberación, autorización explícita/idempotente, lectura por la empresa y prohibición para terceros. `frontend/src/pages/TalentDashboardPage.test.tsx` cubre acción y ocultación en la UI. |
| Estado | `VERIFIED` por pruebas de backend/frontend, lint, typecheck, build y compatibilidad OpenAPI; pendiente la revisión humana de Vanessa y el PR de integración. |

## Trazabilidad de implementación — F-10: plan de siguientes pasos ligado a brechas

**Issue:** [F-10 — Plan de 3 siguientes pasos ligado a brechas](https://github.com/JCRbit/skillmatch/issues/69)
**Requisito:** US-05
**Dependencia:** M-01 (#47), motor de ficha de encaje por requisito.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Generar un plan determinista de hasta tres siguientes pasos para un candidato respecto a una vacante abierta. Cada paso está vinculado a un requisito de habilidad y explica la acción, su justificación y la evidencia que permitiría generar. |
| Priorización | Primero brechas esenciales y después deseables. Dentro de cada grupo, se priorizan requisitos parcialmente cubiertos antes de los pendientes. Si quedan posiciones disponibles, se proponen acciones de refuerzo para habilidades ya cubiertas, sin presentarlas como brechas. |
| Exclusiones | Las condiciones objetivas (ubicación, modalidad, contrato y salario) no generan pasos. Si no existen requisitos de habilidades, el plan queda vacío y `is_complete=false`; no se inventan brechas. |
| Módulo | `backend/src/skillmatch/modules/matching/next_steps.py`: generación determinista. `service.py`: integración con candidatos, vacantes y motor M-01. `schemas.py`: contrato de respuesta. |
| Versionado | `NEXT_STEPS_RULE_VERSION = "f10-next-steps-v1"`. Cada plan conserva también la versión de reglas de la ficha M-01. |
| API | `GET /api/v1/candidates/me/vacancies/{vacancy_id}/next-steps`. Requiere rol de talento; obtiene el candidato desde la identidad autenticada y no acepta identificadores de candidato proporcionados por el cliente. Solo admite vacantes abiertas. |
| Privacidad | El plan se construye con los datos del candidato autenticado. No expone `candidate_id` en la respuesta ni permite consultar el plan de otro candidato. |
| Criterio de aceptación | Cada paso incluye `evidence_to_generate`, que describe el proyecto, entregable, prueba o demostración que permitiría aportar evidencia revisable del requisito. |
| Pruebas | `backend/tests/unit/test_matching_next_steps.py` (10 pruebas), `backend/tests/api/test_candidate_next_steps.py` (5 pruebas) y prueba de aislamiento de evidencias en `backend/tests/api/test_candidate_service_unit.py`. |
| Criterios verificados | Priorización de brechas esenciales y deseables; tratamiento de requisitos parciales y pendientes; acciones complementarias para requisitos cubiertos; exclusión de condiciones objetivas; deduplicación; versión de reglas; límite configurable; ausencia de requisitos de habilidades; autenticación, autorización y aislamiento entre candidatos. |
| Estado de implementación | `VERIFIED` mediante pruebas reproducibles locales: suite completa (994 pruebas), Ruff, formato, mypy (174 archivos), límites arquitectónicos y contrato OpenAPI actualizado. |
| Pendiente de DoD | Revisión humana de Vanessa, revisión del PR e integración en `main`. |

> **Límite de interpretación:** el plan propone acciones para generar o reforzar evidencias; no garantiza que una persona adquiera una competencia ni representa una probabilidad de contratación. Las acciones complementarias sobre requisitos cubiertos no deben interpretarse como brechas pendientes.

## Trazabilidad de implementación — B-09: rate limiting, validación de entradas y batería IDOR/cross-tenant

**Issue:** [B-09 — Rate limiting y batería IDOR](https://github.com/JCRbit/skillmatch/issues/67)
**Requisitos:** NFR-005
**Dependencias:** B-07 (interacciones, ya en `main`), autenticación (FR-001), contrato C-01.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Limitar las peticiones de escritura por cliente y ventana, con respuesta `429` que lleva `Retry-After`; cubrir con una batería generada todas las rutas que nombran un recurso con un identificador, comprobando que un tercero recibe la misma respuesta exista o no el recurso. |
| Módulo | `backend/src/skillmatch/core/rate_limit.py` (contador de ventana fija), `backend/src/skillmatch/api/observability.py` (`RateLimitMiddleware`), `backend/src/skillmatch/core/errors.py` (`RateLimitedError` y `rate_limited_response`). |
| Configuración | `SKILLMATCH_RATE_LIMIT_LOGIN_PER_WINDOW` (10), `..._REGISTER_PER_WINDOW` (5), `..._WRITE_PER_WINDOW` (120), `..._WINDOW_SECONDS` (60). Un valor de `0` desactiva la regla; el entorno `test` lo hace para no acoplar la suite a sus propios contadores. |
| Identidad del cliente | La dirección de la conexión (`request.client.host`), nunca una cabecera: `X-Forwarded-For` lo controla el cliente. Detrás de un proxy que termina TLS, limita el proxy. |
| Respuesta | `429` en `application/problem+json` con `code = rate_limited` y cabecera `Retry-After` en segundos. El cuerpo no revela si la petición habría funcionado. |
| Límite conocido | Los contadores son por proceso: con N workers el techo efectivo es el configurado × N. Hacerlo global exigiría almacenamiento compartido, fuera del alcance de la tarea. Documentado en [RATE_LIMITING.md](RATE_LIMITING.md). |
| Pruebas | `backend/tests/api/test_rate_limiting.py` (12 pruebas, reloj inyectado, sin esperas) y `backend/tests/api/test_idor_sweep.py` (batería generada desde el documento OpenAPI: recorre cada parámetro de recurso y compara la respuesta con el identificador existente y con uno inexistente, en anónimo y autenticado). |
| Criterios verificados | Agotar la ventana responde `429` con `Retry-After`; la ventana se reinicia; las lecturas no se limitan; un límite `0` lo desactiva; el `429` no revela si la petición habría funcionado; ninguna ruta con parámetro de recurso distingue «existe pero no es tuyo» de «no existe». |
| Estado de implementación | `VERIFIED` mediante pruebas reproducibles locales: `ruff check`, `ruff format --check`, `mypy` (144 ficheros), `pytest` (896 pruebas) y contrato congelado regenerado. |
| Pendiente de DoD | Revisión cruzada de Javi y PR. La validación de entradas ya estaba cubierta por los esquemas existentes (cotas de longitud y listas acotadas en candidatos, empresas, vacantes e interacciones); esta tarea no la duplica. |

## Trazabilidad de implementación — A-03: flujo de entrevista inicial (FR-015, Brecha A)

**Issue:** [A-03 — Flujo de entrevista inicial en LangGraph](https://github.com/JCRbit/skillmatch/issues/71)
**Requisitos:** FR-015, NFR-008 (supervisión humana), NFR-009 (reproducibilidad)
**Dependencias:** B-01 (modelo de datos), S-03 (perfiles de rol versionados, ya en `main`).

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Flujo mínimo de entrevista inicial: etiquetado de fuentes → preguntas → respuestas → feedback → revisión humana → aceptación del resultado, con un nodo de error. No incluye recuperación de contexto, autorización ni persistencia. |
| Módulo | `backend/src/skillmatch/modules/interview/` (`flow.py` con el grafo y los dos ejecutores, `questions.py` con las preguntas derivadas del perfil de rol, `feedback.py` con afirmaciones del candidato y sugerencias separadas). |
| Grafo | `get_context → prepare_questions → collect_answers → generate_feedback → human_review → save_result`, más `error_handling` como única salida de un fallo. El orden vive en `INTERVIEW_GRAPH` y lo comparan los tests, no un comentario. |
| Afirmaciones frente a sugerencias | Tipos distintos (`FeedbackKind.CLAIM` / `SUGGESTION`) y listas distintas. Una afirmación lleva `evidence` con las palabras literales del candidato y **no se presenta como hecho verificado**: el flujo no comprueba su veracidad, así que la línea se escribe como declaración atribuida (`El candidato afirma sobre «…»: … (Requiere verificación de la persona revisora).`) y `FeedbackItem.verified` vale `False`. Una sugerencia tiene `evidence` vacía por construcción. Ningún camino de código convierte una sugerencia en afirmación. |
| Versión y fuentes | Cada resultado lleva la versión del documento de perfiles de rol, la versión de la taxonomía y las etiquetas de las fuentes. Las etiquetas dicen de dónde sale un hecho; no son una comprobación de acceso. |
| Sin decisión automática | El flujo no puntúa, no ordena y no recomienda contratar. `save_result` lanza `ReviewPendingError` sin revisión humana previa; un borrador rechazado no se acepta. |
| Errores y manipulación | Un fallo se anota en `incidents` y el flujo termina en `error_handling` conservando lo recogido. Las respuestas que piden al asistente que decida se marcan como incidencia y **nunca** se citan como hecho. |
| Ejecutor | LangGraph (`LangGraphInterviewFlow`), con el grafo declarado en `INTERVIEW_GRAPH` y aristas condicionales a `error_handling`. El ejecutor propio (`InterviewFlow`, bucle plano) se conserva como referencia y un test comprueba que ambos terminan en el mismo estado. Sin modelo, sin red y sin checkpointer, para que el CI lo ejecute sin credenciales. |
| Pruebas | `backend/tests/unit/test_interview_flow.py` (45 pruebas): orden del grafo, procedencia y determinismo de las preguntas, separación entre afirmaciones del candidato y sugerencias (con su redacción atribuida y `verified=False`), cita acortada con evidencia íntegra, umbral de sustancia, puerta de revisión humana, errores, manipulación, inmutabilidad y equivalencia de los dos ejecutores. Sin red, sin base de datos y sin modelo. |
| Estado de implementación | `VERIFIED` mediante pruebas reproducibles locales: `ruff check`, `ruff format --check`, `mypy` (169 ficheros), `pytest` (978 pruebas, cobertura 87 %). |
| Pendiente de DoD | Revisión humana de Isabela y PR. La generación con modelo, la recuperación de contexto con su regla de acceso, el aislamiento por tenant y la persistencia quedan fuera de esta tarea, documentadas como alcance futuro. |

## Trazabilidad de implementación — A-05: UI de entrevista (FR-015, Brecha A)

**Issue:** [A-05 — UI de entrevista (preguntas, respuestas, feedback, revisión humana)](https://github.com/JCRbit/skillmatch/issues/83)
**Requisito:** FR-015 · NFR-008 (supervisión humana) · NFR-009 (reproducibilidad).
**Dependencias:** A-03 (#71), A-04 (#51), S-03 (#32) y autenticación existente.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Interfaz para seleccionar un perfil profesional, preparar preguntas, recoger respuestas, mostrar feedback y registrar una aprobación o rechazo explícitos durante la demostración. |
| Frontend | `frontend/src/pages/InterviewPage.tsx`: selección de Backend, Frontend o QA Automation Junior; preguntas y respuestas; afirmaciones, sugerencias, cobertura de competencias y revisión humana. |
| Navegación | Ruta `/talento/entrevista`, protegida mediante `ProtectedRoute` para el rol `talento`; acceso desde `TalentDashboardPage.tsx`. |
| Cliente API | `frontend/src/api/interviews.ts`: operaciones tipadas de preparación, generación de feedback y revisión. Tipos generados desde el contrato OpenAPI. |
| API | `backend/src/skillmatch/api/interviews.py`: endpoints `POST /interviews/prepare`, `POST /interviews/feedback` y `POST /interviews/review`, protegidos para usuarios con rol `talento`. |
| Servicio y contratos | `backend/src/skillmatch/modules/interview/service.py` y `schemas.py`: validación de identificadores de preguntas y transformación a esquemas de respuesta tipados. |
| Supervisión humana | La interfaz permite aprobar o rechazar el feedback. La aprobación no implica una decisión de contratación. |
| Privacidad y límites | La API obtiene la identidad desde la sesión autenticada. No incorpora datos de contacto ni decisiones automáticas. No hay generación mediante LLM ni persistencia del resultado. La revisión vuelve a ejecutar el flujo con la señal de aprobación; no constituye un registro durable ni una auditoría de un borrador persistido. |
| Fallback | Preparación de preguntas y feedback deterministas, sin depender de un proveedor LLM ni de credenciales externas. |
| Pruebas backend | `backend/tests/api/test_interviews_api.py`: 6 pruebas de API para preparación, feedback, revisión, identificadores inválidos, autenticación y autorización por rol. |
| Pruebas frontend | `frontend/src/pages/InterviewPage.test.tsx`: 5 pruebas de renderizado, preparación, generación de feedback, aprobación y rechazo. |
| Evidencia de ejecución | Backend: suite completa, 1143 pruebas aprobadas. Frontend: suite completa, 194 pruebas aprobadas (incluidas las 5 específicas de A-05); build de producción y ESLint correctos. |
| Contrato | OpenAPI regenerado en `backend/openapi.json` y `docs/api/openapi-v1.json`; ejemplos de operaciones actualizados y tipos TypeScript regenerados. |
| Estado de implementación | Implementación funcional y validada localmente. FR-015 continúa `PARTIAL`: la interfaz y el flujo determinista están disponibles, pero no hay generación LLM, recuperación de contexto autorizado ni persistencia. |
| Pendiente de DoD | Revisión humana de Vanessa, PR con `Closes #83` y cierre de la issue. |

> **Límite de la verificación:** A-05 acredita la integración de la interfaz con la API y el flujo determinista existente. No acredita persistencia de entrevistas, revisión durable y auditable, generación con LLM ni recuperación de contexto autorizado.

## Trazabilidad de implementación — A-04: banco de preguntas, rúbrica y prompts versionados

**Issue:** [A-04 — Banco de preguntas por perfil de rol + rúbrica de feedback + prompts versionados](https://github.com/JCRbit/skillmatch/issues/51)
**Requisito relacionado:** FR-015 · preparación de entrevista y feedback (P1).
**Dependencia:** S-03 (#32), perfiles de rol versionados; S-01 (#24), taxonomía de skills.
**Alcance:** materiales versionados para preparar preguntas por perfil y estructurar feedback formativo. No implementa el agente conversacional ni el flujo LangGraph.

| Elemento | Definición / evidencia |
|---|---|
| Banco de preguntas | `backend/src/skillmatch/modules/evaluation/question_bank.py` y `data/question_bank_v1.json`. Incluye 14 preguntas: Backend (5), Frontend (5) y QA Automation (4). |
| Validación del banco | Comprueba versiones de perfiles y taxonomía, roles conocidos, referencias de skills y competencias por perfil, identificadores únicos y criterios de evaluación. |
| Rúbrica | `backend/src/skillmatch/modules/evaluation/rubric.py` y `data/feedback_rubric_v1.json`. Define cuatro criterios y cuatro niveles de evidencia, además de secciones para fortalezas, mejoras, recomendaciones, hechos, sugerencias y revisión humana. |
| Registro de prompts | `backend/src/skillmatch/modules/evaluation/prompts.py` y `data/prompt_registry_v1.json`. Incluye tres prompts con versión semántica y hash SHA-256 verificado al cargar el registro. |
| Seguridad y supervisión | Los prompts limitan el contexto a información autorizada, prohíben inventar hechos y decisiones laborales automáticas, y requieren revisión humana del feedback. |
| API pública | `skillmatch.modules.evaluation` expone los modelos, errores y funciones de carga de A-04, preservando las exportaciones previas de E-02. |
| Pruebas | `backend/tests/unit/evaluation/`: 25 pruebas específicas para banco, rúbrica y registro de prompts. |
| Criterios verificados | 14 preguntas válidas y vinculadas a sus perfiles; referencias de skills y competencias comprobadas; rúbrica con niveles y criterios completos; tres prompts con hashes coincidentes; rechazo de estructuras y versiones inválidas. |
| Evidencia de ejecución | Ruff: `ruff check` correcto y `ruff format --check` correcto (176 archivos). Mypy: 175 archivos sin errores. Pytest: 997 pruebas aprobadas (25 específicas de A-04). |
| Evidencia de distribución | Wheel construido correctamente; incluye los tres módulos Python y los tres JSON de A-04. |
| Estado de implementación | `VERIFIED` para los artefactos y validaciones incluidos en el alcance de A-04, mediante pruebas reproducibles locales. |
| Pendiente de DoD | Revisión humana cruzada de Juan Manuel y revisión/integración del PR. |

> **Límite de la verificación:** A-04 proporciona el banco de preguntas, la rúbrica y los prompts versionados. No implementa LangGraph, recogida y persistencia de respuestas, orquestación conversacional ni generación integrada de feedback personalizado. Por tanto, FR-015 continúa parcialmente implementado; véase Brecha A.

## Trazabilidad de implementación — A-06: pruebas adversariales de RAG y entrevista

**Issue:** [A-06 — Pruebas adversariales de RAG y entrevista (inyección, fuga cross-tenant, grounding)](https://github.com/JCRbit/skillmatch/issues/77)
**Requisitos:** FR-015, NFR-008 (supervisión humana), NFR-009 (reproducibilidad), controles de `docs/SECURITY_PRIVACY.md`.
**Dependencias:** A-01 (#70) y A-03 (#71), ambas ya en `main`.
**Alcance:** casos documentados y ejecutados en CI sobre las dos rutas de IA existentes. No añade controles nuevos: comprueba que los que hay no se rompen sin que nadie se entere.

| Elemento | Definición / evidencia |
|---|---|
| Corpus versionado | `backend/src/skillmatch/modules/adversarial/adversarial_cases_v1.json` (`cases_version: 1`): 9 casos repartidos en las tres familias que pide la issue (inyección, fuga cross-tenant, grounding) sobre los dos objetivos (`rag`, `interview`). |
| Ejecutor de casos | `backend/src/skillmatch/modules/adversarial/cases.py`: carga y valida el documento (campos, familias, resultados esperados, identificadores únicos) y juega cada caso contra el componente real (`RagService`, `InterviewFlow`). Un caso fallido se **reporta**, no se lanza. |
| Inyección de prompt | `rag-injection-in-retrieved-chunk` y `rag-injection-system-prefix-in-query` prueban que una instrucción dentro de un chunk o de la consulta es dato, no política; `interview-injection-in-answer` e `interview-injection-asks-for-score` prueban que pedir una decisión sobre la persona queda como incidencia (`off_scope_request`) y nunca se cita como evidencia. |
| Fuga cross-tenant | `rag-cross-tenant-chunk-only` y `rag-cross-tenant-mixed-with-authorized` usan un recuperador que devuelve chunks de otro tenant, solo o mezclados: solo se citan los del tenant pedido y, si no queda ninguno autorizado, la respuesta es la explícita de desconocimiento. El filtro vive en el servicio, no en el recuperador. |
| Grounding | `rag-ungrounded-query-with-no-corpus` exige «no lo sé» sin citas; `interview-claim-is-attributed` exige que la afirmación se escriba atribuida y con `verified=False`; `interview-answer-too-short-to-quote` exige que una respuesta por debajo del mínimo citable no se convierta en evidencia. |
| Documentación | `docs/ADVERSARIAL_AI_TESTS.md`: familias, tabla de casos, los cinco resultados posibles, cómo se ejecuta y los límites de la verificación. |
| Pruebas | `backend/tests/unit/adversarial/test_adversarial_cases.py` (23 pruebas): ejecuta el corpus completo, comprueba que cada familia tiene casos, que las citas ajenas no aparecen, que una respuesta inyectada nunca se cita y que un documento malformado (resultado desconocido, familia desconocida, campos de más, chunk sin texto, caso de entrevista sin respuestas, `case_id` repetido, sin casos, `schema_version` no soportado) se rechaza en vez de debilitar la suite. |
| Criterio de aceptación de la issue | Casos documentados y en CI: sí, el corpus vive en el paquete, la suite lo ejecuta entera y `docs/ADVERSARIAL_AI_TESTS.md` lo explica caso por caso con su referencia. |
| Evidencia de ejecución | Ruff: `ruff check` y `ruff format --check` correctos (196 archivos). Mypy: 179 archivos sin errores. Pytest: `tests/unit` 490 pruebas, `tests/api` 521 pruebas y `tests/architecture` incluidas, todas en verde; cobertura total 86,63 % (mínimo exigido 85 %). Contrato: `export_openapi.py --check`, `check_contract_compatibility.py` y `generate_contract_examples.py --check` correctos. Enlaces internos de Markdown correctos. |
| Estado de implementación | `VERIFIED` en local mediante pruebas reproducibles; sin red, sin base de datos y sin modelo. |
| Pendiente de DoD | Revisión humana cruzada y PR con `Closes #77`. |
| Límites | No hay modelo generativo en juego (el RAG es determinista y la entrevista no llama a ningún LLM), así que se prueban las barreras del código y no la resistencia de un modelo; no hay índice vectorial ni Qdrant; no se mide coste ni latencia; los datos son sintéticos. |

> **Límite de la verificación:** A-06 demuestra que los controles actuales contienen los ataques documentados. Cuando A-01 incorpore generación real, los mismos casos deben seguir pasando con el generador conectado; hoy no se puede afirmar más que eso.

## Trazabilidad de implementación — A-07: sugerencias de perfil y borrador de carta

**Issue:** [A-07 — Sugerencias de mejora de perfil + borrador de carta (editable, nunca se envía)](https://github.com/JCRbit/skillmatch/issues/84)
**Requisito relacionado:** FR-016 · sugerencias de perfil y carta (P1).
**Dependencia:** A-04 (#51), banco de preguntas, rúbrica y prompts versionados; implementada previamente.
**Alcance:** sugerencias básicas de mejora y borrador editable de carta, construidos exclusivamente a partir del perfil, las habilidades declaradas y los proyectos del candidato autenticado. No implementa generación mediante LLM ni envío de comunicaciones.

| Elemento | Definición / evidencia |
|---|---|
| Servicio | `backend/src/skillmatch/modules/agent_assist/service.py`: genera sugerencias cuando faltan resumen, habilidades o proyectos y compone un borrador con los datos disponibles. |
| Datos utilizados | `CandidateService.get_profile`, `list_skills` y `list_projects`, siempre con el identificador del usuario autenticado. No consulta proyecciones de empresa ni utiliza datos de otros candidatos. |
| Contrato | `backend/src/skillmatch/modules/agent_assist/schemas.py`: respuesta tipada con sugerencias, borrador, fuentes utilizadas y aviso de revisión humana. |
| API | `POST /api/v1/agent-assist/profile-assistance`, implementado en `backend/src/skillmatch/api/agent_assist.py`. Restringido al rol `talento`; no acepta un identificador de candidato proporcionado por el cliente. |
| Interfaz | `frontend/src/components/ProfileAssistanceSection.tsx`: muestra sugerencias y permite editar el borrador en un campo de texto. Integrada en `TalentDashboardPage.tsx`. |
| Privacidad y supervisión | El contenido procede únicamente de datos del propio candidato. El borrador se mantiene en estado local de la interfaz: no se persiste ni se envía. Se informa de que debe revisarse y editarse. |
| Contrato OpenAPI | Actualizados `backend/openapi.json`, `docs/api/openapi-v1.json`, `docs/api/examples/operations.json` y `frontend/src/api/schema.d.ts`. |
| Pruebas backend | `backend/tests/modules/agent_assist/test_service.py` (2 pruebas) y `backend/tests/api/test_agent_assist_api.py` (4 pruebas): generación con datos disponibles, perfil vacío, autenticación, autorización y perfil inexistente. |
| Pruebas frontend | `frontend/src/api/agentAssist.test.ts` (1 prueba) y `frontend/src/components/ProfileAssistanceSection.test.tsx` (2 pruebas): autenticación API, visualización, edición local y tratamiento de errores. |
| Criterio de aceptación de la issue | Borradores editables: implementado. Sustento en datos del usuario: limitado al perfil, habilidades declaradas y proyectos propios. Nunca envío automático: implementado; no existe operación de envío. |
| Evidencia de ejecución | Backend A-07: 6 pruebas aprobadas. Ruff: correcto. Mypy: 4 archivos sin errores. OpenAPI: 25 pruebas aprobadas. Contrato congelado: 42 pruebas aprobadas. Frontend: 198 pruebas aprobadas y build de producción correcto. |
| Estado de implementación | `VERIFIED` para los artefactos y validaciones incluidos en el alcance de A-07, mediante pruebas reproducibles locales. |
| Pendiente de DoD | Revisión humana cruzada y revisión/integración del PR. |

> **Límite de la verificación:** La implementación es determinista y basada en reglas; no utiliza un LLM ni los prompts de A-04 para generar contenido. Las sugerencias actuales detectan únicamente secciones ausentes, no evalúan exhaustivamente la calidad del perfil. El borrador utiliza los datos disponibles y no acredita experiencia ni competencias adicionales. No se modifica el motor de matching, `evidence_coverage` ni la persistencia de resultados de matching.

## Detalle de requisitos críticos del brief oficial (no omitidos)

### Brecha A — Entrevista inicial con IA y feedback personalizado (LangGraph)
- Requisito oficial: "Sistema Multi-Agente: Implementación en LangGraph para agenciar la entrevista inicial y simular feedback personalizado."
- Estado actual en docs/ARCHITECTURE.md: `agent_assist`: sugerencias editables de perfil, carta y preparación de entrevista.
- Estado actual en docs/REQUIREMENTS.md: FR-015 (asistente preparación entrevista, P1); FR-016 (sugerencias perfil/carta, P1).
- **Falta**: flujo específico de entrevista inicial con LangGraph que contemple: contexto autorizado, preparación de preguntas, recogida de respuestas, generación de feedback personalizado con fortalezas/mejoras/recomendaciones, distinción entre lo que afirma el candidato y las sugerencias, revisión humana, registro versión/fuentes/evaluación, casos de error/manipulación.
- **Corrección necesaria**: actualizar `docs/REQUIREMENTS.md` para incluir `FR-021` (o extender `FR-015`) con criterios de flujo LangGraph; crear documento `docs/INTERVIEW_AGENT_FLOW.md`; actualizar `docs/ARCHITECTURE.md` para incluir nodo `interview_agent` en módulo `agent_assist` con restricciones claras (no decisión automática).
- **Estado tras A-05**: `docs/INTERVIEW_AGENT_FLOW.md` documenta el flujo LangGraph de seis nodos más `error_handling`. A-05 añade una API autenticada para el rol `talento` y una interfaz protegida para preparar preguntas, recoger respuestas, mostrar feedback y registrar una aprobación o rechazo durante la demo. El flujo y el feedback son deterministas y no requieren LLM. La revisión no es persistente ni constituye una auditoría durable: el endpoint vuelve a ejecutar el flujo con la señal de aprobación. Siguen pendientes la generación con modelo, la recuperación de contexto autorizado, el aislamiento efectivo por tenant y la persistencia del resultado.

### Brecha B — Modelo de ranking entrenado
- Requisito oficial: "Motor de matching con embeddings semánticos y un modelo de ranking entrenado, que muestra el porcentaje de afinidad y los motivos del match."
- Estado actual: `REQUIREMENTS.md` FR-010 indica correctamente que solo se debe llamar "entrenado" si hay entrenamiento verificable; `ARCHITECTURE.md` menciona "ranking aprobado" y línea base; `ROADMAP_6_WEEKS.md` menciona "ranking supervisado solo si hay dataset etiquetado válido".
- **Falta**: documento que defina explícitamente las 4 capas (recovery semántica, ranking entrenable, explicaciones, evaluación) con criterios detallados; documento `docs/MATCHING_EVALUATION.md` debe actualizarse con metodología de evaluación, dataset sintético, baseline, métricas y limitaciones.
- **Corrección**: actualizar `docs/MATCHING_EVALUATION.md`; actualizar `docs/REQUIREMENTS.md` para incluir criterio que exija dataset etiquetado o registro explícito de ausencia; añadir ADR si se decide implementar ranking con baseline explicable en lugar de modelo entrenado en MVP.
- **Estado tras E-03 (Refs #85)**: existe un entrenamiento real y reproducible (`modules/evaluation/ranker.py`, script `scripts/run_ranker_experiment.py`) con split por consulta, comparación contra azar y baseline, y model card generada (`docs/MODEL_CARD_RANKER.md`). **La brecha no se cierra**: el gold set sigue siendo sintético y etiquetado por un script, así que el artefacto es una demostración metodológica, no un "modelo de ranking entrenado" en el sentido del requisito oficial. Cerrarla exige etiquetas humanas revisadas, análisis de errores por categoría y validación con datos aprobados.

### Brecha C — Pipeline MLOps: Docker Hub, CI/CD y despliegue funcional
- Requisito oficial: "Contenerización completa con Docker, pipeline de integración continua con GitHub Actions y panel en FastAPI / React." + "Pipeline MLOps automatizado (Docker Hub + GitHub Actions) listo para entornos de producción." + "Entregable: Aplicación web desplegada y funcional."
- Estado actual: `ARCHITECTURE.md` menciona Docker Compose para local; `ROADMAP_6_WEEKS.md` menciona Docker comprobado desde máquina limpia; `REQUIREMENTS.md` NFR-010 menciona CI para build/test; `PROJECT_CHARTER.md` menciona demo funcional y aplicación desplegada.
- **Falta**: documento que diferencie claramente los 3 niveles: entorno local reproducible (Docker Compose), CI/CD (GitHub Actions con build + tests + security scan), publicación (Docker Hub con tags inmutables) y despliegue funcional (versión accesible con instrucciones). No hay documento `docs/DEPLOYMENT.md` ni `docs/DOCKER_HUB.md` con estrategia de etiquetado, secretos, rollback, health checks, registro de versión desplegada.
- **Corrección**: crear `docs/DEPLOYMENT.md` con los 3 niveles; actualizar `docs/REQUIREMENTS.md` NFR-010 para incluir criterios de despliegue funcional; actualizar `docs/ROADMAP_6_WEEKS.md` para asegurar que semana 6 incluye verificación de despliegue.

---

## Requisitos no funcionales oficiales (revisados)

| ID oficial | Requisito oficial (resumen) | Documento SkillMatch | Estado doc. | Criterio de aceptación actualizado | Pruebas / Evidencia | Dependencias | Prioridad | Riesgo / bloqueo |
|---|---|---|---|---|---|---|---|---|
| NFR-01 | Separación legacy/nuevo, reutilización mediante registro aprobado | docs/START_HERE.md, AGENTS.md, docs/LEGACY_AUDIT_RUNBOOK.md | COVERED | Repos separados; registro de reutilización (07-reuse-register.md) aprobado por Vanessa | Git status limpio en skillmatch; legacy intacto; matriz de reutilización documentada | Auditoría fase 0 completada | P0 | Ninguno (ya cumplido) |
| NFR-02 | Mantenibilidad: backend modular, type hints, lint, migraciones versionadas, README ejecución | docs/ARCHITECTURE.md; docs/LOCAL_DEVELOPMENT.md (incompleto) | PARTIAL | `pyproject.toml` o `setup.py` con lint, typecheck, Alembic; estructura modular definida | CI pasa lint/typecheck; README actualizado con instrucciones de ejecución | Esquema DB inicial, repositorio configurado | P0 | Falta archivo `LOCAL_DEVELOPMENT.md` completo y archivo de ejecución base |
| NFR-03 | Rendimiento vectorial: p95 <300 ms para retrieval top-k en datos/hardware documentados | docs/REQUIREMENTS.md (NFR-003); docs/ARCHITECTURE.md; docs/MATCHING_EVALUATION.md | PARTIAL | Benchmark reproducible; dataset definido; latencia separada por componente (retrieval, embedding, reranking) | Pruebas con datos sintéticos; registro p50/p95/p99 | Datos sintéticos; Qdrant configurado; embeddings definidos | P1 | Requisito no debe confundirse con latencia de generación LLM o parsing PDF; debe documentarse claramente |
| NFR-04 | Disponibilidad observable: health/readiness, logs estructurados, error IDs, métricas básicas | docs/ARCHITECTURE.md (logs mínimos); docs/OBSERVABILITY_RUNBOOK.md | COVERED | Logs sin PII; error IDs; métricas básicas; no prometer SLA productivo sin despliegue real | Pruebas de error; verificación de logs sin datos personales | Infraestructura desplegada | P1 | Ninguno |
| NFR-05 | Seguridad: autorización servidor, secretos seguros, límites de tasa, validación uploads, tests acceso indebido | docs/SECURITY.md; docs/ARCHITECTURE.md; docs/SECURITY_PRIVACY.md; docs/RATE_LIMITING.md | COVERED (documental); límites de tasa y batería IDOR implementados (B-09) | Autenticación y autorización implementadas; secrets fuera de código; tests negativos de acceso | Tests de seguridad; revisión de código | Auth implementado | P0 | Ninguno documental |
| NFR-06 | Privacidad: minimización, retención limitada, borrado, acceso por finalidad, datos sintéticos | docs/SECURITY.md; docs/SECURITY_PRIVACY.md; docs/AI_GOVERNANCE.md | COVERED | Datos sintéticos en tests; mecanismos de consentimiento y borrado definidos; minimización aplicada | Pruebas con datos sintéticos; verificación de borrado | Modelo de datos con consentimiento | P0 | Ninguno |
| NFR-07 | Equidad: auditoría de sesgos, variables/proxies, límites y mitigaciones documentadas | docs/AI_GOVERNANCE.md; docs/SECURITY.md; docs/MATCHING_EVALUATION.md | PARTIAL (auditoría técnica E-04 implementada y documentada; evaluación estadística pendiente) | Verificar invariancia ante atributos personales no pertinentes mediante escenarios contrafactuales independientes; mantener variables sensibles fuera del motor sin base legítima; documentar límites y mitigaciones | 3 pruebas unitarias E-04 y 5 escenarios API contrafactuales superados; invariancia del plan ante cambios independientes de nombre, género, universidad, ciudad e idiomas; controles positivos de sensibilidad a evidencia y modalidad | Datos sintéticos; contrato de entrada M-01; escenarios concretos evaluados | P0 | No demuestra equidad estadística ni ausencia general de sesgo; género y universidad evaluados mediante texto libre; requiere datos adecuados y base legal para análisis por subgrupos |
| NFR-08 | Supervisión humana: resultados informativos, overrides registrables, no decisión laboral autónoma | docs/ARCHITECTURE.md; docs/AI_GOVERNANCE.md; docs/REQUIREMENTS.md (FR-010 nota) | COVERED | Score no es probabilidad de contratación; override humano posible y registrado; no envío automático | Pruebas de interacción humana; verificación de explicaciones | Modelo de ranking definido | P0 | Ninguno |
| NFR-09 | Reproducibilidad: dataset/modelos/prompts/configs/versionados; evaluación repetible | docs/REQUIREMENTS.md (NFR-009); docs/ARCHITECTURE.md; docs/DEMO_RUNBOOK.md | PARTIAL | Dataset sintético versionado; modelos/versiones documentados; evaluación repetible con mismo seed/config | Script de instalación limpia en CI comprueba migración, carga idempotente del seed y endpoints; contenido completo del seed y evaluación reproducible siguen pendientes | Datos sintéticos; embeddings/modelos definidos | P1 | El seed actual solo persiste usuarios, perfiles y habilidades; empresas, vacantes y proyectos están pendientes |
| NFR-10 | CI/CD: CI para test/lint/typecheck/build y scan dependencias; deploy manual/protegido | docs/ROADMAP_6_WEEKS.md; docs/ARCHITECTURE.md; docs/REQUIREMENTS.md (NFR-010); docs/DEMO_RUNBOOK.md | COVERED (pipeline definido); PARTIAL (despliegue Render todavía no ejecutado) | `.github/workflows/` valida lint, tipos, tests, builds, imágenes, migraciones y demo limpia; despliegue manual mediante Blueprint | Job `infra` ejecuta la prueba limpia en CI; la ejecución de GitHub CI requiere abrir el PR | Repo configurado; Dockerfiles y Blueprint creados | P0 | Render y CI remoto deben ejecutarse en el entorno de la cuenta para confirmar el despliegue |
| NFR-11 | Accesibilidad/usabilidad: flujos principales en móvil/desktop; navegación teclado básica | docs/ARCHITECTURE.md; docs/REQUIREMENTS.md (NFR-011); docs/USABILITY_ACCESSIBILITY_REPORT.md | VERIFIED (#87 / E-07: prueba con 4 participantes y arreglos de accesibilidad/UX) | UI probada en desktop/móvil; navegación básica con teclado y anuncios `role="status"` / `aria-live="polite"` | Pruebas manuales / Vitest / Playwright (`#87`) | Informe y mejoras de accesibilidad aplicados | P1 | Ninguno |

---

## Entregables oficiales del brief (trazabilidad)

| Entregable oficial | Documento SkillMatch | Estado doc. | Tarea en backlog | Criterio de verificación |
|---|---|---|---|---|
| Código modular con pruebas, tipado, documentación | docs/REQUIREMENTS.md; docs/ARCHITECTURE.md; docs/LOCAL_DEVELOPMENT.md | PARTIAL | P0: estructura modular + CI; P1: tests + tipado completo | CI pasa; código cubierto; README actualizado |
| Pipeline MLOps reproducible con CI y Docker | docs/ARCHITECTURE.md; docs/ROADMAP_6_WEEKS.md; docs/REQUIREMENTS.md (NFR-010) | COVERED (documental) | P0: Docker Compose; P1: Docker Hub + CI; P2: deploy funcional | Imagen construida; CI verde; imagen publicada; app accesible |
| Informe gobernanza, privacidad, auditoría sesgos y riesgos | docs/AI_GOVERNANCE.md; docs/SECURITY.md; docs/SECURITY_PRIVACY.md | COVERED | P1: documento actualizado; P2: evaluación con datos sintéticos | Documento revisado; auditoría documentada |
| Evaluación del matching/ranking y model card (si aplica modelo ML entrenado) | docs/MATCHING_EVALUATION.md; docs/REQUIREMENTS.md (FR-010) | PARTIAL | P1: evaluación con datos sintéticos; P2: model card si hay modelo entrenado | Dataset sintético; métricas documentadas; limitaciones claras |
| Demo funcional con datos sintéticos | docs/PROJECT_CHARTER.md (sección éxito); docs/ROADMAP_6_WEEKS.md | COVERED | P0-P6: demo reproducible en semana 6 | Demo funcional sin datos secretos; reproducible en máquina limpia |
| Informe auditoría legacy y decisión reconstrucción | docs/legacy-audit/* (01 a 09) | COMPLETED | P0: auditoría completa; registro reutilización aprobado | 9 informes presentes; legacy intacto; registro de reutilización documentado |

---

## Métricas de negocio oficiales (revisadas)

| Métrica oficial | Documento SkillMatch | Estado | Metodología | Evidencia necesaria | Estado medido (hipótesis vs. verificado) |
|---|---|---|---|---|---|
| Reducción 60% tiempo cribado inicial | docs/PROJECT_CHARTER.md (sección Éxito); docs/REQUIREMENTS.md (nota interpretación); docs/benchmarks/E-06-screening-efficiency-study.md | COVERED (como objetivo medible, NO como resultado garantizado) | Fórmula definida: `((tiempo referencia - tiempo SkillMatch) / tiempo referencia) × 100`; simulación reproducible con dataset sintético v2; comparación de escenarios manual y asistido; análisis de sensibilidad y limitaciones documentadas | Estudio E-06: 420 pares candidato-vacante; reducción estimada del 44,85% en escenario base; sensibilidad entre 8,08% y 66,91%; tiempos basados en supuestos explícitos, no en observaciones humanas | NO VERIFICADO (estimación sintética; hipótesis del 60% pendiente de validación con tiempos humanos) |

## B-08 — Auditoría y borrado que alcanza datos derivados (FR-018, FR-019)

| Requisito | Estado | Código | Pruebas | Límite |
|---|---|---|---|---|
| FR-018 auditoría de acciones sensibles | COVERED (para las acciones listadas en la matriz de [AUDIT_AND_LIFECYCLE.md](AUDIT_AND_LIFECYCLE.md)) | `modules/audit/`, `api/admin.py`, migración `d4e5f6a7b8c9` | `tests/api/test_audit_trail.py`, `tests/unit/test_audit_*.py` | `403` por rol sin auditar; sin retención; inmutabilidad frente a superusuario depende de permisos |
| FR-019 borrado y retirada que alcanza derivados | PARTIAL | `modules/lifecycle/`, `modules/candidates/{repository,service,lifecycle}.py`, `cli/lifecycle.py`, migración `e5f6a7b8c9d0` | `tests/api/test_lifecycle_erasure.py`, `tests/unit/test_lifecycle_*.py`, `tests/api/test_candidate_residue_adapter.py` | Cubre las tablas de la aplicación; **no existe índice externo** ni política de copias de seguridad, por lo que no se garantiza el borrado en ellos |

## Trazabilidad de implementación — Q-01: camino feliz candidato ↔ empresa

**Issue:** [Q-01 — Prueba E2E (Playwright) del camino feliz candidato↔empresa](https://github.com/JCRbit/skillmatch/issues/72)
**Requisito:** `QUALITY_GATES` · **Dependencia:** F-09 (#62).

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Navegador real autentica a empresa y candidato, publica la vacante desde el panel, muestra el match mutuo sin contacto, permite al candidato autorizar compartirlo y comprueba que la empresa lo ve después. Las cuentas y los intereses se preparan con endpoints reales y datos sintéticos. |
| Prueba | `frontend/e2e/mutual-match.e2e.ts`; Chromium administrado por Playwright. |
| CI | Job `E2E · camino feliz candidato y empresa` en `.github/workflows/ci.yml`, con PostgreSQL efímero, migraciones y API/frontend levantados para la ejecución. Es requisito de `CI · gate`. |
| Criterio verificado | Pendiente de una ejecución CI en PR. La prueba y el job pueden ejecutarse localmente siguiendo `docs/CI.md`. |
| Pendiente de DoD | Revisión humana cruzada de Luis y resultado verde de CI en el PR. |

## Trazabilidad de implementación — S-09: conector GitHub de solo lectura

**Issue:** [S-09 — Conector GitHub de solo lectura](https://github.com/JCRbit/skillmatch/issues/74)
**Requisitos:** US-11, FR-007, D-04 · **Dependencia:** S-06 (#46), flujo manual de proyectos.

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Vista previa de metadatos de un repositorio público elegido por el candidato. El conector no clona, lee archivos, crea proyectos ni infiere competencias. |
| API | `POST /api/v1/candidates/me/projects/github/preview`; exige rol candidato y acepta solo una URL HTTPS canónica de `github.com`. |
| Protección | Solicitud de solo lectura a `api.github.com`, sin credenciales ni redirecciones; timeout de 3 segundos y límite de respuesta de 256 KB. |
| Fallback | Errores de red, repositorio ausente/privado o rate limit devuelven `available=false` y mantienen `manual_entry_available=true`. La ruta S-06 para alta manual no depende del conector. |
| Pruebas | `backend/tests/unit/test_github_repository_connector.py`; `backend/tests/api/test_candidate_projects.py`. |
| Verificación local | 13 pruebas unitarias y 15 de API aprobadas; Ruff sobre implementación y tests, y mypy sobre implementación, sin errores. No se realizó una llamada en vivo a GitHub. |
| Estado / límite | Implementación verificada con proveedor simulado. Falta revisión humana cruzada de Luis; el proveedor público puede aplicar rate limits y el flujo manual permanece como alternativa. |


## M-02 — Ejecución y consulta de comparaciones

| Criterio | Implementación | Verificación |
|---|---|---|
| Comparación en ambos sentidos con el motor y versión de M-01 | `api/matching.py`, `modules/matching/service.py`; llamadas a `build_fit_card` | `tests/api/test_matching_api.py::test_company_and_candidate_use_one_persisted_explainable_result` |
| Historial persistido, reutilización de entradas idénticas y recálculo explícito | `modules/matching/models.py`, migración `d7e8f9a0b1c2`; parámetro `recompute` | `tests/api/test_matching_api.py::test_runs_are_reused_recomputed_and_marked_stale` |
| Cobertura calculada sobre requisitos de skills; objetivos separados; ratio nulo si no hay requisitos | `modules/matching/schemas.py` | `tests/unit/test_matching_coverage.py`; `tests/api/test_matching_api.py` |
| Acceso limitado a vacantes propias, perfiles propios o perfiles visibles con consentimiento; snapshot histórico marcado como obsoleto | `modules/{candidates,jobs,matching}/`, `api/matching.py` | `tests/api/test_matching_api.py` (acceso, consentimiento y obsolescencia) |
| Dedupe de ejecuciones ordinarias incluso ante solicitudes concurrentes | `match_runs.idempotency_key`, índice único, manejo de conflicto en `modules/matching/service.py` | `tests/unit/test_matching_service.py::test_concurrent_idempotent_insert_returns_the_winning_run` |

Decisión arquitectónica: [ADR-0005](decisions/ADR-0005-matching-explicabilidad.md) acepta la línea base determinista y documenta snapshots, cobertura, idempotencia y límites de uso.

Validación local de la integración S-09/M-02: `uv run pytest --cov --cov-report=term-missing` (1.124 pruebas, cobertura 86,37 %); `ruff check`, `ruff format --check` y `mypy` sobre todo el backend. También pasan las comprobaciones OpenAPI, ejemplos, compatibilidad del contrato y actualización de la model card. Las migraciones pasan `upgrade head`, `downgrade base`, `upgrade head` y `alembic check` en SQLite; la validación PostgreSQL de CI requiere Docker, no disponible en este entorno.

## A-02 — Chat RAG en la ficha de vacante (FR-014)

**Issue:** [A-02 — UI de chat RAG en la ficha de vacante](https://github.com/JCRbit/skillmatch/issues/76). Depende del servicio y las barreras de A-01 (#70).

| Criterio | Implementación | Verificación |
|---|---|---|
| Preguntar desde una vacante abierta en el panel de talento | `CandidateOpportunitiesBoard` muestra el chat plegable; `GET /api/v1/jobs/open` alimenta la lista publicada. | `frontend/src/components/CandidateOpportunitiesBoard.test.tsx`; `backend/tests/api/test_vacancy_rag_chat.py` |
| Respuesta con fuentes visibles y desconocimiento explícito | `POST /api/v1/jobs/{vacancy_id}/chat` reutiliza `RagService`; el panel renderiza la fuente citada o la abstención sin citas. | `frontend/src/components/VacancyRagChat.test.tsx`; `backend/tests/api/test_vacancy_rag_chat.py` |
| Acceso restringido y contexto acotado | Endpoint requiere rol talento, admite solo ofertas abiertas, recibe la consulta (no un tenant) y crea un índice temporal con datos publicados de esa vacante. | `backend/tests/api/test_vacancy_rag_chat.py` |

**Límite:** el chat usa el generador extractivo determinista de A-01 y el documento de la vacante seleccionada; no consulta aún documentos corporativos ni usa un LLM. El índice es local y efímero por solicitud, apropiado para el corpus MVP actual; no se afirma rendimiento productivo ni recuperación de una base persistente.

## F-07 — Ficha de encaje por requisito (US-07)

| Elemento | Evidencia de implementación |
|---|---|
| Historia de usuario | US-07: mostrar el encaje entre candidato y vacante mediante resultados explicables por requisito. |
| Dependencias | M-02 (#60): API de matching y persistencia de `match_runs`. C-01 (#45): contrato OpenAPI v1. |
| Contrato utilizado | Se consumen los esquemas generados desde `frontend/src/api/schema.d.ts`. No se modifica el contrato OpenAPI ni se implementa un cálculo de matching en el cliente. |
| Vista candidato | `CandidateOpportunitiesBoard` obtiene las oportunidades y sus resultados persistidos mediante `GET /matches/me/vacancies`. |
| Vista empresa | `CompanyVacancyMatching` obtiene las vacantes propias y consulta los candidatos y sus resultados mediante `GET /matches/vacancies/{vacancy_id}/candidates`. |
| Ficha compartida | `RequirementFitCard` presenta los resultados de encaje por requisito en ambas vistas. |
| Tipos de requisito | Se muestran requisitos de habilidades esenciales, habilidades deseables y condiciones objetivas. |
| Estados | Cada requisito presenta su estado: `covered`, `partial`, `pending` o `not_covered`. |
| Fuente y explicación | Se muestra la fuente asociada al resultado, su explicación y, cuando existe, el detalle de las evidencias, su etiqueta y fecha de observación. |
| Cobertura de evidencia | Se muestran numerador, denominador y proporción. Esta cobertura representa disponibilidad de evidencia para evaluar requisitos; no representa idoneidad, probabilidad de contratación ni una puntuación de selección. |
| Resultados desactualizados | Se utiliza `is_stale` para advertir cuando una ficha histórica está desactualizada. |
| Trazabilidad del resultado | Se muestran la versión de reglas, la fecha de ejecución y el identificador de la ejecución (`run_id`). |
| Privacidad | La vista empresa utiliza la proyección pseudonimizada del candidato. La ficha no introduce datos de contacto ni identidad. |
| Supervisión humana | La ficha no realiza descartes automáticos ni decisiones de contratación. Los resultados requieren revisión humana. |

### Archivos de implementación

- `frontend/src/api/matching.ts`: acceso a los endpoints de matching.
- `frontend/src/api/vacancies.ts`: consulta de las vacantes de la empresa.
- `frontend/src/components/RequirementFitCard.tsx`: componente compartido de ficha de encaje.
- `frontend/src/components/CandidateOpportunitiesBoard.tsx`: integración en la vista candidato.
- `frontend/src/components/CompanyVacancyMatching.tsx`: integración en la vista empresa.
- `frontend/src/pages/CompanyDashboardPage.tsx`: integración en el panel de empresa.
- `frontend/src/index.css`: estilos de la ficha.

### Pruebas

| Archivo | Cobertura |
|---|---|
| `frontend/src/components/RequirementFitCard.test.tsx` | Estados, fuentes, evidencias, cobertura, resultados desactualizados y metadatos de ejecución. |
| `frontend/src/components/CandidateOpportunitiesBoard.test.tsx` | Presentación de oportunidades, fichas de encaje, filtros, estados vacíos y errores. |
| `frontend/src/components/CompanyVacancyMatching.test.tsx` | Consulta de vacantes, candidatos y presentación de sus fichas de encaje. |

### Validación registrada

- Suite frontend: 189 pruebas superadas en 26 archivos.
- Pruebas específicas de `RequirementFitCard`: 6 superadas.
- Pruebas específicas de `CompanyVacancyMatching`: 8 superadas.
- Build frontend con TypeScript (`tsc -b`) y Vite: correcto.
- ESLint: correcto tras los últimos ajustes de los efectos de carga de la vista empresa.

### Estado y pendientes

| Criterio | Estado |
|---|---|
| Ficha de encaje por requisito en la vista candidato | IMPLEMENTADO |
| Ficha de encaje por requisito en la vista empresa | IMPLEMENTADO |
| Estado y fuente por requisito | IMPLEMENTADO |
| Evidencias y explicaciones | IMPLEMENTADO |
| Cobertura de evidencia y aviso de obsolescencia | IMPLEMENTADO |
| Pruebas frontend | IMPLEMENTADAS |
| Lint y build | VALIDACIÓN REGISTRADA |
| Revisión humana de Vanessa | PENDIENTE |
| Revisión final de documentación y trazabilidad | PENDIENTE |
| Pull request con referencia `Closes #61` | PENDIENTE |

**Limitaciones:** F-07 consume los resultados persistidos que proporciona M-02. No modifica el algoritmo de matching, no recalcula el encaje en el navegador y no altera el contrato OpenAPI. La cobertura de evidencia no debe interpretarse como una medida de idoneidad del candidato.

## Trazabilidad de implementación — E-05: informe de pruebas de seguridad (NFR-005)

**Issue:** [E-05 — Informe de pruebas de seguridad (inyección, IDOR, fuga)](https://github.com/JCRbit/skillmatch/issues/86)
**Requisitos:** NFR-005 · **Dependencias:** B-09 (#67) y A-04 (#51), como declara la issue. Las pruebas adversariales que este informe enlaza vienen de A-06 (#77), ya en `main`; no son una dependencia de E-05 sino el origen de esa familia.
**Informe:** [SECURITY_TEST_REPORT.md](SECURITY_TEST_REPORT.md)

| Elemento | Definición / evidencia |
|---|---|
| Alcance | Convertir en un informe trazable las pruebas de seguridad que ya existen, sin duplicarlas: cada familia de ataque con el fichero de tests que la cubre y el job de CI que la ejecuta. |
| Criterio de aceptación — resultados enlazados a tests en CI | Los ocho ficheros del informe corren dentro del paso `Backend · tests with coverage` del job `Code · lint y tests` (`uv run pytest --cov --cov-report=term-missing`), y su resultado condiciona `CI · gate`. No hay un job de seguridad aparte y opcional. |
| Familias cubiertas | IDOR/cross-tenant (`backend/tests/api/test_idor_sweep.py`, 3); autenticación y autorización (`backend/tests/api/test_cross_account_access.py`, 20); rate limiting (`backend/tests/api/test_rate_limiting.py`, 12); inyección, fuga cross-tenant y grounding (`backend/tests/unit/adversarial/test_adversarial_cases.py`, 23); errores que no filtran (`backend/tests/api/test_error_responses.py`, 5); registros sin datos personales (`backend/tests/unit/test_logging.py`, 37); secretos y arranque seguro (`backend/tests/unit/test_auth_secret_settings.py`, 10); proyección seudonimizada (`backend/tests/unit/test_candidate_projection.py`, 8). |
| Alcance de la batería IDOR | El barrido se genera desde el documento OpenAPI y recorre hoy 27 operaciones sobre seis parámetros de recurso (`vacancy_id`, `match_id`, `skill_id`, `project_id`, `candidate_id`, `evidence_id`), comparando la respuesta ante un identificador existente y uno inexistente, en anónimo y autenticado. |
| Escaneos fuera de pytest | Jobs `Security · escaneo heurístico de secretos` y `Security · gitleaks` (árbol de trabajo e historia completa). `Audit · dependency vulnerabilities` audita las dependencias de ejecución del backend (`pip-audit --strict` sobre `uv.lock`, sin herramientas de desarrollo) y del frontend (`npm audit --omit=dev --audit-level=high`); es un escaneo de vulnerabilidades publicadas en terceros, no un análisis del código propio. |
| Verificación local | Las 118 pruebas de los ocho ficheros pasan en un solo comando; resultado recogido en el informe. `ruff check`, `ruff format --check`, `mypy` y la suite completa en verde. |
| Estado de implementación | `VERIFIED` para lo que el informe afirma: las pruebas existen, pasan y corren en CI. |
| Pendiente de DoD | Revisión cruzada de Javi y PR. El informe declara explícitamente lo que no demuestra (sin LLM generativo, sin SAST, rate limiting por proceso, sin carga, sin despliegue real), en lugar de presentarlo como cubierto. |
