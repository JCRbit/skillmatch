# ADR-0010 — Render para el preview de demo

- Estado: Aceptado para el preview solicitado en P-08; no implica autorización para publicar ni
  usar datos reales.
- Fecha: 2026-12-05

## Contexto

P-07 prepara imágenes y despliegue Docker en un host. Para la demo se solicita además un despliegue
administrado en Render, sin worker separado y con base de datos PostgreSQL. El repositorio es un
monorepo con API FastAPI y frontend Vite.

## Decisión

1. Declarar una Blueprint `render.yaml` con API Docker, frontend estático y Render Postgres en la
   misma región.
2. Ejecutar `alembic upgrade head` en el comando de inicio de la API. Render Free no ofrece
   `preDeployCommand` ni tareas one-off; la API inicia una sola instancia en este perfil de demo.
3. Normalizar la URL que entrega Render a `postgresql+asyncpg` para el motor asíncrono de la API.
4. Generar los secretos de auth y auditoría en Render; permitir CORS solo desde el dominio web
   configurado.
5. Usar planes gratuitos solo para una preview temporal con datos sintéticos. No es una opción de
   producción: PostgreSQL Free expira y no ofrece backups.
6. Mantener el despliegue Docker de P-07 como opción reproducible de host; el preview de Render no
   ofrece la misma verificación de imagen por SHA ni rollback automatizado.

## Consecuencias y límites

- Render proporciona una URL pública y TLS gestionado para web y API, pero son dos orígenes y se
  debe mantener la URL de CORS alineada con el dominio frontend.
- La migración corre en cada arranque/redeploy. Si se escala a varias instancias, se debe mover a
  una migración coordinada antes de iniciar el servicio.
- El blueprint no carga datos demo. El seed actual no crea credenciales utilizables y aún no
  persiste companies, vacancies ni projects.
- El despliegue inicial, la URL asignada, la persistencia y el rollback deben verificarse en
  Render por una persona con acceso al workspace.
