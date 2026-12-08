# ADR-0011 — Railway como plataforma de despliegue

- **Estado:** Adoptado operativamente.
- **Fecha:** 2026-12-07.
- **Ámbito:** Despliegue de SkillMatch.

## Contexto

SkillMatch necesita una plataforma de despliegue que permita ejecutar el frontend, el backend y PostgreSQL como servicios independientes, con conectividad entre ellos y comprobaciones de salud y disponibilidad.

El ADR-0009 propuso inicialmente un despliegue basado en un host Docker, Docker Compose y Caddy. Esa propuesta no describe la infraestructura que se está utilizando para el despliegue actual.

La Sprint Review C (4-5 de diciembre de 2026) registra un despliegue de frontend y backend en Railway, con comprobación satisfactoria de salud y disponibilidad de la base de datos.

El repositorio también conserva una configuración de Render (`render.yaml`) y el ADR-0010, relativos a una alternativa de preview que no representa la plataforma de despliegue adoptada actualmente.

## Decisión

Se establece Railway como plataforma de despliegue de SkillMatch.

La arquitectura desplegada utiliza:

- Un servicio frontend.
- Un servicio backend.
- Un servicio PostgreSQL vinculado al backend.
- Comprobaciones de salud y disponibilidad para verificar el estado del backend y su conexión con la base de datos.

Los dominios registrados para el despliegue son:

- Frontend: https://skillmatch-web.up.railway.app
- Backend: https://api-skillmatch.up.railway.app

La región registrada para los servicios es EU West.

## Evidencias de despliegue

La Sprint Review C registra:

- Frontend desplegado en Railway.
- Backend desplegado en Railway.
- Comprobación de `/health`.
- Comprobación de `/ready`, incluyendo la disponibilidad de PostgreSQL.
- Commit desplegado: `344d890098132ebca531d5703ff357fba4b9fe0a`.

Estas evidencias acreditan un despliegue funcional, pero no implican que todos los procedimientos operativos estén automatizados o verificados.

La comprobación realizada el 07/12/2026 confirmó que los endpoints `/version` del backend y `/version.json` del frontend devolvieron el mismo SHA:

`224a65e392739292cc8b8bddb79351325f893411`

Este SHA coincide con `main` tras el merge del PR #197.

## Consecuencias

- Railway es la referencia principal para los procedimientos de despliegue y operación.
- La configuración de servicios, variables y secretos debe mantenerse en Railway.
- Los procedimientos de comprobación deben incluir la salud del backend y su conexión con PostgreSQL.
- La documentación debe distinguir entre el despliegue vigente en Railway y las alternativas históricas.
- El procedimiento de rollback debe documentarse y verificarse expresamente antes de considerarlo operativo.

## Alternativas y antecedentes

### Host Docker

El ADR-0009 documenta una propuesta basada en un host Docker, Compose y Caddy. Se conserva como antecedente arquitectónico, pero no describe el despliegue vigente.

### Render

El ADR-0010 y `render.yaml` documentan una alternativa basada en Render. Se conservan como referencia histórica y no como procedimiento principal de despliegue.

## Pendiente de verificación

- Validar mediante una prueba controlada el procedimiento de rollback de aplicación.
- Verificar y documentar las variables de entorno configuradas en cada servicio.
- Documentar el procedimiento de recuperación ante fallos de PostgreSQL.
- Confirmar la política de copias de seguridad y restauración.

