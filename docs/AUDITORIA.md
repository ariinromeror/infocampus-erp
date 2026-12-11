# Auditoría de InfoCampus ERP

**Fecha:** 23 de noviembre de 2026 · **Código revisado:** rama `main`, commit `4c72822` · **Sin cambios de código, sin tocar Supabase ni Neon, sin commits.**

## Resumen

La base está bien pensada: SQL siempre con parámetros (no encontré inyección SQL), contraseñas con bcrypt y roles en el servidor. Pero **no está en condiciones de llamarse "producción completa"**, como dice el README:

- Una sola cuenta con sesión puede congelar toda la API (probado con 60 peticiones).
- La contraseña de director es pública, así que cualquiera puede usar esa cuenta.
- Muchas operaciones básicas de escritura fallan siempre: crear usuarios, crear o editar períodos, corregir notas, guardar convenios, reinscribir, registrar notas finales.
- La deuda de un alumno puede desaparecer sin que haya pagado.

| Gravedad | Cantidad |
|---|---|
| Crítico | 6 |
| Alto | 19 |
| Medio | 21 |
| Bajo | 10 |

**Cómo leer la columna "Prueba":** *Reproducido* = lo ejecuté y vi el fallo. *Código* = se deduce leyendo, no lo ejecuté. *Sin verificar* = depende de producción, que no toqué.

## Cómo se hizo

- Copia del código en una carpeta temporal y una base PostgreSQL local desechable, llena con `populate.py`. Nunca se usó `backend/.env`.
- La skill `security-audit` **no está instalada** en esta máquina. Cubrí su terreno a mano: modelo de amenazas, autenticación, permisos, inyección, secretos, dependencias, historial. `code-review`, `web-review`, `ux-audit`, `systematic-debugging`, `writing-plans` y `verification-before-completion` sí se usaron.
- Visual: 75 pantallas a 375px y 1280px (150 capturas) con Chrome y axe-core.
- **Lectura:** backend, función de Supabase y SQL completos. Del frontend leí todos los servicios, autenticación, rutas y la mayoría de los hooks; las pantallas las recorrí todas en el navegador, pero no leí línea por línea todos los `.jsx`. El generador de datos se leyó por partes (esquema, usuarios y salida).
- **No revisado:** el despliegue real en Render y Vercel, la configuración de Supabase, ni llamadas reales a Groq.

---

## CRÍTICO

### C1. Una cuenta normal puede congelar toda la API
- **Dónde:** `backend/routers/ia_context.py:509-558`, `backend/database.py:79`
- **Prueba:** Reproducido. 60 peticiones simultáneas a `/api/ia/contexto` con una cuenta de director: 57 sin respuesta y `/api/health` muerto. Más de un minuto después seguía muerto, con las 20 conexiones en `idle in transaction`; hubo que matar el proceso. Con 40 no ocurrió.
- **Causa:** cada petición retiene una conexión y pide tres más. Cuando las 20 están ocupadas, todas esperan a todas, y `acquire()` no tiene tiempo límite.
- **Qué puede pasar:** caída total. La cuenta de director es pública (C2), así que basta un bucle desde un navegador.
- **Corregir:** usar una sola conexión para las tres consultas; `acquire(timeout=5)`; `command_timeout` en el pool; límite de peticiones por usuario.

### C2. La contraseña de todas las cuentas es pública y da acceso total de escritura
- **Dónde:** `frontend/src/constants/demoCredenciales.js:4`, `scripts_db/populate.py:83`, `frontend/src/pages/director/pages/UsuariosPage.jsx:105`, `frontend/src/pages/coordinador/pages/UsuariosPage.jsx:65`
- **Prueba:** Código. Misma contraseña para director, tesorero y todos los demás; va dentro del JavaScript público y el repositorio es público. Además es la contraseña que reciben los usuarios nuevos.
- **Qué puede pasar:** cualquiera cambia notas, cierra el ciclo, borra becas o desactiva al director. Si un día hay datos reales, es una fuga completa.
- **Corregir:** demo en una base separada que se reinicia cada noche y en modo solo lectura para lo delicado; contraseñas únicas fuera de la demo; un interruptor `ENABLE_DEMO_LOGIN`. Ya existe uno hecho y sin unir en la rama `cursor/implement-prd-e6b1`.

