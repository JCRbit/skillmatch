# Índice maestro de documentación — SkillMatch

Estado: implementación de producto en curso | Última revisión: 01/12/2026 | Rama de integración: `feat/P-07-demo-deployment`

Este archivo es la única puerta de entrada a la documentación del repositorio. Los enlaces son relativos a `docs/` (donde vive este archivo). Si un documento no aparece aquí, o no existe, o no es parte del alcance vigente.

## Regla cero (leer primero)

- [AGENTS.md](../AGENTS.md) — Instrucciones del proyecto para agentes.
- [START_HERE.md](../START_HERE.md) — Qué es, qué hacer y qué NO hacer.
- [PROJECT_CHARTER.md](PROJECT_CHARTER.md) — Identidad, alcance, métricas y principios no negociables.
- [DECISION_LOG.md](DECISION_LOG.md) — Registro de decisiones de producto y proceso (`D-01`…`D-12`).
- **Propuesta Integral Bilateral MVP v5.0** — documento rector de alcance y ejecución (no versionado en este repositorio por ser un PDF con datos de terceros; disponible en el canal del equipo). Si hay conflicto de alcance, este documento manda; si hay conflicto de arquitectura, mandan los ADR.

## 1. Requisitos oficiales (fuente de verdad)

- [REQUIREMENTS.md](REQUIREMENTS.md) — `FR-001`…`FR-020`, `NFR-001`…`NFR-011`, entregables y notas de interpretación (incluye `FR-015` flujo LangGraph y `FR-015-ext` agente de perfil).
- [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md) — Matriz completa con estados (`COVERED` / `PARTIAL` / `DECISION_REQUIRED` / `NOT_IMPLEMENTED`), criterios, dependencias y evidencia necesaria.
- [REQUIREMENTS_GAP_ANALYSIS.md](REQUIREMENTS_GAP_ANALYSIS.md) — Brechas A (LangGraph entrevista/feedback), B (ranking entrenado vs. baseline) y C (CI/Docker/despliegue); métrica 60 % como hipótesis; decisiones pendientes con responsables.

## 3. Arquitectura y decisiones técnicas

- [ARCHITECTURE.md](ARCHITECTURE.md) — Propuesta (`PROPOSED`): FastAPI + React + PostgreSQL + Qdrant + Docker Compose; módulos; flujo de matching (6 pasos); RAG; rendimiento (<300 ms); límites (monolito modular, datos sintéticos, blind hiring, sin datos reales sin base).
- [DEPLOYMENT.md](DEPLOYMENT.md) — 3 niveles: local reproducible (`docker-compose`); CI/GitHub Actions (build + tests + scan); despliegue funcional (tag inmutable, rollback, health checks, registro de versión, sin datos reales ni secretos).
- [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) — Prueba de instalación limpia, seed idempotente y pasos/límites del preview en Render.
- [TECH_STACK.md](TECH_STACK.md) — Stack técnica propuesta y dependencias.
- [DATA_MODEL.md](DATA_MODEL.md) — Esquema de datos previsto.
- [AUDIT_AND_LIFECYCLE.md](AUDIT_AND_LIFECYCLE.md) — Auditoría de acciones y borrado/retirada que alcanza datos derivados (B-08, FR-018/FR-019): eventos, matriz de cobertura, outbox, destinos reales, garantías y límites.
- [INTERVIEW_AGENT_FLOW.md](INTERVIEW_AGENT_FLOW.md) — Flujo de entrevista inicial (A-03, FR-015): los seis nodos y el de error, hechos frente a sugerencias, la revisión humana que bloquea el guardado, casos de error y manipulación, y por qué el ejecutor es propio de momento.
- [ADVERSARIAL_AI_TESTS.md](ADVERSARIAL_AI_TESTS.md) — Pruebas adversariales de las rutas de IA (A-06, FR-015): inyección de prompt, fuga cross-tenant y grounding, con el corpus versionado que ejecuta CI, los cinco resultados posibles y los límites de la verificación.
- [RATE_LIMITING.md](RATE_LIMITING.md) — Limitación de peticiones (B-09, NFR-005): qué rutas se limitan, ajustes y valores por defecto, forma del `429` con `Retry-After`, de dónde sale la identidad del cliente, por qué es por proceso y qué no se guarda.
- [SECURITY_TEST_REPORT.md](SECURITY_TEST_REPORT.md) — Informe de pruebas de seguridad (E-05, NFR-005): cada familia de ataque con el fichero de tests que la cubre y el job de CI que la ejecuta, y lo que el informe no demuestra.
- [CANDIDATE_PROFILE.md](CANDIDATE_PROFILE.md) — Perfil de candidato (B-03, FR-002): endpoints, decisiones, esquema físico y criterios de aceptación con sus pruebas.

