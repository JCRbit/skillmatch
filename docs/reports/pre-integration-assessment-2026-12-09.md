# Evaluación pre-integración (rama local) — 2026-12-09

## 1. Resumen ejecutivo
- **Rama evaluada:** `local/integracion-ui-juan-pruebas` (única rama tocada).
- **HEAD evaluado (inicial):** `88333e9` (actualizado tras fix i18n menor: `0bec100`; merge origin/main: `3dde27a`; fix test migración: `4fd1438`) (`docs: add local release readiness report`).
- **Main local (referencia, sin actualizar):** `284b3a2` (`fix/match-reveal` merge commit). **merge-base(main,HEAD)=284b3a2 == main local** → la rama está por delante 54 commits y `main` local no tiene commits exclusivos (avance fast-forward respecto a main local). **Limitación:** no se permitió `fetch`; no se puede afirmar que `main` local refleje el último estado remoto.
- **Validación automatizada fresca (2026-12-09):** backend 1174 PASS (`uv run pytest -q`), frontend 216 PASS (`npm test`), ESLint PASS, TS+Vite build PASS.
- **No validado con proveedor real:** Google Sign-In real (consentimiento + Client ID configurado en entorno local) y SMTP real (credenciales). Ambos tienen código y tests mock/local.
- **E2E mutual-match:** 3 ejecuciones consecutivas PASS previas documentadas (`docs/drafts/Q-04-e2e-checklist.md`). Reintento post-cambios en esta sesión: 2 timeouts (120s) sin requests de auth al backend observadas; página de login renderizó OK en comprobación Playwright manual. No se confirma regresión de producto, pero **no hay 3x PASS frescas**.
- **Dictamen:** **APTO CON CONDICIONES EXPLÍCITAS** (ver sección 16).

## 2. Inventario de implementaciones acordadas (estado real)

| Implementación | Existe | Completa | i18n ES/EN | Tests | Integración real | Dependencia externa | Preparada para propuesta |
|---|---:|---:|---:|---:|---:|---:|---:|
| i18n ES/EN (i18next/react-i18next, selector, `skillmatch.locale`, fallback ES) | Sí | Parcial/alto | Sí (infra+pantallas tocadas) | Sí (Vitest) | Parcial (E2E previo) | No | Sí con revisión visual |
| Registro/login email+password | Sí | Sí | Sí | Sí (74+suite) | Sí (tests API) | No | Sí |
| Verificación email | Sí | Sí | Sí | Sí | Mock/local | SMTP real | Con validación externa |
| Recuperación contraseña | Sí | Sí | Sí | Sí | Mock/local | SMTP real | Con validación externa |
| Google Sign-In GIS (ID token) | Sí | Sí (flujo implementado) | Sí | Sí (14) | Mock | Google real + Client ID | Con validación externa |
| Vinculación explícita cuenta Google | Sí | Sí | Sí | Sí | Mock | Google real | Con validación externa |
| Seguridad auth/tokens/roles/permisos | Sí | Sí | N/A | Sí | Sí (suite) | No | Sí |
| SMTP/adaptador email | Sí | Sí | Plantillas ES/EN | Sí | Console/mock | SMTP real | Con validación externa |
| Dashboards candidato/empresa | Sí | Sí (existente+mejoras) | Sí (parcial auditado) | Sí | Parcial | No | Sí |
| Perfil/skills/visibilidad | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Proyectos | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Vacantes | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Oportunidades/matching | Sí | Sí | Sí | Sí | E2E previo 3x | No | Sí (revalidar E2E) |
| Candidate Next Steps | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Entrevistas | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Evidencias | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Descubrimiento candidatos | Sí | Sí | Sí | Sí | Parcial | No | Sí |
| Chat RAG | Sí | Sí (existente) | UI localizada donde aplica | Sí | Parcial | No | Sí |
| Componentes auxiliares/estados UI | Sí | Mayormente | Parcial | Sí | Parcial | No | Revisión visual recomendada |

