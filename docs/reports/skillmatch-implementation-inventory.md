# SkillMatch — Inventario de implementaciones (rama local)

> **Rama:** `local/integracion-ui-juan-pruebas`  
> **HEAD de referencia:** `d7c5df1` (post-merge `origin/main` `ebc163a`)  
> **Alcance:** inventario técnico/funcional de lo desarrollado en esta rama. No implica publicación, PR ni despliegue.  
> **Evidencia:** tests automatizados locales + inspección de código. Google/SMTP reales pendientes de credenciales.

## A. Resumen general
La rama integra mejoras de experiencia candidato/empresa, internacionalización ES/EN, cierre de autenticación (verificación email, reset contraseña, rate limiting), Google Sign-In (GIS ID token) con hardening, y sincronización con cambios recientes de `main` (S-10 cross-functional, E-06, fixes deploy/docs). El objetivo es mantener la arquitectura existente (FastAPI modular + React/Vite + PostgreSQL) y mejorar flujos reales sin reescrituras.

## B. Internacionalización (i18n)
- **Arquitectura:** `i18next` + `react-i18next` (`frontend/src/i18n.ts`), recursos por dominio en `frontend/src/i18n/locales/{es,en}/*.json`.
- **Idiomas:** español (fallback) e inglés.
- **Selector:** `LanguageSwitcher` en cabecera (`skillmatch.locale`, persistencia localStorage).
- **Detección/fallback:** idioma inicial por preferencia guardada/navegador con fallback `es`.
- **Cobertura:** pantallas auth (login/register/forgot/reset/verify), dashboards, perfil/skills/visibilidad/proyectos, oportunidades/matching, next steps, entrevistas/evidencias, descubrimiento empresa, mensajes de UI comunes.
- **Limitación:** contenido dinámico/usuario/IA/citas no se traduce (se conserva original). Revisión visual exhaustiva recomendada.

## C. Autenticación
- **Registro/login:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout` (descartar token cliente).
- **Verificación email:** `POST /api/v1/auth/verify-email/request`, `POST /api/v1/auth/verify-email/confirm` (token hash, caducidad, un solo uso).
- **Recuperación:** `POST /api/v1/auth/password-reset/request`, `POST /api/v1/auth/password-reset/confirm` (token hash, caducidad, un solo uso).
- **Seguridad:** JWT HS256 con `token_version`; reset incrementa `token_version` invalidando JWT previos. Respuestas genéricas para evitar enumeración. Rate limiting en endpoints sensibles (memoria por proceso). scrypt para contraseñas.
- **Frontend:** `LoginPage`, `RegisterPage`, `ForgotPasswordPage`, `ResetPasswordPage`, `VerifyEmailPage`, `AuthProvider`.

## D. Google Sign-In
- **Flujo:** GIS (ID token). Frontend obtiene challenge/nonce backend (`POST /api/v1/auth/google/challenge`), inicializa GIS con `nonce`, envía credential+nonce a `POST /api/v1/auth/google`.
- **Validación backend:** `google-auth` verifica firma/claves Google, `iss`, `aud`, `exp`, `email_verified`, `sub`; se valida claim `nonce` y se consume nonce one-time (TTL, atómico, memoria por proceso). Se comprueba `Origin` permitido.
- **Cuentas:** login/registro talento-empresa; no crea admin; no auto-link por email coincidente (409); vinculación explícita autenticada `POST /api/v1/auth/google/link`.
- **Config:** `SKILLMATCH_GOOGLE_OAUTH_CLIENT_ID` = `VITE_GOOGLE_CLIENT_ID` (mismo Client ID público). Sin client secret en este flujo.
- **Limitaciones:** validación real pendiente de Client ID/consentimiento. Nonce/rate limit en memoria por proceso.

## E. Candidate Journey
Registro/Login -> Onboarding/Perfil (`/talento`) -> Skills/Visibilidad/Consentimientos -> Proyectos (`/talento/proyectos`) -> Oportunidades/Encaje (board en dashboard) -> Interés (expresar/retirar) -> Matching -> Next Steps (plan por vacante) -> Entrevistas (`/talento/entrevista`) -> Evidencias.

- **Rutas:** `/register`, `/login`, `/forgot-password`, `/reset-password`, `/verify-email`, `/talento`, `/talento/proyectos`, `/talento/entrevista`.
- **Componentes clave:** `TalentDashboardPage`, `ProfileForm`, `SkillsSection`, `VisibilitySection`, `ProjectsPage`/`ProjectForm`, `CandidateOpportunitiesBoard`, `RequirementFitCard`, `VacancyRagChat`, `CandidateNextStepsPanel`, `InterviewPage`.
- **Endpoints:** auth/*, candidates/me, candidates/me/visibility, candidates/me/consents/*, candidates/me/skills, projects/me, matches/me/vacancies, candidates/me/interests, candidates/me/vacancies/{id}/next-steps, interviews/*, matches/contact release.
- **Next Steps:** calculados por backend (estado real por requisito/evidencia), no hardcodeados en frontend.

## F. Candidate Dashboard
- Perfil, skills, visibilidad, consentimiento, oportunidades con encaje, interés, estado matching, next steps por vacante, acceso a proyectos/entrevista.
- Valor: visibilidad de progreso real y acciones siguientes basadas en brechas/evidencia.

## G. Company Dashboard
- Perfil empresa, vacantes (crear/editar/publicar), descubrimiento candidatos, matching, intereses, autorización contacto.
- Componentes: `CompanyDashboardPage`, `VacancyForm`, `CompanyVacancyMatching`, `CompanyMatchStatusPanel`, `CompanyCandidateDiscovery`.

## H. Matching y Next Steps
- Matching por encaje por requisito (no score opaco de contratación). Next Steps: `GET /candidates/me/vacancies/{vacancy_id}/next-steps` devuelve plan con `previous_state`, acción, racional y evidencia a generar.

## I. Otros componentes
- Entrevistas (`InterviewPage`), evidencias (`EvidenceReviewPanel` y subcomponentes), chat RAG de vacante (`VacancyRagChat`), descubrimiento candidatos, comparativas rol (`RoleCardsComparison`).

## J. Backend y base de datos
- **Endpoints nuevos relevantes:** auth verify/reset/google challenge+login+link.
- **Modelos/tablas:** `email_verified_at`, `token_version` en users; `auth_email_verification_tokens`; `auth_password_reset_tokens`; `auth_oauth_accounts`; cross-functional (main) `8ba2f83be565`; merge migration `f1a2b3c4d5e6`.
- **Config:** `SKILLMATCH_GOOGLE_OAUTH_CLIENT_ID`, SMTP settings, CORS.
- **Dependencias:** `google-auth` (verificación ID token).

## K. Pruebas y configuración
- Backend: `cd backend && uv run pytest -q`
- Frontend: `cd frontend && npm test`
- Lint/build: `cd frontend && npm run lint && npm run build`
- E2E: `cd frontend && npx playwright test e2e/mutual-match.e2e.ts` (requiere stack local real).
- Migraciones: `cd backend && uv run alembic upgrade head`
- Env: copiar `.env.example` -> `.env` y `frontend/.env.example` -> `frontend/.env`.

## L. Limitaciones y preparación para producción
- Google real y SMTP real pendientes de credenciales/configuración externa.
- Nonce store y rate limit en memoria por proceso (requiere store compartido para multi-worker).
- E2E 3x fresco pendiente en entorno estable.
- No usar datos reales/PII; no publicar secretos.
