# ADR-0005 — Matching explicable y entrenamiento responsable

- Estado: Aceptado

Construir primero una línea base reproducible que combina filtros legítimos, similitud semántica y evidencia de competencias/proyectos. La explicación se genera a partir de datos estructurados y factores efectivamente usados, no de una justificación libre inventada por un LLM.

No confundir score normalizado con probabilidad de contratación. Para usar el término “modelo de ranking entrenado”, debe haber dataset etiquetado con origen y derechos conocidos, separación train/validation/test, baseline, métricas de ranking (p. ej. NDCG@k/Recall@k/MRR apropiadas), análisis de subgrupos/errores, versión y model card. Si no hay datos apropiados, entregar baseline explicable y documentar la brecha.

No utilizar atributos sensibles ni proxies como objetivos de ranking. La auditoría de equidad debe revisar posibles efectos de características no obvias. Mantener humano en el bucle.

## Addendum de implementación S-09: conector GitHub opcional

La vista previa de GitHub es una ayuda opcional al alta manual de S-06. La persona pega la URL de
un único repositorio público; el servidor acepta `github.com` y `www.github.com` por HTTPS,
normaliza `.git` y barra final y construye las rutas exclusivamente en `api.github.com` después
de validar owner y repo. No se listan repositorios ni se requieren scopes, credenciales o tokens
de GitHub. Las peticiones son GET, no siguen redirecciones, esperan como máximo 3 segundos cada
una y limitan cada respuesta a 256 KB. GitHub aplica su límite público no autenticado (60
peticiones por hora por IP, según la [documentación oficial de GitHub](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)); una vista previa completa puede consumir hasta tres peticiones, por lo que el límite teórico es de 20 vistas previas por hora e IP. No se reintenta automáticamente.

Se consultan los metadatos del repo, su mapa de lenguajes y el README; se recortan el README a
20.000 caracteres y los textos de metadatos a sus límites de esquema. Solo se exponen nombre,
descripción, lenguajes, topics, fechas y README. No se solicitan colaboradores ni datos de
identidad. El formulario puede sugerir nombre, descripción, stack, fuente y fecha; no crea ni
guarda nada hasta la confirmación de la persona, y deja el rol para que lo complete. Un fallo,
timeout, repo privado/inexistente, rate limit, respuesta inválida o flag desactivado deja intacto
el formulario manual. `SKILLMATCH_GITHUB_CONNECTOR_ENABLED=false` desactiva las consultas para la
demo. La vista previa no se persiste ni mantiene historial: solo se persisten los campos que la
persona revise y envíe al alta S-06 y las propuestas de evidencia que el flujo de S-06 genere.

Este addendum registra el comportamiento implementado para US-11 / FR-007, bajo D-04: una
dependencia externa nunca bloquea la entrada manual. La integración es solo una sugerencia de
captura, no una fuente verificada ni una inferencia automática de competencias.
