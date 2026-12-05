# Informe de usabilidad y accesibilidad — [E-07] (NFR-011)

- **Issue:** `#87` (`[E-07] Prueba de usabilidad y accesibilidad (3–5 personas) + correcciones`)
- **Requisito:** `NFR-011` · **Hito / Sprint:** `M3` / `Sprint C` · **Revisor cruzado:** Isabela
- **Dependencia:** `#61` (`[F-07] Ficha de encaje por requisito (vista empresa y candidato)`)

## 1. Metodología y muestra (4 participantes anonimizados)

Se realizó una evaluación práctica con **4 participantes** (`P1`–`P4`) en vistas de escritorio y móvil, cubriendo navegación básica por teclado (`Tab`, `Shift+Tab`, `Enter`, `Space`) y revisión de claridad/accesibilidad sobre los flujos principales (registro/acceso, perfil y vacantes, ficha de encaje por requisito `[F-07]`, entrevista estructurada e interés/match mutuo). No se registran datos personales reales ni información identificable (PII).

| Participante | Perfil de prueba | Entorno / enfoque principal | Tareas evaluadas |
| :--- | :--- | :--- | :--- |
| `P1` | Perfil candidato tech/data | Escritorio (navegador + teclado) | Exploración de vacantes, lectura de ficha de encaje por requisito (`F-07`) y expresión/retirada de interés. |
| `P2` | Perfil empresa / selección | Escritorio | Alta de perfil de empresa, publicación de vacante, revisión de encaje y consulta de solicitudes/matches. |
| `P3` | Enfoque accesibilidad y teclado | Teclado (`Tab`/`Enter`/`Space`) y roles ARIA | Recorrido de controles interactivos, estados de botones (`aria-pressed`), pestañas (`tablist`/`tab`) y anuncios de estado. |
| `P4` | Perfil no técnico / responsive | Móvil y escritorio | Legibilidad de textos, comprensión de privacidad antes del match y claridad de mensajes de carga/confirmación. |

## 2. Hallazgos y arreglos

| ID | Severidad | Área / Flujo | Hallazgo | Corrección aplicada |
| :--- | :--- | :--- | :--- | :--- |
| `UA-01` | Alta | Panel de empresa | Un único panel largo mezclaba perfil, vacantes, encaje y solicitudes, dificultando orientarse en pantalla. | Reorganización en pestañas conectadas (`Perfil`, `Vacantes`, `Encaje`, `Solicitudes`) con roles `tablist`/`tab`, `aria-selected` y avisos por pestaña. |
| `UA-02` | Alta | Interés en vacantes (`Q-04`) | El botón de interés necesitaba reflejar estado persistente real y anunciarse claramente al cambiar. | Persistencia vía API (`listCandidateInterests`, `createCandidateInterest`, `withdrawCandidateInterest`), `aria-pressed` y `aria-live="polite"` en el aviso `role="status"`. |
| `UA-03` | Media | Legibilidad y encoding | Algunos separadores y textos en vistas mostraban caracteres rotos (`mojibake`) o búsquedas por ID de demo poco claras. | Limpieza de separadores `·` en UTF-8 y ocultación de la búsqueda por ID de demo en el panel de empresa. |
| `UA-04` | Media | Móvil, teclado y privacidad | Necesidad de mantener visibles las reglas de privacidad antes del match y foco/etiquetas claras en formularios y botones. | Mensajes explícitos de privacidad antes del match mutuo, `aria-label` en filtros/secciones y verificación de navegación con teclado y vistas móvil/escritorio. |

## 3. Verificación y límites honestos

- **Verificación automatizada y manual:** pruebas unitarias de componentes (`Vitest`), lint (`ESLint`), tipado (`TypeScript`) y comprobación manual de navegación por teclado y vistas en escritorio y móvil.
- **Límites honestos:** esta evaluación cubre una muestra reducida de 4 participantes y comprobaciones funcionales de teclado/ARIA y responsive; no sustituye una auditoría formal WCAG AAA ni pruebas exhaustivas con lectores de pantalla comerciales en todos los sistemas operativos.

_Nota: este informe no contiene datos personales, credenciales ni secretos._