# ADR-0009 — Despliegue de la demo: un host Docker, Compose y Caddy, con imágenes por SHA

- Estado: **Propuesto** — pendiente de revisión humana (Luis) y de que el PO y Javi confirmen el alojamiento. Implementa la tarea `P-07` (issue #82) sobre lo publicado en `P-06`.

## Contexto

La demo del release candidate debe estar **accesible por URL**, con datos sintéticos, sin secretos expuestos y con **versión visible** y **vuelta atrás** a la imagen anterior (`DEPLOYMENT.md`, Nivel 3). El alojamiento concreto sigue siendo una decisión pendiente, así que el diseño no puede depender de un proveedor. Hay un backend (FastAPI), un frontend estático y PostgreSQL; no hay carga de producción real ni requisitos de alta disponibilidad.

## Decisión

1. **Un único host Docker** (una VM o un servidor pequeño) ejecuta `deploy/compose.demo.yaml`: `db`, `migrate` (una pasada de `alembic upgrade head`), `api` y `web`. Solo `web` publica un puerto.
2. **`web` es Caddy** con el frontend ya compilado dentro de la imagen y un *reverse proxy* hacia `api`. Así el navegador solo habla con **un origen**: no hay CORS que abrir, y `/health`, `/ready` y `/version` salen por la misma URL pública. HTTPS: o lo pone una plataforma/túnel delante, o Caddy lo obtiene solo si se define `SKILLMATCH_DOMAIN` (`deploy/compose.demo.tls.yaml`).
3. **Las imágenes se descargan por SHA completo** (las publicadas por `publish-image.yml`: API y web con el mismo tag). El host no construye nada ni recibe código fuente: el SHA es la versión, y `deploy.sh` comprueba que el label `org.opencontainers.image.revision` de cada imagen coincide con el tag antes de arrancarla.
4. **`deploy/deploy.sh` es el único camino** para desplegar y volver atrás: descarga y verifica, hace copia de la base de datos, migra, arranca y exige que `/ready` responda y que `/version` (API) y `/version.json` (web) informen del SHA pedido. Si no lo consigue, **vuelve solo** a la versión anterior.
5. **Las migraciones solo avanzan.** Volver al código anterior es seguro mientras el esquema no cambie; si el último despliegue movió la revisión de Alembic, `rollback` **se niega** hasta que alguien elija `--restore-db` (restaura la copia previa al despliegue; se pierden los datos posteriores) o `--code-only` (solo código; asume que el código antiguo tolera el esquema nuevo). Los cambios de esquema deben ser aditivos (expandir y luego contraer) para que el rollback de código siga siendo posible.
6. **Los secretos viven solo en el host** (`deploy/demo.env`, modo 600, ignorado por Git), nunca en imágenes, workflows ni argumentos de línea de comandos.

## Consecuencias

- Funciona en cualquier proveedor que dé una máquina con Docker; cambiar de alojamiento no cambia el procedimiento.
- Hay una sola máquina: sin alta disponibilidad y con un corte breve al desplegar (aceptable para una demo; no para producción comercial).
- El despliegue es manual (SSH al host). Automatizarlo desde GitHub Actions es posible pero exige decidir cómo autenticarse en el host (clave SSH restringida a `deploy.sh`); queda fuera de esta tarea por no multiplicar secretos antes de elegir el alojamiento.
- El reinicio al desplegar tira la sesión de quien esté probando; los tokens siguen siendo válidos (misma clave) pero hay segundos de indisponibilidad.

## Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| PaaS (Render, Fly.io, Railway...) | Depende de una cuenta y un proveedor aún sin elegir, y del modelo de cada uno para migraciones y rollback; el diseño actual se traslada a ellos si se decide |
| Kubernetes | Desproporcionado para una demo de un host; más superficie y más secretos |
| Frontend en un CDN/hosting estático y API aparte | Obliga a CORS, a dos URLs y a dos despliegues que pueden quedar en versiones distintas |
| Construir en el host desde el código | El host tendría código fuente y herramientas de compilación; el SHA dejaría de identificar bytes concretos |
| Desplegar por `latest` | No hay trazabilidad ni vuelta atrás fiable; `P-06` ya prohíbe `latest` |
