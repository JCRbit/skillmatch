# Gobernanza de IA, matching y revisiÃ³n humana

## Uso previsto

Asistir a candidatos y empresas a descubrir compatibilidad de competencias, comprender evidencias y preparar entrevistas. La herramienta no debe determinar automÃ¡ticamente la contrataciÃ³n ni emitir rechazos definitivos. Esta definiciÃ³n de uso previsto debe mantenerse alineada con el comportamiento y la UI reales.

## Riesgo regulatorio

Los sistemas destinados a selecciÃ³n/reclutamiento pueden entrar en categorÃ­as de alto riesgo bajo el Reglamento de IA de la UE segÃºn finalidad y uso. La clasificaciÃ³n, obligaciones aplicables, calendario de aplicaciÃ³n y excepciones deben verificarse con asesoramiento cualificado y la versiÃ³n vigente del Reglamento antes de un despliegue real. No afirmar que basta una auditorÃ­a tÃ©cnica o el â€œhuman in the loopâ€ para cumplir.

## Registro de sistema/modelo

Para cada componente AI documentar:

- nombre, finalidad, owner, versiÃ³n/model/provider, hash de configuraciÃ³n/prompts;
- datos de entrada/origen, base de acceso/consentimiento y retenciÃ³n;
- features usados, quÃ© no usa, idioma, limitaciones y condiciones de fallo;
- evaluaciÃ³n del matching/ranking, resultados y subgrupos donde sea apropiado/legal;
- amenazas y mitigaciones, acceso humano, logging y proceso de override;
- momento y criterio para revisiÃ³n/reentrenamiento/desactivaciÃ³n.

## Matching responsable

- Priorizar evidencia de skills/proyectos verificables frente a proxies de pedigree (universidad, marca de empresa, aÃ±os de experiencia).
- No inferir gÃ©nero, edad, origen, salud, personalidad o atributos sensibles desde nombre, foto, idioma o repositorio.
- No usar diversidad/cultura como un score opaco. Si se incluyen preferencias de entorno, deben ser explÃ­citas, legÃ­timas y auditadas.
- Mostrar factores con evidencias y huecos: â€œno se encontrÃ³ evidenciaâ€ no significa â€œno sabe hacerloâ€.
- Exponer escala del score y lÃ­mites; nunca llamarlo probabilidad de Ã©xito sin calibraciÃ³n validada.
- Mantener decisiÃ³n humana final, posibilidad de corregir datos y registrar el override y motivos cuando se use.
- Auditar errores y posibles diferencias de impacto, con separaciÃ³n y gobernanza adecuada de datos demogrÃ¡ficos.

## MÃ©tricas de evaluaciÃ³n

Retrieval: Recall@k, Precision@k, MRR/NDCG@k con conjunto etiquetado por evaluadores y guÃ­a de anotaciÃ³n.
Ranking: NDCG@k/MRR, tasa de false negative por skills, cobertura, estabilidad y anÃ¡lisis por idioma/familia de puestos.
Equidad: diferencias de resultados/errores por subgrupo solo si existe base legal y estadÃ­stica suficiente; interpretar con cautela y no prometer paridad matemÃ¡tica universal.
RAG: factualidad respecto al corpus, citas correctas, refusal when unsupported, leakage/ACL tests e inyecciÃ³n adversarial.
UX: tiempo de cribado de baseline frente a asistido, tasa de correcciÃ³n manual, abandono y satisfacciÃ³n. Estudiar objetivo -60% con metodologÃ­a definida; no presentarlo como hecho.

## Model card mÃ­nima

1. PropÃ³sito/uso previsto y usos prohibidos.
2. Datos de evaluaciÃ³n y derechos/origen.
3. Modelo/embedding/ranking y configuraciÃ³n.
4. MÃ©tricas con intervalos/muestras/limitaciones.
5. AnÃ¡lisis de errores y fairness.
6. SupervisiÃ³n/override y logging.
7. Privacidad/retenciÃ³n.
8. Riesgos conocidos y mitigaciones.
9. Versionado, fecha, owner y plan de revisiÃ³n.

---

## 1. Registro de sistemas y componentes de IA (SkillMatch)