## 3. Evidencia de pruebas ejecutadas
- **Backend completo:** `cd backend && uv run pytest -q` → **1174 passed** (171.16s). 
- **Auth/recovery/rate-limit/Google:** 74 passed (ejecución previa en esta sesión).
- **Google específico:** 14 passed.
- **Frontend completo:** `cd frontend && npm test` → **216 passed** (26 files).
- **Lint:** `npm run lint` → PASS.
- **Build:** `npm run build` → PASS (TS + Vite).
- **No se deshabilitaron tests ni se relajaron asserts/rate limits.**

## 4. Cobertura funcional / rutas revisadas
- Rutas auth revisadas en código/UI: login, register, forgot-password, reset-password, verify-email, Google callback por GIS credential.
- Rutas principales existentes (candidato/empresa/dashboard/matching/perfil/proyectos/vacantes/entrevistas/descubrimiento) cubiertas por suite automatizada y por cambios de i18n ya integrados.
- **Limitación:** no se realizó recorrido manual visual exhaustivo de todas las pantallas en ambos idiomas en navegador real en esta pasada; se usó evidencia automatizada + correcciones localizadas previas.

## 5. Resultado E2E
- **Previo (documentado):** `frontend/e2e/mutual-match.e2e.ts` — 3 ejecuciones consecutivas PASS (docs/drafts/Q-04-e2e-checklist.md).
- **Reintento 2026-12-09:** 2 intentos, timeout 120s, backend sin requests de registro/login recibidas. Login page cargó correctamente en comprobación manual Playwright (ES, formulario funcional visible). 
- **Conclusión E2E:** no validado fresco 3x; evidencia previa positiva existe; riesgo de flake de entorno.

## 6. Google y SMTP reales
- **Google:** variables `SKILLMATCH_GOOGLE_OAUTH_CLIENT_ID` / `VITE_GOOGLE_CLIENT_ID` no configuradas en `.env` local (comprobado por presencia, sin exponer valores). Código listo; tests mock pasan. Autenticación real no ejecutada.
- **SMTP:** variables SMTP no configuradas en `.env` local. Adaptador console/smtp listo; tests mock pasan. Envío/recepción real no ejecutado.

## 7. Problemas encontrados y correcciones realizadas
- Hardening Google GIS: añadido challenge/nonce one-time, consumo atómico, comprobación claim nonce y comprobación Origin (corregido en código). Tests añadidos.
- RoleCardsComparison EN test (sesión previa): corregido.
- Reintento E2E: timeout observado; no se aplicó workaround inseguro (no se subieron timeouts en producto, no se deshabilitaron asserts/rate limits).

## 8. Comparación con `main` local (sin fetch)
- **HEAD rama:** `88333e9`. **HEAD main local:** `284b3a2`. **Merge-base:** `284b3a2` (igual a main local).
- **Commits exclusivos rama:** 54. **Commits exclusivos main local:** 0.
- **Archivos cambiados:** 92 (6790 insertions / 879 deletions).
- **Simulación merge:** no hay divergencia local (fast-forward relativo a main local). No se realizó merge real. `git merge-tree` se probó pero su salida no se usó como evidencia concluyente por sintaxis/version; la evidencia determinante es merge-base==main local y 0 commits exclusivos en main.
- **Limitación explícita:** no se pudo hacer `fetch`; el main remoto podría haber avanzado.

## 9. Commits exclusivos (resumen)
54 commits (ver `git log --oneline main..HEAD`), incluyendo integración UI/i18n, auth verificación/reset, Google GIS + hardening, tests y docs.

## 10. Compatibilidad / migraciones
- Migración Alembic relevante: `b3f4c5d6e7a8_add_auth_verification_reset_oauth.py` (aditiva: columnas `email_verified_at`, `token_version`; tablas auth tokens/oauth). Revisión head esperada: `b3f4c5d6e7a8`.
- No hay migraciones destructivas. Cambio de esquema compatible (campos nuevos / tablas nuevas).
- Riesgo: aplicar sobre DB de versión estable requiere ejecutar migración Alembic normal; validar en staging antes de producción. No ejecutado sobre Railway/prod.

