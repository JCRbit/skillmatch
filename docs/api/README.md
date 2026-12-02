# Contrato de la API v1 — congelado

Estado: `FROZEN` · Versión del contrato: **v1** · Issue: `C-01` (#45) · Responsable: Luis · Revisor: Isabela

Esta carpeta publica el contrato HTTP de SkillMatch para quien lo consume: el frontend, el backend
y cualquier cliente que se genere a partir de él. Mientras el contrato está congelado, el documento
es la fuente de verdad, no el código: si los dos discrepan, falla la CI.

## Contenido

| Archivo | Qué es |
|---|---|
| [`openapi-v1.json`](openapi-v1.json) | El documento OpenAPI 3.1 de la API v1, publicado. |
| [`examples/operations.json`](examples/operations.json) | Un ejemplo de petición y respuesta por operación, generado desde el documento. Sirve de mock. |
| `README.md` | Este documento: la política de freeze y cómo se cambia el contrato. |

Los tres artefactos se generan, no se escriben a mano:

```bash
# desde backend/
uv run python scripts/export_openapi.py              # regenera backend/openapi.json
cp openapi.json ../docs/api/openapi-v1.json          # publica el documento
uv run python scripts/generate_contract_examples.py  # regenera los ejemplos
```

## Política de freeze

**Tras el freeze, el contrato solo cambia por un PR aprobado por la PO (Vanessa) y por quien
consume el contrato.** Ese es el criterio de aceptación de `C-01` y la razón de que el documento
viva en el repositorio y no en la cabeza de nadie.

Qué se considera cambio compatible, y por tanto puede entrar con un PR normal:

- un endpoint nuevo;
- un código de respuesta nuevo;
- una cabecera de respuesta nueva;
- un campo **opcional** nuevo en una petición;
- un campo nuevo en una respuesta, opcional u obligatorio;
- un campo de respuesta que deja de ser obligatorio;
- un parámetro que deja de ser obligatorio;
- un cuerpo de petición que deja de ser obligatorio;
- un valor nuevo en un enum de **entrada**;
- un tipo que se ensancha (`integer` → `number`).

Qué es un **cambio incompatible** (`breaking`) y no puede entrar en la v1:

- quitar o renombrar un endpoint, un método o un parámetro;
- quitar un código de respuesta documentado;
- quitar un campo de una respuesta;
- hacer obligatorio un campo, un parámetro o un cuerpo de petición que antes era opcional, o
  añadir un parámetro obligatorio;
- quitar una cabecera de respuesta documentada, o estrechar el esquema de la que queda;
- quitar un valor de un enum de **entrada**;
- añadir un valor a un enum de **respuesta**: un cliente que hoy hace `switch` sobre los valores
  conocidos no sabe qué hacer con el nuevo;
- cambiar el tipo de un campo o de los elementos de una lista, o dejar de admitir `null` donde se
  admitía;
- cambiar el esquema al que apunta un campo;
- quitar el requisito de autenticación de una operación.

La comparación es **direccional**, y esa es la regla de fondo: se compara contra el documento que el
cliente ya tiene delante. Una petición que hoy se acepta tiene que seguir aceptándose (así que
estrechar una entrada rompe), y una respuesta que hoy se entiende tiene que seguir entendiéndose
igual (así que quitar un campo o ampliar un enum rompe). Por eso el mismo esquema se comprueba dos
veces, una como petición y otra como respuesta: casi todos los esquemas del contrato aparecen en
los dos papeles.

Qué se compara, en concreto:

| Nivel | Se comprueba |
|---|---|
| Operación | operaciones y códigos de respuesta eliminados, requisito de seguridad eliminado |
| Parámetros | parámetro eliminado, parámetro que pasa a obligatorio, parámetro nuevo obligatorio, cambio de tipo de su esquema |
| Cuerpo de petición | medio eliminado, cuerpo opcional que pasa a obligatorio, campos obligatorios nuevos o que pasan a obligatorios, campo obligatorio eliminado, tipos y enums |
| Respuestas | medio o código eliminado, cabecera eliminada o con esquema estrechado, campo eliminado, campo que deja de ser obligatorio, tipos, enums, `$ref` |
| Esquemas con nombre | todo lo anterior, en las dos direcciones |
| Tipos | tipo distinto, `integer` aceptado donde se prometió `number`, pérdida de `null`, tipo de los elementos de una lista |

Un cambio incompatible se publica como **v2**, con su propio prefijo `/api/v2`, su propio
`openapi-v2.json` y su propio PR aprobado. La v1 se mantiene mientras haya un consumidor: retirarla
es una decisión de producto, no una consecuencia de haber añadido la v2.

## Cómo se comprueba en CI

El job `Contract · compatibilidad` ejecuta, desde `backend/`:

```bash
uv run python scripts/export_openapi.py --check              # openapi.json no está obsoleto
uv run python scripts/check_contract_compatibility.py        # el generado no rompe lo publicado
uv run python scripts/generate_contract_examples.py --check   # los ejemplos siguen al día
```

El primero detecta que alguien cambió un endpoint sin regenerar el documento. El segundo compara
el documento publicado con el que produce el código y falla si algo se ha estrechado; es el que
convierte "hay que aprobarlo" en algo que no depende de que alguien se acuerde. El tercero evita
que los mocks se queden atrás.

El checker no se cree a sí mismo: `backend/tests/api/test_contract_freeze.py` le pasa documentos
mutados a mano y comprueba que cada cambio incompatible de la lista de arriba falla y que cada
cambio compatible pasa. Añadir un caso al checker sin su test deja el hueco abierto, y el test es
la forma de cerrarlo.

Cuando el check falla por un cambio incompatible, hay dos salidas legítimas: revertirlo, o abrir
la v2 con la aprobación de la PO y de quien consume el contrato.

## Cobertura actual

El contrato publicado recoge lo que el sprint B ha entregado: identidad y autenticación, perfil de
candidato con preferencias, visibilidad, skills y consentimientos granulares, la proyección
seudonimizada que lee una empresa, el CRUD de empresa y vacantes, y el flujo de **interés y match
mutuo** (`B-07`, #49).

Las diez operaciones de `B-07` entran en la v1 por ser aditivas: ninguna ruta, campo, código de
respuesta ni valor de enum existente se ha estrechado, así que el checker las admite y el documento
se regeneró en el mismo PR (`backend/openapi.json` y `docs/api/openapi-v1.json` copia exacta, más
`docs/api/examples/operations.json`). Son:

| Método | Ruta | Qué hace |
|---|---|---|
| `POST` | `/api/v1/companies/me/interests` | La empresa declara interés en un candidato visible para una de sus vacantes abiertas. |
| `GET` | `/api/v1/companies/me/interests` | Intereses que la empresa ha expresado. |
| `DELETE` | `/api/v1/companies/me/interests/{vacancy_id}/{candidate_id}` | La empresa retira su interés; si había match, se cierra y el contacto se retira. |
| `GET` | `/api/v1/companies/me/matches` | Matches de la empresa, con el contacto del candidato solo si está liberado. |
| `GET` | `/api/v1/companies/me/matches/{match_id}` | Un match de la empresa; `404` si no es suyo. |
| `POST` | `/api/v1/candidates/me/interests` | El candidato declara interés en una vacante abierta (solo nombra la vacante). |
| `GET` | `/api/v1/candidates/me/interests` | Intereses propios del candidato. |
| `DELETE` | `/api/v1/candidates/me/interests/{vacancy_id}` | El candidato retira su interés. |
| `GET` | `/api/v1/candidates/me/matches` | Matches del candidato, con el contacto de la empresa solo si está liberado. |
| `GET` | `/api/v1/candidates/me/matches/{match_id}` | Un match del candidato; `404` si no es suyo. |
| `POST` | `/api/v1/candidates/me/matches/{match_id}/release-contact` | El candidato autoriza compartir su contacto para un match activo propio. |

El cliente nunca envía un estado ni un campo de liberación. El match se calcula en servidor; el
candidato expresa el permiso mediante una acción autenticada y el servidor verifica que ese match
le pertenece y sigue activo. El contacto permanece oculto hasta entonces. La respuesta de un
interés es idéntica tanto si el otro lado existe como si no, para que la ruta no sirva para
enumerar candidatos.