### C3. La deuda desaparece al inscribir
- **Dónde:** `backend/routers/administrativo.py:117-128`; lo disparan `frontend/src/pages/secretaria/SecretariaReinscripcionPage.jsx:98` y `frontend/src/pages/secretaria/hooks/useInscripciones.js:233`
- **Prueba:** Reproducido. Inscribí una materia de $180: el estado de cuenta mostró deuda 0 y al cobrar respondió "no tiene deudas pendientes".
- **Causa:** se crea un pago `pendiente` y se enlaza a la inscripción, pero todo el sistema entiende "tiene `pago_id`" como "ya pagó". Ningún endpoint pasa un pago de pendiente a completado.
- **Qué puede pasar:** dinero que nunca se cobra y alumnos que figuran al día.
- **Corregir:** deuda = inscripciones sin un pago **completado**; endpoint para confirmar pagos; migrar los pagos pendientes ya creados.

### C4. Robo de sesión con código dentro del nombre de un alumno (XSS guardado)
- **Dónde:** `frontend/src/pages/tesorero/components/pdfUtils.js:93` y `:157` (también `:255`, `:362`, `:470`), `frontend/src/pages/profesor/components/pdfUtils.js:156`
- **Prueba:** Reproducido. Secretaría guardó un nombre con HTML (respuesta 200); al generar el PDF en Estados de Cuenta como tesorero, el código se ejecutó en la ventana de impresión y alcanzó la página original.
- **Qué puede pasar:** esa ventana comparte origen con la app, y la sesión está en `localStorage` (`frontend/src/context/AuthContext.jsx:66`). Quien edita nombres puede robar la sesión del tesorero o del profesor. Lo mismo vale para el concepto de pago.
- **Corregir:** escapar todo texto antes de meterlo en el HTML, o generar el PDF con jsPDF o en el backend; validar nombres en el servidor; añadir CSP (hoy `frontend/vercel.json` no tiene cabeceras).

### C5. Tablas de Supabase posiblemente abiertas al público
- **Dónde:** `frontend/src/supabase/client.js:3-4` (URL y clave pública escritas en el código), `scripts_db/populate.py:409-597` (crea las tablas sin activar RLS ni permisos)
- **Prueba:** **Sin verificar**, porque no debía tocar Supabase. Es el punto más urgente de comprobar.
- **Qué puede pasar:** si RLS (la regla que decide quién ve cada fila) está apagado, con esa clave pública se puede leer y modificar `usuarios` sin pasar por el backend, incluido `password_hash`.
- **Corregir:** en el panel de Supabase abrir *Advisors → Security*. Si sale "RLS disabled", activar RLS en todas las tablas sin políticas para `anon`. `client.js` no lo importa nadie: se puede borrar. Rotar la clave `anon`.

### C6. Crear usuarios falla siempre
- **Dónde:** `backend/routers/administrativo.py:220-223`
- **Prueba:** Reproducido, error 500 con director y con secretaría: `Connection.cursor() missing 1 required positional argument`.
- **Causa:** quedó código de psycopg2 en un módulo migrado a asyncpg.
- **Qué puede pasar:** no se puede dar de alta a nadie por esa vía. Y la otra vía, primera matrícula, crea alumnos que no pueden entrar (A9).
- **Corregir:** `await conn.fetchrow("SELECT id ... WHERE cedula=$1 OR email=$2", ...)`. **Junto con A2**, porque hoy este error es lo único que tapa una escalada de permisos.

---

## ALTO

### A1. Tesorero o secretaría pueden desactivar al director o cambiarle el correo
- **Dónde:** `backend/routers/administrativo.py:250-297`
- **Prueba:** Reproducido, 200 en los dos casos.
- **Qué puede pasar:** dejar fuera al director o secuestrar su identificador de acceso. El tesorero no necesita este endpoint más que para convenios.
- **Corregir:** tabla de "quién puede editar a qué rol y qué campos"; tesorería solo campos de convenio y beca; nadie edita a alguien de mayor rango.

### A2. Escalada de permisos escondida en crear usuario
- **Dónde:** `backend/routers/administrativo.py:49` y `:216`
- **Prueba:** Código (hoy lo tapa C6). `rol` es texto libre: secretaría podría crear un director.
- **Corregir:** `Literal[...]` para el rol y matriz de roles permitidos según quién crea.