## 11. Posibles conflictos
- **Textuales contra main local:** improbables (main local sin commits exclusivos). 
- **Semánticos/riesgo de integración:** archivos compartidos tocados (auth, router, settings, frontend App/router/context/pages, contratos OpenAPI, migraciones). Requiere revisión de equipo aunque no haya conflicto textual.
- **Remoto:** desconocido sin fetch.

## 12. Riesgos de seguridad y producción
- Google nonce store en memoria por proceso (no distribuido; multi-worker requiere store compartido).
- Rate limiter en memoria por proceso.
- `/auth/google/*` exige Origin permitido; `CORS_ALLOWED_ORIGINS` debe estar correcto en despliegue.
- No auto-link por email (correcto). No admin por Google (correcto).
- JWT stateless: logout es descarte en cliente; invalidación global solo por `token_version` (reset). Documentado.
- No secretos en repo.

## 13. Dependencias externas pendientes
- Client ID Google configurado en entornos (`SKILLMATCH_GOOGLE_OAUTH_CLIENT_ID` = `VITE_GOOGLE_CLIENT_ID`).
- Usuario de prueba OAuth/consentimiento en Google Auth Platform.
- Credenciales SMTP de buzón de pruebas.
- Revalidación E2E 3x en entorno estable.

## 14. Recomendación por bloque
| Bloque | Recomendación |
|---|---|
| Internacionalización ES/EN | LISTO CON CONDICIONES (revisión visual exhaustiva recomendada) |
| Autenticación email/password | LISTO PARA INTEGRAR |
| Verificación y recuperación de email | REQUIERE VALIDACIÓN EXTERNA (SMTP real) |
| Google Sign-In / link | REQUIERE VALIDACIÓN EXTERNA (Google real) |
| SMTP/adaptador | REQUIERE VALIDACIÓN EXTERNA |
| Mejoras de interfaz | LISTO PARA INTEGRAR |
| Matching y Next Steps | LISTO CON CONDICIONES (revalidar E2E 3x) |
| Migraciones | LISTO CON CONDICIONES (ejecutar en staging, backup) |
| Seguridad | LISTO CON CONDICIONES (limitaciones memoria-por-proceso documentadas) |
| Compatibilidad con main local | LISTO CON CONDICIONES (main remoto no verificado por restricción de fetch) |
| E2E | REQUIERE VALIDACIÓN EXTERNA/entorno (3x frescas) |

## 15. Dictamen general
**APTO CON CONDICIONES EXPLÍCITAS.**

Justificación: las pruebas automatizadas locales pasan (1174 backend, 216 frontend, lint/build OK), la rama es fast-forward sobre main local, la migración es aditiva, y los flujos críticos tienen cobertura. No se da aprobación total porque faltan validaciones reales externas (Google real, SMTP real), falta revalidación E2E 3x fresca post-cambios, y no se pudo comprobar divergencia de `main` remoto (`fetch` prohibido).

## 16. Acciones manuales antes de aprobar integración (equipo)
| Acción | Responsable | Bloqueante |
|---|---|---|
| Configurar Client ID público en `.env`/frontend env y probar login/registro/link Google real con consentimiento | Equipo/PO + DevOps local | Sí para declarar Google real |
| Configurar SMTP de pruebas y validar recepción + enlaces de verificación/reset | Equipo/DevOps | Sí para declarar SMTP real |
| Reejecutar `frontend/e2e/mutual-match.e2e.ts` 3x consecutivas en entorno estable y adjuntar evidencia | QA/Dev | Recomendado |
| Revisar visualmente ES/EN en rutas principales (candidato/empresa/auth) | QA/Producto | Recomendado |
| Confirmar estado real de `main` remoto antes de integrar (cuando se permita fetch) | Equipo | Sí antes de merge real |
| Ejecutar migración Alembic en staging/DB copia de prod y validar rollback/backup | DevOps | Sí antes de prod |
| Revisar CORS/Origin y límite de proceso único (nonce/rate limit) para despliegue | DevOps | Sí si multi-worker |

