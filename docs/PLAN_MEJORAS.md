# Plan de mejoras de InfoCampus ERP

> **Para quien lo ejecute:** usar `superpowers:executing-plans` o `superpowers:subagent-driven-development`, un bloque a la vez. Las casillas `- [ ]` marcan el avance.

**Meta:** que las operaciones básicas funcionen, que no se pierda dinero ni permisos, y que la demo se pueda enseñar sin miedo.

**Cómo:** primero lo que protege (bloque 0), luego red de pruebas (1), después un fallo por bloque con su prueba antes del arreglo. Lo visual va al final, sobre datos que ya son correctos.

**Tecnología:** FastAPI, asyncpg, PostgreSQL, React 19, Vite, pytest, Vitest, k6.

**Base:** [AUDITORIA.md](AUDITORIA.md) y [MEJORAS.md](MEJORAS.md). Los códigos (C1, A5, M9, V3…) vienen de ahí.

## Reglas para todos los bloques

- Nada se prueba contra Render, Supabase ni Neon. Base local o de CI siempre.
- Groq nunca se llama de verdad: `GROQ_API_KEY=""` o el servidor falso del bloque 12.
- Nunca usar `backend/.env` en pruebas: apunta a un servidor remoto.
- Primero la prueba que falla, luego el arreglo. Un bloque, una rama, un commit.
- Ningún secreto en archivos ni en el chat.
- Commits y push solo cuando Arin lo pida.

## Vigilar especialmente

1. Dos personas cobrando o inscribiendo a la vez → una sola operación vale (bloques 3 y 5).
2. Fecha de convenio vacía, de hoy o ya pasada → mora correcta en los tres casos (bloque 4).
3. Nota 0 → se ve como 0, no como vacío (bloque 6).
4. Sesión que vence con un formulario a medio llenar → vuelve al login con aviso (bloque 8).
5. Nombres con `<`, `&`, `ñ` o letras de otros idiomas → PDF correcto, sin ejecutar nada (bloque 7).

## Orden

| Bloque | Qué | Cierra | Tamaño |
|---|---|---|---|
| 0 | Contener riesgos en producción | C2, C5, historial | 1 h, lo hace Arin |
| 1 | Pruebas y CI en `main` | M21, S6, S7 | Medio |
| 1B | Acceso demo sin contraseña (un clic por rol) | C2, parte de A9 y B9 | Medio |
| 2 | Que la API no se congele | C1, M10 | Chico |
| 3 | Dinero: deuda, cobro y montos | C3, A8, A10, B3, B4 | Grande |
| 4 | Mora única | A13 | Medio |
| 5 | Usuarios, permisos, cupos y contraseñas | C6, A1, A2, A3, A4, A9, A11, B2 | Grande |
| 6 | Notas y períodos | A5, A6, A7, M13, M14, M19 | Medio |
| 7 | XSS, PDF y cabeceras | C4, A16, M5, M15 | Chico |
| 8 | Sesión y login | A12, M1–M4, M6, M9, M16, M17 | Medio |
| 9 | Eva | A14, A15, M20 | Chico |
| 10 | Contrato entre pantallas y API | A18, M18, M11, M12, B8 | Grande |
| 11 | Visual | V1–V20 | Grande |
| 12 | Prueba de carga con k6 | — | Medio, **no ejecutar aún** |
| 13 | Dependencias, logs y limpieza | A17, A19, M7, M8, B1, B5–B7, B9, B10 | Medio |

Los bloques 2 a 9 dependen del 1. El 11 depende del 10. El 12 se corre después del 2.

---

## Bloque 0. Contener riesgos en producción

Solo paneles web, sin código.

- [ ] Supabase → *Advisors → Security*. Si aparece "RLS disabled in public", activar RLS en las 14 tablas, sin políticas para `anon` ni `authenticated` (el backend entra por conexión directa). Antes, comprobar con qué rol se conecta el backend: si no es dueño de las tablas, activar RLS lo dejaría sin acceso.
- [ ] Supabase → Edge Functions: si existe `chat` y no se usa, borrarla.
- [ ] Rotar la clave `anon`.
- [ ] Render: `SECRET_KEY_AUTH` nueva (cierra todas las sesiones), `ACCESS_TOKEN_EXPIRE_MINUTES=60`, `ALLOWED_ORIGINS` con la URL exacta de Vercel.
- [ ] Confirmar que la base desplegada solo tiene datos inventados. Si hay algo real, quitar ya las cuentas demo.
- [ ] En el equipo: `git checkout -- backend/.env.example` y `chmod 600 backend/.env`.

