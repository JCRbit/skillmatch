# ADR-0005 — Matching explicable y entrenamiento responsable

- Estado: Aceptado para la línea base determinista M-01/M-02; la evolución semántica y cualquier modelo entrenado siguen sujetas a evaluación.

Construir primero una línea base reproducible que combina filtros legítimos, similitud semántica y evidencia de competencias/proyectos. La explicación se genera a partir de datos estructurados y factores efectivamente usados, no de una justificación libre inventada por un LLM.

No confundir score normalizado con probabilidad de contratación. Para usar el término “modelo de ranking entrenado”, debe haber dataset etiquetado con origen y derechos conocidos, separación train/validation/test, baseline, métricas de ranking (p. ej. NDCG@k/Recall@k/MRR apropiadas), análisis de subgrupos/errores, versión y model card. Si no hay datos apropiados, entregar baseline explicable y documentar la brecha.

No utilizar atributos sensibles ni proxies como objetivos de ranking. La auditoría de equidad debe revisar posibles efectos de características no obvias. Mantener humano en el bucle.
## Aplicación en M-01/M-02

La primera implementación registrada es una ficha determinista por requisito, compartida por
las consultas de empresa y candidato. No produce un score global ni una probabilidad de
contratación. Los requisitos esenciales y deseables muestran estado, fuente, fecha y explicación;
las condiciones objetivas quedan en una lista separada. La cobertura cuenta requisitos de skills
con alguna fuente de evidencia evaluable sobre el total de requisitos esenciales y deseables. Si
no hay requisitos, se devuelve `ratio: null`.

M-02 persiste cada versión efectiva como snapshot en `match_runs`, con pareja candidato–vacante,
versión de reglas, huella de entradas, fecha y ficha explicable. Una clave de idempotencia única
evita duplicados ordinarios ante consultas concurrentes; un recálculo explícito conserva una
ejecución histórica adicional. Las lecturas comparan la huella con las entradas actuales y marcan
los snapshots antiguos como obsoletos. La retención del historial sigue el ciclo de vida de los
perfiles y vacantes mediante borrado en cascada.

La cobertura informa de disponibilidad de evidencia, nunca de idoneidad general. La ausencia de
evidencia conserva el estado `pending`; no se rechaza automáticamente a ninguna persona. La
decisión de selección permanece bajo supervisión humana.

## Consecuencias y límites

- `RULE_VERSION` debe cambiar cuando cambie el comportamiento de evaluación para que los
  resultados anteriores se distingan de los nuevos.
- La unicidad de la clave de idempotencia es una garantía de base de datos; la aplicación vuelve
  a leer y devolver la ejecución ganadora cuando una inserción concurrente pierde la carrera.
- Los estados por requisito son información de apoyo y no deben convertirse en umbrales de
  rechazo automático.
- La implementación no valida calidad predictiva, equidad estadística ni impacto laboral. Eso
  requerirá datos etiquetados con derechos conocidos, evaluación documentada y revisión humana.
