# S-02 (borrador) — Normalizador de términos → skill canónica: opciones

> **Estado:** BORRADOR para decisión de equipo. No implementa S-02.
> **Issue:** #27 · **Bloqueada por:** #24 S-01 (mergeado, PR #123)
> **Autor del borrador:** Juan Manuel · **Fecha:** 2026-11-27

## Contexto verificado
S-01 (#24, PR #123 mergeado) ya implementó en `backend/src/skillmatch/modules/skills/`:
- `taxonomy.py`: carga/valida `skills_v1.csv` (80 skills, columnas requeridas, IDs únicos, aliases parseados).
- `normalizer.py`: `normalize_alias()` (casefold + colapso de espacios), `build_alias_index()`, `resolve_alias()` con detección de colisiones.
- Tests unitarios: carga, unicidad, aliases, Java/JavaScript independientes, campos ESCO opcionales.

## Hueco respecto al criterio de S-02
S-02 pide: **"≥95 % de aciertos sobre lista de prueba"**. Hoy no existe:
- Lista de prueba versionada (raw term → canonical esperado / unresolved).
- Métrica reproducible de acierto.
- Contrato explícito para términos no resueltos (unknown/OOV), puntuación de confianza, o fuzzy matching.
- Exposición API/CLI/servicio para normalización (si se requiere fuera del módulo interno).

## Opciones

### Opción A — Cerrar #27 como cubierto por S-01
**Cuándo:** si el equipo acepta que el normalizador exacto actual satisface el alcance real.
- **Pros:** evita duplicado; reconoce trabajo ya hecho.
- **Contras:** no cumple literalmente el criterio "≥95 % sobre lista de prueba"; deja sin contrato términos no resueltos.
- **Acción:** cerrar #27 con comentario de evidencia; crear issue pequeña si falta la lista de prueba.

### Opción B — Acotar #27 a "evaluación + contrato de no resueltos" (recomendada)
**Alcance mínimo:**
1. Crear `data/eval/skill_normalization_v1.json` (o similar) con casos etiquetados: alias exactos, variantes de espacios/case, falsos amigos, términos desconocidos.
2. Añadir test que calcule accuracy y exija >=95% sobre la lista.
3. Definir contrato de salida: `{raw_term, canonical_id|null, confidence, reason}`; los no resueltos no se mapean a un canónico incorrecto.
4. No añadir fuzzy matching opaco en esta iteración; si se necesita, issue separada con evaluación.

**Pros:** cumple criterio literal, bajo riesgo, verificable, no duplica S-01.  
**Contras:** requiere definir la lista de prueba y el contrato.

### Opción C — Ampliar S-02 a normalizador robusto (fuzzy/sinónimos)
**Alcance:** normalización de acentos/puntuación, fuzzy/embeddings, sugerencias.  
**Pros:** mayor cobertura.  
**Contras:** mayor riesgo de falsos positivos (Java/JavaScript, C/C#), necesita evaluación cuidadosa; puede solapar con S-06/S-07/E-01. **No recomendado ahora** sin decisión.

## Recomendación
**Opción B**. Reutiliza S-01, cierra el hueco medible del criterio de aceptación y deja fuera el fuzzy matching hasta tener evaluación.

## Preguntas para el equipo
1. ¿Existe ya una “lista de prueba” acordada? Si no, ¿quién la valida (Isabela/PO)?
2. ¿El normalizador debe exponer endpoint API, CLI o solo función interna?
3. ¿Cómo se registran términos no resueltos en S-06/S-07 (raw_term + unresolved_reason)?
4. ¿Se mantiene casefold+espacios exacto como baseline, con fuzzy solo en issue futura?

## Evidencia
- `backend/src/skillmatch/modules/skills/normalizer.py`
- `backend/src/skillmatch/modules/skills/taxonomy.py`
- `backend/tests/unit/test_skills_taxonomy.py`
- Issue #27 comentarios de Juan Manuel (2026-11-26) pidiendo aclaración de alcance.
