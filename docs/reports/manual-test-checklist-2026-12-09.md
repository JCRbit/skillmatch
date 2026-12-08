# Checklist de pruebas manuales — 2026-12-09

> Ejecutar sobre entorno local aislado (`skillmatch_e2e` / stack local de pruebas). Datos sintéticos. No producción/Railway.

## Preparación
- [ ] Backend local levantado y apuntando a DB de pruebas.
- [ ] Frontend local levantado (`VITE_API_URL` apuntando al backend local).
- [ ] Navegador con sesión candidata y sesión empresa separadas.

## Candidato
| Caso | Rol | Acción | Resultado esperado | Resultado observado | Estado | Evidencia |
|---|---|---|---|---|---|---|
| C-01 | Candidato | Registrar cuenta | Cuenta creada, redirección/confirmación según flujo | | NOT TESTED | |
| C-02 | Candidato | Iniciar sesión | Acceso a /talento | | NOT TESTED | |
| C-03 | Candidato | Completar onboarding/perfil | Perfil guardado y visible al recargar | | NOT TESTED | |
| C-04 | Candidato | Editar perfil | Cambios persistidos | | NOT TESTED | |
| C-05 | Candidato | Añadir/editar/eliminar skill | Skill actualizada en UI y API | | NOT TESTED | |
| C-06 | Candidato | Configurar visibilidad | Preferencia guardada | | NOT TESTED | |
| C-07 | Candidato | Crear/editar proyecto | Proyecto persistido | | NOT TESTED | |
| C-08 | Candidato | Consultar oportunidades | Lista de vacantes/encaje visible | | NOT TESTED | |
| C-09 | Candidato | Expresar interés | Estado cambia a interesado | | NOT TESTED | |
| C-10 | Candidato | Retirar interés | Estado se retira | | NOT TESTED | |
| C-11 | Candidato | Ver matching/estado | Estado visible | | NOT TESTED | |
| C-12 | Candidato | Ver Candidate Next Steps | Plan con pasos/racional/evidencia | | NOT TESTED | |
| C-13 | Candidato | Revisar entrevistas/evidencias | Pantallas cargan sin error | | NOT TESTED | |
| C-14 | Candidato | Logout | Sesión cerrada | | NOT TESTED | |

## Empresa
| Caso | Rol | Acción | Resultado esperado | Resultado observado | Estado | Evidencia |
|---|---|---|---|---|---|---|
| E-01 | Empresa | Registro/login | Acceso a /empresa | | NOT TESTED | |
| E-02 | Empresa | Editar perfil empresa | Datos guardados | | NOT TESTED | |
| E-03 | Empresa | Crear vacante | Vacante creada | | NOT TESTED | |
| E-04 | Empresa | Editar/publicar vacante | Estado publicado | | NOT TESTED | |
| E-05 | Empresa | Descubrir candidatos | Lista visible | | NOT TESTED | |
| E-06 | Empresa | Expresar interés | Interés registrado | | NOT TESTED | |
| E-07 | Empresa | Ver matching | Estado correcto | | NOT TESTED | |
| E-08 | Empresa | Autorización contacto (si aplica) | Solo tras condiciones verificadas | | NOT TESTED | |
| E-09 | Empresa | Logout | Sesión cerrada | | NOT TESTED | |

## Matching mutuo
| Caso | Rol | Acción | Resultado esperado | Resultado observado | Estado | Evidencia |
|---|---|---|---|---|---|---|
| M-01 | Ambos | Empresa publica vacante + candidato interesado + empresa interesada | Match mutuo visible en ambos lados | | NOT TESTED | |
| M-02 | Ambos | Recargar/relogin | Estado persiste | | NOT TESTED | |

## i18n / responsive / permisos
| Caso | Rol | Acción | Resultado esperado | Resultado observado | Estado | Evidencia |
|---|---|---|---|---|---|---|
| I-01 | Ambos | Cambiar ES/EN en flujos principales | Textos UI cambian; datos usuario no | | NOT TESTED | |
| R-01 | Ambos | Vista móvil/tablet/escritorio | Sin overflow crítico | | NOT TESTED | |
| S-01 | Anónimo | Acceder ruta protegida | Redirección/bloqueo | | NOT TESTED | |
| S-02 | Candidato | Acceder ruta empresa | Bloqueado | | NOT TESTED | |
| S-03 | Empresa | Acceder ruta candidato | Bloqueado | | NOT TESTED | |

## Nota
- Pruebas automatizadas ejecutadas por agente: ver `final-local-validation-2026-12-09.md` y reportes previos.
- Pruebas manuales personales de Juan: pendientes (marcar PASS/FAIL/BLOCKED con evidencia).


## Guía rápida de arranque local para prueba manual (Juan)

> Usar DB/entorno de pruebas. No usar Railway. No pegar secretos en chats/docs.

1. **DB (ya existente en docker):** `docker ps` y confirmar `skillmatch-db-1` en `127.0.0.1:15432`.
2. **Backend (terminal 1, PowerShell):**
   - `cd backend`
   - leer credenciales DB desde `.env` local (no imprimirlas)
   - establecer `SKILLMATCH_DATABASE_URL` a `postgresql+asyncpg://<user>:<pass>@127.0.0.1:15432/skillmatch_e2e`
   - establecer `SKILLMATCH_ENVIRONMENT=test`, `SKILLMATCH_AUTH_SERVICE_SECRET` (valor de prueba local), `SKILLMATCH_AUDIT_PSEUDONYM_KEY`, `SKILLMATCH_CORS_ALLOWED_ORIGINS='["http://127.0.0.1:5173","http://localhost:5173"]'`
   - `uv run uvicorn skillmatch.app:create_app --factory --host 127.0.0.1 --port 8002`
3. **Frontend (terminal 2):**
   - `cd frontend`
   - `$env:VITE_API_URL='http://127.0.0.1:8002'`
   - `npm run dev -- --host 127.0.0.1 --port 5173`
4. **Abrir:** `http://127.0.0.1:5173`
5. **Crear cuentas de prueba (desde UI):** registrar un candidato y una empresa con emails sintéticos (ej. `candidato.prueba@example.com` / `empresa.prueba@example.com`) y una contraseña de prueba. No usar datos reales.
6. **Apagado:** `Ctrl+C` en frontend y backend. No borrar DB/volúmenes.

*Nota:* este entorno fue usado para capturas por el agente y luego detenido; Juan debe arrancarlo de nuevo cuando vaya a probar.
