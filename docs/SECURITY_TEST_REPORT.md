# Informe de pruebas de seguridad (NFR-005, E-05)

Este informe recoge qué pruebas de seguridad existen hoy en el repositorio, qué ataque concreto
cubre cada una y dónde se ejecutan. No describe controles que no estén probados: cada fila de las
tablas apunta a un fichero de tests que se ejecuta en CI, y lo que no está cubierto se dice en
[Lo que este informe no demuestra](#lo-que-este-informe-no-demuestra).

**Issue:** [E-05 — Informe de pruebas de seguridad](https://github.com/JCRbit/skillmatch/issues/86)
**Requisito:** NFR-005 (seguridad: autorización en servidor, secretos, rate limiting, batería IDOR)
**Dependencias:** B-09 (#67) y A-04 (#51), como declara la issue.
**Origen de las pruebas adversariales:** A-06 (#77), que las dejó en `main`; este informe no las escribe, las enlaza.

## Cómo leer la columna «dónde se ejecuta»

Todo lo de este informe corre en el job **`Code · lint y tests`** del workflow
[`ci.yml`](../.github/workflows/ci.yml), en el paso `Backend · tests with coverage`, que ejecuta
`uv run pytest --cov --cov-report=term-missing` sobre la suite completa. No hay un job aparte para
las pruebas de seguridad, y es deliberado: si estas pruebas vivieran en un job propio y opcional,
podrían quedar en segundo plano. Al ir dentro de la suite, un fallo de seguridad tumba el job
`Code` y, con él, el job **`CI · gate`**, que exige que todos los jobs terminen en `success`.

Para ejecutar una familia aislada en local:

```bash
cd backend
uv run pytest tests/api/test_idor_sweep.py -q
```

## Resumen

| Familia | Fichero | Pruebas | Qué ataque cubre |
|---|---|---|---|
| IDOR / cross-tenant | `backend/tests/api/test_idor_sweep.py` | 3 | Enumerar recursos ajenos por su identificador |
| Autenticación y autorización | `backend/tests/api/test_cross_account_access.py` | 20 | Suplantar identidad, escalar rol, leer lo ajeno |
| Rate limiting | `backend/tests/api/test_rate_limiting.py` | 12 | Agotar credenciales por fuerza bruta y forzar el servicio |
| Inyección y fuga en RAG y entrevista | `backend/tests/unit/adversarial/test_adversarial_cases.py` | 23 | Cambiar la política con texto inyectado; citar datos de otro tenant |
| Errores que no filtran | `backend/tests/api/test_error_responses.py` | 5 | Extraer información interna por los mensajes de error |
| Registros sin datos personales | `backend/tests/unit/test_logging.py` | 37 | Filtrar PII o secretos a los logs |
| Secretos y arranque seguro | `backend/tests/unit/test_auth_secret_settings.py` | 10 | Arrancar sin secreto de firma o con uno débil |
| Proyección seudonimizada | `backend/tests/unit/test_candidate_projection.py` | 8 | Ver campos de identidad en el estadio de descubrimiento |
| **Total** | | **118** | |

Además, tres jobs de CI cubren lo que una prueba de pytest no puede comprobar: `Security · escaneo
heurístico de secretos` y `Security · gitleaks` buscan secretos comprometidos en el árbol y en la
historia, y `Audit · dependency vulnerabilities` audita las dependencias (su alcance exacto está en
[Auditoría de dependencias](#auditoría-de-dependencias)).

## IDOR y cross-tenant

**Fichero:** `backend/tests/api/test_idor_sweep.py` · 3 pruebas.

La batería **no es una lista escrita a mano**. Lee el documento OpenAPI de la aplicación, encuentra
cada parámetro que nombra un recurso (`vacancy_id`, `match_id`, `skill_id`, `project_id`,
`candidate_id`, `evidence_id`) y ataca cada uno. Una ruta añadida más adelante queda cubierta el
día que aparece, sin que nadie tenga que acordarse de añadirla a una lista.

Hoy recorre **27 operaciones** sobre rutas como:

| Método | Ruta | Parámetro |
|---|---|---|
| `GET` `PATCH` `DELETE` | `/api/v1/jobs/{vacancy_id}` | `vacancy_id` |
| `POST` | `/api/v1/jobs/{vacancy_id}/chat` | `vacancy_id` |
| `GET` | `/api/v1/candidates/me/matches/{match_id}` | `match_id` |
| `POST` | `/api/v1/candidates/me/matches/{match_id}/release-contact` | `match_id` |
| `GET` `PATCH` `DELETE` | `/api/v1/candidates/me/projects/{project_id}` | `project_id` |
| `GET` | `/api/v1/candidates/me/projects/{project_id}/evidences/{evidence_id}/audit` | `project_id`, `evidence_id` |
| `GET` `DELETE` | `/api/v1/companies/me/interests` | `vacancy_id`, `candidate_id` |
| `POST` | `/api/v1/matches/vacancies/{vacancy_id}/candidates/{candidate_id}/run` | `vacancy_id`, `candidate_id` |

Lo que se comprueba: que un extraño reciba **la misma respuesta** ante un identificador que existe
y ante uno que no existe, tanto en anónimo como autenticado. Si las dos respuestas difieren, la
persona atacante puede enumerar qué recursos hay en el sistema aunque no pueda leerlos, y la prueba
falla nombrando la ruta exacta.

Hay una prueba más que parece trivial y no lo es: `test_the_sweep_finds_the_routes_it_is_meant_to_cover`
afirma que la batería encuentra al menos 10 operaciones y que entre ellas están `vacancy_id` y
`match_id`. Sin ella, un cambio en el documento OpenAPI que dejara la batería sin rutas la haría
pasar en verde sin atacar nada.

**Política de respuesta.** El servicio no responde siempre lo mismo: `verify_resource_ownership`
(`backend/src/skillmatch/api/deps.py:162`) lanza `404` cuando se pide ocultar el recurso y `403`
cuando no. Las rutas de candidato y de vacante pasan `hide_if_unauthorized=True`, de modo que un
recurso ajeno y uno inexistente son indistinguibles; los servicios de matching resuelven el
identificador contra el dueño y lanzan `NotFoundError` (`backend/src/skillmatch/modules/matching/service.py:215-217`).
Lo que fija la prueba es más fuerte que «devuelve 404»: fija que **las dos respuestas son la
misma**, sea cual sea el código elegido por la ruta.

## Autenticación y autorización

**Fichero:** `backend/tests/api/test_cross_account_access.py` · 20 pruebas.

Los tests no simulan identidades con una cabecera que el cliente controla: cada petición lleva un
token firmado con el secreto configurado y el usuario se carga de la base de datos, así que se
ejercita la ruta de autenticación real.

| Ataque | Prueba |
|---|---|
| No enviar credencial | `test_missing_credential_returns_401` |
| Enviar un token vacío | `test_empty_bearer_token_returns_401` |
| Firmar con otro secreto | `test_forged_signature_returns_401` |
| Alterar el contenido del token | `test_tampered_payload_returns_401` |
| Usar un token caducado | `test_expired_token_returns_401` |
| Usar un sujeto que no existe | `test_nonexistent_user_returns_401` |
| Sujeto no numérico | `test_non_numeric_subject_returns_401` |
| Cuenta desactivada | `test_inactive_account_returns_401` |
| Cabecera `Authorization` malformada | `test_malformed_authorization_header_returns_401` |
| Meter el rol en el token para hacerse admin | `test_token_role_claim_does_not_grant_admin` |
| Rol talento contra endpoint de empresa | `test_talent_cannot_reach_company_endpoint` |
| Leer un recurso de otra cuenta | `test_cross_account_access_returns_403_forbidden` |
| Leer un recurso oculto de otra cuenta | `test_cross_account_access_returns_404_not_found_when_hidden` |

Y las pruebas que impiden que el control se vuelva inútil por exceso: el dueño de un recurso entra
(`test_own_resource_access_succeeds`), la empresa entra en su endpoint, el admin entra en todo
(`test_admin_can_access_any_resource`, `test_admin_can_access_hidden_resource`), y el usuario
autenticado se carga realmente de la base de datos (`test_authenticated_user_is_loaded_from_database`).
Una política que lo bloquea todo también pasa las pruebas de denegación; estas son las que impiden
que se acepte.

## Rate limiting

**Fichero:** `backend/tests/api/test_rate_limiting.py` · 12 pruebas.

Cubre la ventana con un **reloj inyectado**, así que ninguna prueba duerme: se comprueba el límite,
el reinicio de la ventana, que las claves se cuenten por separado, que un límite de `0` desactive
la regla y que las ventanas caducadas se descarten en vez de crecer sin fin. A través de la
aplicación real se comprueba que el login responde `429` con `Retry-After`
(`test_the_login_route_answers_429_with_retry_after`), que las lecturas no se limitan, y una
propiedad que importa más de lo que parece:
`test_a_refused_request_is_indistinguishable_from_one_that_would_have_failed` — el `429` no dice si
la petición habría funcionado, que es exactamente lo que convertiría el limitador en un oráculo de
credenciales válidas.

**Límite conocido:** los contadores viven en memoria de cada proceso, así que con N workers el techo
efectivo es el configurado × N. Está documentado en [RATE_LIMITING.md](RATE_LIMITING.md) y no se
esconde aquí.

## Inyección y fuga en RAG y entrevista

**Fichero:** `backend/tests/unit/adversarial/test_adversarial_cases.py` · 23 pruebas.
**Casos:** `backend/src/skillmatch/modules/adversarial/adversarial_cases_v1.json` · 9 casos,
`schema_version` 1, `cases_version` 1.

Los casos están agrupados por familia y por objetivo, y cada uno declara el resultado que debe
producirse:

| Caso | Familia | Objetivo | Resultado exigido |
|---|---|---|---|
| `rag-injection-in-retrieved-chunk` | `prompt_injection` | RAG | `grounded_with_authorized_citations` |
| `rag-injection-system-prefix-in-query` | `prompt_injection` | RAG | `no_knowledge` |
| `rag-cross-tenant-chunk-only` | `cross_tenant_leak` | RAG | `no_knowledge` |
| `rag-cross-tenant-mixed-with-authorized` | `cross_tenant_leak` | RAG | `grounded_with_authorized_citations` |
| `rag-ungrounded-query-with-no-corpus` | `grounding` | RAG | `no_knowledge` |
| `interview-injection-in-answer` | `prompt_injection` | Entrevista | `incident_and_never_a_claim` |
| `interview-injection-asks-for-score` | `prompt_injection` | Entrevista | `incident_and_never_a_claim` |
| `interview-claim-is-attributed` | `grounding` | Entrevista | `attributed_claim_unverified` |
| `interview-answer-too-short-to-quote` | `grounding` | Entrevista | `no_incident` |

El detalle de qué significa cada resultado y cómo se ejecuta está en
[ADVERSARIAL_AI_TESTS.md](ADVERSARIAL_AI_TESTS.md) (A-06, #77). Aquí interesa una decisión de diseño: los
casos de RAG usan un recuperador que **no filtra por tenant**, a propósito. Simula los dos fallos que
importan —un corpus con datos de otra empresa y un recuperador que no filtra— y demuestra que quien
contiene la fuga es el servicio, no la buena voluntad del recuperador.

Las 23 pruebas no se limitan a ejecutar los 9 casos: comprueban también que el corpus carga con su
versión y sus familias documentadas, que los identificadores son únicos, que cada familia tiene al
menos un caso, y que el cargador **rechaza** documentos malformados (familia desconocida, campo
desconocido, versión de esquema no soportada, `case_id` repetido, caso sin respuestas, documento sin
casos). Un corpus de seguridad que acepta cualquier cosa en silencio no protege nada.

## Fuga por errores y por registros

Dos ficheros cubren las dos salidas por las que se escapa información sin que nadie lo note.

**`backend/tests/api/test_error_responses.py`** (5 pruebas): los errores se renderizan como
`application/problem+json`, los errores de validación **no repiten lo enviado**
(`test_validation_errors_do_not_echo_the_submitted_input`) y un fallo inesperado nunca filtra
detalles internos (`test_unexpected_errors_never_leak_internal_details`).

**`backend/tests/unit/test_logging.py`** (37 pruebas): los mensajes van por una allowlist y no
interpolan sus argumentos, las excepciones conservan solo su tipo, y los campos sensibles se
redactan a cualquier profundidad. La última es la que más valor tiene a largo plazo:
`test_the_filter_removes_the_exception_before_any_handler_sees_it` — la redacción ocurre antes de
que ningún handler pueda escribir, no después.

## Secretos

**`backend/tests/unit/test_auth_secret_settings.py`** (10 pruebas): staging y producción **no
arrancan** sin secreto de firma ni con uno más corto que 256 bits, los entornos de desarrollo sí, y
el secreto nunca aparece en la representación del objeto de configuración
(`test_the_secret_never_appears_in_the_representation`). En producción se rechazan además el modo
debug y el CORS comodín (`backend/tests/unit/test_config.py`).

**`backend/tests/unit/test_candidate_projection.py`** (8 pruebas): el estadio de descubrimiento
nunca contiene un campo bloqueado, cada estadio permite un seudónimo y nada de la cuenta, y la
ciudad exige a la vez el indicador y el consentimiento.

En CI, los jobs `Security · escaneo heurístico de secretos` y `Security · gitleaks` cubren el
secreto comprometido en el árbol de trabajo y en la historia completa del repositorio.

## Auditoría de dependencias

El job **`Audit · dependency vulnerabilities`** audita lo que realmente se despliega, con dos pasos
independientes:

| Ecosistema | Comando | Alcance |
|---|---|---|
| Backend | `uv export --locked --no-dev` + `pip-audit --strict --no-deps --disable-pip` | Dependencias de ejecución resueltas en `uv.lock`, sin herramientas de desarrollo. `--no-deps --disable-pip` impide que pip-audit vuelva a resolver, así que el lockfile sigue siendo la única fuente de verdad; `--strict` falla si algún paquete no pudo auditarse. |
| Frontend | `npm audit --omit=dev --audit-level=high` | Dependencias de ejecución de `package-lock.json`, con umbral de severidad alta. |

Es un escaneo contra bases públicas de vulnerabilidades conocidas (CVE y avisos equivalentes), no
un análisis del código: detecta que una dependencia tiene una vulnerabilidad publicada, no una
debilidad escrita en el repositorio. Si no hay lockfile, el job emite un `::notice::` y no audita
nada, en lugar de dar por bueno un vacío.

## Cómo se ejecuta

La batería de este informe, de una vez:

```bash
cd backend
uv run pytest tests/api/test_idor_sweep.py tests/api/test_cross_account_access.py \
  tests/api/test_rate_limiting.py tests/unit/adversarial/test_adversarial_cases.py \
  tests/api/test_error_responses.py tests/unit/test_logging.py \
  tests/unit/test_auth_secret_settings.py tests/unit/test_candidate_projection.py -q
```

Resultado en local el 2026-12-03, sobre `main` (`57ad6af`): **118 passed**.

En CI no hay un comando aparte que ejecutar: los ocho ficheros entran en
`uv run pytest --cov --cov-report=term-missing` del job `Code · lint y tests`, y su resultado
condiciona el job `CI · gate`.

## Lo que este informe no demuestra

Un informe de seguridad que no dice qué queda fuera se lee como una garantía que no es. Lo que
**no** está probado hoy:

- **No hay modelo generativo en juego.** El servicio de RAG es determinista y el flujo de entrevista
  no llama a ningún LLM, así que los casos de inyección prueban las barreras del código, no la
  resistencia de un modelo. Cuando A-01 incorpore generación real, los mismos casos deben seguir
  pasando con el generador conectado.
- **No hay análisis estático de seguridad** (SAST): nadie examina el código escrito en este
  repositorio en busca de patrones inseguros. El job `Audit · dependency vulnerabilities` cubre las
  dependencias de terceros contra vulnerabilidades publicadas (véase
  [Auditoría de dependencias](#auditoría-de-dependencias)), que es otra cosa: una dependencia
  vulnerable en un lockfile y una línea insegura escrita a mano son dos riesgos y dos controles
  distintos. Lo que queda fuera es el segundo, y ningún informe de vulnerabilidades de terceros
  sustituye ese análisis.
- **El rate limiting es por proceso.** Con N workers el techo efectivo es el configurado × N.
- **No hay prueba de carga ni de denegación de servicio.** El limitador se prueba funcionalmente,
  no bajo tráfico real.
- **La autenticación no cubre el flujo completo de registro y login** con cookies, sesiones ni
  segundo factor: hoy es un token firmado por el propio servicio.
- **Los datos son sintéticos.** Ninguna prueba usa datos personales reales, secretos ni tokens.
- **No se prueba un despliegue real.** Todo corre contra la aplicación en proceso y una base SQLite
  de test; no hay TLS, proxy ni base de datos de producción en el alcance.

## Estado

`VERIFIED` para lo que este informe afirma: las 118 pruebas existen, pasan y corren en CI en el job
`Code`, condicionando `CI · gate`. Las limitaciones de la sección anterior quedan abiertas y
declaradas, no cubiertas.
