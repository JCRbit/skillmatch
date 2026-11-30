# Ãndice maestro de documentaciÃ³n â€” SkillMatch

Estado: fase 0.1 consolidada; sin cÃ³digo de producto implementado | Ãšltima revisiÃ³n: 13/11/2026 | Ãšltimo commit: `6d03022`

Este archivo es la Ãºnica puerta de entrada a la documentaciÃ³n del repositorio. Los enlaces son relativos a `docs/` (donde vive este archivo). Si un documento no aparece aquÃ­, o no existe, o no es parte del alcance vigente.

## Regla cero (leer primero)

- [AGENTS.md](../AGENTS.md) â€” Instrucciones del proyecto para agentes.
- [START_HERE.md](../START_HERE.md) â€” QuÃ© es, quÃ© hacer y quÃ© NO hacer.
- [PROJECT_CHARTER.md](PROJECT_CHARTER.md) â€” Identidad, alcance, mÃ©tricas y principios no negociables.
- [DECISION_LOG.md](DECISION_LOG.md) â€” Registro de decisiones de producto y proceso (`D-01`â€¦`D-12`).
- **Propuesta Integral Bilateral MVP v5.0** â€” documento rector de alcance y ejecuciÃ³n (no versionado en este repositorio por ser un PDF con datos de terceros; disponible en el canal del equipo). Si hay conflicto de alcance, este documento manda; si hay conflicto de arquitectura, mandan los ADR.

## 1. Requisitos oficiales (fuente de verdad)

- [REQUIREMENTS.md](REQUIREMENTS.md) â€” `FR-001`â€¦`FR-020`, `NFR-001`â€¦`NFR-011`, entregables y notas de interpretaciÃ³n (incluye `FR-015` flujo LangGraph y `FR-015-ext` agente de perfil).
- [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md) â€” Matriz completa con estados (`COVERED` / `PARTIAL` / `DECISION_REQUIRED` / `NOT_IMPLEMENTED`), criterios, dependencias y evidencia necesaria.
- [REQUIREMENTS_GAP_ANALYSIS.md](REQUIREMENTS_GAP_ANALYSIS.md) â€” Brechas A (LangGraph entrevista/feedback), B (ranking entrenado vs. baseline) y C (CI/Docker/despliegue); mÃ©trica 60 % como hipÃ³tesis; decisiones pendientes con responsables.

## 3. Arquitectura y decisiones tÃ©cnicas

- [ARCHITECTURE.md](ARCHITECTURE.md) â€” Propuesta (`PROPOSED`): FastAPI + React + PostgreSQL + Qdrant + Docker Compose; mÃ³dulos; flujo de matching (6 pasos); RAG; rendimiento (<300 ms); lÃ­mites (monolito modular, datos sintÃ©ticos, blind hiring, sin datos reales sin base).
- [DEPLOYMENT.md](DEPLOYMENT.md) â€” 3 niveles: local reproducible (`docker-compose`); CI/GitHub Actions (build + tests + scan); despliegue funcional (tag inmutable, rollback, health checks, registro de versiÃ³n, sin datos reales ni secretos).
- [TECH_STACK.md](TECH_STACK.md) â€” Stack tÃ©cnica propuesta y dependencias.
- [DATA_MODEL.md](DATA_MODEL.md) â€” Esquema de datos previsto.
- [CANDIDATE_PROFILE.md](CANDIDATE_PROFILE.md) â€” Perfil de candidato (B-03, FR-002): endpoints, decisiones, esquema fÃ­sico y criterios de aceptaciÃ³n con sus pruebas.

Registro de decisiones de arquitectura (ADRs). Las decisiones de producto y proceso no van aquÃ­: estÃ¡n en [DECISION_LOG.md](DECISION_LOG.md).