### A3. Un profesor puede cambiar la asistencia de secciones ajenas
- **Dónde:** `backend/routers/profesor_routes.py:178-191`
- **Prueba:** Reproducido. Con su propia `seccion_id` y una inscripción de otro profesor, quedó escrita.
- **Corregir:** comprobar que todas las `inscripcion_id` pertenecen a esa sección; si no, 403.

### A4. Un profesor lee pagos, notas y asistencia de cualquier alumno
- **Dónde:** `backend/routers/estudiante_dashboard.py:31-36`
- **Prueba:** Reproducido con `/estudiante/{id}/pagos` de un alumno que no es suyo.
- **Corregir:** el profesor solo ve a sus alumnos y nunca la parte financiera.

### A5. Notas modificables sin rastro y en períodos cerrados
- **Dónde:** `backend/routers/inscripciones.py:42-89`; la pantalla promete lo contrario ("solo se pueden registrar una vez")
- **Prueba:** Reproducido. Cambié una nota de 2024-2 (período cerrado) a 10; cero filas en `historial_notas`.
- **Corregir:** rechazar si el período está cerrado o ya hay nota; registrar siempre en historial, en la misma transacción.

### A6. Corregir notas falla siempre
- **Dónde:** `backend/routers/academico.py:294-303`
- **Prueba:** Reproducido, 500. `modificado_por` es texto y se envía un número.
- **Corregir:** `str(current_user['id'])` o cambiar la columna a entero con clave foránea.

### A7. Crear y editar períodos, y guardar convenios, falla siempre
- **Dónde:** `backend/routers/academico.py:199-203` y `:241-248`, `backend/routers/estudiantes.py:334-338`, `backend/routers/administrativo.py:67` y `:283`
- **Prueba:** Reproducido, 500 en crear período y en las dos vías de convenio. El período activo del seed terminó el 30/06/2026, así que el sistema no puede avanzar de ciclo.
- **Causa:** las fechas llegan como texto y asyncpg exige `date`.
- **Corregir:** declarar esos campos como `date` en los modelos Pydantic.

### A8. Cobro doble y cobros que fallan diciendo "éxito"
- **Dónde:** `backend/routers/estudiantes.py:62-120`
- **Prueba:** Reproducido. 8 clics simultáneos: dos cobros de $756 y 10 pagos para 5 materias. Con un método de pago demasiado largo: 200 "Pago registrado exitosamente. Total: $0.00".
- **Causa:** no se bloquean las filas, y el `except ... continue` sigue dentro de una transacción ya abortada.
- **Corregir:** `SELECT ... FOR UPDATE`, quitar ese `except`, `Literal` para el método de pago y una clave de idempotencia.

### A9. Los alumnos de primera matrícula no pueden entrar
- **Dónde:** `backend/routers/administrativo.py:320-322` y `:355-370`
- **Prueba:** Código. La contraseña temporal se genera y nunca se devuelve ni se envía. Tampoco existe ningún endpoint para cambiar o recuperar contraseñas. Se usa `random`, que es predecible.
- **Corregir:** `secrets`, mostrarla una sola vez, obligar a cambiarla en el primer acceso, y añadir cambio y recuperación de contraseña.

### A10. El servidor confía en los montos que manda el navegador
- **Dónde:** `backend/routers/administrativo.py:36-40` y `:335-351`, `:63`
- **Prueba:** Reproducido. Se registró un pago "completado" de **-$100**. Una beca de 1000% dio deuda de -$4.860.
- **Corregir:** calcular precio y créditos en el servidor; `Field(ge=0, le=100)` en becas; restricciones `CHECK` en la base.

### A11. Se venden más cupos de los que hay
- **Dónde:** `backend/routers/administrativo.py:81-85` y `:131`
- **Prueba:** Reproducido. Un cupo libre y 16 inscripciones a la vez: se aceptaron entre 3 y 16, según la ronda. También se aceptó inscribir en otra carrera y en un período cerrado.
- **Corregir:** `UPDATE ... SET cupo_actual=cupo_actual+1 WHERE cupo_actual<cupo_maximo RETURNING id`; validar período, carrera y prerrequisitos (la tabla existe y nadie la consulta al inscribir).