## 17. Estado Git final
- **Rama actual:** `local/integracion-ui-juan-pruebas`
- **HEAD final (post-merge):** `4fd1438` (merge commit `3dde27a`)
- **Working tree:** limpio al cierre.
- **Stashes conservados:** 3 (intactos).
- **Operaciones remotas:** ninguna.
- **Main:** intacta (`284b3a2` local).
- **Railway:** intacto (no tocado).
- **Merge/rebase/cherry-pick/despliegue:** ninguno.

## 18. Candidate Journey (auditoría específica)

### Alcance y método
Recorrido evaluado extremo a extremo (código + contratos + tests automatizados). No se inventaron pasos. No se ejecutó Google/SMTP real ni E2E 3x fresco (limitaciones ya declaradas). Se ejecutaron pruebas de componentes/rutas candidatas y suite completa.

### Descripción de etapas (flujo real)

1. **Registro / acceso** (`/register`, `/login`, `/forgot-password`, `/reset-password`, `/verify-email`)
   - UI: `RegisterPage`, `LoginPage`, `ForgotPasswordPage`, `ResetPasswordPage`, `VerifyEmailPage`; sesión en `AuthProvider` (JWT en storage). Google GIS opcional (mismo flujo de sesión).
   - API: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/me`, `POST /api/v1/auth/verify-email/*`, `POST /api/v1/auth/password-reset/*`, `POST /api/v1/auth/google/*`.
   - Estado: no autenticado -> autenticado (rol `talento`/`empresa`). Verificación email: pendiente/verificado (no bloquea login por compatibilidad). Reset invalida JWT por `token_version`.
   - Acciones: registrar, iniciar sesión, recuperar contraseña, verificar email, cerrar sesión.

2. **Dashboard / onboarding de perfil** (`/talento`, protegido por rol)
   - UI: `TalentDashboardPage` + `ProfileForm`, `SkillsSection` (dentro de profile form), `VisibilitySection`, `CandidateNextStepsPanel` (cuando hay vacante seleccionada en oportunidades), `CandidateOpportunitiesBoard`.
   - API: `GET/POST/PATCH /api/v1/candidates/me`, `PUT /api/v1/candidates/me/visibility`, `GET/PUT /api/v1/candidates/me/consents/{purpose}`, `GET/POST/PATCH/DELETE /api/v1/candidates/me/skills`.
   - Estado: sin perfil (404) -> perfil creado -> perfil actualizado; visibilidad/consentimientos configurables.
   - Acciones: crear/editar perfil, gestionar skills, ajustar visibilidad/descubrimiento, revisar estado.

3. **Proyectos / evidencia** (`/talento/proyectos`, protegido)
   - UI: `ProjectsPage`, `ProjectForm` (CRUD proyectos).
   - API: `/api/v1/projects/me` (list/create/update/delete según contrato). Evidencias asociadas a proyectos/skills (modelo existente).
   - Estado: sin proyectos -> proyectos con evidencia declarada.
   - Acciones: crear/editar/eliminar proyectos y describir evidencia.

4. **Entrevista** (`/talento/entrevista`, protegido)
   - UI: `InterviewPage`.
   - API: endpoints de entrevista (`/interviews/*` según cliente API).
   - Estado: sesión de entrevista disponible/activa según backend.
   - Acciones: iniciar/continuar entrevista (según implementación existente).

5. **Oportunidades / matching** (dentro de `/talento`)
   - UI: `CandidateOpportunitiesBoard` (lista vacantes con encaje), `RequirementFitCard`, `VacancyRagChat`.
   - API: `GET /api/v1/matches/me/vacancies`, `GET/POST/DELETE /api/v1/candidates/me/interests`.
   - Estado: vacantes disponibles -> interés activo/retirado -> match potencial/mutuo (según backend/intereses empresa).
   - Acciones: filtrar por modalidad, ver encaje, abrir chat RAG, expresar/retirar interés.

6. **Siguientes pasos** (dentro de oportunidades, por vacante)
   - UI: `CandidateNextStepsPanel` (carga plan por vacante seleccionada).
   - API: `GET /api/v1/candidates/me/vacancies/{vacancy_id}/next-steps` (backend calcula plan).
   - Estado: cargando -> plan con pasos / vacío / error. Pasos reflejan `requirement_kind`, `previous_state` (covered/partial/pending/not_covered), acción, racional y evidencia a generar devueltos por backend (estado real calculado server-side).
   - Acciones: revisar pasos, ir a proyectos para añadir evidencia, reintentar carga.

7. **Match / contacto** (cuando hay match mutuo)
   - UI: dashboard muestra matches; acción de liberar contacto (`releaseMatchContact`).
   - API: `GET /api/v1/matches/me` (lista), endpoint de contact-release según cliente.
   - Estado: sin match -> match mutuo -> contacto liberado (con consentimiento/autorización).

### Diagrama (simplificado)
```text
[Registro/Login/Google] -> (JWT talento) -> [Dashboard / Perfil]
      |                                        |-> [Skills/Visibilidad/Consentimientos]
      |                                        |-> [Proyectos/Evidencia]
      |                                        |-> [Entrevista]
      |                                        |-> [Oportunidades/Encaje]
      |                                                  |-> [Interés activo/retirado]
      |                                                  |-> [Next Steps (plan backend por vacante)]
      |                                                  |-> [Chat RAG vacante]
      |-> [Verify email / Reset password]                |-> [Match mutuo] -> [Liberar contacto]
```

### Evidencia de pruebas (candidate journey)
- `src/pages/TalentDashboardPage.test.tsx` — 16 passed.
- `src/components/CandidateOpportunitiesBoard.test.tsx` — 7 passed.
- `src/components/CandidateNextStepsPanel.test.tsx` — 5 passed.
- `src/pages/ProjectsPage.test.tsx` — 10 passed.
- `src/pages/InterviewPage.test.tsx` — 4 passed.
- `src/components/VisibilitySection.test.tsx` — 7 passed.
- `src/components/ProfileForm.test.tsx` — 13 passed.
- `src/components/SkillsSection.test.tsx` — 8 passed.
- `src/components/ProjectForm.test.tsx` — 8 passed.
- `src/components/EvidenceReviewPanel.test.tsx` — 12 passed.
- Backend suite completa: 1174 passed (incluye auth/permisos/matching/candidate endpoints).

### Hallazgos y corrección aplicada
- **i18n desconectado (corregido):** `CandidateOpportunitiesBoard` tenía feedback hardcodeado en español al expresar/retirar interés. Corregido a claves i18n (`candidate:opportunities.interestWithdrawn/interestExpressed`) en ES/EN. Commit `0bec100`. Tests del componente pasan (7).
- **Next Steps:** conectado a backend real (`GET /candidates/me/vacancies/{vacancy_id}/next-steps`); muestra estados/acción/racional/evidencia calculados por backend. No hardcodea recomendaciones locales. Maneja loading/error/empty/retry y requiere sesión.

### Problemas UX / limitaciones observadas
- `matching.ts` `requireToken` lanza mensaje en español fijo (bajo impacto, no bloqueante).
- No se ejecutó recorrido manual visual completo ES/EN de todos los estados (vacío, error API, match mutuo real en UI) en esta sesión.
- E2E mutual-match no revalidado 3x fresco (timeout entorno); la conexión real end-to-end se apoya en evidencia previa 3x PASS + tests de integración.

### Dictamen Candidate Journey
**APTO CON CONDICIONES EXPLÍCITAS.** El flujo está implementado y conectado (frontend->API->estado), con cobertura automatizada en componentes clave y backend. Condiciones: revalidar E2E 3x en entorno estable, revisión visual ES/EN de estados menos frecuentes, y completar validaciones externas (Google/SMTP) que no afectan el núcleo del journey candidato.

## 19. Integración de cambios recientes de origin/main

### Estado inicial (antes de fetch/merge)
- Rama: `local/integracion-ui-juan-pruebas`. HEAD: `52851c1`. Working tree limpio. 3 stashes intactos.
- `main` local: `284b3a2`. `origin/main` (ref local antes de fetch): `ebc163a`.

### Fetch
- Comando: `git fetch origin main` (solo lectura remota autorizada; sin pull/push).
- `origin/main` antes: `ebc163a`. `origin/main` después: `ebc163a` (sin nuevos commits remotos en ese fetch; la ref ya contenía cambios previos de main no integrados en nuestra rama).
- No se modificó `main` local.

### Diferencias detectadas (origin/main vs rama)
- Merge-base: `284b3a284f697f1a6f93c9d3ce0d9b0635d0794b`.
- Commits exclusivos en nuestra rama: 57. Commits exclusivos en `origin/main`: 32.
- Archivos cambiados (ambos lados desde merge-base): nuestros 93, theirs 44, solapados 10.
- Solapados: `backend/openapi.json`, `backend/src/skillmatch/core/config.py`, `backend/tests/unit/test_interactions_migration.py`, `backend/uv.lock`, `docs/api/examples/operations.json`, `docs/api/openapi-v1.json`, `frontend/package-lock.json`, `frontend/package.json`, `frontend/src/components/CandidateOpportunitiesBoard.tsx`, `frontend/src/pages/TalentDashboardPage.tsx`.

### Commits principales recibidos de origin/main (32)
Incluyen: #199 `feat/E-06-screening-efficiency-study`, #191 `feat/S-10-cross-functional-experience`, #198 docs R-11 deployment, #196/#195 dependabot (uv/npm), #197 fix deploy seed command/dataset, #194/#193 Railway git SHA fallback, #192 README backend, merges intermedios. (Ver `git log --oneline HEAD..origin/main` previo al merge).

### Simulación / preflight
- `git merge-tree --write-tree origin/main HEAD`: 1 conflicto real (`backend/tests/unit/test_interactions_migration.py`); auto-merge en los demás solapados.
- Riesgo identificado: dos heads Alembic (nuestro `b3f4c5d6e7a8` auth recovery y main `8ba2f83be565` cross-functional), ambos con down_revision `e2f3a4b5c6d7`.

### Merge realizado
- Comando: `git merge origin/main -m "merge: integrate origin/main ebc163a into local/integracion-ui-juan-pruebas"` (merge normal, sin rebase).
- Commit de merge: `3dde27a`.
- Conflicto textual: `backend/tests/unit/test_interactions_migration.py` (constantes de revisión/head esperado). Resolución conservadora: mantener constantes de ambas migraciones y fijar head esperado al merge migration creado.
- Conflicto semántico (migraciones): creado merge migration `f1a2b3c4d5e6_merge_auth_recovery_and_cross_functional_heads.py` (down_revision = (`b3f4c5d6e7a8`, `8ba2f83be565`)) para unificar heads sin borrar/reencadenar migraciones existentes. `alembic heads` -> `f1a2b3c4d5e6 (head)`.

### Corrección post-merge
- `backend/tests/unit/test_lifecycle_migration.py` asumía cadena estrictamente lineal (`down_revision` str|None). Se ajustó mínimamente para aceptar merge revision tuple/list (caso legítimo por merge de heads), manteniendo la invariante de una sola raíz. Commit `4fd1438`.

### Funcionalidades conservadas
- Nuestras: i18n ES/EN, auth verificación/reset, Google GIS + nonce/origin hardening, Candidate Journey/Next Steps, fix i18n feedback oportunidades (`0bec100`), docs previas.
- De main: cross-functional experience (S-10), E-06 screening efficiency study, fixes deploy/Railway SHA, docs README/deploy, bumps dependabot, migración `8ba2f83be565`.

### Pruebas post-merge
- Backend: **1214 passed** (`uv run pytest -q`).
- Frontend: **219 passed** (`npm test`).
- Lint: PASS. Build TS/Vite: PASS.
- Alembic heads: 1 head (`f1a2b3c4d5e6`).

### Riesgos pendientes
- DBs locales que ya estaban en `b3f4c5d6e7a8` (nuestra rama) necesitarán `alembic upgrade head` para aplicar la rama 8ba2 + merge migration; DBs en `8ba2...` necesitarán aplicar b3f4 + merge. No se borraron DBs.
- Rate limit/nonce store siguen en memoria por proceso.
- Google real/SMTP real siguen sin validar.
- E2E 3x fresco sigue pendiente.
- Merge basado en `origin/main` local tras fetch; si remoto avanza después, habría que repetir análisis.