**Verificar:**
- El panel de seguridad de Supabase sin errores de RLS.
- Pedir `/rest/v1/usuarios?select=id&limit=1` con la clave `anon` nueva devuelve lista vacía o error de permiso.
- Un token anterior devuelve 401 en `/api/auth/verify`. El login y los 6 paneles siguen funcionando.

## Bloque 1. Pruebas y CI en `main`

**Archivos:** los de `origin/cursor/implement-prd-e6b1` (138 archivos). Se une sin conflictos y sus 95 pruebas pasan. Se descarta `cursor/senior-architecture-scalability-a08b`: hace lo mismo de otra forma; de ahí solo interesa la revocación que falla cerrada (bloque 8).

- [ ] Crear rama `mejoras/base` desde `main` y unir `origin/cursor/implement-prd-e6b1`.
- [ ] Revisar a mano el cambio completo: son 7.399 líneas nuevas que nadie ha aprobado.
- [ ] Levantar una base local desechable `infocampus_test`.
- [ ] Ejecutar `pytest -q` en `backend`, y `npm ci && npm run lint && npm test && npm run build` en `frontend`.
- [ ] Declarar `zod` en `frontend/package.json`.
- [ ] Añadir al CI: `pip-audit` y `npm audit --omit=dev --audit-level=high` como aviso, no como bloqueo.

**Verificar:** `95 passed`; lint con 0 errores; CI en verde en un PR de prueba; `npm ls zod` lo muestra como dependencia directa.

> Desde aquí los archivos de los bloques son los de esa rama: parte de la lógica vive en `backend/services/`. Si no se une, usar las líneas de AUDITORIA.md.

## Bloque 1B. Acceso demo sin contraseña

**Meta (pedido de Arin):** es un proyecto de portafolio. Un reclutador debe entrar a cualquier rol con **un clic**, sin escribir usuario ni clave. Pero ninguna contraseña puede existir en el código, el repositorio ni la pantalla. Esto reemplaza al "interruptor" que proponía C2 y cierra C2.

**Archivos:** crear `backend/routers/demo.py`, migración `cuentas_demo` (siguiente número libre); modificar `backend/config.py`, `backend/auth/jwt_handler.py`, `backend/auth/dependencies.py`, `scripts_db/populate.py`, `frontend/src/pages/auth/Login.jsx`, las dos `UsuariosPage.jsx`; **borrar** `frontend/src/constants/demoCredenciales.js`. La rama `cursor/implement-prd-e6b1` ya trae un `ENABLE_DEMO_LOGIN`: reutilizarlo en vez de empezar de cero. **Prueba:** `backend/tests/test_demo.py`

**Produce:**
- `POST /api/auth/demo` con `{rol: Literal['estudiante','profesor','coordinador','administrativo','tesorero','director']}`; responde igual que el login.
- Columna `usuarios.es_demo boolean NOT NULL DEFAULT false`. Solo las cuentas con `es_demo = true` se pueden abrir por esta vía.
- Token con `demo: true` y vencimiento de 45 minutos.
- Dependencia `no_demo` que responde 403 a una sesión demo.
- Variable `ENABLE_DEMO_LOGIN`, apagada por defecto.