### A12. El límite de intentos de login no protege bien
- **Dónde:** `backend/routers/auth.py:15` y `:38`
- **Prueba:** Reproducido con gunicorn y 2 procesos: 10 intentos por minuto, no 5. Cambiando la cabecera `X-Forwarded-For` en cada intento: 30 de 30 sin bloqueo. **Sin verificar** cómo está Render: si confía en esa cabecera, se esquiva; si no, todos los usuarios comparten el mismo cupo. No hay límite por cuenta.
- **Corregir:** almacén compartido (Redis), límite por cuenta además de por IP, y configurar explícitamente la IP de confianza.

### A13. La mora nunca se activa en el período actual y los convenios vencidos protegen para siempre
- **Dónde:** `backend/services/calculos_financieros.py:161` y `:365`, `backend/routers/estudiantes.py:293`
- **Prueba:** Reproducido. Inscripción impaga desde el 01/02/2026 evaluada el 23/11/2026: `en_mora = False`. Convenio vencido en 2025 con $540 de deuda: `en_mora = False`.
- **Causa:** se compara una fecha con una fecha-hora; el error se traga y continúa. El README anuncia esta regla de tres niveles. Además hay al menos cuatro definiciones distintas de mora (`dashboards.py:48`, `tesorero.py:33-38`, `estudiantes.py:289-298` y este servicio).
- **Corregir:** una sola función de mora, con fechas `date`, con pruebas, y usada en todas partes.

### A14. Eva responde sin datos a estudiantes y tesorería
- **Dónde:** `backend/routers/ia_context.py:151-163` y `:442-443`; oculto en `:687-690`
- **Prueba:** Reproducido. Estudiante: `column reference "estado" is ambiguous`. Tesorero: comparación de fecha con fecha-hora. Las dos dan 500 y el chat sigue con contexto vacío.
- **Qué puede pasar:** la función estrella del README no sabe nada del alumno.
- **Corregir:** `a.estado`; comparar `date` con `date`; no tragarse el error. El director también puede romperla guardando texto en "asistencia mínima" (`:205`, reproducido).

### A15. El chat no tiene límites y envía datos personales a Groq
- **Dónde:** `backend/routers/ia_context.py:23-30`, `:448-455`, `:671-726`
- **Prueba:** Código (no se llamó a Groq). Sin límite de peticiones ni de tamaño, y el historial acepta mensajes con rol `system`. Al tesorero se le envían nombres, cédulas y deudas de hasta 15 alumnos.
- **Qué puede pasar:** gastar la cuota o el dinero de Groq desde una cuenta demo, y compartir datos personales con un tercero sin aviso.
- **Corregir:** límite por usuario y por día, máximo de 2.000 caracteres, rol `Literal['user','assistant']`, quitar cédulas y avisar al usuario.

### A16. El servidor hace peticiones a donde diga un nombre (SSRF por PDF)
- **Dónde:** `backend/services/pdf_generator.py:83` (también `:97` y `:161`)
- **Prueba:** Reproducido. Un nombre con `<img src="http://...">` hizo que el backend llamara a esa dirección al generar el estado de cuenta.
- **Corregir:** `xml.sax.saxutils.escape()` en todo texto que entre a `Paragraph`.

### A17. Dependencias con vulnerabilidades conocidas
- **Dónde:** `backend/requirements.txt:4-18`, `frontend/package.json:13-42`
- **Prueba:** Ejecutado. `pip-audit`: 20 avisos distintos en 5 paquetes (la herramienta muestra 38 filas con repetidos): python-jose 3.3.0 (4), python-multipart 0.0.9 (7), starlette 0.38.6 (7), python-dotenv (1), ecdsa (1). `npm audit`: 26 paquetes (1 crítico, 18 altos, 6 moderados, 1 bajo); de producción 12 (1 crítico: jspdf; 8 altos, entre ellos axios y react-router).
- **Matiz:** no todas se pueden explotar aquí. No hay subida de archivos (multipart no se usa) y react-router va en modo SPA. Prioridad: python-jose, starlette, jspdf, axios.
- **Corregir:** cambiar python-jose por PyJWT (eso también quita ecdsa), subir FastAPI, quitar python-multipart, `npm audit fix`.

