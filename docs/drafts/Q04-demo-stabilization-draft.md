# Q-04 (borrador) — Estabilización de datos de demo y casos de borde

> **Estado:** BORRADOR. **Issue:** #92 · **Hito:** M4 · **Aceptación:** "Demo repetible 3 veces seguidas sin fallo"

## Objetivo
Asegurar que la demo del flujo principal puede ejecutarse 3 veces seguidas en entorno limpio sin fallos, con datos sintéticos estables y casos de borde controlados.

## Checklist de estabilización

### Datos
- [ ] Seed idempotente (`seed` CLI) ejecutado 3 veces: misma salida, sin duplicados.
- [ ] Dataset sintético versión fijada (`v1`/`v2`) y checksum verificado.
- [ ] Datos demo aislados (no mezclar con datos de pruebas manuales).
- [ ] Reset limpio documentado: drop/recreate DB + migrate + seed.

### Casos de borde a cubrir
- [ ] Usuario existente con email duplicado / rol incompatible (seed debe fallar controlado).
- [ ] Campos PATCH con `null` en obligatorios → 422 (no 500).
- [ ] Vacante sin empresa / empresa sin usuario → 404/403 controlado.
- [ ] Evidencia vacía / alias / falso amigo presentes en dataset v2.
- [ ] Candidato sin proyectos / proyecto sin skills.

### Flujo demo (repetible)
1. [ ] `docker compose up -d` (o entorno limpio)
2. [ ] Migraciones aplicadas
3. [ ] Seed cargado
4. [ ] Login empresa/candidato
5. [ ] Crear/editar vacante
6. [ ] Crear proyecto y proponer evidencias
7. [ ] Revisar evidencia (confirmar/corregir/retirar)
8. [ ] Verificar respuestas y logs sin datos sensibles

### Evidencia
- [ ] Registrar 3 ejecuciones consecutivas con fecha, commit SHA, resultado.
- [ ] Capturar fallos y convertir en issues si aparecen.

## Riesgos
- Dependencia de servicios externos (DB/Redis/Qdrant) no disponibles.
- Datos de demo mutados entre ejecuciones.
- Flaky tests o timeouts en entorno CI.
