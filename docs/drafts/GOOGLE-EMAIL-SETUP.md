# GOOGLE + EMAIL (SMTP Gmail) - Configuración sencilla

## Estado
- La verificación de email, reenvío y recuperación ya están implementados.
- Google Auth **no** está implementado completamente en backend/frontend en este momento.
- No pongas secretos en Git ni los compartas por chat.

## A) Google (Google Identity Services / botón "Sign in with Google")

### Lo que necesitas crear
1. Entra en Google Cloud Console: https://console.cloud.google.com/
2. Crea un proyecto (ej. `skillmatch-dev`).
3. Configura la pantalla de consentimiento OAuth:
   - Tipo: Externo (para pruebas) o Interno (solo si es Workspace).
   - Añade nombre de app, correo de soporte y correo de contacto.
   - En ámbitos (scopes) usa solo: `openid`, `email`, `profile`.
   - Añade tu correo como usuario de prueba mientras la app esté en modo prueba.
4. Crea credenciales:
   - Tipo: **ID de cliente de OAuth**.
   - Tipo de aplicación: **Aplicación web**.
   - Orígenes autorizados de JavaScript (local): `http://localhost:5173`
   - (No hace falta URI de redirección para el flujo GIS con ID token; si más adelante se usa redirect, añadirla).
5. Copia el **Client ID** (público).

### Variables locales (.env / entorno, NO en Git)
- Backend: `SKILLMATCH_GOOGLE_OAUTH_CLIENT_ID=<tu-client-id>`
- Frontend: `VITE_GOOGLE_CLIENT_ID=<tu-client-id>` (mismo valor)

### Producción (más adelante, sin desplegar ahora)
- Añadir el dominio real en orígenes autorizados (ej. `https://app.tudominio.com`).
- Usar la misma variable con el Client ID correspondiente.
- Revisar pantalla de consentimiento/publicación según necesidad.

## B) Email real con Gmail (SMTP)

> Usa una cuenta Gmail dedicada al equipo. No uses tu contraseña normal.

### Preparar Gmail
1. Crea/usa una cuenta Gmail dedicada al equipo.
2. Activa verificación en 2 pasos en esa cuenta Google.
3. Si está disponible, crea una **Contraseña de aplicación** (App Password) para "Correo".
4. Copia la contraseña de aplicación (16 caracteres).

Si Google no permite crear contraseña de aplicación para esa cuenta, no intentes saltarte controles: deja `SKILLMATCH_EMAIL_DELIVERY_MODE=console` y documenta el bloqueo.

### Variables locales (.env / entorno, NO en Git)
- `SKILLMATCH_EMAIL_DELIVERY_MODE=smtp`
- `SKILLMATCH_SMTP_HOST=smtp.gmail.com`
- `SKILLMATCH_SMTP_PORT=587`
- `SKILLMATCH_SMTP_USERNAME=<correo-del-equipo@gmail.com>`
- `SKILLMATCH_SMTP_PASSWORD=<contraseña-de-aplicación>`
- `SKILLMATCH_SMTP_USE_TLS=true`
- `SKILLMATCH_EMAIL_FROM=<correo-del-equipo@gmail.com>`
- `SKILLMATCH_FRONTEND_BASE_URL=http://localhost:5173`

### Prueba manual (cuando tengas la contraseña de aplicación)
1. Levanta backend con SMTP activado.
2. Registra un usuario de prueba.
3. Comprueba que llega el correo de verificación y abre el enlace.
4. Solicita recuperación de contraseña.
5. Comprueba que llega el correo y cambia la contraseña.
6. Inicia sesión con la nueva contraseña y confirma que la sesión anterior queda invalidada.

## Notas de seguridad
- No registrar tokens/contraseñas/secretos en logs.
- No vincular automáticamente cuentas por email coincidente sin confirmación explícita.
- El modo console no imprime cuerpos/enlaces con tokens.


## Vinculaci?n expl?cita de Google (implementada en rama local)

- Backend: POST /api/v1/auth/google/challenge, POST /api/v1/auth/google, POST /api/v1/auth/google/link (requiere sesi?n autenticada + nonce + Origin permitido), GET /api/v1/auth/me/linked-providers.
- Frontend: secci?n "Seguridad y acceso / M?todos de acceso" en los paneles de talento y empresa. Muestra si Google est? vinculado y permite vincularlo expl?citamente con GIS + nonce.
- Seguridad: no auto-vincula por coincidencia de email; requiere sesi?n autenticada; valida nonce, issuer/audience/sub/email_verified y origen; rechaza sub ya vinculado a otra cuenta (409); no cambia rol.
- Pruebas automatizadas: ackend/tests/api/test_google_auth.py (incluye link expl?cito, conflicto/takeover, nonce/origen faltante o inv?lido, estado linked-providers, login Google tras vinculaci?n) y rontend/src/components/AccountAccessMethodsCard.test.tsx.
- Prueba real navegador: pendiente por usuario de prueba autorizado en Google (no simulada).
