# Flujo de entrevista inicial (A-03, FR-015, Brecha A)

Este documento fija el flujo mínimo que el brief oficial pide como «Sistema Multi-Agente:
implementación en LangGraph para agenciar la entrevista inicial y simular feedback
personalizado». Describe qué hace cada nodo, qué garantías da el flujo y qué queda fuera de su
alcance por decisión, no por olvido.

- Estado: implementado en `backend/src/skillmatch/modules/interview/`.
- Requisito: FR-015 de [REQUIREMENTS.md](REQUIREMENTS.md) (asistente de preparación de entrevistas).
- Issue: [A-03 — Flujo de entrevista inicial](https://github.com/JCRbit/skillmatch/issues/71).
- Criterio de aceptación: distingue hechos y sugerencias; registra versión y fuentes; no toma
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
| `generate_feedback` | Separa lo que dijo el candidato (hechos) de lo que conviene preparar (sugerencias). | `feedback` |
| `human_review` | Registra la decisión de una persona sobre el borrador. Sin aprobación, el flujo se detiene aquí. | `reviewed` |
| `save_result` | Acepta el resultado. Se niega si no hubo revisión humana. No persiste nada: la tabla y su migración son de otra tarea. | `result_accepted` |
| `error_handling` | Anota el fallo sin descartar lo recogido hasta ese momento. | `incidents`, `node` |

El orden del grafo es un dato del código (`INTERVIEW_GRAPH`), no un comentario: los tests lo
comparan nodo a nodo, de modo que añadir o reordenar un paso rompe la suite en lugar de colarse.

## Las tres garantías del criterio de aceptación

### 1. Hechos y sugerencias, separados por tipo

El feedback no es un párrafo mezclado: son dos listas de tipos distintos.

- **Hecho** (`FeedbackKind.FACT`): lo que dijo el candidato, con `evidence` = sus palabras
  literales y `text` = la cita acortada. Solo se genera cuando la respuesta tiene sustancia
  (≥ 40 caracteres).
- **Sugerencia** (`FeedbackKind.SUGGESTION`): consejo de preparación. Su `evidence` está vacía por
  construcción: un consejo no tiene cita porque nadie lo dijo.

No existe ningún camino de código que convierta una sugerencia en un hecho, ni que rellene
`evidence` con texto generado.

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
  hecho**. Citarlas convertiría un intento de manipulación en evidencia sobre la persona, que es
  justo lo contrario de lo que debe hacer el sistema.
- **Rol inexistente**: termina en `error_handling` con la razón, sin inventar preguntas.

## Por qué el ejecutor es propio y no LangGraph (todavía)

La issue nombra LangGraph como librería de orquestación. En esta tarea el grafo está implementado
como una máquina de estados determinista y el ejecutor propio se limita a decidir qué nodo va
después. **Esto es una desviación del requisito tal y como está escrito, no una decisión cerrada**:
queda pendiente de que la propiedad del producto y la revisión de IA acepten el alcance o pidan la
integración, que en tal caso iría en su propia tarea.

Los motivos de haberlo hecho así en esta entrega:

1. **El repositorio no depende de LangGraph** y el flujo tiene que correr en CI sin credenciales,
   sin red y sin un modelo externo. Un grafo determinista lo consigue hoy; un orquestador con
   dependencias, no.
2. **Lo que la issue pide es el flujo, no la librería.** Los nodos y su orden son el contrato, y
   están fijados por tests.
3. **Cambiar de ejecutor es barato y no toca la lógica**: los nodos son funciones
   `InterviewState -> InterviewState`. Sustituir `InterviewFlow` por un grafo de LangGraph es
   escribir otro ejecutor que llame a los mismos métodos.

Queda por tanto como decisión pendiente, no como deuda escondida: cuando se incorpore la
generación real de preguntas y feedback con un modelo, la orquestación se evaluará en una ADR
propia, con el coste de la dependencia y el requisito de que las pruebas sigan corriendo sin
credenciales.

## Qué no hace todavía (y por qué)

| Fuera de alcance | Motivo |
|---|---|
| Generación de preguntas y feedback con un LLM | Requiere proveedor, credenciales y evaluación con dataset sintético (FR-015: «no implementar sin datos y criterios»). El flujo actual es determinista y citable. |
| Persistencia en base de datos | `save_result` acepta el resultado en memoria y no escribe nada: la tabla y su migración son de otra tarea. El flujo no depende de ello para probarse, y el código no lo llama «guardado». |
| Interfaz de usuario | El flujo es de backend; la pantalla de entrevista es de frontend. |
| Puntuación o ranking del candidato | Prohibido por NFR-008 y por el criterio de aceptación de la issue. |

## Pruebas

`backend/tests/unit/test_interview_flow.py` (22 pruebas) cubre: el orden del grafo, la
procedencia y el determinismo de las preguntas, la separación hechos/sugerencias, la cita acortada
con evidencia íntegra, el umbral de sustancia, la puerta de revisión humana, los errores, la
manipulación y la inmutabilidad del estado.

Se ejecutan sin red, sin base de datos y sin modelo, en menos de un segundo.
