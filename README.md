<a href="https://ariinromeror-infocampus-erp.vercel.app/login"><img src="docs/img/portada.png" alt="InfoCampus, la gestión completa de un instituto, con la app en un móvil y su icono" width="100%"></a>

<p align="center">
  <a href="https://ariinromeror-infocampus-erp.vercel.app/login"><b>Probar la demo</b></a> ·
  <a href="docs/GUIA_TECNICA.md">Guía técnica</a> ·
  <a href="https://infocampus-backend.onrender.com/docs">API</a> ·
  <a href="https://github.com/ariinromeror/InfoCampus-Erp-Legacy">Versión antigua en Django</a>
</p>

<p align="center">
  <a href="https://github.com/ariinromeror/infocampus-erp/actions/workflows/backend-ci.yml"><img src="https://github.com/ariinromeror/infocampus-erp/actions/workflows/backend-ci.yml/badge.svg" alt="Pruebas del servidor"></a>
  <a href="https://github.com/ariinromeror/infocampus-erp/actions/workflows/frontend-ci.yml"><img src="https://github.com/ariinromeror/infocampus-erp/actions/workflows/frontend-ci.yml/badge.svg" alt="Pruebas de la web"></a>
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-316192?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB" alt="React 19">
  <img src="https://img.shields.io/badge/PWA-en_pantalla_de_inicio-5A0FC8?logo=pwa&logoColor=white" alt="PWA">
</p>

## Un instituto, seis trabajos distintos

El director quiere ver cómo va todo. El tesorero, quién debe dinero. El profesor, poner notas. El alumno, saber a qué hora tiene clase.

InfoCampus le da a cada uno su propia pantalla, y todas usan los mismos datos.

<img src="docs/img/recorrido.gif" alt="Recorrido por InfoCampus: entrada, panel del director, estudiantes, ingresos y mora" width="100%">

## Pruébalo en un minuto

Abre **[la demo](https://ariinromeror-infocampus-erp.vercel.app/login)** y elige quién eres. No hace falta cuenta.

| Entra como | Y mira esto |
|---|---|
| **Director** | Alumnos, ingresos y avisos del instituto |
| **Coordinador** | Carreras, materias y horarios |
| **Tesorero** | Cobros, recargos y becas |
| **Secretaría** | Matricular a un alumno |
| **Profesor** | Notas y asistencia |
| **Estudiante** | Horario, notas y saldo, y pregúntale a Eva |

El servidor gratuito se duerme: la primera carga puede tardar un minuto. Los datos son inventados.

## Instálala en el móvil

InfoCampus tiene manifiesto de PWA: se puede poner en la pantalla de inicio con su icono y abrir como una app.

- **iPhone:** en Safari, Compartir y «Añadir a pantalla de inicio».
- **Android:** en Chrome, menú y «Instalar aplicación» o «Añadir a pantalla de inicio».

Todavía no funciona sin conexión.

## Así se ve

| El panel del director | Los alumnos |
|---|---|
| ![Panel del director](docs/img/dashboard.png) | ![Lista de estudiantes](docs/img/estudiantes.png) |
| **Los ingresos** | **Quién debe dinero** |
| ![Ingresos por período](docs/img/ingresos.png) | ![Lista de mora](docs/img/mora.png) |

## Eva, la asistente que conoce al alumno

Cuando un alumno pregunta «¿cuánto debo?», el servidor busca sus datos y se los pasa a la IA junto con la pregunta. Eva responde con su saldo, sus notas y su horario.

```mermaid
flowchart LR
    A[Alumno pregunta] --> B[FastAPI]
    B -->|busca sus datos| C[(PostgreSQL)]
    C --> B
    B -->|pregunta + datos| D[Groq]
    D --> E[Respuesta<br>para ese alumno]
```

## Lo difícil, por dentro

- **La última plaza.** Si dos alumnos piden a la vez el último sitio de una clase, solo entra uno.
- **Los recargos por pagar tarde.** Dependen del plan de pago, del período y de los días de gracia. El dinero se calcula con `Decimal`.
- **Una demo abierta sin regalar las llaves.** Los botones de acceso dan un permiso de 45 minutos que no puede cambiar cuentas, becas ni ajustes.
- **Cerrar sesión cierra de verdad.** El permiso queda anulado también en el servidor.
- **De Django a FastAPI.** La primera versión era Django. Reescribí el servidor entero, con SQL escrito a mano.

| | |
|---|---|
| **74** rutas de API | **106** pruebas del servidor |
| **6** tipos de usuario | **PostgreSQL real** en las pruebas |

## Con qué está hecho

```mermaid
flowchart LR
    U[Móvil u ordenador] --> V[React 19 + Vite<br>en Vercel]
    V -->|JWT| R[FastAPI<br>en Render]
    R -->|asyncpg| S[(PostgreSQL<br>en Supabase)]
    R -.-> G[Groq: Eva]
```

<details>
<summary><b>Arrancarlo en tu ordenador</b></summary>

Necesitas Python 3.12, Node y PostgreSQL 15.

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # pon aquí tus datos
uvicorn main:app --reload
```

```bash
cd frontend
npm install
npm run dev
```

Para ver los botones de la demo, pon `ENABLE_DEMO_LOGIN=true`. Publicarlo está explicado en [docs/DEPLOY.md](docs/DEPLOY.md).

</details>

## Lo que todavía no hace

- **Las pruebas cubren la mitad del código** (52 %). Lo siguiente es llegar a más.
- **Es un proyecto personal.** Ningún instituto lo usa todavía en su día a día.

---

Hecho por **Arin Romero**. Fue mi primer proyecto completo, aprendiendo por mi cuenta y con IA como herramienta · [GitHub](https://github.com/ariinromeror)