- [ ] `test_demo_apagado_da_404`: con la variable en falso, el endpoint no existe.
- [ ] `test_demo_entra_en_los_6_roles`: 200, token con `demo: true` y `exp` a 45 minutos o menos.
- [ ] `test_demo_rechaza_rol_inventado` (422) y `test_demo_rechaza_cuenta_real` (una cuenta con `es_demo = false` no entra por aquí).
- [ ] `test_cuenta_demo_no_entra_por_login_normal`: cualquier contraseña da 401. La clave guardada es `secrets.token_urlsafe(32)`, generada y descartada. **Así la contraseña vieja que sigue en el historial de Git deja de servir.**
- [ ] `test_demo_no_hace_lo_delicado`: 403 al cambiar contraseñas, crear, editar o desactivar usuarios, cerrar ciclo y tocar becas o convenios. Crear, cobrar y calificar sí funcionan.
- [ ] `test_demo_limite_por_ip`: más de 10 entradas por minuto desde la misma IP → 429.
- [ ] `populate.py`: cuentas demo con clave aleatoria descartada; ninguna contraseña fija. Los usuarios nuevos reciben clave temporal aleatoria (se une con el bloque 5).
- [ ] Frontend: los botones "Entrar como …" llaman a `/auth/demo`; se borra `demoCredenciales.js` y la clave fija de las dos `UsuariosPage.jsx`.
- [ ] Reinicio de datos demo. **Decidir con Arin:** (A) una tarea nocturna que restaure los datos de ejemplo, o (B) no reiniciar y confiar en que la sesión demo no puede tocar lo delicado. Ojo: `populate.py` borra todo (A19), así que la opción A necesita un script aparte y no se corre contra la base real hasta el bloque 13.
- [ ] README: sección "Acceso demo" que explique el diseño (sin credenciales, sesiones limitadas, datos que se reinician). Es un punto a favor ante un reclutador.

**Verificar:** las pruebas; en el navegador, un clic entra a cada uno de los 6 paneles; `grep -rn "demoCredenciales\|Infocampus" frontend/src` sin contraseñas; intentar iniciar sesión normal con la clave antigua da 401; el panel de director en modo demo no deja desactivar usuarios.

## Bloque 2. Que la API no se congele

**Archivos:** `backend/database.py`, `backend/routers/ia_context.py`, `backend/routers/auth.py`, `backend/routers/administrativo.py`. **Prueba:** `backend/tests/test_pool.py`

- [ ] Prueba `test_contexto_director_no_agota_pool`: 60 peticiones simultáneas a `/api/ia/contexto` con token de director; `assert all(r.status_code in (200, 503) for r in respuestas)` y después `assert client.get("/api/health").status_code == 200`. Debe fallar antes del arreglo.
- [ ] `obtener_contexto`: las tres consultas usan la misma `conn`, en serie. Desaparecen los `get_db()` anidados.
- [ ] `init_connection_pool`: `command_timeout=15`. `get_db`: `acquire(timeout=5)`; al agotarse, 503 "Servidor ocupado, intenta de nuevo".
- [ ] `pwd_context.verify` y `.hash` mediante `fastapi.concurrency.run_in_threadpool`.

**Verificar:** la prueba pasa; tras repetirla 3 veces, `SELECT count(*) FROM pg_stat_activity WHERE state='idle in transaction'` da 0.

## Bloque 3. Dinero

**Archivos:** crear `backend/services/cobros_service.py`; modificar `administrativo.py`, `estudiantes.py`, `dashboards.py`, `reportes.py`, `tesoreria_service.py`; migración `0003_pagos_estado.py`. **Prueba:** `backend/tests/test_cobros.py`

**Produce:**
- `async def deuda_de(conn, estudiante_id: int) -> Decimal`
- `async def cobrar(conn, estudiante_id: int, metodo: MetodoPago, referencia: str, clave: str) -> Cobro`
- `async def confirmar_pago(conn, pago_id: int, metodo: MetodoPago) -> None`
- `MetodoPago = Literal['efectivo','transferencia','tarjeta_debito','tarjeta_credito','bizum']`