| Componente / Módulo | Finalidad y uso previsto | Estado / Versión | Datos de entrada y privacidad | Límites y supervisión humana |
|---|---|---|---|---|
| **Normalización y taxonomía de skills** (S-01 / S-02) | Mapear habilidades declaradas y alias/falsos amigos a catálogo curado (~80 skills, referencia ESCO). | Activo en base / evaluación en curso | Texto de skills/proyectos sintéticos sin PII directa; sin inferencia sensible. | Errores de ambigüedad o falsos amigos requieren revisión o corrección explícita del usuario. |
| **Adaptador de embeddings e índice** (E-01) | Generar vectores densos locales/configurables y recuperar candidatos/fragmentos con filtros explícitos. | Preparación / benchmark (hashing-ngrams-v1, 256 dims) | Corpus sintético; prohibido guardar PII en metadata del índice. | Embeddings no sustituyen reglas de elegibilidad ni filtros de privacidad/ACL. |
| **Motor de matching híbrido y explicabilidad** (Fase A / MATCHING_EVALUATION.md) | Calcular encaje por requisito, **cobertura de evidencia** (cubiertos / evaluados) y 3 pasos accionables. | Baseline determinista / sin modelo entrenado en producción | Perfil estructurado, evidencias confirmadas y vacante; sin proxies sensibles. | **No** es probabilidad de contratación ni decisión automática; siempre requiere criterio humano. |
| **Asistente RAG de oferta/empresa** (A-01 prep) | Responder consultas acotadas a documentación autorizada del tenant con citas y rechazo explícito si falta contexto. | Esqueleto de preparación con ACL y grounding guards | Fragmentos filtrados por 	enant_id; rechazo explícito (NO_KNOWLEDGE_ANSWER) sin fuentes. | Nunca cita ni recupera fuera del 	enant_id; responde "no lo sé" si no hay base autorizada. |
| **Preparador de entrevistas / asistencia de flujo** (FR-014–FR-015 / Apply Copilot) | Apoyar preparación de entrevista o sugerencias estructuradas sin envío automático externo. | En diseño / diferido en auto-envío | Entradas acotadas al contexto autorizado; sin scraping ni envío automático. | Requiere revisión humana obligatoria; prohibido operar cuentas externas o decidir candidaturas. |

---

## 2. Evaluación GDPR y EU AI Act: límites y salvaguardas

- **Reglamento de IA de la UE (EU AI Act — Anexo III):** los sistemas de apoyo en selección, cribado o empleabilidad pueden encuadrarse en categorías de alto riesgo según su finalidad y uso real. SkillMatch se diseña bajo salvaguardas estrictas: **cero decisiones automatizadas de contratación o descarte** (NFR-008), trazabilidad de decisiones/eventos, evaluación sobre datos sintéticos y **supervisión humana obligatoria**.
- **GDPR / LOPDGDD y privacidad por diseño:**
  - **Minimización y *blind hiring*:** en descubrimiento inicial, las empresas acceden únicamente a vistas seudonimizadas por lista blanca (*allowlist*), sin exponer identidad ni contacto prematuro.
  - **Consentimiento e interés mutuo:** la liberación de datos de contacto exige interés mutuo verificado en servidor, consentimiento explícito y registro en auditoría (B-05 / B-08).
  - **Borrado y retirada (AUDIT_AND_LIFECYCLE.md):** las acciones de retirada o borrado deben propagarse y dejar traza auditable sin almacenar PII libre en logs.
- **Límites honestos no negociables:**
  - Un score normalizado o una **cobertura de evidencia** (equisitos cubiertos / requisitos evaluados) **no** equivale a probabilidad de éxito ni de contratación.
  - La hipótesis de reducción del **60 %** en tiempo de cribado inicial es una métrica experimental a medir en pruebas controladas, nunca un resultado garantizado.
  - No se emplean CVs reales sin base legal, *scraping* no autorizado ni *auto-apply*.

---

## 3. Matriz de evaluación ética y mitigación de sesgos