- [api/README.md](api/README.md) — Contrato de la API v1 congelado (C-01): documento publicado, ejemplos/mocks y política de freeze; qué es un cambio incompatible (parámetros, cuerpos, tipos, enums, `$ref`) y cómo se abre la v2.

Registro de decisiones de arquitectura (ADRs). Las decisiones de producto y proceso no van aquí: están en [DECISION_LOG.md](DECISION_LOG.md).

- [decisions/ADR-0002-stack-inicial.md](decisions/ADR-0002-stack-inicial.md) — Stack inicial.
- [decisions/ADR-0003-source-of-truth-vectors.md](decisions/ADR-0003-source-of-truth-vectors.md) — Fuente de verdad de vectores (reconstrucción desde datos minimizados).
- [decisions/ADR-0004-jobs-async.md](decisions/ADR-0004-jobs-async.md) — Procesamiento asíncrono en segundo plano.
- [decisions/ADR-0005-matching-explicabilidad.md](decisions/ADR-0005-matching-explicabilidad.md) — Explicabilidad y límites del score de matching.
- [decisions/ADR-0007-auditoria-transaccional.md](decisions/ADR-0007-auditoria-transaccional.md) — Auditoría: eventos seudonimizados en la misma transacción, detalles sin texto libre.
- [decisions/ADR-0008-borrado-outbox-indices-derivados.md](decisions/ADR-0008-borrado-outbox-indices-derivados.md) — Borrado y retirada: invalidación inmediata, outbox transaccional y destinos verificables.
- [decisions/ADR-0009-interes-mutuo-y-liberacion-de-contacto.md](decisions/ADR-0009-interes-mutuo-y-liberacion-de-contacto.md) — Interés mutuo: dos filas por par, match explícito y contacto liberado como hecho registrado.
- [decisions/ADR-0006-agent-harness.md](decisions/ADR-0006-agent-harness.md) — Harness de agentes y límites de autonomy.
- [decisions/ADR-0009-demo-deployment.md](decisions/ADR-0009-demo-deployment.md) — Despliegue de la demo: un host Docker, Compose y Caddy, con imágenes por SHA y rollback (propuesto).
- [decisions/ADR-0010-render-demo-preview.md](decisions/ADR-0010-render-demo-preview.md) — Blueprint Render opcional para el preview de demo, migraciones y límites del plan gratuito.

## 4. Evaluación y gobernanza de IA