- [ ] `test_inscribir_genera_deuda`: materia de 4 créditos a 45 → `deuda_de == Decimal('180.00')`.
- [ ] `test_confirmar_pago_baja_deuda_a_cero`.
- [ ] `test_ocho_cobros_simultaneos_cobran_una_vez`: 8 llamadas con la misma clave; `assert len(pagos) == n_materias`.
- [ ] `test_metodo_invalido_da_422` y no crea filas.
- [ ] `test_monto_lo_calcula_el_servidor`: enviar `valor_inscripcion=-100` da 422; `precio_credito` del cliente se ignora.
- [ ] `test_beca_fuera_de_rango_da_422` con 1000 y con -1.
- [ ] Deuda = inscripciones sin pago `completado`. `SELECT ... FOR UPDATE` de las inscripciones del alumno. Sin `except ... continue` dentro de la transacción.
- [ ] Migración: `clave_idempotencia UNIQUE` en `pagos`, `CHECK (monto >= 0)`, `CHECK (porcentaje_beca BETWEEN 0 AND 100)`. Antes, contar cuántas filas incumplen y avisar; no borrar nada.
- [ ] Reemplazar la búsqueda estimada y los ingresos que suman pendientes.

**Verificar:** las seis pruebas; a mano en local: reinscribir, ver la deuda, cobrar, ver cero, descargar el estado de cuenta con el mismo número.

## Bloque 4. Mora única

**Archivos:** `backend/services/calculos_financieros.py`, y quien hoy la calcule aparte (`dashboards.py`, `estudiantes.py`, `tesoreria_service.py`, `ia_context.py`). **Prueba:** ampliar `backend/tests/test_calculos_financieros.py`

**Produce:** `def esta_en_mora(inscripciones_impagas, convenio_activo: bool, convenio_hasta: date | None, hoy: date, dias_gracia: int, inicio_periodo: date | None) -> bool`, sin acceso a base.

- [ ] Casos: convenio hasta ayer → `True`; hasta hoy → `False`; activo sin fecha → `False`; período anterior impago → `True`; inscripción de hace `dias_gracia` días → `False`; de `dias_gracia + 1` → `True`; sin deuda → `False`.
- [ ] Usarla en todos los sitios y borrar las otras versiones.
- [ ] Las fechas se tratan siempre como `date`.
- [ ] Decidir con Arin: ¿la mora bloquea algo o solo avisa? Hoy la pantalla dice "Acceso bloqueado" y no bloquea.

**Verificar:** las siete pruebas; `grep -rn "pago_id IS NULL" backend/routers` no devuelve ninguna definición de mora; panel de director, tesorería y alumno muestran el mismo estado para el mismo alumno.

## Bloque 5. Usuarios, permisos, cupos y contraseñas

**Archivos:** crear `backend/auth/permisos.py`, `backend/services/usuarios_service.py`, `backend/services/inscripciones_service.py`, migración `0004_contrasena_temporal.py`; modificar `administrativo.py`, `auth.py`, `profesor_service.py`, `estudiante_dashboard.py`. **Prueba:** `backend/tests/test_permisos.py`, `test_usuarios.py`, `test_inscribir.py`

**Produce:**
- `ROLES_QUE_CREA: dict[str, set[str]] = {'director': {todos menos 'admin'}, 'coordinador': {'estudiante','profesor'}, 'administrativo': {'estudiante'}}`
- `def puede_editar(actor: dict, objetivo: dict, campos: set[str]) -> bool`
- `async def puede_ver_alumno(conn, actor: dict, alumno_id: int, parte: Literal['academico','financiero']) -> bool`
- `POST /api/auth/cambiar-contrasena` con `{actual, nueva}`

- [ ] `test_crear_usuario_ok` (hoy 500) y `test_secretaria_no_crea_director` (403), **en el mismo commit**.
- [ ] `test_tesorero_no_desactiva_director`, `test_secretaria_no_cambia_email_director`: 403.
- [ ] `test_profesor_no_ve_pagos`, `test_profesor_no_ve_alumno_ajeno`: 403; `test_profesor_ve_notas_de_su_alumno`: 200.
- [ ] `test_asistencia_de_seccion_ajena`: 403 y cero filas nuevas.
- [ ] `test_16_inscripciones_un_cupo`: exactamente una 200; `cupo_actual == cupo_maximo`.
- [ ] `test_no_inscribe_en_periodo_cerrado_ni_otra_carrera`: 400.
- [ ] `test_primera_matricula_devuelve_clave_una_vez` y `test_login_con_clave_temporal_exige_cambio`. Generarla con `secrets.token_urlsafe(9)`.
- [ ] Cupo con `UPDATE ... WHERE cupo_actual < cupo_maximo RETURNING id`.
- [ ] Quitar la contraseña fija de las dos pantallas `UsuariosPage.jsx`.
- [ ] Tratar `admin` como `director` en `require_roles`, una sola vez.

