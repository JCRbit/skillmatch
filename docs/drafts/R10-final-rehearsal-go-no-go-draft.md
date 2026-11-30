# R-10 (borrador) — Ensayo general final + checklist go/no-go

> **Estado:** BORRADOR. **Issue:** #102 · **Hito:** MG  
> **Objetivo:** decidir GO/NO-GO con evidencia antes de la entrega final.

## 1) Criterios go/no-go (P0)

| Área | Criterio | Evidencia | Owner | GO/NO-GO |
|---|---|---|---|---|
| CI/CD | `main` en verde (lint, typecheck, tests, build, audit, gitleaks, migraciones) | Link a run de CI | Javi | TBD |
| Despliegue | URL desplegada accesible o entorno local limpio documentado | URL/captura + `/health`, `/ready`, `/version` | Javi | TBD |
| Datos demo | Seed reproducible en entorno limpio (migrate + seed) | Comando + salida/manifest | Juan | TBD |
| Demo | Flujo principal ejecutado 3 veces seguidas sin fallo (Q-04) | Registro de 3 corridas | Equipo | TBD |
| Seguridad/privacidad | Sin P0 abiertos; sin datos reales/secretos en logs/pantallas | Revisión issues + checklist | Luis/Vanessa | TBD |
| Funcional | Camino feliz candidato↔empresa completo | Checklist E2E/manual | Equipo | TBD |
| Presentación | Roles, guion, tiempos y Plan B confirmados | Guion cronometrado + R-09 | Vanessa/Equipo | TBD |

## 2) Checklist operativo

- [ ] `docker compose down -v && docker compose up -d --build`
- [ ] `docker compose exec api alembic upgrade head`
- [ ] `docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1`
- [ ] Verificar `/health`, `/ready`, `/version`
- [ ] Ejecutar flujo demo (candidato/empresa/evidencias/match/contacto según alcance disponible)
- [ ] Repetir 3 veces y registrar incidencias
- [ ] Confirmar que no hay P0 abiertos en GitHub
- [ ] Confirmar plan B sin LLM / sin servicio externo (R-09)
- [ ] Confirmar intervenciones y tiempos por persona

## 3) Registro de ensayos

| # | Fecha | Commit SHA | Entorno | Resultado | Incidencias | Responsable |
|---:|---|---|---|---|---|---|
| 1 | TBD | TBD | TBD | TBD | TBD | TBD |
| 2 | TBD | TBD | TBD | TBD | TBD | TBD |
| 3 | TBD | TBD | TBD | TBD | TBD | TBD |

## 4) Horas por persona

| Persona | Preparación | Ensayo | Ajustes | Total |
|---|---:|---:|---:|---:|
| Juan Manuel | TBD | TBD | TBD | TBD |
| Vanessa | TBD | TBD | TBD | TBD |
| Isabela | TBD | TBD | TBD | TBD |
| Luis | TBD | TBD | TBD | TBD |
| Javi | TBD | TBD | TBD | TBD |

## 5) Decisión final

- **Decisión:** GO / NO-GO
- **Fecha/hora:**
- **Participantes:**
- **Motivo:**
- **Acciones pendientes (si NO-GO o GO con riesgos):**
  - [ ] TBD — owner — fecha
