---
description: Retoma InfoCampus ERP desde la bitácora: lee «CONTINUAR AQUÍ» y ejecuta el siguiente paso
---

Trabajo por pasos: una ventana = un paso. Esta ventana es la del siguiente paso. Gasta pocos tokens: lee solo lo necesario.

**1. Lee lo mínimo.**
- `BITACORA.md` (raíz): el resumen del inicio y la sección «CONTINUAR AQUÍ». No leas el historial entero.
- Si `BITACORA.md` no existe, es la primera vez: lee `README.md` y `docs/PLAN_MEJORAS.md` (y `docs/MEJORAS.md` / `docs/AUDITORIA.md` solo si el plan los cita), toma el primer paso pendiente del plan y créalo al cerrar (paso 4).
- Si hay argumentos ($ARGUMENTS), son el paso o la zona a retomar (`backend`, `frontend`, `supabase`).

**2. Dime en 3 líneas, antes de empezar:**
- Dónde quedó el proyecto.
- Qué paso toca ahora.
- Qué necesita de mí Arin, si algo queda pendiente.

**3. Ejecuta ese paso** siguiendo al pie de la letra el prompt de «CONTINUAR AQUÍ» (o el paso del plan si es la primera vez). Si depende de una decisión o prueba de Arin que no está hecha, para y pregúntala. No avances al paso siguiente por tu cuenta. Ejecuta las pruebas/comprobaciones que el proyecto tenga antes de dar el paso por hecho.

**4. Cierra el paso** (sin saltarte nada):
- Crea o actualiza `BITACORA.md` con una entrada fechada: qué se hizo, cómo se verificó, decisiones tomadas. Si no existe, créala con un resumen arriba y una sección «CONTINUAR AQUÍ».
- Marca el paso como hecho en `docs/PLAN_MEJORAS.md`.
- Reescribe «CONTINUAR AQUÍ» con el prompt del paso siguiente (listo para pegar) y lo que debe hacer Arin.
- Termina con un cierre de máximo 5 líneas, en español y sin jerga, que acabe con: «abre un chat nuevo en esta carpeta y escribe /estado».

Reglas: nunca pongas secretos en el chat ni en el repo; un solo paso por ventana.