- [decisions/ADR-0002-stack-inicial.md](decisions/ADR-0002-stack-inicial.md) â€” Stack inicial.
- [decisions/ADR-0003-source-of-truth-vectors.md](decisions/ADR-0003-source-of-truth-vectors.md) â€” Fuente de verdad de vectores (reconstrucciÃ³n desde datos minimizados).
- [decisions/ADR-0004-jobs-async.md](decisions/ADR-0004-jobs-async.md) â€” Procesamiento asÃ­ncrono en segundo plano.
- [decisions/ADR-0005-matching-explicabilidad.md](decisions/ADR-0005-matching-explicabilidad.md) â€” Explicabilidad y lÃ­mites del score de matching.
- [decisions/ADR-0006-agent-harness.md](decisions/ADR-0006-agent-harness.md) â€” Harness de agentes y lÃ­mites de autonomy.

## 4. EvaluaciÃ³n y gobernanza de IA

- [MATCHING_EVALUATION.md](MATCHING_EVALUATION.md) â€” 4 capas (recuperaciÃ³n semÃ¡ntica / ranking / explicaciones / evaluaciÃ³n); baseline sin entrenar (Fase A); ranking aprendido solo con datos etiquetados (Fase B); latencia separada; la mÃ©trica 60 % no es probabilidad de contrataciÃ³n.
- [AI_GOVERNANCE.md](AI_GOVERNANCE.md) â€” Gobernanza de IA, privacidad, GDPR, supervisiÃ³n humana, registro de decisiones y auditorÃ­a de sesgos.
- [SECURITY_PRIVACY.md](SECURITY_PRIVACY.md) â€” Seguridad y privacidad (autenticaciÃ³n, autorizaciÃ³n, datos sintÃ©ticos, sin PII en logs).
- [SECURITY.md](../SECURITY.md) â€” PolÃ­tica de reporte de vulnerabilidades.
- [APPLY_COPILOT_SPEC.md](APPLY_COPILOT_SPEC.md) â€” EspecificaciÃ³n del Apply Copilot (sugerencia/rellenado; nunca auto-envÃ­o).
- [OBSERVABILITY_RUNBOOK.md](OBSERVABILITY_RUNBOOK.md) â€” Runbook de observabilidad, health checks y registro de auditorÃ­a.

## 5. Equipo, proceso y gobierno

