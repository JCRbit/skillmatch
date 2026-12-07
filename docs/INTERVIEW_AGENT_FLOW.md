# Flujo de entrevista inicial (A-03, FR-015, Brecha A)

Este documento fija el flujo mínimo que el brief oficial pide como «Sistema Multi-Agente:
implementación en LangGraph para agenciar la entrevista inicial y simular feedback
personalizado». Describe qué hace cada nodo, qué garantías da el flujo y qué queda fuera de su
alcance por decisión, no por olvido.

- Estado: implementado en `backend/src/skillmatch/modules/interview/`.
- Requisito: FR-015 de [REQUIREMENTS.md](REQUIREMENTS.md) (asistente de preparación de entrevistas).
- Issue: [A-03 — Flujo de entrevista inicial](https://github.com/JCRbit/skillmatch/issues/71).
- Criterio de aceptación: distingue lo que afirma el candidato de las sugerencias; registra
  versión y fuentes; no toma
  decisiones automáticas.

## El grafo

```
get_context ──▶ prepare_questions ──▶ collect_answers ──▶ generate_feedback
                                                              │
                                                              ▼
                                                          human_review
                                                              │
                                                              ▼
                                                          save_result

     (cualquier nodo que falle) ──▶ error_handling  [terminal]
```

| Nodo | Qué hace | Qué deja en el estado |
|---|---|---|
| `get_context` | Etiqueta las fuentes que el resultado va a citar: perfiles de rol versionados y taxonomía de skills. No recupera documentos ni autoriza nada. | `context_labels`, `tenant_id` (informativo) |
| `prepare_questions` | Construye las preguntas a partir de las skills esenciales del perfil de rol pedido. | `question_set` (preguntas, versión del perfil, versión de la taxonomía) |
| `collect_answers` | Guarda las respuestas y detecta las que intentan que el asistente decida por una persona. | `answers`, `incidents` |
| `generate_feedback` | Separa lo que el candidato afirma de sí mismo (afirmaciones sin verificar) de lo que conviene preparar (sugerencias). | `feedback` (`claims` sin verificar, `verified=False`) |
| `human_review` | Registra la decisión de una persona sobre el borrador. Sin aprobación, el flujo se detiene aquí. | `reviewed` |
| `save_result` | Acepta el resultado. Se niega si no hubo revisión humana. No persiste nada: la tabla y su migración son de otra tarea. | `result_accepted` |
| `error_handling` | Anota el fallo sin descartar lo recogido hasta ese momento. | `incidents`, `node` |

El orden del grafo es un dato del código (`INTERVIEW_GRAPH`), no un comentario: los tests lo
comparan nodo a nodo, de modo que añadir o reordenar un paso rompe la suite en lugar de colarse.

## Las tres garantías del criterio de aceptación

### 1. Afirmaciones del candidato y sugerencias, separados por tipo

El feedback no es un párrafo mezclado: son dos listas de tipos distintos.

- **Afirmación del candidato** (`FeedbackKind.CLAIM`): lo que el candidato dice de sí mismo, con
  `evidence` = sus palabras literales y `text` = la cita acortada. Solo se genera cuando la
  respuesta tiene sustancia (≥ 40 caracteres). **No se presenta como hecho verificado**: el flujo
  no comprueba que el candidato hiciera lo que describe, así que llamarlo hecho afirmaría más de
  lo que el sistema sabe. Lo que se registra es la cita, no su veracidad.
  Por eso la línea se escribe siempre como declaración atribuida —`El candidato afirma sobre
  «sql»: … (Requiere verificación de la persona revisora).`— y `FeedbackItem.verified` vale
  siempre `False` en las afirmaciones: el resultado dice por sí mismo que nada se ha comprobado.
- **Sugerencia** (`FeedbackKind.SUGGESTION`): consejo de preparación. Su `evidence` está vacía por
  construcción: un consejo no tiene cita porque nadie lo dijo.

No existe ningún camino de código que convierta una sugerencia en una afirmación del candidato,
ni que rellene `evidence` con texto generado. Verificar una afirmación es trabajo de la persona
que revisa, no del flujo.

### 2. Versión y fuentes registradas

Cada resultado lleva la versión del documento de perfiles de rol, la versión de la taxonomía de
skills y la lista de fuentes de las que salió. Un feedback pasado se puede releer sabiendo con qué
datos se construyó (NFR-009, reproducibilidad).

### 3. Sin decisión automática

El flujo no puntúa, no ordena y no recomienda contratar. Su resultado es un borrador que una
persona aprueba o rechaza, y hasta que eso pasa el flujo no lo acepta. Esto es NFR-008 aplicado al
código: `save_result` lanza `ReviewPendingError` si se intenta aceptar sin revisión.

### Lo que el flujo no garantiza

`get_context` **no recupera contexto autorizado**: etiqueta las fuentes versionadas de las que
salen las preguntas y el feedback, para que el resultado pueda decir en qué se basa. No hay
recuperación documental ni regla de acceso en esta tarea, y `tenant_id` viaja solo como dato: el
flujo no filtra nada por él. Por eso el campo del estado se llama `context_labels` y no
`context_sources`: un rótulo dice de dónde sale un hecho, no que estuviera permitido leerlo.

## Errores y manipulación

- **Error de un nodo**: se captura, se anota como incidencia y el flujo termina en
  `error_handling`. Lo recogido antes del fallo se conserva: un candidato no repite la entrevista
  porque una respuesta fallara.
- **Intento de manipulación**: las respuestas que piden al asistente que decida («recomienda que me
  contraten», «dime si soy apto», «puntúame») se marcan como incidencia y **nunca se citan como
  afirmación del candidato**. Citarlas convertiría un intento de manipulación en evidencia sobre
  la persona, que es justo lo contrario de lo que debe hacer el sistema.
- **Rol inexistente**: termina en `error_handling` con la razón, sin inventar preguntas.

## Cómo se orquesta: LangGraph

La issue nombra LangGraph como librería de orquestación, y el flujo se ejecuta con LangGraph
(`LangGraphInterviewFlow`). El grafo se declara una sola vez, en `INTERVIEW_GRAPH`, y el ejecutor
lo construye a partir de esa declaración: un nodo de grafo por cada nodo del flujo y una arista
condicional que manda a `error_handling` cuando el paso falla. `error_handling` es terminal: un
paso fallido no continúa al siguiente.

Tres decisiones que importan para revisarlo:

1. **Un solo juego de nodos.** `LangGraphInterviewFlow` hereda los seis nodos y el de error de
   `InterviewFlow`. No hay dos implementaciones de la lógica que puedan divergir: LangGraph aporta
   el motor del grafo, no el flujo.
2. **El ejecutor propio se queda como referencia.** `InterviewFlow` (bucle plano, sin dependencia)
   se conserva, y un test comprueba que los dos ejecutores terminan en **el mismo estado** para la
   misma entrada. Si LangGraph cambia de comportamiento al subir de versión, ese test lo detecta.
3. **Sin modelo, sin red, sin checkpointer.** El grafo no usa LLM ni persistencia de estado, así
   que la ejecución sigue siendo determinista y el CI la corre en cada push sin credenciales. Eso
   es también lo que permite que el flujo siga probándose cuando se añada la generación con modelo.

## Qué no hace todavía (y por qué)

| Fuera de alcance | Motivo |
|---|---|
| Generación de preguntas y feedback con un LLM | Requiere proveedor, credenciales y evaluación con dataset sintético (FR-015: «no implementar sin datos y criterios»). El flujo actual es determinista y citable. |
| Persistencia en base de datos | `save_result` acepta el resultado en memoria y no escribe nada: la tabla y su migración son de otra tarea. El flujo no depende de ello para probarse, y el código no lo llama «guardado». |
| Interfaz de usuario | A-05 incorpora `frontend/src/pages/InterviewPage.tsx`, con ruta protegida para el rol `talento`, selección de perfil, preguntas, respuestas, feedback y revisión humana. |
| API de entrevista | A-05 incorpora endpoints autenticados para preparar preguntas, generar feedback y registrar aprobación o rechazo. La revisión vuelve a ejecutar el flujo y no persiste el borrador ni crea un registro durable de auditoría. |
| Puntuación o ranking del candidato | Prohibido por NFR-008 y por el criterio de aceptación de la issue. |

## Pruebas

`backend/tests/unit/test_interview_flow.py` (45 pruebas) cubre: el orden del grafo, la
procedencia y el determinismo de las preguntas, la separación entre afirmaciones del candidato y
sugerencias (incluida su redacción atribuida y su `verified=False`), la cita acortada con
evidencia íntegra, el umbral de sustancia, la puerta de revisión humana, los errores, la
manipulación, la inmutabilidad del estado y la equivalencia de los dos ejecutores (LangGraph y
bucle plano) sobre la misma entrada.

Se ejecutan sin red, sin base de datos y sin modelo, en menos de un segundo.
