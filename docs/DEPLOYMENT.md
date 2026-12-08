# Estrategia de despliegue — SkillMatch

**Estado:** Entorno local reproducible y CI implementados. Railway es la plataforma de despliegue actual de la demo. El despliegue en un host Docker preparado en `[P-07]` se conserva como alternativa técnica. El preview en Render definido en `[P-08]` se conserva como configuración alternativa.

**Fecha de actualización:** 07/12/2026

## Nivel 1 — Entorno local reproducible

- `docker-compose.yml` con servicios: app (FastAPI + React build servido estáticamente o vía proxy), PostgreSQL, Qdrant, Redis (opcional) y worker (cuando se requiera).
- Datos sintéticos para pruebas; sin datos reales de candidatos ni empresas.
- Instrucciones en `docs/LOCAL_DEVELOPMENT.md`.
- Verificación: `docker compose up` arranca; tests pasan; datos sintéticos cargados.

## Nivel 2 — Integración y entrega continua (GitHub Actions)

- Workflow `ci.yml`: lint / typecheck / tests / scan de dependencias / validación de Compose y **build + smoke test de la imagen de producción** en cada PR (job `Infra`). Detalle en [`CI.md`](CI.md).
- Workflow `publish-image.yml` (`[P-06]`, issue #58; ampliado en `[P-07]` con la imagen web): publica las imágenes **API y web** en Docker Hub. Solo se lanza a mano (`workflow_dispatch`), solo desde `main`, solo si `CI · gate` está en verde para ese commit, y el job que publica espera la aprobación del entorno `docker-hub` (revisores obligatorios).
- Tag versionado por SHA = **SHA completo del commit** (`<namespace>/<repositorio>:<sha>`), el mismo para la imagen de la API y la web. No se publica `:latest`; el workflow se niega a sobrescribir un tag existente y, si una ejecución anterior solo llegó a subir una de las dos imágenes, sube la que falta sin tocar la otra. La inmutabilidad efectiva del tag requiere activar la política correspondiente en Docker Hub.
- La imagen probada es la imagen publicada: se construye una vez, se prueba (la API con `scripts/smoke_test_image.sh`: usuario no root, sin dependencias de desarrollo, `/health`, docs desactivadas y label de revisión; la web con `scripts/smoke_test_web_image.sh`: usuario no root, sin Node ni fuentes, cabeceras de seguridad, caché, proxy hacia `/api`, endurecida y de solo lectura) y solo entonces se hace `docker push` de las dos.
- Secretos configurados en GitHub (no en código), como *environment secrets* del entorno `docker-hub`: `DOCKER_HUB_USERNAME`, `DOCKER_HUB_TOKEN` (access token de Docker Hub con permiso de escritura sobre un único repositorio, nunca la contraseña). Variables `DOCKER_HUB_IMAGE` y `DOCKER_HUB_WEB_IMAGE` = `<namespace>/<repositorio>` (dos repositorios distintos); versión de uv fijada por defecto en `0.13.9` (variable opcional `UV_VERSION` para sobrescribirla).
- Verificación automatizada: el job `Infra` valida la construcción y las pruebas de humo de ambas imágenes. La primera publicación, la comprobación de los labels OCI en el registro y la verificación de las imágenes publicadas quedan sujetas a autorización y ejecución; no se consideran realizadas por el mero hecho de que CI pase.

### Puesta en marcha de la publicación de imágenes (una sola vez, requiere admin del repositorio)

1. En *Settings → Environments → New environment*, crear `docker-hub`: configurar **Required reviewers** (un compañero distinto de quien lanza el workflow; activar *Prevent self-review*) y **Deployment branches** limitado a `main`.
2. En ese entorno, configurar los secretos `DOCKER_HUB_USERNAME` y `DOCKER_HUB_TOKEN`, y las variables `DOCKER_HUB_IMAGE` y `DOCKER_HUB_WEB_IMAGE`. El namespace debe corresponder a los repositorios de Docker Hub elegidos; no se debe inventar.
3. En Docker Hub, crear los repositorios y, si el plan lo permite, activar la inmutabilidad de tags como segunda barrera (el workflow ya comprueba que el tag no exista).
4. Lanzar *Actions → Publish image → Run workflow* en `main`, aprobar el entorno y comprobar el resumen de la ejecución (tag, digest y commit).

### Contenido de las imágenes y trazabilidad

- Etapa `production` de `backend/Dockerfile`: Python slim, entorno virtual con dependencias de runtime bloqueadas por `uv.lock` (`--locked --no-dev`), paquete instalado sin modo editable, sin `uv` ni tests, usuario `app` (UID 10001), `HEALTHCHECK` sobre `/health`, `SKILLMATCH_ENVIRONMENT=production` por defecto (docs de la API desactivadas; la validación de ajustes rechaza `debug` y CORS `*`).
- Labels OCI `revision` (SHA), `created`, `source`, `title` y `description`, más la variable `SKILLMATCH_GIT_SHA` para que `[P-05]` pueda exponer la versión desplegada.
- Incluye `alembic.ini` y `alembic/` para ejecutar las migraciones desde la misma imagen: `docker run --rm --env-file <env> <imagen> alembic upgrade head` (el servicio `migrate` de `deploy/compose.demo.yaml` lo hace en cada despliegue del host Docker).

## Nivel 3 — Publicación y despliegue funcional

### Plataforma actual: Railway

Railway es la plataforma utilizada para el despliegue actual de la demo. La configuración y los procedimientos operativos se documentan en [`DEMO_RUNBOOK.md`](DEMO_RUNBOOK.md).

- **Frontend:** `https://skillmatch-web.up.railway.app`
- **Backend:** `https://api-skillmatch.up.railway.app`
- **Verificación:** durante la revisión Sprint Review C, realizada el 04/12/2026 y documentada el 05/12/2026, se comprobó el despliegue asociado al commit `344d890098132ebca531d5703ff357fba4b9fe0a`.
- **Readiness:** el endpoint `/ready` devolvió `status: ok`, incluida la comprobación de conexión con la base de datos.
- **Alcance de la evidencia:** estas comprobaciones acreditan que la aplicación estuvo desplegada y que los endpoints verificados respondieron correctamente. No acreditan por sí solas que se haya probado un rollback, una restauración de base de datos o un procedimiento de recuperación ante pérdida de datos.
- **Despliegue comprobado el 07/12/2026:** los endpoints `/version` del backend y `/version.json` del frontend devolvieron el SHA `224a65e392739292cc8b8bddb79351325f893411`, coincidente con `main` tras el merge del PR #197.

La configuración de Railway se gestiona desde el proyecto y los servicios configurados en su plataforma. No se debe asumir que existe un archivo `railway.toml` o `railway.json` versionado en el repositorio.

### Comprobaciones del despliegue en Railway

Los endpoints públicos utilizados para comprobar la aplicación son:

- `https://skillmatch-web.up.railway.app`: frontend.
- `https://api-skillmatch.up.railway.app`: backend.
- `https://api-skillmatch.up.railway.app/health`: comprobación de disponibilidad del proceso.
- `https://api-skillmatch.up.railway.app/ready`: comprobación de disponibilidad y conexión con la base de datos.

El resultado satisfactorio de `/ready` constituye evidencia de que la aplicación puede acceder a la base de datos en el momento de la comprobación. No sustituye a una prueba de backup y restauración.

### Migraciones de base de datos en Railway

La imagen del backend incluye Alembic y los archivos de migración, pero el comando `CMD` del Dockerfile arranca directamente Uvicorn. No ejecuta `alembic upgrade head`.

El script `backend/start_render.sh` sí ejecuta las migraciones antes de iniciar Uvicorn, pero está preparado para Render y no es utilizado por el comando de arranque configurado en Railway.

Por tanto, las migraciones en Railway requieren una ejecución independiente y controlada antes de desplegar versiones que introduzcan cambios de esquema. No se ha configurado ni verificado su ejecución automática en Railway.

### Rollback de la aplicación en Railway

Si un despliegue provoca un fallo de aplicación:

1. Abrir el proyecto SkillMatch en Railway.
2. Seleccionar el servicio afectado (`frontend` o `backend`).
3. Consultar sus despliegues y localizar la última versión que se haya comprobado como funcional.
4. Utilizar la opción `Rollback` desde el menú de acciones del deployment anterior, si está disponible.
5. Comprobar de nuevo el frontend, `/health` y `/ready`.
6. Revisar los logs de ambos servicios para confirmar que no persisten errores.

**Limitación importante:** volver a una versión anterior de la aplicación no revierte automáticamente los cambios realizados en el esquema de la base de datos. Antes de ejecutar una migración debe comprobarse su compatibilidad con la versión anterior de la aplicación. No se debe considerar probado el procedimiento de rollback hasta realizar una prueba controlada.

### Backup y recuperación de la base de datos en Railway

La disponibilidad de la base de datos durante la comprobación de `/ready` no demuestra que exista una estrategia de recuperación verificada.

Antes de considerar cubierta la recuperación de datos, hay que:

1. Comprobar en la configuración de Railway qué mecanismos de backup o recuperación están disponibles para la base de datos del proyecto.
2. Confirmar si existe recuperación a un punto en el tiempo (*Point-in-Time Recovery*, PITR), qué retención aplica y cuáles son sus condiciones.
3. Documentar la frecuencia y retención efectivas de las copias disponibles.
4. Realizar una prueba controlada de restauración en un entorno separado, sin sobrescribir la base de datos utilizada por la demo.
5. Verificar que la aplicación puede conectarse a la base de datos restaurada y que los datos esperados están presentes.

Hasta completar estas comprobaciones, la configuración efectiva de backups, la retención y la restauración deben considerarse pendientes de verificación. No se debe afirmar que existe una recuperación probada basándose únicamente en que Railway aloje la base de datos.

### Datos sintéticos

El conjunto de `data/synthetic/v1/` es sintético. El loader actual persiste candidatos, perfiles y skills, y valida pero aún no persiste empresas, vacantes ni proyectos. Sus cuentas no tienen contraseña y no pueden iniciar sesión.

El seed no se ejecuta automáticamente como parte del despliegue de Railway. Los comandos de carga y las limitaciones de los datos de demostración se describen en [`DEMO_RUNBOOK.md`](DEMO_RUNBOOK.md).

No se deben introducir datos reales de candidatos o empresas en la demo sin autorización y sin haber definido previamente las medidas de protección y tratamiento correspondientes.

### Comprobaciones

| Qué | Cómo |
|---|---|
| Frontend desplegado | Abrir `https://skillmatch-web.up.railway.app` |
| Backend disponible | Consultar `https://api-skillmatch.up.railway.app/health` |
| Backend y base de datos disponibles | Consultar `https://api-skillmatch.up.railway.app/ready` |
| Versión desplegada | Consultar el endpoint de versión documentado y comprobar el SHA del despliegue |
| Logs de aplicación | Revisar los logs de los servicios `frontend` y `backend` en Railway |
| Rollback de aplicación | Procedimiento manual desde Railway; prueba controlada pendiente |
| Recuperación de base de datos | Confirmar backups, retención y realizar una prueba de restauración; pendiente de verificación |

### Alternativa técnica: despliegue en un host Docker (`[P-07]`, issue #82)

El procedimiento de despliegue en un host Docker se conserva como alternativa técnica. No debe confundirse con el despliegue actual en Railway.

La decisión de diseño original está documentada en [ADR-0009](decisions/ADR-0009-demo-deployment.md). Los archivos relacionados son: `deploy/` (Compose, plantilla de entorno y `deploy.sh`), `frontend/Dockerfile` y `frontend/Caddyfile` (imagen web), `scripts/smoke_test_deployment.sh`, `scripts/smoke_test_web_image.sh` y `scripts/test_deploy.sh`.

Arquitectura prevista para esta alternativa:

    navegador ──HTTPS──▶ web (Caddy) ──/api, /health, /ready, /version──▶ api (FastAPI) ──▶ db (PostgreSQL)
                           └─ sirve el frontend compilado                    ▲
                           └─ /version.json                    migrate ─────┘ (alembic upgrade head, una vez)

- **Una URL, un origen.** `web` es el único servicio con puerto publicado; `api` y `db` solo existen dentro de la red de Compose. No hay CORS que abrir.
- **Versión visible.** `GET /version` (API) y `GET /version.json` (web) informan del SHA del commit; el despliegue solo se da por bueno si ambos coinciden con el pedido. Cada respuesta lleva `X-Request-ID` para seguirla en los logs.
- **Health.** `GET /health` (el proceso vive) y `GET /ready` (la base de datos responde), ambos accesibles desde fuera y usados por los *healthchecks* de Compose y por `deploy.sh`.
- **Imágenes por SHA.** `deploy.sh deploy <sha>` descarga `<DOCKER_HUB_IMAGE>:<sha>` y `<DOCKER_HUB_WEB_IMAGE>:<sha>` (las publica `publish-image.yml`) y comprueba que el label `org.opencontainers.image.revision` de cada una es ese SHA antes de arrancar nada.
- **Endurecimiento.** Contenedores sin capacidades (`cap_drop: ALL`), sistema de ficheros de solo lectura, `no-new-privileges`, usuarios no root, logs con rotación y base de datos sin puerto publicado.

#### Puesta en marcha del host (una sola vez)

Requisitos: una máquina Linux con **Docker Engine y Compose v2.20 o superior**, `curl`, `gzip` y `flock`. El alojamiento concreto es una decisión pendiente. Si Caddy debe obtener el certificado, se necesita un nombre DNS apuntando al host y los puertos 80 y 443 abiertos.

1. Clonar el repositorio en el host (solo se usan `deploy/` y `scripts/`; no hace falta el código de la aplicación) y entrar en él.
2. Ejecutar `cp deploy/demo.env.example deploy/demo.env && chmod 600 deploy/demo.env` y rellenar el fichero **en el host**:
   - `SKILLMATCH_API_IMAGE` / `SKILLMATCH_WEB_IMAGE`: los repositorios de las variables `DOCKER_HUB_IMAGE` y `DOCKER_HUB_WEB_IMAGE`, **sin tag**.
   - `SKILLMATCH_AUTH_SERVICE_SECRET`: generar con `openssl rand -base64 48 | tr -d '\n'` (mínimo 32 caracteres; la API se niega a arrancar con menos).
   - `POSTGRES_PASSWORD`: generar con `openssl rand -hex 24` (va dentro de una URL: solo caracteres seguros).
   - `SKILLMATCH_PUBLIC_URL`: la URL pública (sin barra final) para la prueba de humo final.
   - HTTPS propio: `SKILLMATCH_DOMAIN=<nombre DNS>`; detrás de un túnel o plataforma con TLS: dejarlo vacío (la web queda en `127.0.0.1:8080`).
3. Si el repositorio de Docker Hub es privado, ejecutar `docker login` con un token de **solo lectura**.
4. Publicar las imágenes (ver Nivel 2) y apuntar el SHA del commit que se quiere enseñar.

#### Desplegar

    deploy/deploy.sh deploy <sha-completo-de-40-caracteres>

Lo que hace, en orden, y en cada paso aborta **sin tocar lo que ya funciona** si algo falla:

1. Valida el SHA y el fichero de entorno (secretos largos y no de ejemplo; nada se imprime).
2. Descarga las dos imágenes y comprueba que su label de revisión coincide con el tag.
3. Si ya había una versión desplegada, hace una copia de la base de datos (`deploy/backups/`, modo 600, se conservan las 5 últimas).
4. Arranca la nueva versión: `migrate` aplica Alembic, luego `api` y `web`.
5. Espera (120 s) a que `/ready` responda y a que **API y web informen del SHA pedido**.
6. Ejecuta `scripts/smoke_test_deployment.sh` contra la URL pública (cabeceras, 401 sin token, docs de la API cerradas, CORS, bundle sin secretos...).
7. Si falla el paso 5 o el paso 6, **vuelve solo** a la versión anterior (restaurando la copia si la migración había cambiado el esquema), sale con estado 1 y lo deja en `history`.

Otros comandos: `status` (versión servida y contenedores), `history`, `backup`, `verify [sha]` y `seed`. `deploy.sh --help` los lista.

#### Volver a la imagen anterior (rollback)

    deploy/deploy.sh rollback                 # el último despliegue no cambió el esquema
    deploy/deploy.sh rollback --code-only     # sí lo cambió; el código anterior tolera el esquema nuevo
    deploy/deploy.sh rollback --restore-db    # sí lo cambió; se restaura la copia previa (se pierden datos posteriores)

- Es **exactamente la imagen anterior**, identificada por su SHA y verificada como en un despliegue normal. La inmutabilidad del tag depende de la política configurada en Docker Hub.
- Si el último despliegue movió la revisión de Alembic, `rollback` sin opción se **niega** (estado 3) y explica las dos salidas: las migraciones solo avanzan, así que el código antiguo podría no entender la base de datos nueva. `--code-only` no ejecuta migraciones; `--restore-db` hace antes una copia de seguridad de la base de datos actual.
- Tras un rollback no se puede encadenar otro: para ir a cualquier versión anterior, `deploy <sha>`.
- **Regla para los cambios de esquema** (para que `--code-only` siga siendo posible): primero añadir (columnas nuevas opcionales, tablas nuevas) y retirar lo viejo en un despliegue posterior.

#### Comprobaciones del despliegue en host Docker

| Qué | Cómo |
|---|---|
| El despliegue es correcto | `deploy.sh deploy` lo exige por sí mismo (pasos 5 y 6) |
| Estado de la demo en cualquier momento | `scripts/smoke_test_deployment.sh https://<url> [sha]` (solo lecturas; con `SMOKE_LOGIN_EMAIL` y `SMOKE_LOGIN_PASSWORD` en el entorno también prueba un login sintético) |
| La imagen web es sana | `scripts/smoke_test_web_image.sh <imagen> [sha]` (CI y publicación) |
| La lógica de despliegue y rollback | `bash scripts/test_deploy.sh` (comprobaciones automatizadas con `docker` y `curl` simulados; corre en el job `Infra`) |
| Sin secretos | el `.env` no entra en Git; las imágenes no los contienen; el *bundle* se revisa en la prueba de humo; los secretos nunca se pasan como argumento |

#### Validación de integración local anterior (2026-12-01)

Antes de integrar B-08, S-03 y S-08 se levantó un stack desechable con las imágenes locales de API y web, PostgreSQL real y el Compose de demo (sin el overlay TLS). En aquella ejecución PostgreSQL quedó saludable, las seis migraciones disponibles entonces alcanzaron `b2c3d4e5f6a7`, y los contenedores de API y web quedaron saludables.

En esa misma ejecución, `scripts/smoke_test_deployment.sh` pasó las comprobaciones HTTP de SPA, `/health`, `/ready`, `/version`, SHA de ambas imágenes, documentación desactivada, cabeceras de seguridad, autenticación, CORS y bundle. La prueba de login sintético se omitió porque no se configuraron credenciales de prueba. Después se eliminaron los contenedores, volúmenes y red del proyecto desechable.

Esta evidencia corresponde al estado anterior a la integración de B-08, S-03 y S-08. **No valida el estado integrado actual**: la cadena de migraciones llega ahora a `e5f6a7b8c9d0`; la prueba de instalación limpia de CI debe ejecutarse sobre el árbol integrado actual.

La prueba anterior tampoco equivale a un despliegue en un host real: no valida el proveedor de alojamiento, el DNS, los certificados TLS, la publicación en Docker Hub ni el procedimiento completo de `deploy.sh` contra infraestructura real.

#### Qué no cubre `[P-07]` (límites honestos)

- **Sin alta disponibilidad:** un host y un corte de unos segundos al desplegar.
- **Despliegue manual** por SSH al host. Automatizarlo desde Actions exige decidir la autenticación (clave restringida a `deploy.sh`) y se hará cuando se elija el alojamiento.
- **Las copias de seguridad** viven en el mismo host: protegen de un mal despliegue, no de perder la máquina. Para algo más, copiarlas fuera.
- `bash scripts/test_deploy.sh` prueba la lógica de despliegue y rollback con `docker` y `curl` simulados. La integración local desechable descrita arriba solo validó el estado anterior a B-08, S-03 y S-08; la validación del Compose integrado actual sigue pendiente. La ejecución en un host real también sigue pendiente.
- El `/ready` público muestra solo `ok` o el fallo de la base de datos; no expone versiones de dependencias ni configuración.

### Preview alternativo en Render (`[P-08]`)

El Blueprint opcional de Render para el preview de demo está en [`render.yaml`](../render.yaml), con instrucciones y límites en [`DEMO_RUNBOOK.md`](DEMO_RUNBOOK.md).

Esta configuración se conserva como alternativa de preview. No representa la plataforma de despliegue actual ni acredita que exista un despliegue operativo en Render. El uso de la preview debe limitarse a registros de prueba y datos sintéticos.

La decisión correspondiente está documentada en [ADR-0010](decisions/ADR-0010-render-demo-preview.md).

## Decisiones pendientes

- Confirmar la estrategia de backup, retención y recuperación de la base de datos utilizada por Railway, y realizar una prueba controlada de restauración.
- Probar el procedimiento de rollback de aplicación en Railway, teniendo en cuenta la compatibilidad entre versiones y migraciones de base de datos.
- Nombre definitivo de repositorio remoto y organización, y namespace de Docker Hub para la publicación de imágenes.
- Confirmar si se mantiene el host Docker como alternativa o si se descarta en favor de Railway.
- Confirmar con Vanessa (PO) que el despliegue funcional forma parte del alcance obligatorio para la defensa y no solo el build de imagen.

## Restricciones

- No publicar imágenes ni realizar despliegues sin autorización expresa.
- No inventar credenciales, URLs ni namespaces.
- No incluir datos reales ni secretos en las imágenes.
- No considerar probados los procedimientos de rollback o recuperación hasta haber ejecutado y documentado las pruebas correspondientes.

## Trazabilidad

- Requisito: NFR-010 ([`REQUIREMENTS.md`](REQUIREMENTS.md)); brecha C de [`REQUIREMENTS_TRACEABILITY.md`](REQUIREMENTS_TRACEABILITY.md).
- Tareas: `[P-06]` (Dockerfile de producción y publicación), `[P-07]` (despliegue accesible con rollback) y `[P-08]` (preview de demo en Render).
- Decisión de despliegue en host Docker: [ADR-0009](decisions/ADR-0009-demo-deployment.md).
- Decisión de preview en Render: [ADR-0010](decisions/ADR-0010-render-demo-preview.md).
- Decisión de despliegue en Railway: [ADR-0011](decisions/ADR-0011-railway-deployment.md).

## Limitaciones conocidas de `[P-06]`

- Solo `linux/amd64`. Multi-arquitectura, SBOM y atestación de procedencia quedan fuera de alcance (la imagen se publica con `docker push` para garantizar que lo publicado es exactamente lo probado).
- Inicialmente solo publicaba la imagen del backend; `[P-07]` añade la imagen web (Caddy con el build de Vite) y `deploy/`.
- La inmutabilidad real del tag depende de la configuración de Docker Hub; el workflow solo evita sobrescribir al publicar.