- [PROJECT_CHARTER.md](PROJECT_CHARTER.md) â€” Identidad, roles, principios, criterios de Ã©xito, MVP, fuera de alcance, restricciones y supuestos.
- [RACI.md](RACI.md) â€” Matriz RACI inicial (equipo tÃ©cnico propuesto, aÃºn por validar).
- [TEAM_WORKING_AGREEMENT.md](TEAM_WORKING_AGREEMENT.md) â€” Roles (PO/SM), reparto inicial, cadencia sugerida y acuerdos de trabajo con agentes.
- [ROADMAP_6_WEEKS.md](ROADMAP_6_WEEKS.md) â€” Cronograma 2 nov.â€“11 dic. 2026 con gating; salidas por semana.
- [QUALITY_GATES.md](QUALITY_GATES.md) â€” Checks de pull request y objetivo de merge.
- [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) â€” Criterios de terminaciÃ³n (`VERIFIED` solo con evidencia de test o demo reproducible).
- [PRODUCT_NAME_DECISION.md](PRODUCT_NAME_DECISION.md) â€” DecisiÃ³n pendiente del nombre pÃºblico (`PENDING_PO_DECISION`); `SkillMatch` sigue siendo codename provisional.
- **Propuesta Integral Bilateral MVP v5.0** â€” documento rector de alcance y ejecuciÃ³n (externo al repositorio, disponible en el canal del equipo). Origen de las decisiones `D-01`â€¦`D-12`, del backlog `US-01`â€¦`US-18`, del equipo/RACI, de la metodologÃ­a y de la demo.
- [DECISION_LOG.md](DECISION_LOG.md) â€” Decisiones de producto y proceso (`D-01`â€¦`D-12`) con estado, responsable, evidencia y fecha de revisiÃ³n.
- [PRODUCT_BACKLOG.md](PRODUCT_BACKLOG.md) â€” Snapshot del backlog de producto de la v5.0 (`US-01`â€¦`US-18`, MoSCoW) y Definition of Ready; el tracker vivo estÃ¡ en GitHub Issues/Projects.
- [NARRATIVE_V0.md](NARRATIVE_V0.md) â€” Narrativa v0 (problema, propuesta de valor y lÃ­mites honestos para sesiÃ³n transversal, `[R-03]`).
- [SPRINT_PLANNING_B.md](SPRINT_PLANNING_B.md) — Acta de planificación del Sprint B / Hito M2 ([G-04], issue #42).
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


## 6. OperaciÃ³n y desarrollo

- [CONTRIBUTING.md](CONTRIBUTING.md) â€” CÃ³mo contribuir (alcance, commits, revisiones).
- [LOCAL_DEVELOPMENT.md](LOCAL_DEVELOPMENT.md) â€” Entorno local reproducible.
- [HARNESS_AND_AGENT_WORKFLOW.md](HARNESS_AND_AGENT_WORKFLOW.md) â€” Flujo de trabajo con agentes y reglas de coordinaciÃ³n.
- [LEGACY_AUDIT_RUNBOOK.md](LEGACY_AUDIT_RUNBOOK.md) â€” Procedimiento reproducible de auditorÃ­a.
- [REFERENCES.md](REFERENCES.md) â€” Referencias externas y fuentes normativas citadas.
- [AUDIT_FIRST_PROMPT.md](../AUDIT_FIRST_PROMPT.md) â€” Prompt de arranque de la auditorÃ­a (fase 0).
- [CLAUDE.md](../CLAUDE.md) â€” Adaptador de instrucciones para Claude Code.
- [.claude/](../.claude/) â€” Mismas habilidades para Claude Code.
- [.cursor/](../.cursor/) â€” Reglas de editor para Cursor.
- [.github/](../.github/) â€” Plantillas de issue y PR, instrucciones para Copilot y workflows de CI.
- [../.github/workflows/ci.yml](../.github/workflows/ci.yml) â€” CI mÃ­nimo (enlaces de documentaciÃ³n, escaneo heurÃ­stico de secretos, lint/tests cuando exista `backend/` o `frontend/`).
- [../scripts/](../scripts/) â€” Scripts de apoyo: `legacy_inventory.sh` y `check_foundation.sh`.
- [../.env.example](../.env.example) â€” Plantilla de variables de entorno (solo valores de desarrollo; nunca secretos reales).

## 7. Estado del repositorio (verificado 24/11/2026)

- **Estado del proyecto**: implementaciÃ³n de producto en curso. El repositorio contiene `backend/` y `frontend/`.
- **Backend**: Python, FastAPI y SQLAlchemy; incluye autenticaciÃ³n/autorizaciÃ³n B-02 y endpoints de observabilidad P-05. La rama de trabajo actual desarrolla B-03 (perfil de candidato).
- **Frontend**: existe `frontend/package.json`; su estado funcional y nivel de integraciÃ³n deben verificarse por separado.
- **Rama local de trabajo**: `feat/candidate-crud`.
- **Ãšltimo commit de HEAD**: `b10c15f` â€” `merge: integrate B-02 authentication into P-05 observability`.
- **Alcance en curso**: B-03 â€” CRUD del perfil de candidato, skills declaradas, preferencias y visibilidad (issue #30).
- **Estado de B-03**: cambios implementados y validados localmente; todavÃ­a sin commit ni push. Los archivos modificados y nuevos permanecen en el Ã¡rbol de trabajo.
- **Calidad del backend B-03**: Ãºltima validaciÃ³n local con 484 tests superados, cobertura de ramas del 97,98 %, Ruff y mypy sin errores.
- **MigraciÃ³n B-03**: definida en Alembic, pero todavÃ­a no ejecutada.
- **CI y despliegue**: su estado operativo debe comprobarse en GitHub Actions y en el entorno de despliegue; la existencia de los archivos de configuraciÃ³n no demuestra por sÃ­ sola que estÃ©n funcionando.
- **Documento rector**: Propuesta Integral Bilateral MVP v5.0, disponible en el canal del equipo y no versionada en el repositorio.
- **Fuente de verdad del alcance**: requisitos, matriz de trazabilidad, backlog y decisiones documentadas, junto con el documento rector. El estado de ejecuciÃ³n debe contrastarse con GitHub Issues/Projects.
- **Nota**: este Ã­ndice refleja el estado verificado en la fecha indicada; debe actualizarse cuando se integren nuevas funcionalidades o cambie el estado de las ramas.
