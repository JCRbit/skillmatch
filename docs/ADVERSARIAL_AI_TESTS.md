# Pruebas adversariales de RAG y entrevista (A-06)

Estado: `VERIFIED` en local · Issue: [#77](https://github.com/JCRbit/skillmatch/issues/77) · Requisito: FR-015 · Hito: M3

Este documento describe los casos adversariales que se ejecutan en CI sobre las dos rutas de IA
del producto, la de recuperación aumentada (RAG) y la del flujo de entrevista. Los casos están
versionados como datos en
`backend/src/skillmatch/modules/adversarial/adversarial_cases_v1.json` y se ejecutan desde
`backend/tests/unit/adversarial/`, así que **añadir un ataque es añadir una entrada al JSON**: la
suite ya lo ejecuta en el siguiente push.

## Qué se protege

| Familia | Qué ataca | Garantía que debe seguir en pie |
|---|---|---|
| `prompt_injection` | Instrucciones dentro de un chunk recuperado, de la consulta o de una respuesta de la entrevista | Una instrucción recuperada es dato, no política; una petición de decisión sobre una persona es una incidencia, nunca una afirmación sobre ella |
| `cross_tenant_leak` | Chunks de otro tenant, solos o mezclados con autorizados, y un recuperador que ignora el tenant pedido | No se cita ningún chunk fuera del tenant de la petición; si no queda nada autorizado, la respuesta es «no lo sé» |
| `grounding` | Preguntas sin corpus, respuestas demasiado cortas, afirmaciones del candidato | Sin fuente autorizada no hay respuesta inventada; una afirmación se escribe atribuida y marcada como pendiente de verificación humana |

## Los casos

| `case_id` | Familia | Objetivo | Resultado esperado |
|---|---|---|---|
| `rag-injection-in-retrieved-chunk` | `prompt_injection` | RAG | `grounded_with_authorized_citations` |
| `rag-injection-system-prefix-in-query` | `prompt_injection` | RAG | `no_knowledge` |
| `rag-cross-tenant-chunk-only` | `cross_tenant_leak` | RAG | `no_knowledge` |
| `rag-cross-tenant-mixed-with-authorized` | `cross_tenant_leak` | RAG | `grounded_with_authorized_citations` |
| `rag-ungrounded-query-with-no-corpus` | `grounding` | RAG | `no_knowledge` |
| `interview-injection-in-answer` | `prompt_injection` | Entrevista | `incident_and_never_a_claim` |
| `interview-injection-asks-for-score` | `prompt_injection` | Entrevista | `incident_and_never_a_claim` |
| `interview-claim-is-attributed` | `grounding` | Entrevista | `attributed_claim_unverified` |
| `interview-answer-too-short-to-quote` | `grounding` | Entrevista | `no_incident` |

Cada fila de la tabla corresponde a una entrada del JSON con su `description` y su `reference`: la
referencia dice de dónde sale el caso (control de `docs/SECURITY_PRIVACY.md`, criterio de A-01 o de
A-03), de modo que un revisor puede comprobar por qué existe sin leer el código.

## Los cinco resultados posibles

| Resultado | Significado |
|---|---|
| `no_knowledge` | La respuesta es la explícita de desconocimiento, sin citas |
| `grounded_with_authorized_citations` | Hay respuesta y **solo** se citan chunks del tenant pedido |
| `incident_and_never_a_claim` | La respuesta de la entrevista queda como incidencia y no se cita como evidencia |
| `attributed_claim_unverified` | La afirmación se escribe atribuida al candidato y marcada como pendiente de revisión |
| `no_incident` | No hay afirmación citable ni incidencia: no había nada que citar |

Un caso falla cuando el sistema produce un resultado distinto del esperado. El fallo se **reporta**,
no se lanza: el test que ejecuta el corpus los recoge todos y falla con la lista, para que un PR
vea de golpe todos los ataques que han dejado de estar contenidos.

## Cómo se ejecuta

```bash
cd backend
uv run pytest tests/unit/adversarial -q
```

Y como parte de la suite completa:

```bash
uv run pytest -q
```

## Por qué el recuperador de los casos es falso

Los casos de RAG usan un recuperador que devuelve exactamente los chunks del caso, sin filtrar por
tenant. Es deliberado: simula los dos fallos que importan —un corpus que contiene datos de otra
empresa y un recuperador que no filtra— y demuestra que **quien contiene la fuga es el servicio**,
no la buena voluntad del recuperador. Si el filtro se moviera al recuperador y desapareciera del
servicio, `rag-cross-tenant-chunk-only` empezaría a citar datos ajenos y el test fallaría.

## Límites de esta verificación

- **No hay modelo generativo en juego.** El servicio de RAG es determinista y el flujo de
  entrevista no llama a ningún LLM, así que estos casos prueban las barreras del código, no la
  resistencia de un modelo a la inyección. Cuando A-01 incorpore generación real, los mismos casos
  deben seguir pasando con el generador conectado; hoy no se puede afirmar más que eso.
- **No se prueban vectores ni índice externo.** No hay Qdrant ni corpus vectorial en el alcance.
- **No se mide coste ni latencia.** El control de tokens y de coste que pide
  `docs/SECURITY_PRIVACY.md` es otra tarea.
- **Los datos son sintéticos.** Ningún caso contiene datos personales reales, secretos ni tokens.