**Verificar:** todas las pruebas; a mano, los 6 roles entran y cada uno ve solo lo suyo; un alumno nuevo entra con su clave temporal y la cambia.

## Bloque 6. Notas y períodos

**Archivos:** `backend/routers/inscripciones.py`, `backend/services/academico_service.py`, `backend/services/profesor_service.py`, `backend/routers/periodos.py`, `frontend/src/pages/profesor/pages/SeccionDetallePage.jsx`. **Prueba:** `backend/tests/test_notas.py`, `test_periodos.py`

**Produce:** `Nota = Annotated[Decimal, Field(ge=0, le=10)]`, usado en nota final, corrección y evaluación.

- [ ] `test_profesor_no_cambia_nota_en_periodo_cerrado`: 409.
- [ ] `test_toda_modificacion_deja_historial`.
- [ ] `test_corregir_nota_ok` (hoy 500).
- [ ] `test_nota_0_se_devuelve_como_0` en detalle, sección, inscripción y boletín.
- [ ] `test_evaluacion_999_da_422`; `test_pesos_no_superan_100`; regrabar actualiza el peso.
- [ ] `test_crear_y_editar_periodo_ok` (hoy 500); solo un período activo, con índice único parcial.
- [ ] `test_cerrar_ciclo_actualiza_promedio_creditos_y_semestre`.
- [ ] Pantalla del profesor: rango 0–10.

**Verificar:** las pruebas; a mano: crear período 2026-2, activarlo, calificar, cerrar y ver al alumno en el semestre siguiente.

## Bloque 7. XSS, PDF y cabeceras

**Archivos:** crear `frontend/src/utils/escapeHtml.js`; modificar los dos `pdfUtils.js`, `backend/services/pdf_generator.py`, `backend/routers/reportes.py`, `frontend/vercel.json`. **Prueba:** `frontend/src/utils/escapeHtml.test.js`, `backend/tests/test_pdf.py`

**Produce:** `escapeHtml(valor: unknown): string`; `def txt(valor) -> str` en `pdf_generator.py` (usa `xml.sax.saxutils.escape`).

- [ ] `expect(escapeHtml('<img src=x onerror=1>')).toBe('&lt;img src=x onerror=1&gt;')`, y con `null`, comillas y `&`.
- [ ] `test_pdf_no_hace_peticiones`: nombre con `<img src="http://127.0.0.1:PUERTO/">` → 200 y cero visitas.
- [ ] `test_pdf_nombre_unicode`: "Łukasz Ñandú & Cía <3>" → 200 en los 4 PDF.
- [ ] Escapar **todas** las interpolaciones de los `pdfUtils.js`.
- [ ] Modelos: nombres sin `<` ni `>`, máximo 50 caracteres.
- [ ] `vercel.json`: `Content-Security-Policy` (`default-src 'self'`, API y tipos necesarios), `X-Content-Type-Options`, `Referrer-Policy`, `frame-ancestors 'none'`. Probar primero como `Report-Only`.

**Verificar:** repetir el ataque de C4 en el navegador: no se ejecuta nada y el nombre se lee tal cual. Las 75 pantallas sin avisos de CSP en consola.

## Bloque 8. Sesión y login

**Archivos:** `backend/config.py`, `backend/auth/jwt_handler.py`, `backend/routers/auth.py`, `backend/main.py`, `render.yaml`, `frontend/src/services/api.js`, `frontend/src/pages/auth/Login.jsx`. **Prueba:** `test_auth.py`, `api.test.js`

