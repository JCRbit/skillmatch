# Q-04 - Checklist E2E demo (3 corridas consecutivas)

> Objetivo: cerrar AC de #92 con evidencia real de demo.  
> Regla: 3 corridas **consecutivas** sin fallo. Si una falla, se corrige y se reinicia el conteo.

## Preflight (antes de corrida 1)
- [ ] `git rev-parse --short HEAD` registrado: `______`
- [ ] `.env` configurado (sin secretos en evidencia)
- [ ] `docker compose up --build -d`
- [ ] `docker compose ps` (api/postgres/lifecycle healthy/up)
- [ ] `docker compose exec api alembic upgrade head` OK
- [ ] Seed sintético aplicado (dataset/version): `______`
- [ ] `/health`, `/ready`, `/version` OK
- [ ] Navegador limpio / sesión privada

## Flujo E2E mínimo por corrida
Marcar PASS/FAIL y adjuntar evidencia (captura/log con timestamp).

| Paso | Acción | Esperado | C1 | C2 | C3 |
|---|---|---|:--:|:--:|:--:|
| 1 | Login/registro candidato demo | Sesión válida, sin error 5xx |  |  |  |
| 2 | Completar/visualizar perfil candidato + skills | Datos guardados/visibles |  |  |  |
| 3 | Login empresa demo | Acceso a panel empresa |  |  |  |
| 4 | Crear/visualizar vacante | Vacante visible, validación OK |  |  |  |
| 5 | Ver matching/fit card (si disponible en entorno) | Resultado explicable, sin crash |  |  |  |
| 6 | Interés/match mutuo/contacto (según alcance desplegado) | Regla de privacidad respetada |  |  |  |
| 7 | Revisar logs/errores | Sin errores bloqueantes |  |  |  |

## Evidencia por corrida
- Timestamp inicio/fin:
- Operador:
- Entorno (local/staging/URL):
- Capturas/video:
- Logs relevantes:
- Incidencias encontradas:
- Resultado: PASS / FAIL

## Criterio de cierre #92
- [ ] Corrida 1 PASS
- [ ] Corrida 2 PASS
- [ ] Corrida 3 PASS consecutivas
- [ ] Evidencia adjuntada en issue #92 (sin PII/secretos)
- [ ] Bloqueos conocidos documentados (si los hay)
