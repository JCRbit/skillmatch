# Q-04 (borrador) — Estabilización de datos de demo y casos de borde

> **Estado:** BORRADOR. **Issue:** #92 · **Hito:** M4 · **Aceptación:** "Demo repetible 3 veces seguidas sin fallo"

## Objetivo
Asegurar que la demo del flujo principal puede ejecutarse 3 veces seguidas en entorno limpio sin fallos, con datos sintéticos estables y casos de borde controlados.

## Estado actual (2026-11-30)
- Smoke técnico parcial ejecutado en local: stack Docker up, migraciones OK, seed v1 idempotente (3 pasadas dry-run/apply), `/health` `/ready` `/version` OK.
- API flow parcial verificado: empresa/vacante + perfil/skill/visibilidad/consent/proyecto/evidencia confirm+withdraw.
- Pendiente para cierre #92: flujo demo completo E2E/UI repetido 3 veces consecutivas en entorno limpio, con evidencia registrada.

## Checklist de estabilización

### Datos
- [ ] Seed idempotente (`seed` CLI) ejecutado 3 veces: misma salida, sin duplicados.
- [ ] Dataset sintético versión fijada (`v1`/`v2`) y checksum/manifest verificado.
- [ ] Datos demo aislados (no mezclar con datos de pruebas manuales).
- [ ] Reset limpio documentado: drop/recreate DB + migrate + seed.

### Casos de borde a cubrir
- [ ] Usuario existente con email duplicado / rol incompatible (seed debe fallar controlado).
- [ ] Campos PATCH con `null` en obligatorios → 422 (no 500).
- [ ] Vacante sin empresa / empresa sin usuario → 404/403 controlado.
- [ ] Evidencia vacía / alias / falso amigo presentes en dataset v2.
- [ ] Candidato sin proyectos / proyecto sin skills.
- [ ] Consents/visibilidad: revocar discovery desactiva discoverable.

### Flujo demo (repetible, 3 corridas)
1. [ ] `docker compose down -v && docker compose up -d --build`
2. [ ] `docker compose exec api alembic upgrade head`
3. [ ] `docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1` (o v2 cuando aplique)
4. [ ] Login empresa/candidato (API o UI)
5. [ ] Crear/editar vacante
6. [ ] Crear proyecto y proponer evidencias
7. [ ] Revisar evidencia (confirmar/corregir/retirar)
8. [ ] Verificar respuestas y logs sin datos sensibles
9. [ ] Repetir desde paso 1 o con reset DB y registrar resultado

### Comandos rápidos de smoke (local)

Script prep (borrador): `scripts/demo_smoke.sh` (soporta `COMPOSE`, `BASE_URL`, imprime `RUN_ID` UTC)

```bash
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1 --dry-run
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/ready
```

### Evidencia
- [ ] Registrar 3 ejecuciones consecutivas con fecha, commit SHA, resultado.
- [ ] Capturar fallos y convertir en issues si aparecen.

### Plantilla de registro (3 corridas)

| Corrida | Fecha (UTC) | Commit SHA | Entorno | Dataset | Resultado | Incidencias | Evidencia |
|---:|---|---|---|---|---|---|---|
| 1 | TBD | TBD | local/docker | v1 | TBD | TBD | logs/captura |
| 2 | TBD | TBD | local/docker | v1 | TBD | TBD | logs/captura |
| 3 | TBD | TBD | local/docker | v1 | TBD | TBD | logs/captura |

## Riesgos
- Dependencia de servicios externos (DB/Redis/Qdrant) no disponibles.
- Datos de demo mutados entre ejecuciones.
- Flaky tests o timeouts en entorno CI.
