# Sprint Planning B — G-04

> **Estado:** Consolidado (cierre documental de planificación Sprint B)
> **Issue:** #42 · **Hito:** M2 (Demo v1 del flujo completo) · **Periodo del sprint:** 23–27 noviembre 2026 (cierre M2: 29 nov.)
> **Facilitador (SM):** Javi · **Product Owner (PO):** Vanessa · **Revisión cruzada:** Javi

## 1. Objetivo del Sprint B (Hito M2)

Construir y conectar el flujo bidireccional completo entre talento y empresa (**demo v1**), garantizando privacidad desde el diseño (consentimiento granular y proyección seudonimizada), explicabilidad verificable por requisito y evidencia sin dependencia obligatoria de IA generativa, y cierre de pendientes de arranque de `M1` necesarios para la integración end-to-end.

## 2. Capacidad y reparto de responsabilidad (alineado con RACI)

| Rol / Integrante | Foco principal en Sprint B (M2) |
|---|---|
| **Vanessa (PO)** | Priorización de alcance `M2`, validación funcional y ética/GDPR (`B-05`, `B-06`, `R-01`), integración UI de vacantes (`F-03`) y gobierno (`G-04`, `V-01`, `V-02`). |
| **Javi (SM)** | Facilitación de ceremonias, desbloqueo de dependencias, control de WIP de PRs, CI/flujo (`G-04`, `G-07`) y revisión cruzada. |
| **Juan Manuel** | Normalización y taxonomia/evidencias (`S-06`, `S-07`), motor de encaje y cobertura (`M-01`, `M-02`), datos sintéticos y evaluación. |
| **Isabela** | Journeys frontend de candidato/empresa (`F-04`..`F-09`), comparador de role cards (`F-05`) e integración con endpoints v1. |
| **Luis** | Endpoints FastAPI, modelos SQLAlchemy/Alembic, privacidad/consentimiento (`B-05`, `B-06`), match mutuo (`B-07`) y contratos OpenAPI. |

## 3. Backlog comprometido para Sprint B (M2)

| Código | Área | Entregable / Historia | Criterio de verificación (DoD) |
|---|---|---|---|
| **B-03 / B-04 / F-03** | Arrastre M1 -> M2 | Consolidación CRUD candidato, empresa/vacante (`POST /api/v1/jobs`) y formulario estructurado de empresa | Migraciones aplicadas, contratos OpenAPI sincronizados y tests unitarios/API/UI en verde. |
| **S-06 / S-07** | Skills & Evidencias | Alta manual de proyecto de candidato y revisión/validación de evidencias asociadas | Proyectos y evidencias persistidos con validación de esquema y cobertura de tests. |
| **F-04** | Frontend Talento | Vista/formulario de alta de proyectos y evidencias del candidato | Integrado en panel de talento y validado contra contrato backend. |
| **M-01 / M-02** | Matching | Motor de ficha de encaje por requisito (esencial/deseable) y API de matching con cobertura de evidencia | Score explicable desglosado por requisito y evidencia; latencia y determinismo verificados. |
| **F-05** | Frontend Talento | Comparador de 3 role cards con explicación de encaje y brechas | Renderizado con datos reales del endpoint de matching y sin textos inventados. |
| **B-05 / B-06** | Privacidad & Gobernanza | Consentimiento granular del candidato, proyección seudonimizada por *allowlist* y tests de no-filtración de PII | Prohibición estricta de fuga de datos identificativos antes del match mutuo (`test_candidate_projection`). |
| **B-07** | Backend Core | Expresión de interés idempotente, detección de match mutuo y liberación de contacto verificada en servidor | Solo se libera contacto cuando existe interés mutuo confirmado en base de datos. |
| **F-06..F-09** | Frontend Bilateral | Flujo UI de interés, match mutuo y visualización controlada de contacto | Probado end-to-end para roles `talento` y `empresa`. |
| **A-04 / R-05** | IA & Demo | Banco de preguntas y rúbrica estructurada de entrevista (`A-04`) y guion reproducible de demo v1 (`R-05`) | Documentados en `docs/` sin dependencias de red externas frágiles. |
| **G-04 / G-07 / V-02** | Gobernanza | Acta de Sprint Planning B (`G-04`), Retrospectiva Sprint B (`G-07`) y Sprint Review B (`V-02`) | PRs revisadas de forma cruzada y enlazadas en `docs/INDEX.md`. |

## 4. Riesgos, dependencias y regla de gating (29 nov.)

1. **Coordinación de contratos API (`B-*` <-> `F-*`):** Cualquier cambio en esquemas Pydantic (`extra="forbid"`) o rutas `/api/v1/*` debe reflejarse en `backend/openapi.json` y validarse con el owner de frontend antes de cerrar PR.
2. **Cuello de botella en revisiones cruzadas:** Priorizar primero PRs bloqueantes de esquema/migraciones y contratos API antes de abrir nuevas ramas en paralelo.
3. **Regla de gating al cierre de `M2` (29 nov.):** Conforme a `ROADMAP_6_WEEKS.md`, si falla algún flujo P0 de CRUD, seudonimización (`B-06`) o match mutuo (`B-07`), se recortan automáticamente tareas `SHOULD`/`COULD` (`S-09`, `S-10`, `E-03`, `A-07`) para blindar el *feature freeze* del 7 de diciembre (`D-10`).

## 5. Criterios de aceptación de `G-04` (#42)

- [x] Objetivo del Sprint B alineado con el hito `M2` de `ROADMAP_6_WEEKS.md`.
- [x] Entregables comprometidos desglosados por área con criterios de verificación (`DEFINITION_OF_DONE.md`).
- [x] Riesgos, dependencias y regla de gating documentados.
- [x] Documento enlazado en `docs/INDEX.md` y sometido a revisión cruzada de Javi.

_Nota: este documento sigue las reglas de privacidad del proyecto y no contiene datos personales ni secretos._