### A18. Medio frontend espera otros datos de los que da la API
- **Dónde y prueba:**

| Pantalla | Problema | Archivo | Prueba |
|---|---|---|---|
| Profesor: notas finales | Lista siempre vacía: lee `data.data.inscripciones`, la API da `alumnos` | `frontend/src/pages/profesor/hooks/useNotas.js:20` | Reproducido |
| Profesor: notas finales | Valida 0–20; la API acepta 0–10 | `frontend/src/pages/profesor/pages/SeccionDetallePage.jsx:46` | Código |
| Secretaría: reinscripción | Nunca hay secciones: la API no devuelve `carrera_id` | `frontend/src/pages/secretaria/SecretariaReinscripcionPage.jsx:48` | Reproducido |
| Secretaría: inscripciones | Buscar alumno da 403 por rol | `frontend/src/pages/secretaria/hooks/useInscripciones.js:60` | Reproducido en API |
| Coordinador: secciones | Crear da 422 y no avisa | `frontend/src/pages/coordinador/pages/SeccionesPage.jsx:96-111` | Reproducido |
| Coordinador: períodos | Llama a `createPeriodo` y `updatePeriodo`, que no existen | `frontend/src/pages/coordinador/pages/PeriodosPage.jsx:39` y `:53` | Código |
| Coordinador: usuarios | "0 usuarios" siempre | `frontend/src/pages/coordinador/hooks/useUsuarios.js:15` | Reproducido |
| Coordinador: becas | Guardar da 403 | `frontend/src/pages/coordinador/pages/BecasPage.jsx:80` | Reproducido en API |
| Director: crear profesor | 422 y se rompe la pantalla (error #31 de React) | `frontend/src/pages/director/pages/ProfesoresPage.jsx:93-99` | Reproducido |
| Director: editar usuario | Cambiar rol o contraseña dice "actualizado" y no hace nada | `frontend/src/pages/director/pages/UsuariosPage.jsx:95-98` | Código |
| Director: usuarios | Sin nombres ("?"), y cuenta 200 de 231: "0 tesoreros" | `frontend/src/pages/director/pages/UsuariosPage.jsx:227` | Reproducido |
| Director: estado de cuenta | Descarga el reporte de **tesorería** en su lugar | `frontend/src/pages/director/pages/ReportesPage.jsx:219-220` | Código |
| Director: configuración | Muestra parámetros vacíos y "/20"; el backend usa 7.0 fijo | `frontend/src/pages/director/pages/ConfiguracionPage.jsx:8-22` | Reproducido (pantalla) |
| Tesorero: convenios | Siempre 0 (hay 8 vigentes en el seed) | `frontend/src/pages/tesorero/pages/ConveniosPage.jsx:42` | Reproducido |
| Estudiante: mora | La alerta nunca sale: lee `en_mora`, que no viene | `frontend/src/pages/estudiante/Dashboard.jsx:49` | Código |

- **Corregir:** contrato único (tipos generados desde OpenAPI), una prueba por endpoint, y mostrar siempre los errores.

### A19. Un script borra toda la base sin preguntar
- **Dónde:** `scripts_db/populate.py:399-406`
- **Prueba:** Código. `DROP TABLE ... CASCADE` de 14 tablas contra lo que diga `DATABASE_URL`, sin confirmación. El `backend/.env` de esta máquina apunta a un servidor remoto: un descuido con esa variable borra la base real. El esquema solo existe dentro de este script.
- **Corregir:** negarse si el host no es local salvo `--si-borrar-todo`; esquema en migraciones versionadas.

---

## MEDIO

| # | Problema | Dónde | Qué puede pasar | Corregir |
|---|---|---|---|---|
| M1 | Cerrar sesión puede no cerrarla: si falla la base, el token revocado se acepta y `logout` dice "Sesión cerrada". La migración que crea esa tabla también se traga su error. **Reproducido** | `backend/auth/jwt_handler.py:75-77` y `:96-97`, `backend/main.py:75-76` | Token robado sigue vivo | Fallar cerrado (503) y no arrancar si falla la migración |
| M2 | `SECRET_KEY_AUTH` se acepta vacía y sin largo mínimo. **Reproducido** | `backend/config.py:16` | Cualquiera podría firmar tokens | `Field(min_length=32)` y rechazar valores de ejemplo |
| M3 | Se aceptan tokens firmados sin vencimiento ni identificador. **Reproducido** | `backend/auth/jwt_handler.py:105-116` | Tokens eternos e irrevocables si alguien firma uno | Exigir `exp` y `jti`, más `iss` y `aud` |
| M4 | El README dice 60 minutos; `render.yaml` pone 1440 (24 h) | `render.yaml:27` | Robo de sesión útil un día entero | Poner 60 |
| M5 | Sesión en `localStorage` y sin cabeceras de seguridad | `frontend/src/context/AuthContext.jsx:66`, `frontend/vercel.json:1-3` | Agrava C4 | CSP y `nosniff`; a futuro, cookie httpOnly |
| M6 | CORS: con `ALLOWED_ORIGINS` vacía se abre a todo el mundo. **Reproducido.** El valor por defecto es correcto y un origen ajeno se rechaza (probado); no hay cookies, por eso es medio | `backend/main.py:122-127` | Config olvidada = API abierta | Fallar al arrancar en producción |
| M7 | 65 respuestas muestran el error interno al usuario, aunque el README dice lo contrario. **Reproducido** | `backend/routers/administrativo.py:144` y 64 más, `backend/main.py:212` | Da pistas de tablas y consultas | Mensaje genérico con un código de seguimiento |
| M8 | Cédula en el log de **cada** petición, y el usuario escrito en cada login | `backend/auth/dependencies.py:103`, `backend/routers/auth.py:40` y `:71` | Datos personales en Render; si alguien teclea la clave en el campo de usuario, queda escrita | Registrar solo el id interno |
| M9 | Se adivina qué cuentas existen por el tiempo: 499 ms si existe, 50 ms si no. **Reproducido** | `backend/routers/auth.py:70-76` | Enumerar usuarios | Verificar contra un hash falso |
| M10 | bcrypt bloquea el proceso entero durante cada login (unos 450 ms aquí) | `backend/routers/auth.py:76` | Con 50 entradas a la vez, todo se congela | `run_in_threadpool` |
| M11 | Peticiones raras dan 500: `limit=0`, `page=0`, `dias` enorme, contraseña de 5.000 caracteres, byte nulo, token con id de texto. **Reproducido** | `backend/routers/tesorero.py:89-90`, `backend/routers/administrativo.py:151-152`, `backend/routers/reportes.py:252`, `backend/auth/schemas.py:13-14` | Errores y ruido en logs | `Query(ge=1, le=100)` y `max_length` |
| M12 | Listados sin tope: `limit=1000000` devolvió todos los pagos (414 KB); `/academico/secciones` manda las 587. **Reproducido** | `backend/routers/tesorero.py:90`, `backend/routers/academico.py:577-645` | Lentitud y extracción masiva | Paginación obligatoria |
| M13 | Notas sin rango: evaluación de 999 con peso -50 aceptada (**reproducido**); la corrección tampoco valida. Al regrabar, el peso no se actualiza | `backend/routers/profesor_routes.py:32-37` y `:287`, `backend/routers/academico.py:67-69` | Promedios absurdos | `Field(ge=0, le=10)`, suma de pesos = 100 |
| M14 | Una nota de 0 se muestra como "sin nota". **Reproducido** | `backend/routers/estudiantes.py:181`, `backend/routers/inscripciones.py:208`, `backend/routers/academico.py:834`, `backend/routers/reportes.py:532` | Reprobados que parecen sin evaluar | `is not None` |
| M15 | PDF: un nombre con letra fuera de latin-1 (Łukasz) da 500. **Reproducido** | `backend/routers/reportes.py:234-240` | Alumno sin estado de cuenta | Nombre de archivo con la cédula |
| M16 | Login fallido: la página se recarga, se cierra el formulario y no se ve el mensaje. **Reproducido** | `frontend/src/services/api.js:48-55` | Nadie entiende por qué no entra | Excluir `/auth/login` de esa regla |
| M17 | Con el token vencido el usuario sigue dentro viendo errores. **Reproducido** | `frontend/src/services/api.js:53-59` | Pantallas vacías sin explicación | Todo 401 con sesión → volver a login con aviso |
| M18 | `withRetry` con `Promise.allSettled` nunca reintenta ni muestra error | `frontend/src/pages/director/hooks/useDirectorDashboard.js:16-27` y 3 más | Dashboards en cero, como si no hubiera datos | Revisar los resultados y fallar |
| M19 | El promedio, los créditos y el semestre nunca se actualizan; cerrar ciclo no los toca. `audit_logs` nunca se escribe | `backend/routers/periodos.py:118-149` | Alumnos siempre en el mismo semestre. "En mora: Acceso bloqueado" tampoco bloquea nada | Recalcular al cerrar ciclo; registrar auditoría |
| M20 | Función de Supabase alterna: CORS `*`, sin comprobar revocación ni cuenta activa, con clave de servicio y sin límites. **Sin verificar** si está desplegada | `supabase/functions/chat/index.ts:4-9` y `:653-675`, `supabase/config.toml:4-5` | Puerta trasera con permisos totales | Borrarla del proyecto y de Supabase si no se usa |
| M21 | Sin pruebas ni CI en `main`; 95 errores de ESLint; `zod` se usa sin estar declarado | `frontend/package.json:13-29`, `frontend/src/pages/auth/Login.jsx:10` | Los errores de arriba llegan a producción; un cambio de ESLint rompe el login | Ver plan, bloque 1 |

## BAJO

| # | Problema | Dónde |
|---|---|---|
| B1 | `/docs`, `/redoc` y `/openapi.json` públicos en producción | `backend/main.py:101-103` |
| B2 | El rol `admin` entra en unos endpoints y recibe 403 en otros (reproducido en 5) | `backend/routers/academico.py:687`, `backend/routers/estudiante_dashboard.py:34` |
| B3 | "Ingresos totales" suma pagos pendientes y cancelados | `backend/routers/dashboards.py:50`, `backend/routers/reportes.py:257-291` |
| B4 | Búsqueda de tesorería inventa la deuda (3 créditos por materia) | `backend/routers/tesorero.py:333-344` |
| B5 | `/requirements.txt` de la raíz contradice al del backend (sin asyncpg ni slowapi, otra versión de bcrypt) | `requirements.txt:7-41` |
| B6 | La tabla de tokens revocados crece sin limpieza | `backend/migrations/001_revoked_tokens.sql:2-5` |
| B7 | `LICENSE` vacío; `DEPLOY.md` dice carpeta `infocampus-erp` y 4 procesos, el README 2 | `docs/DEPLOY.md:20-22` |
| B8 | `asignarBeca` enviaría la beca en el cuerpo y el backend la lee de la URL: quitaría la beca diciendo "actualizada". Hoy nadie la llama | `frontend/src/services/tesoreroService.js:6-10`, `backend/routers/tesorero.py:355-358` |
| B9 | Contraseñas generadas con `Math.random` en el navegador | `frontend/src/pages/secretaria/hooks/useInscripciones.js:24` |
| B10 | Código sin uso: `client.js` de Supabase, `BlockedScreen`, `TareasPage`, 5 generadores de PDF | `frontend/src/components/BlockedScreen.jsx:5`, `backend/services/pdf_generator.py:175` |

---

## Pruebas: qué existe y qué pasó al ejecutarlo

**Confirmado: en `main` no hay pruebas ni CI** (cero archivos de test o `.github/workflows`).

| Qué ejecuté | Resultado |
|---|---|
| `python -m compileall backend scripts_db` | Sin errores |
| `npm ci` y `npm run build` | Compila. Avisos: tres archivos de ~500–610 KB |
| `npm run lint` | **Falla:** 95 errores y 18 avisos |
| Backend + base local | Arranca, `/api/health` 200 |
| `populate.py` (base local) | Funciona, 6,5 s |
| `pip-audit`, `npm audit` | Ver A17 |

**Importante:** en GitHub hay pruebas hechas y nunca unidas. Las ejecuté en la copia: `cursor/implement-prd-e6b1` → **95 pasan**; `cursor/senior-architecture-scalability-a08b` → **89 pasan**. Son dos caminos distintos para lo mismo; hay que elegir uno. La primera se une con `main` sin conflictos. **Ojo: aunque pasan todas, C1, C4, C6, A13 y A14 siguen en las dos ramas**, porque ninguna prueba los cubre.

## Historial de Git

**Sí: las credenciales que quitó `4c72822` siguen en el historial**, y el repositorio es **público**. Cualquiera puede verlas en el commit anterior.

| Qué | Dónde sigue | Estado |
|---|---|---|
| Lista de cuentas con contraseña (`credenciales_infocampus_*`, 4 nombres distintos) y `usuarios_y_claves.txt` | Historial, desde febrero 2026 | La contraseña sigue en uso: está también en 4 archivos de `HEAD` (C2) |
| Clave `anon` y URL de Supabase | Historial **y** `HEAD` (`frontend/src/supabase/client.js:4`) | Pública por diseño, pero solo es segura con RLS (C5) |
| Claves de Groq, contraseñas de base de datos, clave `service_role`, claves privadas | **No encontradas** en todo el historial (todas las ramas, búsqueda por patrones) | — |

**Recomendación:** cambiarlas, no confiar en borrar el historial.
1. Cambiar la contraseña de todas las cuentas que no sean demo.
2. Rotar la clave `anon` de Supabase después de confirmar RLS.
3. Rotar `SECRET_KEY_AUTH` para cerrar todas las sesiones. No la vi filtrada; es prevención.
4. Reescribir el historial es opcional y de último recurso: ya pudo copiarse.

La búsqueda por patrones no garantiza encontrar un secreto con formato raro.

**Aviso sobre tu copia:** `backend/.env.example` aparece borrado y `backend/.env` existe (está bien ignorado por Git). Si haces commit así, se pierde la plantilla. Además `.env` lo puede leer cualquier usuario del equipo: conviene `chmod 600`.

## Qué revisé y está bien

- **Inyección SQL:** no encontrada. Todos los valores van como parámetros; lo que se concatena son nombres de columna fijos. Probé comillas en login y búsqueda.
- **CORS:** un origen ajeno es rechazado con la configuración por defecto.
- **Estudiante contra estudiante:** un alumno no puede leer los pagos de otro (403).
- **Cierre de sesión normal:** un token revocado da 401.
- **Subida de archivos:** no existe en el proyecto.
- **Móvil:** ninguna de las 75 pantallas desborda la página a 375px (el corte es dentro de las tarjetas, ver `MEJORAS.md`).

## Qué hace cada módulo

| Módulo | Función |
|---|---|
| `backend/main.py` | Arranque, CORS, límite de login, migración única, rutas |
| `backend/config.py`, `database.py` | Variables de entorno; conexiones a PostgreSQL |
| `backend/auth/` | Crear y validar tokens, roles, modelos de login |
| `routers/auth.py` | Entrar, salir, perfil, verificar |
| `routers/academico.py` | Carreras, materias, secciones, períodos, horarios, profesores, corrección de notas |
| `routers/administrativo.py` | Usuarios, inscripciones, primera matrícula |
| `routers/inscripciones.py` | Notas finales y detalle de inscripción |
| `routers/profesor_routes.py` | Secciones, asistencia y evaluaciones del profesor |
| `routers/estudiantes.py` | Detalle, estado de cuenta, cobro, convenio |
| `routers/estudiante_dashboard.py`, `estudiante_routes.py` | Resumen, notas, asistencia, pagos y horario del alumno |
| `routers/tesorero.py` | KPIs, pagos, mora, ingresos, becas |
| `routers/periodos.py` | Cierre de ciclo y estadísticas |
| `routers/reportes.py`, `services/pdf_generator.py` | PDF de certificados, cuenta, tesorería y boletín |
| `routers/dashboards.py` | KPIs institucionales, financieros y de profesor |
| `routers/director_router.py` | Auditoría de notas y configuración |
| `routers/ia_context.py` | Contexto por rol y chat Eva con Groq |
| `services/calculos_financieros.py` | Mora y deuda |
| `scripts_db/populate.py` | Crea el esquema y los datos de ejemplo |
| `supabase/functions/chat` | Versión anterior de Eva |
| `frontend/src/services`, `context` | Cliente de la API y sesión |
| `frontend/src/pages/<rol>` | Sub-aplicación de cada uno de los 6 roles |
| `frontend/src/components`, `layouts` | Chat, menú, cabecera, piezas compartidas |
