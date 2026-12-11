# BITACORA — Info Campus ERP

## Resumen
ERP académico (FastAPI + asyncpg en Render, frontend React en Vercel, base en Supabase).
Hubo una auditoría con 32 hallazgos (API se congela con 60 peticiones, clave pública de todos los roles, credenciales viejas en el historial, deuda que desaparece al inscribir, cobro doble, XSS al imprimir PDF, crear usuarios/períodos y corregir notas dan 500, etc.). Los documentos están en `docs/`: `docs/AUDITORIA.md`, `docs/MEJORAS.md` y `docs/PLAN_MEJORAS.md` (sin rastrear por git todavía).

## Plan por pasos (una ventana = un paso)
1. **Base de datos a Neon** (primero). Migrar de Supabase a Neon y repuntar `DATABASE_URL`.
2. **Script de ping a Render** para que el servidor gratis no se duerma.
3. **Cambios de la auditoría**, por bloques pequeños, empezando por seguridad/dinero (bloque a bloque, nunca todo de golpe).

## Análisis hecho (solo lectura)
- Conexión: `backend/database.py` usa asyncpg (pool, `statement_cache_size=0` por pgbouncer de Supabase) y psycopg2 para scripts. `DATABASE_URL` viene de variable de entorno (`backend/config.py`).
- `render.yaml` dice región frankfurt «cerca de Supabase»; comentarios mencionan Supabase/puerto 5432. Hay que actualizarlos.
- Esquema: solo hay `backend/migrations/001_revoked_tokens.sql` y `scripts_db/populate.py` (borra 14 tablas sin confirmar). **No hay un esquema completo en el repo**: hay que sacarlo de Supabase con `pg_dump`.
- `supabase/functions/chat` (Edge Function) y `frontend/.../client.js` usan Supabase: revisar si siguen en uso antes de apagar Supabase.
- Ya existe `GET /api/health` (hace `SELECT 1`): sirve para el ping, y además mantiene despierta la base.
- Riesgo: `scripts_db/credenciales_infocampus_*.txt` está en disco (no rastreado por git, pero comprobar `.gitignore`).
- Neon: usar la cadena *pooled* (con `-pooler`) mantiene compatible `statement_cache_size=0`; necesita `sslmode=require`. Neon suspende el cómputo por inactividad (el ping de /api/health también ayuda).

## Entrada: estado de la migración (Neon)
- Neon (rama de backend/.env, `neondb`): 29 tablas de un esquema viejo tipo Django (`portal_*`, `django_*`, `authtoken_*`, `usuarios` 516 filas, etc.). No tiene `revoked_tokens` ni el esquema actual. Confirmado como datos de prueba: se pueden reemplazar.
- Supabase `infocampus-erp` (id `grejfejbxalkhleqctxg`): estaba PAUSADO. Límite gratuito de 2 proyectos activos, así que se pausó `local-saas-engine` (id `srluopwkkkekarmairkd`) con OK de Arin. Después se pidió reactivar `infocampus-erp`: estado `COMING_UP`, todavía sin acceso a su base.
- Supabase ACTIVE_HEALTHY. Esquema real: 28 tablas en public + alembic_version (versión 006). Filas exactas: usuarios 226, inscripciones 1629, pagos 1675, secciones 587, materias 126, asistencias 20565, evaluaciones_parciales 3445, carreras 12, periodos_lectivos 7, revoked_tokens 78, audit_logs 200. O sea, sí hay datos (no son 0 como decía el listado).
- RLS desactivado en las 28 tablas (aviso crítico de Supabase). No aplicado: se decide con Arin.
- No hay carpeta alembic en el repo: el esquema hay que sacarlo de Supabase. No hay pg_dump ni sudo en la máquina; la contraseña de la base de Supabase no está disponible.
- Pendiente: decidir si se copian datos o solo esquema, y por qué vía.
- `eva-mimbri` sigue ACTIVE: no tocar.
- `local-saas-engine` quedó pausado: reactivar cuando haga falta (liberando otro cupo).

## Entrada: esquema aplicado a Neon
- Esquema extraído de Supabase (catálogo pg_catalog) y aplicado a Neon: 28 tablas, 33 claves foráneas, 91 índices, 23 secuencias, 1 función (`set_username_default`, no usada por ningún trigger). Verificado: coincide con el origen.
- DATOS COPIADOS (entrada posterior): 28 tablas, conteos idénticos Supabase/Neon (usuarios 226, pagos 1675, asistencias 20565...). Se usó SUPA_SERVICE_KEY de backend/.env y GRANT SELECT temporal a service_role, ya revocado.
- (Histórico) Datos: NO copiados en ese momento. La API REST de Supabase niega lectura con la clave publicable y con la clave anon (permiso denegado). Opciones pendientes: (a) clave de servicio guardada en un archivo fuera del repo; (b) volcado de datos hecho por Arin; (c) aceptar Neon solo con esquema vacío.
- Scripts en la carpeta temporal de la sesión: migracion/ (schema.sql, constraints.sql, fks.sql) y pgcheck/migrate.mjs (modo SOLO_ESQUEMA=1 ya usado).
- Pendiente de seguridad: RLS desactivado en las 28 tablas de Supabase (aviso crítico). No se ha tocado.

## Entrada 2026-11-24: paso 2, ping a Render
- Creado `.github/workflows/ping-render.yml` (GitHub Actions, cada 10 min + ejecución manual) y `scripts_db/ping_render.sh` (curl a `/api/health`, 60 s por intento, 2 reintentos; sale con error y mensaje claro si no hay 200).
- Verificado en local: URL real de Render devuelve 200 (exit 0); URL inválida falla con mensaje claro (exit 1).
- Decisión: GitHub Actions (no depende de la PC de Arin) y 10 min (Render duerme tras ~15 min). Sin secretos en el repo.
- Pendiente de Arin: el ping solo empieza al hacer commit y push. GitHub pausa los cron tras 60 días sin actividad en el repo.

## CONTINUAR AQUÍ
**Paso 2 completado** (ping a Render creado y probado en local; falta commit/push de Arin para que corra en GitHub). Siguiente: paso 3, cambios de la auditoría, primer bloque (seguridad/dinero).

**Qué debe hacer Arin:** cuando quiera, pedir el commit y push de `.github/workflows/ping-render.yml` y `scripts_db/ping_render.sh`; luego revisar en la pestaña Actions de GitHub que corre.

Prompt para pegar (modelo Opus, esfuerzo alto):

```
Paso 3 del plan en BITACORA.md, primer bloque: seguridad/dinero de docs/AUDITORIA.md, docs/MEJORAS.md y docs/PLAN_MEJORAS.md (lee solo lo de este bloque). No avances a otros bloques.
1) Antes de tocar código, lista los hallazgos de este bloque (clave pública de todos los roles, cobro doble, deuda que desaparece al inscribir, XSS al imprimir PDF, credenciales viejas) con el cambio mínimo para cada uno, y espera mi OK.
2) Haz los cambios de uno en uno, con prueba o verificación por cada uno. Nunca pongas secretos en el chat ni en el repo.
3) No hagas commit sin que yo lo pida.
4) Cierra: entrada fechada en BITACORA.md, reescribe «CONTINUAR AQUÍ» con el prompt del siguiente bloque y termina diciendo «abre un chat nuevo en esta carpeta y escribe /estado».
```
