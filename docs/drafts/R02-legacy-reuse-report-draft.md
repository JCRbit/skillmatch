# R-02 (borrador) — Informe final de reutilización legacy + ADRs + runbook

> **Estado:** BORRADOR para revisión (Javi). No cierra el registro sin validación humana.
> **Issue:** #88 · **Hito:** M4 · **Aceptación:** "Registro de reutilización cerrado"

## 1. Artefactos base (ya existentes)

- Registro: `docs/REUSE_REGISTER.csv` (contiene filas con estado `UNKNOWN`/`REFERENCE_ONLY provisional`).
- Auditoría legacy: `docs/legacy-audit/` (inventario, arquitectura, dependencias/licencias, riesgos, calidad/reproducibilidad, code quality/testing, reuse register, reconstrucción/backlog).
- ADRs: `docs/adr/ADR-0001`…`ADR-0006`.
- Runbooks/docs operativas: `docs/OBSERVABILITY_RUNBOOK.md`, `docs/LOCAL_DEVELOPMENT.md`, `docs/DEPLOYMENT.md`.

## 2. Trabajo pendiente para cerrar #88

| Tarea | Evidencia esperada | Estado |
|---|---|---|
| Revisar cada fila de `docs/REUSE_REGISTER.csv` | Estado final por fila: `REUSE`, `ADAPT`, `REFERENCE_ONLY`, `DO_NOT_REUSE` o `UNKNOWN` con plan | Pendiente |
| Enlazar evidencia por componente | Ruta a informe en `docs/legacy-audit/` o nota de auditoría | Pendiente |
| Confirmar licencias/derechos de datos | Nota por fuente (código, datos, ToS) | Pendiente |
| Revisar ADRs 0001-0006 | Fecha de revisión/estado vigente o actualización | Pendiente |
| Verificar runbook en entorno limpio | Comando/resultado o checklist de máquina limpia | Pendiente |
| Revisión humana | Aprobación de Javi | Pendiente |

## 3. Criterio de cierre propuesto

- [ ] No quedan filas `UNKNOWN` sin plan y owner.
- [ ] Cada decisión tiene evidencia enlazada.
- [ ] ADRs revisados; cambios registrados si aplica.
- [ ] Runbook verificado (arranque, logs, health, migraciones, rollback, demo).
- [ ] Revisión humana de Javi.

## 4. Nota de seguridad

No copiar código/datos legacy al repo nuevo sin evidencia de licencia, necesidad y revisión. Artefactos con riesgo de ToS/credenciales/auto-submit (p. ej. auto-apply bots) permanecen como `DO_NOT_REUSE`.