| Riesgo ético / de sesgo | Escenario o fallo potencial | Medida preventiva y control técnico | Criterio de verificación / prueba |
|---|---|---|---|
| **Proxies de procedencia o antigüedad** | Favorecer perfiles por nombre, institución, género, edad o años genéricos en lugar de evidencia. | Evaluar por requisitos de competencia y evidencias confirmadas por el usuario; excluir atributos sensibles. | Batería de pruebas contrafactuales (E-04) y casos equivalentes con distintos datos/nombres. |
| **Falsos amigos o ambigüedad lingüística** | Confundir términos similares entre ES/EN o en dominios técnicos (*false friends*). | Catálogo curado con normalización explícita (S-01/S-02) y casos de prueba multilingües. | Tests unitarios y de evaluación con casos bilingües, falsos amigos y campos incompletos. |
| **Falsa precisión o efecto *black box*** | Interpretar un indicador o porcentaje como verdad absoluta o decisión final del sistema. | Exponer desglose por requisito, huecos explícitos ("sin evidencia confirmada") y regla NFR-008. | Revisión de UI/API (MATCHING_EVALUATION.md) y guion de demo verificando ausencia de scores opacos. |
| **Fuga entre tenants o alucinación** | Filtrar información de otro inquilino o inventar respuestas sin respaldo documental. | Filtro estricto por 	enant_id (A-01), citas obligatorias y rechazo explícito cuando no hay contexto. | Pruebas unitarias de rechazo *cross-tenant* y batería adversarial (A-06) de *grounding* e inyección. |
| **Opacidad en borrado o cambio de estado** | Dejar datos residuales o estados inconsistentes tras revocar consentimiento o retirar evidencia. | Transacciones auditadas, invalidación/propagación documentada y pruebas de reconciliación de estados. | Tests de ciclo de vida/auditoría (B-08) y reconciliación de estados de evidencia (S-07). |

---

## 4. Model Card — Motor de matching de SkillMatch (Baseline Fase A)

1. **Propósito, uso previsto y usos prohibidos:** apoyar el descubrimiento transparente de encaje por requisito entre perfiles junior (Backend, Frontend, QA Automation) y vacantes, mostrando evidencias confirmadas y carencias. Prohibido su uso como decisión automática de contratación, descarte o perfilado psicológico/biométrico.
2. **Datos de evaluación, derechos y origen:** en fase de desarrollo/demostración se emplean exclusivamente **datos sintéticos** sin PII real, cubriendo casos claros, difíciles, bilingües, falsos amigos, vacantes/perfiles incompletos y pruebas contrafactuales.
3. **Arquitectura, embeddings/ranking y configuración:** enfoque baseline en **Fase A** (sin entrenamiento supervisado de ranking en producción; el ranking aprendido en **Fase B** solo procede si existe dataset válido, etiquetado y sin fuga de datos). Combina recuperación/filtros explícitos y evaluación por requisito con ponderaciones documentadas como hipótesis.
4. **Métricas, intervalos y limitaciones:** se evalúan recuperación (Recall@k, Precision@k, MRR/NDCG@k), cobertura de requisitos, coherencia de explicaciones y latencia separada por etapa (p50/p95/p99, objetivo de recuperación vectorial < 300 ms bajo configuración documentada). Limitado al tamaño y variedad del corpus sintético; no mide probabilidad real de contratación.
5. **Análisis de errores y equidad:** revisión de falsos negativos por habilidad, sensibilidad a variaciones contrafactuales y casos límite (E-04). Las comparativas por subgrupos solo se realizan cuando exista base legal y muestra estadísticamente pertinente, evitando promesas de paridad matemática absoluta.
6. **Supervisión humana, override y logging:** toda decisión final corresponde a personas (NFR-008). Los usuarios pueden revisar/retirar evidencias y corregir información, quedando los eventos relevantes registrados con trazabilidad auditable.
7. **Privacidad y retención:** diseño *privacy-by-design* con *blind hiring* inicial, liberación de contacto solo tras interés mutuo verificado y alineación con las políticas de retención/borrado del proyecto (SECURITY_PRIVACY.md y AUDIT_AND_LIFECYCLE.md).
8. **Riesgos conocidos y mitigaciones:** posible ambigüedad léxica en descripciones libres, latencia variable en llamadas externas/LLM y riesgo de sobreinterpretación del indicador por usuarios finales; mitigado mediante normalización curada, medición separada de latencia y explicaciones explícitas por requisito.
9. **Versionado, fecha, owner y plan de revisión:** baseline Fase A (R-01, diciembre 2026); **Owner:** Vanessa García (PO / AI Governance). Revisión obligatoria ante cambios en taxonomía/reglas de scoring, incorporación de datasets o modelos nuevos, o cierres de hito (M3 / MG).