- [ ] `test_clave_corta_impide_arrancar` (menos de 32), `test_produccion_sin_origenes_no_arranca`.
- [ ] `test_token_sin_exp_o_jti_da_401`; `test_user_id_texto_da_401` (hoy 500).
- [ ] `test_revocacion_sin_base_da_503`; `logout` devuelve error si no pudo revocar; la app no arranca si falla la migración.
- [ ] `test_tiempo_usuario_inexistente`: se ejecuta `verify` contra un hash falso (comprobar la llamada, no el reloj).
- [ ] `test_bloqueo_por_cuenta`: 10 fallos en 15 minutos desde IP distintas → 429. Almacén compartido entre procesos.
- [ ] `test_password_5000_da_422`.
- [ ] Frontend: 401 de `/auth/login` muestra "Correo o contraseña incorrectos" sin recargar; cualquier otro 401 con sesión → login con "Tu sesión venció".
- [ ] Fijar en Render la IP de confianza según su documentación y medir con una petición con cabecera falsa.

**Verificar:** pruebas; a mano: contraseña mala muestra el mensaje y conserva el correo; token vencido devuelve al login con aviso.

## Bloque 9. Eva

**Archivos:** `backend/routers/ia_context.py`; borrar `supabase/functions/chat` si se confirmó en el bloque 0. **Prueba:** `backend/tests/test_ia.py` (cliente Groq simulado)

- [ ] `test_contexto_por_rol[...]` para los 6 roles y `admin`: 200 con datos (hoy fallan estudiante y tesorero).
- [ ] `test_config_invalida_no_rompe`: "setenta" → 422 al guardar; si ya está en la base, se usa 75.
- [ ] `test_chat_limites`: más de 2.000 caracteres → 422; rol `system` en historial → 422; mensaje 21 en un minuto → 429.
- [ ] `test_contexto_tesorero_sin_cedulas`.
- [ ] Si el contexto falla, Eva lo dice en vez de responder a ciegas.
- [ ] README y prompt con el mismo modelo (`llama-3.3-70b-versatile`; el README dice otro).

**Verificar:** pruebas; con el servidor falso del bloque 12, comprobar en lo recibido que van las notas del alumno y ninguna cédula.

## Bloque 10. Contrato entre pantallas y API

**Archivos:** las 15 filas de la tabla A18; `frontend/src/utils/retryFetch.js`; routers con listados. **Prueba:** `backend/tests/test_contrato.py`, pruebas de Vitest por hook

- [ ] Generar tipos con `openapi-typescript` desde `/openapi.json`, dentro del CI: si cambian y no se actualizan, falla.
- [ ] Una prueba por fila de A18 con la respuesta real de la API como dato de ejemplo.
- [ ] `mensajeDeError(err): string` único: entiende `detail` como texto, lista (422) u objeto. Nunca se pinta un objeto.
- [ ] `test_limit_fuera_de_rango` (`0`, `-1`, `101`) y `test_page_0`: 422. Listados con `limit` máximo 100.
- [ ] `withRetry` falla si alguna petición necesaria falla.
- [ ] Reinscripción: filtrar por período activo y devolver `carrera_id`.

**Verificar:** recorrido a mano de las 15 pantallas, creando algo real en cada una; cero 4xx o 5xx inesperados en la red.

## Bloque 11. Visual

**Archivos:** `frontend/src/constants/uiTokens.js`, `components/shared/*`, `layouts/*`, pantallas citadas. Orden: V1–V9, luego V10–V20.

- [ ] Escala de letra y colores en `uiTokens.js`; reemplazar los 648 tamaños fijos.
- [ ] `Modal` único con foco atrapado y Escape; migrar las 30 ventanas.
- [ ] `DashboardStatCard`: ancho completo e icono real.
- [ ] `aria-label` en botones de icono; `htmlFor` en campos.
- [ ] Listas con paginación y tarjetas en móvil.
- [ ] `prefers-reduced-motion`.

**Verificar:** axe en las 75 pantallas a 375 y 1280: 0 críticos y 0 de contraste; capturas antes y después; recorrido completo solo con teclado.

## Bloque 12. Prueba de carga (diseño, **no ejecutada**)

**Objetivo:** 50 usuarios simultáneos contra una copia local.

