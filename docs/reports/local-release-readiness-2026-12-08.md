# Informe de preparación local (release readiness) — 2026-12-08

## A. Resumen ejecutivo
- **Rama:** `local/integracion-ui-juan-pruebas` (única rama de trabajo usada).
- **HEAD final:** `878acb9` (`test(auth): cover google nonce expiry and token claim validation`).
- **Working tree:** limpio. **Stashes conservados:** 3 (`stash@{0}` fix/candidate-interest-ui WIP, `stash@{1}` main compose web backend mount, `stash@{2}` fix/q04-candidate-jobs-discovery WIP).
- **Estado general:** la rama contiene el trabajo de integración UI/i18n + auth (verificación email, reset contraseña, rate limiting) + Google GIS (ID token) con hardening de nonce/origin. Las suites automatizadas locales pasan. **No** se realizaron operaciones remotas, no se tocó `main`, no se tocó Railway.
- **Completado en esta ejecución:** endurecimiento Google GIS (challenge/nonce one-time + consumo atómico + verificación claim nonce + comprobación Origin), pruebas Google ampliadas (14), validación de suites (backend 1171 / frontend 216), comprobación de configuración local (sin exponer secretos), intento de re-ejecución E2E real, informe.
- **No verificado (externo):** login Google real con consentimiento (falta Client ID en `.env` local / acción de navegador), envío/recepción SMTP real (faltan credenciales SMTP).
- **Riesgos relevantes:** nonce store y rate limiter en memoria por proceso (no apto multi-worker sin store compartido); E2E mutual-match no revalidado 3x en esta sesión por timeout de entorno (evidencia previa 3x PASS existe).

## B. Inventario de funcionalidades
| Funcionalidad | Estado | Nota |
|---|---|---|
| Internacionalización ES/EN (infra i18next, selector, persistencia `skillmatch.locale`, fallback ES) | COMPLETADA Y PROBADA (parcial por alcance) | Infra preservada; RoleCardsComparison corregido (6 tests). No se declara auditoría exhaustiva de cada texto/estado de toda la app; contenido dinámico/usuario/IA no se traduce. |
| Registro/login email+contraseña (JWT+scrypt) | COMPLETADA Y PROBADA | Suite auth 74 PASS; backend completo 1171 PASS. |
| Verificación de email (token hash, caducidad, un solo uso, reenvío) | COMPLETADA Y PROBADA (mock/local) | Flujo y tests pasan; SMTP real pendiente. |
| Recuperación de contraseña (token hash, caducidad, un solo uso, invalidación JWT por `token_version`) | COMPLETADA Y PROBADA (mock/local) | Flujo y tests pasan; SMTP real pendiente. |
| Cierre de sesión | COMPLETADA Y PROBADA | Stateless: cliente descarta token; backend invalida por `token_version` en reset. No revocación server-side global fuera de ese mecanismo. |
| Protección rutas/roles/permisos | COMPLETADA Y PROBADA | Cobertura existente en suite backend (1171). |
| Google Sign-In GIS (ID token) + challenge/nonce + link explícito | COMPLETADA, PENDIENTE DE VALIDACIÓN EXTERNA | Código+tests mock OK; falta prueba real con Client ID configurado y consentimiento Google. |
| SMTP real (verificación/reset) | COMPLETADA, PENDIENTE DE VALIDACIÓN EXTERNA | Adaptador console/smtp implementado; sin credenciales locales configuradas; no se envió correo real. |
| Mejoras UI acordadas (Next Steps, dashboards, matching, discovery, etc.) | COMPLETADA Y PROBADA (regresión automatizada) | No se reescribieron; suites frontend/backend pasan. |
| Matching mutuo E2E real | COMPLETADA Y PROBADA (evidencia previa) / REQUIERE REVALIDACIÓN | 3x PASS previas documentadas en `docs/drafts/Q-04-e2e-checklist.md`. Reintento esta sesión: 2 timeouts (entorno), sin requests al backend. |

## C. Pruebas (ejecutadas)
| Comando | Tipo | Resultado |
|---|---|---:|
| `uv run pytest tests/api/test_google_auth.py -q` | Integración API (mock Google verifier, SQLite fixture) | 14 passed |
| `uv run pytest tests/api/test_auth_endpoints.py tests/api/test_auth_recovery.py tests/api/test_rate_limiting.py tests/api/test_google_auth.py -q` | Integración API (mock/local) | 74 passed |
| `uv run pytest -q` | Suite backend completa | 1171 passed |
| `npm test` | Frontend unit/component (Vitest/jsdom) | 216 passed (26 files) |
| `npm run lint` | ESLint | PASS |
| `npm run build` | TypeScript + Vite build | PASS |
| `npx playwright test e2e/mutual-match.e2e.ts --timeout=120000` (stack local: `skillmatch_e2e`, backend 8002, frontend 5173) | E2E real full-stack (intento) | 1 failed (timeout 120s), 2 intentos; sin requests de auth al backend observadas. No cuenta como PASS. |