- [MATCHING_EVALUATION.md](MATCHING_EVALUATION.md) — 4 capas (recuperación semántica / ranking / explicaciones / evaluación); baseline sin entrenar (Fase A); ranking aprendido solo con datos etiquetados (Fase B); latencia separada; la métrica 60 % no es probabilidad de contratación.
- [MODEL_CARD_RANKER.md](MODEL_CARD_RANKER.md) — Model card del ranker de demostración (E-03, FR-010): qué modelo es, split por consulta sin fuga, métricas de azar/baseline/ranker sobre las mismas consultas de test, pesos aprendidos y límites; generado por script, nunca editado a mano.
- [AI_GOVERNANCE.md](AI_GOVERNANCE.md) — Gobernanza de IA, privacidad, GDPR, supervisión humana, registro de decisiones y auditoría de sesgos.
- [SECURITY_PRIVACY.md](SECURITY_PRIVACY.md) — Seguridad y privacidad (autenticación, autorización, datos sintéticos, sin PII en logs).
- [SECURITY.md](../SECURITY.md) — Política de reporte de vulnerabilidades.
- [APPLY_COPILOT_SPEC.md](APPLY_COPILOT_SPEC.md) — Especificación del Apply Copilot (sugerencia/rellenado; nunca auto-envío).
- [OBSERVABILITY_RUNBOOK.md](OBSERVABILITY_RUNBOOK.md) — Runbook de observabilidad, health checks y registro de auditoría.

## 5. Equipo, proceso y gobierno

- [PROJECT_CHARTER.md](PROJECT_CHARTER.md) — Identidad, roles, principios, criterios de éxito, MVP, fuera de alcance, restricciones y supuestos.
- [RACI.md](RACI.md) — Matriz RACI inicial (equipo técnico propuesto, aún por validar).
- [TEAM_WORKING_AGREEMENT.md](TEAM_WORKING_AGREEMENT.md) — Roles (PO/SM), reparto inicial, cadencia sugerida y acuerdos de trabajo con agentes.
- [ROADMAP_6_WEEKS.md](ROADMAP_6_WEEKS.md) — Cronograma 2 nov.–11 dic. 2026 con gating; salidas por semana.
- [QUALITY_GATES.md](QUALITY_GATES.md) — Checks de pull request y objetivo de merge.
- [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) — Criterios de terminación (`VERIFIED` solo con evidencia de test o demo reproducible).
- [PRODUCT_NAME_DECISION.md](PRODUCT_NAME_DECISION.md) — Decisión pendiente del nombre público (`PENDING_PO_DECISION`); `SkillMatch` sigue siendo codename provisional.
- **Propuesta Integral Bilateral MVP v5.0** — documento rector de alcance y ejecución (externo al repositorio, disponible en el canal del equipo). Origen de las decisiones `D-01`…`D-12`, del backlog `US-01`…`US-18`, del equipo/RACI, de la metodología y de la demo.
- [DECISION_LOG.md](DECISION_LOG.md) — Decisiones de producto y proceso (`D-01`…`D-12`) con estado, responsable, evidencia y fecha de revisión.
- [PRODUCT_BACKLOG.md](PRODUCT_BACKLOG.md) — Snapshot del backlog de producto de la v5.0 (`US-01`…`US-18`, MoSCoW) y Definition of Ready; el tracker vivo está en GitHub Issues/Projects.
- [NARRATIVE_V0.md](NARRATIVE_V0.md) — Narrativa v0 (problema, propuesta de valor y límites honestos para sesión transversal, `[R-03]`).
- [SPRINT_REVIEW_B.md](SPRINT_REVIEW_B.md) — Preparación y acta de Sprint Review B / Hito M2 (`[V-02]`).
- [SPRINT_PLANNING_B.md](SPRINT_PLANNING_B.md) — Cierre documental del Sprint B: tareas, responsables, estimaciones y dependencias ([G-04]).


## 6. Operación y desarrollo