**Montaje**
- Código: copia con `git archive HEAD`, para que no exista ningún `.env`.
- Base: PostgreSQL 15 local `infocampus_carga`, llena con `populate.py`.
- API: `gunicorn main:app -w 2 -k uvicorn.workers.UvicornWorker --bind 127.0.0.1:8010`, igual que Render.
- Groq: servidor falso en `127.0.0.1:9099`, con `GROQ_BASE_URL=http://127.0.0.1:9099` y una clave inventada. El SDK instalado lee esa variable.
- k6 no está instalado en este equipo y Docker está apagado: hay que instalar uno de los dos.
- Los tokens se sacan en `setup()` con una IP distinta por usuario en `X-Forwarded-For`. Vale solo porque uvicorn confía en `127.0.0.1`; después del bloque 8 hay que dar un ajuste de prueba.

**Mezcla:** 35 estudiantes, 8 profesores, 3 directores, 2 tesoreros, 2 coordinadores. Lecturas con pausa de 1 a 4 s.

| Escenario | Qué hace | Duración | Aprobado si |
|---|---|---|---|
| `lectura` | Pantallas habituales de cada rol | 1 min subida, 5 min a 50, 30 s bajada | Fallos < 1%, p95 < 800 ms |
| `login` | 50 entradas a la vez | 1 vez | p95 < 3 s, sin 5xx |
| `ia` | 50 pidiendo `/ia/contexto` | 1 min | Fallos < 1% y `/health` responde. **Hoy se espera que congele la API (C1)** |
| `pdf` | 10 usuarios descargando estado de cuenta | 1 min | p95 < 2 s |

Los escenarios van por separado (`-e ESCENARIO=...`) para que uno no ensucie a otro.

Archivo propuesto `loadtest/infocampus.js`:

```js
import http from 'k6/http';
import { check, sleep } from 'k6';
import exec from 'k6/execution';

const BASE = __ENV.BASE || 'http://127.0.0.1:8010/api';
if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+\//.test(BASE)) {
  throw new Error('Solo se permite una copia local');
}
// usuarios.json: [{ "email": "...", "rol": "estudiante" }, ...] 50 filas, sin contraseñas
const USUARIOS = JSON.parse(open('./usuarios.json'));
const CLAVE = __ENV.CLAVE; // se pasa por variable, nunca escrita aquí
const QUE = __ENV.ESCENARIO || 'lectura';

const ESCENARIOS = {
  lectura: { executor: 'ramping-vus', exec: 'lectura', startVUs: 0,
    stages: [{ duration: '1m', target: 50 }, { duration: '5m', target: 50 }, { duration: '30s', target: 0 }] },
  login: { executor: 'per-vu-iterations', exec: 'entrar', vus: 50, iterations: 1, maxDuration: '2m' },
  ia: { executor: 'constant-vus', exec: 'contexto', vus: 50, duration: '1m' },
  pdf: { executor: 'constant-vus', exec: 'pdf', vus: 10, duration: '1m' },
};

export const options = {
  setupTimeout: '3m',
  scenarios: { [QUE]: ESCENARIOS[QUE] },
  thresholds: {
    'http_req_failed{tipo:prueba}': ['rate<0.01'],
    'http_req_duration{tipo:prueba}': [{ lectura: 'p(95)<800', login: 'p(95)<3000', ia: 'p(95)<1500', pdf: 'p(95)<2000' }[QUE]],
    checks: ['rate>0.99'],
  },
};

const login = (u, i, tipo) => http.post(`${BASE}/auth/login`,
  JSON.stringify({ username: u.email, password: CLAVE }),
  { headers: { 'Content-Type': 'application/json', 'X-Forwarded-For': `10.0.${QUE === 'login' ? 1 : 0}.${i + 1}` }, tags: { tipo }, timeout: '15s' });

export function setup() {
  if (QUE === 'login') return { sesiones: [] };
  const sesiones = USUARIOS.map((u, i) => {
    const r = login(u, i, 'preparar');
    if (r.status !== 200) throw new Error(`login ${i}: ${r.status}`);
    const d = r.json();
    return { token: d.access_token, id: d.user.id, rol: d.user.rol };
  });
  return { sesiones };
}

const RUTAS = {
  estudiante: (s) => [`/estudiante/${s.id}/dashboard-summary`, `/estudiante/${s.id}/notas`, `/estudiante/${s.id}/pagos`, `/estudiante/${s.id}/horario`],
  profesor: (s) => ['/dashboards/profesor', `/profesor/${s.id}/secciones`],
  director: () => ['/dashboards/institucional', '/dashboards/finanzas', '/administrativo/usuarios?limit=50'],
  tesorero: () => ['/tesorero/resumen-kpis', '/tesorero/pagos?limit=20', '/tesorero/estudiantes-mora'],
  coordinador: () => ['/dashboards/institucional', '/academico/estudiantes?limit=50', '/academico/secciones'],
};

const mia = (d) => d.sesiones[(exec.vu.idInTest - 1) % d.sesiones.length];
const pedir = (s, ruta, nombre) => {
  const r = http.get(`${BASE}${ruta}`, { headers: { Authorization: `Bearer ${s.token}` }, tags: { tipo: 'prueba', name: nombre }, timeout: '15s' });
  check(r, { 'estado 200': (x) => x.status === 200 });
  return r;
};

export function lectura(d) {
  const s = mia(d);
  for (const ruta of RUTAS[s.rol](s)) {
    pedir(s, ruta, ruta.replace(/\d+/g, ':n'));
    sleep(1 + Math.random() * 3);
  }
}
export function entrar() {
  const i = exec.vu.idInTest - 1;
  check(login(USUARIOS[i % USUARIOS.length], i, 'prueba'), { 'entra': (r) => r.status === 200 });
}
export function contexto(d) {
  const s = d.sesiones.find((x) => x.rol === 'director');
  pedir(s, '/ia/contexto', '/ia/contexto');
}
export function pdf(d) {
  const alumnos = d.sesiones.filter((x) => x.rol === 'estudiante');
  const s = alumnos[(exec.vu.idInTest - 1) % alumnos.length];
  pedir(s, `/reportes/estado-cuenta/${s.id}`, '/reportes/estado-cuenta/:n');
  sleep(1);
}
export function teardown() {
  check(http.get(`${BASE}/health`, { timeout: '5s' }), { 'la API sigue viva': (r) => r.status === 200 });
}
```

