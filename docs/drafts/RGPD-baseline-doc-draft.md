# Borrador — RGPD baseline (documentación/compliance)

> **Estado:** borrador para revisión de PO/legal. **No es asesoría legal ni declaración de cumplimiento.**  
> **Owner sugerido:** Vanessa (PO) · **Revisores:** legal/privacidad antes de datos reales.  
> **Relacionado:** `docs/SECURITY_PRIVACY.md`, NFR-007, D-03, FR-008, ADRs de privacidad/consentimiento.

## Objetivo

Preparar la base documental RGPD para SkillMatch en un escenario de **tratamiento de bajo riesgo**, antes de usar datos reales. La herramienta AEPD **Facilita RGPD** se usará como punto de partida para generar borradores, que deberán revisarse y adaptarse a los tratamientos reales de SkillMatch.

## Alcance

- Tratamientos previstos (bajo riesgo, a validar): cuenta de usuario, perfil candidato/empresa, skills, matching, consentimiento, visibilidad, logs técnicos mínimos.
- Fuera de alcance / validar aparte: datos de alto riesgo, categorías especiales, decisiones automatizadas con efectos jurídicos/significativos, tratamiento masivo, datos de menores, transferencias internacionales no evaluadas.

## Entregables propuestos

| Entregable | Fuente base | Ubicación propuesta | Responsable | Estado |
|---|---|---|---|---|
| Registro de Actividades de Tratamiento (RAT) | Facilita RGPD + revisión interna | `docs/privacy/rat.md` o formato aprobado | PO + legal | Pendiente |
| Cláusula informativa primera capa (registro) | Facilita RGPD adaptada | `docs/privacy/primera-capa-registro.md` + UI | PO/legal + frontend | Pendiente |
| Política de privacidad completa | Facilita RGPD adaptada | `docs/privacy/politica-privacidad.md` | PO + legal | Pendiente |
| Aviso legal (si aplica) | Facilita RGPD / criterio legal | `docs/privacy/aviso-legal.md` | PO + legal | Pendiente |
| Cláusulas encargados de tratamiento | Facilita RGPD / contratos proveedores | `docs/privacy/encargados.md` | PO + legal | Pendiente |
| Anexo medidas técnicas/organizativas | Facilita RGPD + `SECURITY_PRIVACY.md` | `docs/privacy/medidas-seguridad.md` | Tech + PO | Pendiente |

## Contenido mínimo a adaptar a SkillMatch

- **Responsable:** identidad real del responsable (no placeholder).  
- **Finalidades:** gestión de cuenta, perfil, matching, consentimiento, comunicaciones operativas; evitar finalidades no implementadas.  
- **Legitimación:** consentimiento cuando corresponda; ejecución de servicio/medidas precontractuales según aplique (validar con legal).  
- **Destinatarios/encargados:** proveedores reales (hosting, DB, email, LLM si aplica) solo tras aprobación; no incluir terceros inexistentes.  
- **Transferencias internacionales:** solo si existen y con base documentada.  
- **Plazos de conservación:** definir por tipo de dato (cuenta, perfil, logs, evidencias, backups).  
- **Derechos:** acceso, rectificación, supresión, oposición, limitación, portabilidad, retirada de consentimiento cuando aplique.  
- **Contacto:** canal real para ejercicio de derechos.

## Criterios de aceptación (doc)

- [ ] Documentos generados con Facilita RGPD para caso de bajo riesgo y adaptados a SkillMatch.
- [ ] Sin copiar texto de otras apps/productos; sin placeholders legales en versión final.
- [ ] Revisado por Vanessa/PO; marcado como pendiente de revisión legal antes de datos reales.
- [ ] Enlazado desde `docs/SECURITY_PRIVACY.md`.
- [ ] Mapa de tratamientos real: qué datos, finalidad, base, conservación, destinatarios, medidas.
- [ ] No se incluyen categorías especiales ni tratamientos de alto riesgo sin evaluación específica (DPIA si aplica).

## Riesgos / notas

- Facilita RGPD ayuda con bajo riesgo; no sustituye criterio legal ni DPIA cuando proceda.
- Cualquier uso de LLM/proveedores externos con datos personales requiere aprobación, minimización y disclosure.
- La trazabilidad de consentimiento debe evitar datos innecesarios (IP solo si justificada).