- [CONTRIBUTING.md](CONTRIBUTING.md) — Cómo contribuir (alcance, commits, revisiones).
- [LOCAL_DEVELOPMENT.md](LOCAL_DEVELOPMENT.md) — Entorno local reproducible.
- [HARNESS_AND_AGENT_WORKFLOW.md](HARNESS_AND_AGENT_WORKFLOW.md) — Flujo de trabajo con agentes y reglas de coordinación.
- [LEGACY_AUDIT_RUNBOOK.md](LEGACY_AUDIT_RUNBOOK.md) — Procedimiento reproducible de auditoría.
- [REUSE_REPORT.md](REUSE_REPORT.md) - Informe final de reutilización legacy (R-02) con evidencia y decisiones.
- [REUSE_REGISTER.csv](REUSE_REGISTER.csv) - Registro de reutilización (estado por componente/fuente).
- [REFERENCES.md](REFERENCES.md) — Referencias externas y fuentes normativas citadas.
- [AUDIT_FIRST_PROMPT.md](../AUDIT_FIRST_PROMPT.md) — Prompt de arranque de la auditoría (fase 0).
- [CLAUDE.md](../CLAUDE.md) — Adaptador de instrucciones para Claude Code.
- [.claude/](../.claude/) — Mismas habilidades para Claude Code.
- [.cursor/](../.cursor/) — Reglas de editor para Cursor.
- [.github/](../.github/) — Plantillas de issue y PR, instrucciones para Copilot y workflows de CI.
- [../.github/workflows/ci.yml](../.github/workflows/ci.yml) — CI mínimo (enlaces de documentación, escaneo heurístico de secretos, lint/tests cuando exista `backend/` o `frontend/`).
- [../scripts/](../scripts/) — Scripts de apoyo: `legacy_inventory.sh` y `check_foundation.sh`.
- [../.env.example](../.env.example) — Plantilla de variables de entorno (solo valores de desarrollo; nunca secretos reales).

## 7. Estado del repositorio (verificado 01/12/2026)

- **Estado del proyecto**: implementación de producto en curso.
- **Backend**: Python, FastAPI, SQLAlchemy y PostgreSQL. El repositorio integra autenticación/autorización (B-02), perfil de candidato (B-03), observabilidad (P-05), auditoría y ciclo de vida de datos derivados (B-08), perfiles de rol versionados (S-03) y correcciones del dataset sintético v2 (S-08).
- **Frontend**: aplicación React/Vite en `frontend/`; la integración de despliegue se sirve mediante Caddy.
- **Rama de trabajo**: `feat/P-07-demo-deployment`.
- **Integración de `origin/main`**: preparada mediante merge de `1147820eaacc501dbc95f6d804f13c73b44a902f` (incluye B-08, S-03 y S-08). El merge no tiene conflictos de contenido pendientes, pero todavía no se ha creado el merge commit.
- **Alcance P-07**: despliegue de demostración con Docker Compose y Caddy, scripts de despliegue, comprobaciones de salud, smoke tests y rollback.
- **Validación backend anterior a S-03/S-08**: 837 tests superados, cobertura total de ramas del 88,11 %, Ruff y mypy sin errores. Estos resultados corresponden al árbol que ya integraba B-08, pero preceden a la incorporación de S-03/S-08; no deben interpretarse como validación final del merge actual.
- **Validación P-07 anterior a la integración más reciente**: `scripts/test_deploy.sh` superó 102/102 comprobaciones; también pasaron las comprobaciones de sintaxis Bash, ShellCheck, YAML y smoke tests de imágenes.
- **Integración Docker Compose**: la prueba local con servicios se superó antes de incorporar B-08. La instalación limpia automatizada repite migraciones, seed idempotente y comprobaciones de API/web en CI; la API ejecuta el outbox sin servicio `lifecycle` separado.
- **Pendiente de validar tras esta integración**: pruebas específicas de S-03/S-08, validación completa de configuración y servicios Compose, y comprobaciones finales de documentación y estado Git.
- **CI y publicación de imágenes**: no se consideran verificadas por la mera existencia de workflows; la ejecución de GitHub Actions y la publicación en el registry siguen pendientes.
- **Límites del despliegue**: no se ha validado un host real, TLS público ni un despliegue de producción. La integración local no equivale a producción validada.
- **Control de cambios**: el merge permanece sin commit y sin push. Los archivos de respaldo no versionados deben conservarse hasta que se decida expresamente su tratamiento.
- **Fuente de verdad del alcance**: requisitos, matriz de trazabilidad, backlog, decisiones documentadas y estado de GitHub Issues/Projects. Este índice debe actualizarse al cerrar la integración y completar las validaciones.
