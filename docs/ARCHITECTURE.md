# Arquitectura objetivo (propuesta)

Estado: `PROPOSED`. No implementar la arquitectura a ciegas hasta completar auditoría legacy y aprobar ADRs.

## Contexto

```mermaid
flowchart LR
  U[Candidate / Company] --> WEB[React + TypeScript]
  WEB --> API[FastAPI REST]
  EXT[Apply Copilot - stretch] -. permissioned API .-> API
  API --> PG[(PostgreSQL - source of truth)]
  API --> Q[(Qdrant - derived vectors)]
  API --> R[(Redis queue - optional at first)]
  R --> W[Background worker: parse / ingest / embed]
  W --> PG
  W --> Q
  SRC[Approved job sources / GitHub API / CV upload] --> W
  API --> LLM[Embedding / LLM provider adapter]
  LLM --> API
```

## Límites de módulos

- `identity`: identidad, roles y autorización.
- `candidates`: perfiles, habilidades, preferencias, CV metadata y referencias de proyectos.
- `companies`: datos de organización y miembros.
- `jobs`: ofertas canonizadas, fuentes, expiración y duplicados.
- `ingestion`: conectores, frecuencia, normalización, trazas y errores.
- `documents`: uploads, parsing, almacenamiento temporal y retención.
- `github_evidence`: cliente API, límites de tasa, resultados enlazados y procedencia.
- `matching`: embeddings, filtros, candidatos top-k, ranking y explicación.
- `interactions`: intereses, match mutuo, etapas y acceso de contacto.
- `rag`: recuperación autorizada y generación con citas/fuentes.
- `agent_assist`: sugerencias editables de perfil, carta y preparación de entrevista. El flujo de entrevista inicial (`modules/interview/`, A-03) separa hechos de sugerencias, registra versión y fuentes, y no guarda nada sin revisión humana; ver [INTERVIEW_AGENT_FLOW.md](INTERVIEW_AGENT_FLOW.md).
- `audit`: eventos de acciones sensibles seudonimizados y solo de inserción (B-08, FR-018). Módulo hoja: no importa ningún otro. Ver [AUDIT_AND_LIFECYCLE.md](AUDIT_AND_LIFECYCLE.md).
- `lifecycle`: outbox de borrados y contrato de destinos de datos derivados (B-08, FR-019). Depende solo de `audit`; `candidates` depende de él y aporta el destino que limpia sus datos.
- `application_tracker`: registro manual/confirmado de candidaturas.
- `browser_extension`: producto opcional separado del backend principal.

## Fuentes de verdad

- PostgreSQL: datos canónicos, usuario, permisos, ofertas, interacción, consentimiento, auditoría y estado del trabajo.
- Qdrant: índice derivado de vectores con metadatos mínimos; eliminar/recalcular al actualizar o suprimir la fuente.
- Redis: cola/cache volátil; no es fuente de verdad.
- Object storage local/dev: solo para desarrollo. En despliegue real, definir un almacenamiento privado con control de acceso, expiración y cifrado.
- Logs: diagnósticos mínimos; nunca CV completo, tokens, prompts con PII por defecto o respuestas sensibles.

## API y seguridad

- API REST con OpenAPI y modelos Pydantic.
- Autorización servidor para todo recurso por usuario/empresa/tenant.
- Endpoints públicos limitados, límites de tasa y validación de uploads.
- No confiar en el frontend para la vista ciega ni el interés mutuo.
- Datos de terceros tratados como contenido, no como instrucciones (mitigación prompt injection).

## Flujo matching

1. Canonizar la oferta y el perfil autorizado.
2. Aplicar filtros estructurados estrictamente pertinentes (ubicación/modalidad, elegibilidad esencial si corresponde y explícita; nunca filtros discriminatorios).
3. Recuperar candidatos/ofertas por Qdrant y/o búsqueda textual.
4. Combinar con evidencia de skills/proyectos y el modelo/ranking aprobado.
5. Calcular explicación a partir de factores deterministas y evidencias disponibles; no permitir que el LLM invente factores.
6. Guardar modelo/config/versión relevantes; exponer incertidumbre y permitir corrección/override humano.

## RAG

- Retrieval includes the cosine similarity score in each chunk; low-confidence matches are excluded below `MIN_RETRIEVAL_SIMILARITY` (`0.25`), and the answer generator abstains if a score is absent, non-finite, or outside cosine's `[-1, 1]` range. The current hashing embedder is a deterministic baseline rather than a pretrained semantic model. The threshold therefore needs calibration against a representative relevance set before production tuning or swapping embedding providers.
- Corpus autorizado de páginas corporativas/ofertas/preguntas y fuentes identificadas.
- ACL aplicada antes de recuperar contexto, no solo después de generar la respuesta.
- El retriever local filtra `tenant_id` dentro del índice antes de calcular similitudes; la validación del servicio tras recuperar es defensa adicional. Entradas sin metadatos de fuente válidos se descartan.
- La respuesta extractiva aplica un umbral de similitud y devuelve los IDs exactos de los chunks usados. Sin una puntuación suficiente, IDs citables o contexto, responde «No lo sé»; las citas se limitan a esos chunks.
- La consulta se limita a 2.000 caracteres y la recuperación a 20 chunks. La puntuación coseno con el hashing embedder es un filtro de relevancia inicial, no una garantía semántica calibrada; cualquier cambio de modelo o umbral requiere evaluación propia de relevancia, abstención, citas y fuga entre tenants antes de habilitarse.
- Instrucciones del usuario separadas de documentos recuperados; documentos externos no pueden invocar herramientas.
- Respuesta con fuentes, fecha, fallback si hay evidencia insuficiente y tests de inyección.

## Rendimiento

- No calcular embeddings dentro de una petición de listado si pueden precomputarse al actualizar perfil/oferta.
- Medir p50/p95/p99; separar `embedding`, `vector retrieval`, `reranking` y `LLM generation`.
- Índices, caché y workers se añaden tras benchmark; el retrieval <300 ms se verifica sobre corpus y hardware documentados.

## Despliegue inicial

Monolito modular FastAPI + frontend React, PostgreSQL, Qdrant y worker cuando se requieran tareas persistentes. Docker Compose para local/integración; despliegue real con secretos, TLS, copias de seguridad, restauración probada, alertas y entornos separados. No usar microservicios antes de que exista una necesidad observada.

## Auditoría y ciclo de vida de datos (B-08)

Dirección de dependencias: `audit` ← `lifecycle` ← `candidates` (y `identity`, `companies`, `jobs` → `audit`). Un test de arquitectura la fija.

- Las operaciones sensibles escriben su evento de auditoría en la misma transacción que el cambio de negocio.
- El borrado de perfil y la retirada de consentimiento cambian las tablas de la aplicación y encolan un trabajo en la misma transacción; la API ejecuta una pasada del procesador tras la respuesta y al arrancar. La fila persistente permite retomar trabajos si el proceso se duerme o falla. `skillmatch-lifecycle --once` queda como recuperación manual opcional.
- Hoy no hay índice derivado externo; el único destino real es la base de datos de candidatos. Qdrant (ADR-0003) se integrará añadiendo un adaptador, sin cambiar el contrato.