Diferencias: **unit/component** = Vitest/jsdom; **integración API** = FastAPI TestClient + DB fixture/mocks; **E2E real** = navegador + frontend real + backend real + PostgreSQL real; **proveedor real** = Google/SMTP reales (no ejecutados).

## D. Cambios realizados (esta ejecución)
- `backend/src/skillmatch/api/auth.py` — challenge nonce, comprobación Origin, consumo atómico nonce, validación nonce en Google auth/link.
- `backend/src/skillmatch/modules/identity/google.py` — `GoogleNonceStore` (TTL, one-time, lock), verificación claim nonce.
- `backend/src/skillmatch/modules/identity/schemas.py` — `nonce` requerido en requests Google, `GoogleChallengeResponse`.
- `backend/src/skillmatch/api/observability.py` — rate limit para `/auth/google/challenge`.
- `backend/tests/api/test_google_auth.py` — 14 tests (incluye nonce expirado/faltante/replay/origin/claims).
- `backend/tests/api/conftest.py` — CORS origins de test para Origin check.
- `frontend/src/components/GoogleSignInButton.tsx` — obtiene challenge, inicializa GIS con nonce.
- `frontend/src/api/client.ts`, `frontend/src/context/AuthContext.ts`, `frontend/src/context/AuthProvider.tsx`, `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/RegisterPage.tsx` — wiring nonce/sesión Google.
- `docs/api/openapi-v1.json`, `docs/api/examples/operations.json`, `backend/openapi.json` — contrato actualizado.
- `docs/reports/local-release-readiness-2026-12-08.md` — este informe.

Commits locales: `9310501`, `5214087`, `878acb9`. Migraciones nuevas: ninguna.

## E. Configuración externa pendiente
- **Google (proyecto `skillmatch-517111`, cliente web GIS existente):** configurar el mismo Client ID público en `.env` (`SKILLMATCH_GOOGLE_OAUTH_CLIENT_ID`) y `frontend/.env` (`VITE_GOOGLE_CLIENT_ID`). No Client Secret para este flujo GIS. Añadir usuario de prueba en Google Auth Platform (fuera del código). Probar login/registro talento/empresa, link, conflicto, logout/relogin.
- **SMTP (Gmail/SMTP autorizado):** configurar `SKILLMATCH_EMAIL_DELIVERY_MODE=smtp`, `SKILLMATCH_SMTP_HOST`, `SKILLMATCH_SMTP_PORT`, `SKILLMATCH_SMTP_USERNAME`, `SKILLMATCH_SMTP_PASSWORD` (app password), `SKILLMATCH_EMAIL_FROM`. Probar verificación y reset con buzón de pruebas autorizado. **No incluir valores reales en repo/logs.**

## F. Riesgos antes de producción
- Nonce store en memoria por proceso: no distribuido; con múltiples workers/instancias el challenge puede no consumirse en el mismo proceso.
- Rate limiting en memoria por proceso: no distribuido.
- Google/SMTP reales no validados en esta sesión por falta de credenciales/consentimiento.
- E2E mutual-match no revalidado 3x post-cambios en este entorno (timeout). Evidencia previa 3x PASS existe.
- CORS/Origin para Google endpoints requiere `cors_allowed_origins` correcto en despliegue.
- No añadir Redis/infra nueva sin decisión de equipo; documentar antes de escalar a multi-worker.

## G. Recomendación para el equipo
| Bloque | Recomendación |
|---|---|
| Auth email/contraseña + verificación/reset + rate limit | LISTO PARA REVISIÓN DEL EQUIPO |
| Google GIS (código + mock tests) | REQUIERE VALIDACIÓN EXTERNA (login real) |
| SMTP (adaptador + mock) | REQUIERE VALIDACIÓN EXTERNA (envío/recepción real) |
| i18n infraestructura + fixes aplicados | LISTO PARA REVISIÓN DEL EQUIPO (auditoría visual exhaustiva recomendada) |
| Matching/Next Steps/descubrimiento (regresión automatizada) | LISTO PARA REVISIÓN DEL EQUIPO |
| E2E mutual-match | REQUIERE REVALIDACIÓN (3x) en entorno estable |

## H. Estado de Git
- **Rama actual:** `local/integracion-ui-juan-pruebas`
- **HEAD final:** `878acb9`
- **Working tree:** limpio al cierre de cambios de código/pruebas (este informe se añade como archivo de documentación local).
- **Stashes conservados:** 3 (sin tocar).
- **Confirmación:** no se realizaron operaciones remotas (`push`/`pull`/`fetch`), no se modificó `main`, no se modificó Railway, no se borraron DB/volúmenes.
