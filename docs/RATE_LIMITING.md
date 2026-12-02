# Limitación de peticiones (rate limiting)

Estado: implementado en la tarea **B-09** del issue #67, requisito **NFR-005**.

## Qué se limita

Solo las **escrituras** (`POST`, `PUT`, `PATCH`, `DELETE`). Las lecturas no gastan presupuesto: son
baratas, cacheables y ya están acotadas al llamante. Las escrituras sí, porque cada una llega a la
base de datos y las rutas de autenticación se pueden adivinar a base de intentos.

| Ruta | Ajuste | Valor por defecto |
|---|---|---|
| `POST /api/v1/auth/login` | `rate_limit_login_per_window` | 10 por ventana |
| `POST /api/v1/auth/register` | `rate_limit_register_per_window` | 5 por ventana |
| Resto de escrituras | `rate_limit_write_per_window` | 120 por ventana |
| Longitud de la ventana | `rate_limit_window_seconds` | 60 s |

Todos son variables de entorno con el prefijo `SKILLMATCH_`, como el resto de la configuración. Un
valor de **0 desactiva** la regla correspondiente; el entorno `test` lo hace para que la suite no
dependa de cuántas peticiones hayan hecho otros tests.

## Cómo responde

Al agotar la ventana:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 37
Content-Type: application/problem+json
```

```json
{
  "type": "about:blank",
  "title": "Too many requests",
  "status": 429,
  "detail": "Too many requests. Try again later.",
  "code": "rate_limited",
  "instance": "/api/v1/auth/login"
}
```

El cuerpo **no dice** si la petición habría funcionado: no revela si las credenciales eran buenas
ni si el recurso existía. Es el mismo principio anti-enumeración que ya siguen los `404`.

## De dónde sale la identidad del cliente

De la conexión (`request.client.host`), nunca de una cabecera. `X-Forwarded-For` lo controla el
cliente y haría el límite trivial de saltar. Detrás de un proxy que termina TLS, **el proxy es
quien debe limitar**, o debe reescribir la dirección de forma fiable.

## Por qué es por proceso

Los contadores viven en memoria del proceso. Con **N workers**, el techo efectivo es el valor
configurado × N. Es un compromiso deliberado: hacerlo global exigiría almacenamiento compartido
(Redis u otro), que esta tarea no añade. Queda escrito aquí en vez de escondido.

La ventana es **fija**, no deslizante: un dict de contadores que se reinicia al expirar y que se
barre cuando crece demasiado (`SWEEP_THRESHOLD`). Su debilidad conocida —una ráfaga a caballo del
cambio de ventana puede alcanzar el doble del límite— es aceptable para lo que cubre aquí:
adivinación de contraseñas y avalanchas accidentales, no un adversario con reloj.

## Qué no se guarda

La clave es una cadena opaca que el middleware construye con método, ruta y dirección del cliente.
El contador guarda una cadena y un entero, **nunca el cuerpo de la petición**, así que ningún dato
personal entra en él (FR-012).

## Cómo se prueba

`backend/tests/api/test_rate_limiting.py`:

- la ventana con un **reloj inyectado**, sin dormir el test;
- claves contadas por separado, reinicio tras la ventana, barrido de ventanas caducadas y
  `reset()`;
- el middleware de verdad sobre la aplicación: `429` con `Retry-After`, lecturas sin límite y
  límite `0` que lo desactiva;
- que el `429` no revela si la petición habría funcionado.
