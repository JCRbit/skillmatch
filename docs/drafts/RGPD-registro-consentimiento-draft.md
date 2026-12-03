# Borrador — Issue técnica: primera capa RGPD + consentimiento trazable en registro

> **Estado:** borrador para crear issue. **No publicar en GitHub sin confirmación.**  
> **Owner sugerido:** Frontend + Backend · **Reviewer:** Vanessa (PO) / privacidad  
> **Relacionado:** NFR-007, D-03, FR-008, `docs/SECURITY_PRIVACY.md`, borrador `RGPD-baseline-doc-draft.md`.

## Título propuesto

`[P-XX/NFR-007] Primera capa RGPD y consentimiento trazable en registro`

## Historia / requisito

Como usuario que se registra en SkillMatch, quiero ver información clara sobre el tratamiento de mis datos y dar un consentimiento explícito, para entender la finalidad y ejercer mis derechos.

## Alcance

- Añadir **primera capa** en flujo de registro (talento/empresa): responsable, finalidad, legitimación, destinatarios, derechos, enlace a información adicional/política completa.
- Añadir **checkbox desmarcado y obligatorio** antes de completar registro.
- Guardar **traza mínima** de aceptación: versión de términos/política, timestamp UTC, estado de aceptación, identificador de usuario.
- Exponer política completa por enlace/ruta interna (contenido adaptado, revisado por PO/legal).

## Fuera de alcance (para no inflar)

- Texto legal definitivo sin revisión PO/legal.
- Gestión completa de derechos ARSOPL en UI (puede ser issue aparte).
- IP como prueba por defecto; solo incluir si se justifica minimización/base legal y se documenta.
- Cookies/banner complejo si no aplica al flujo actual.

## Criterios de aceptación

- [ ] El registro muestra primera capa visible antes de enviar.
- [ ] El checkbox de aceptación está **desmarcado por defecto** y es obligatorio.
- [ ] El enlace a política completa funciona y el contenido es el aprobado para el entorno.
- [ ] Backend rechaza registro sin aceptación explícita.
- [ ] Se persiste traza mínima: `terms_version` (o equivalente), `terms_accepted_at` (UTC), `accepted_terms=true`.
- [ ] No se guardan datos innecesarios; no se loguea texto sensible ni PII innecesaria.
- [ ] Tests: API rechaza sin consentimiento, acepta con consentimiento, guarda traza; frontend muestra checkbox/enlace.
- [ ] Docs actualizadas: `SECURITY_PRIVACY.md` y/o `docs/privacy/`.

## Propuesta técnica (a validar con arquitectura)

### Datos mínimos

```text
accepted_terms: bool (required true)
terms_version: string (ej. "privacy-v1")
terms_accepted_at: datetime UTC
```

Opcional solo si justificado:
```text
terms_accepted_ip: string/ip - NO por defecto; requiere justificación de minimización.
```

### API

- Extender `RegisterRequest` con campos de consentimiento explícito (nombres a definir por contrato).
- Validar `accepted_terms == true` y `terms_version` soportada.
- No romper clientes existentes sin versionado/migración acordada.

### Frontend

- Bloque de primera capa visible en registro.
- Checkbox desmarcado + texto claro + link a política.
- Error accesible si falta aceptación.

## Dependencias / riesgos

- Depende de contenido legal aprobado (borrador RGPD baseline).
- Cambia contrato de registro: requiere actualizar OpenAPI, tipos frontend, tests y trazabilidad.
- Riesgo de sobre-recolección si se añade IP sin justificación.

## Definition of Done (si se implementa)

- [ ] Tests añadidos/actualizados; lint y typecheck en verde.
- [ ] Revisión humana (PO/legal para texto; tech para implementación).
- [ ] Trazabilidad y docs/ADR actualizados si cambia comportamiento.
- [ ] Sin datos reales, secretos ni tokens.
- [ ] PR referencia issue con `Refs`/`Closes` según corresponda.