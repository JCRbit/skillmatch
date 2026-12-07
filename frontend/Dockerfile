# syntax=docker/dockerfile:1

FROM node:26-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Empty means same-origin requests through Caddy.
ARG VITE_API_URL=
ENV VITE_API_URL=${VITE_API_URL}

RUN npm run build

ARG RAILWAY_GIT_COMMIT_SHA
ARG GIT_SHA=${RAILWAY_GIT_COMMIT_SHA:-unknown}
RUN SHA="${GIT_SHA:-${RAILWAY_GIT_COMMIT_SHA:-unknown}}" \
    && printf '{"git_sha":"%s"}\n' "$SHA" > dist/version.json

FROM caddy:2-alpine AS production

RUN mkdir -p /srv /data /config /tmp \
    && chown -R 10001:10001 /srv /data /config /tmp

COPY --from=build --chown=10001:10001 /app/dist/ /srv/
COPY --chown=10001:10001 Caddyfile /etc/caddy/Caddyfile

ARG RAILWAY_GIT_COMMIT_SHA
ARG GIT_SHA=${RAILWAY_GIT_COMMIT_SHA:-unknown}
ARG BUILD_DATE=unknown
ARG SOURCE_URL=

LABEL org.opencontainers.image.title="skillmatch-web" \
      org.opencontainers.image.description="SkillMatch frontend (React/Vite served by Caddy)" \
      org.opencontainers.image.source="${SOURCE_URL}" \
      org.opencontainers.image.revision="${GIT_SHA}" \
      org.opencontainers.image.created="${BUILD_DATE}"

USER 10001:10001

EXPOSE 8080

CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
