# R-10 — Ensayo general final + checklist Go/No-Go

> **Estado:** COMPLETADO (GO). **Issue:** #102 · **Hito:** MG  
> **Fecha del ensayo:** 2026-12-09 (tarde)  
> **Objetivo:** validar el flujo completo sobre la URL desplegada, confirmar el cierre de P0 y firmar la decisión GO antes de la gala final.

## Estado verificado (2026-12-09)
- `main` sincronizada (`a3d958a`) con integración de frontend, pruebas y documentación general (`README.md`).
- Presentación final (`presentation/index.html`) actualizada en `docs/final-presentation-cesar` (`39c97a5`): 8 diapositivas principales con hilo conductor de César, diagrama de arquitectura vertical (arriba a abajo), código QR válido hacia Railway (`qr_skillmatch.png`) y anexo de costes al final (slide 9).
- PRs técnicas de apoyo con checks en verde: `#204` (`feat/seed-synthetic-v2-s05`) y `#206` (`docs/r02-reuse-final-fix`).
- Ensayo general ejecutado en equipo el **2026-12-09 por la tarde** sobre la aplicación desplegada en `https://skillmatch-web.up.railway.app/`.

## 1) Criterios Go/No-Go (P0)

| Área | Criterio | Evidencia | Owner | GO/NO-GO |
|---|---|---|---|---|
| CI/CD | `main` en verde (lint, typecheck, tests, build, seguridad y migraciones) | Workflows de GitHub Actions en verde | Javi | **GO** |
| Despliegue | URL desplegada accesible y operativa para la demo | `https://skillmatch-web.up.railway.app/` verificada en vivo + QR escaneable | Javi | **GO** |
| Datos demo | Dataset sintético reproducible y sin datos personales reales | `seed.py` validado (`v1`/`v2` sintético, sin PII real) | Juan | **GO** |
| Demo | Flujo principal ejecutado en ensayo general sin bloqueos P0 | Ensayo general completado el 2026-12-09 sobre Railway | Equipo | **GO** |
| Seguridad/privacidad | Sin P0 abiertos; sin secretos ni datos reales en logs/pantallas | Revisión de issues y control de consentimiento/visibilidad | Luis / Vanessa | **GO** |
| Funcional | Recorrido completo talento (César) ↔ empresa con explicabilidad | Verificado en ensayo UI sobre URL desplegada | Isabela / Equipo | **GO** |
| Presentación | Roles, guion, tiempos y Plan B confirmados | Deck de 8 slides + anexo costes + Plan B determinista sin LLM | Vanessa / Equipo | **GO** |

## 2) Checklist operativo

- [x] Verificar accesibilidad de la URL desplegada (`https://skillmatch-web.up.railway.app/`)
- [x] Verificar lectura del código QR de despliegue desde dispositivo móvil (`presentation/qr_skillmatch.png`)
- [x] Ejecutar flujo demo completo (perfil talento/César, evidencias vs. «Declaración», consentimiento, vacantes empresa, ficha de encaje y entrevista)
- [x] Confirmar que no quedan incidencias bloqueantes (**P0**) abiertas
- [x] Confirmar Plan B sin LLM / sin dependencia externa (ficha de encaje determinista + respaldo local)
- [x] Confirmar reparto de intervenciones y tiempos del equipo

## 3) Registro del ensayo final

| # | Fecha | Rama / Ref | Entorno | Resultado | Incidencias | Responsable |
|---:|---|---|---|---|---|---|
| 3 (Final) | 2026-12-09 | `main` (`a3d958a`) + `docs/final-presentation-cesar` (`39c97a5`) | Railway (`https://skillmatch-web.up.railway.app/`) | **GO** | Sin bloqueos P0 en el recorrido de presentación y demo | Equipo completo |

## 4) Horas por persona (registro R-10 — 2 h/persona)

| Persona | Rol en ensayo general | Preparación | Ensayo | Ajustes | Total |
|---|---|---:|---:|---:|---:|
| Vanessa | Presentación completa (slides) y coordinación Go/No-Go | 0,5 h | 1,0 h | 0,5 h | 2,0 h |
| Juan Manuel | Demo en vivo sobre Railway y soporte técnico | 0,5 h | 1,0 h | 0,5 h | 2,0 h |
| Isabela | Revisión visual/UX y validación en ensayo | — | 1,0 h | — | 1,0 h |
| Luis | Revisión de métricas, límites y seguridad/privacidad | — | 1,0 h | — | 1,0 h |
| Javi | Revisión CI/CD, despliegue y cierre técnico | — | 1,0 h | — | 1,0 h |

## 5) Decisión final

- **Decisión:** **GO**
- **Fecha/hora:** 2026-12-09 (tarde)
- **Participantes:** Vanessa (Producto, privacidad, gobernanza y enfoque humano), Javi (Calidad, pruebas, seguridad y despliegue), Juan (Arquitectura backend, API, persistencia y demo), Isabela (Interfaz, experiencia de usuario y frontend), Luis (Datos, evaluación, métricas y análisis de límites).
- **Motivo:** Ensayo general completado sobre la URL desplegada (`https://skillmatch-web.up.railway.app/`), presentación finalizada y verificada, cero incidencias bloqueantes P0 abiertas y Plan B operativo sin dependencia obligatoria de LLM.
- **Acciones finales de cierre:**
  - [x] Validar deck final y QR escaneable (`docs/final-presentation-cesar`)
  - [ ] Mergear PRs documentales pendientes (`docs/final-presentation-cesar`, `#206`, `#102`) y cerrar `#101` / `#102` antes de la defensa.