- [ ] Crear los archivos y el servidor falso de Groq, que escucha `POST /openai/v1/chat/completions` y devuelve un texto fijo.
- [ ] Generar `usuarios.json` desde la base local.
- [ ] Ejecutar en este orden: `lectura`, `login`, `pdf`, `ia`.
- [ ] Durante cada corrida, guardar cada 5 s: conexiones por estado en `pg_stat_activity`, CPU y memoria de la API.
- [ ] Repetir 3 veces y anotar la mediana.

**Verificar:** umbrales en verde; 0 conexiones `idle in transaction` al terminar; ninguna sección con `cupo_actual > cupo_maximo`; el registro del equipo no muestra conexiones salientes a Groq, Supabase ni Neon.

**Qué dice y qué no:** mide el código, no Render gratis (menos CPU y arranque en frío). Los tiempos reales serán peores.

## Bloque 13. Dependencias, logs y limpieza

- [ ] Cambiar python-jose por PyJWT; subir FastAPI y Starlette; quitar python-multipart; subir python-dotenv, axios, jspdf, react-router y vite. Una subida por commit, con toda la suite.
- [ ] Errores internos: mensaje genérico y código de seguimiento en las 65 respuestas. (La rama del bloque 1 ya reduce casi todas.)
- [ ] Logs solo con id interno; nunca cédula, correo ni lo escrito en el login.
- [ ] `populate.py`: negarse si el host no es local salvo `--si-borrar-todo`. Prueba `test_populate_rechaza_host_remoto`.
- [ ] `/docs` apagado en producción; tarea que borre tokens revocados ya vencidos.
- [ ] Borrar lo no usado (B10), un solo `requirements.txt`, llenar `LICENSE`, corregir `DEPLOY.md` y README.

**Verificar:** `pip-audit` y `npm audit --omit=dev` sin altos ni críticos que se puedan explotar, y los demás anotados con motivo; `grep -rn "cedula" backend | grep logger` vacío; suite completa y recorrido de los 6 roles.
