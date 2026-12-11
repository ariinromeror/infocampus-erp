# Mejoras propuestas

Complemento de [AUDITORIA.md](AUDITORIA.md). Aquí van propuestas; los fallos están allá.
**Prioridad:** P1 = antes de enseñarlo como portafolio · P2 = siguiente · P3 = pulido.

## Parte A. Visual y uso

Revisado en Chrome sobre la copia local: 75 pantallas a 375px y 1280px, más axe-core, teclado y flujos a mano. Solo modo claro (no hay oscuro). No se probó con lector de pantalla real ni en tableta.

### Lo que dicen las medidas

| Medida | 375px | 1280px |
|---|---|---|
| Pantallas con desborde horizontal de página | 0 de 75 | 0 de 75 |
| Textos de menos de 12px | 70% (16.505 de 23.468) | 68% (19.310 de 28.484) |
| Pantallas con contraste insuficiente (ambos tamaños) | 148 de 150 | |
| Pantallas con botones sin nombre (ambos tamaños) | 82 de 150 | |
| Campos o listas sin etiqueta (axe) | 78 campos y 46 listas en total | |

En el código, `text-[10px]` aparece 437 veces y `text-[11px]` 211.

### P1. Arreglar ya

| # | Qué | Dónde | Por qué | Propuesta |
|---|---|---|---|---|
| V1 | Contraste del menú y textos secundarios: gris `#62748e` sobre `#0f172a` = 3,74; `#90a1b9` sobre blanco = 2,63. Mínimo 4,5 | `frontend/src/components/UniversalSidebar.jsx:31`, y `slate-400` en toda la app | Es el fallo más repetido; mucha gente no puede leerlo | `slate-300` en el menú oscuro; `slate-600` en texto secundario sobre blanco |
| V2 | Letra diminuta: casi todo a 10–11px, mayúsculas, muy espaciado e itálico | `frontend/src/constants/uiTokens.js:15` y 648 usos | Cansa y se ve "generado" | Escala de 12/14/16/20/28. Mayúsculas solo en etiquetas cortas. Sin itálica en el menú |
| V3 | Los KPI miden distinto y quedan huecos en la mitad de la pantalla | `frontend/src/components/shared/DashboardStatCard.jsx:38-41` | `className` pisa el `w-full`: todos los dashboards se ven rotos | Unir las clases en una sola cadena |
| V4 | Todos los KPI llevan el mismo icono | `frontend/src/components/shared/DashboardStatCard.jsx:19` | Los iconos de lucide no son funciones, así que cae en `Activity`. Además importa la librería entera | Pasar el componente y usarlo directo; baja también el archivo de 597 KB |
| V5 | Errores invisibles: crear sección no avisa, el login fallido recarga | AUDITORIA A18, M16 | El usuario cree que hizo algo | Mensaje junto al botón y sin cerrar el formulario |
| V6 | Botón de Eva en el login sin sesión, tapa "Ver más sobre este proyecto" a 375px | `frontend/src/App.jsx:128` | Promete notas y pagos a quien no ha entrado | Mostrar solo con sesión; margen inferior en móvil |
| V7 | Datos vacíos como si fueran reales: "0 tesoreros", "0 convenios", avatares "?" | AUDITORIA A18 | Quita confianza al primer vistazo | Corregir el dato y distinguir "vacío" de "no se pudo cargar" |
| V8 | Campo de documento cortado a 375px en Primera Matrícula | `frontend/src/pages/secretaria/SecretariaPrimeraMatriculaPage.jsx` | No se ve lo que se escribe | `min-w-0` en el campo o ponerlo en dos filas |
| V9 | Botones de menú y de cerrar sin nombre para lectores de pantalla | `frontend/src/layouts/Header.jsx:26`, `frontend/src/components/UniversalSidebar.jsx:78`; 587 lápices en Secciones | En móvil el menú es el único camino | `aria-label` en todos los botones de icono |

### P2. Siguiente

| # | Qué | Dónde | Propuesta |
|---|---|---|---|
| V10 | Ventanas emergentes: `Escape` no cierra (probado en Períodos), ninguna declara `role="dialog"` y hay unas 30 distintas | `frontend/src/pages/coordinador/pages/PeriodosPage.jsx`, varios | Un solo `Modal` con foco atrapado, Escape y devolución de foco |
| V11 | Contenido cortado en móvil dentro de la tarjeta: Secciones y Usuarios del director, Becas, Notas y Horario del alumno | `frontend/src/pages/director/pages/SeccionesPage.jsx`, `UsuariosPage.jsx` | En móvil, filas como tarjetas y el botón debajo |
| V12 | Listas enormes: Secciones pinta 587 filas y más de 1.170 botones | Director, coordinador y secretaría | Paginar; filtrar por período activo por defecto |
| V13 | "Promedio general 1.7": cuenta como 0 las materias sin nota | `frontend/src/pages/estudiante/pages/NotasPage.jsx:11-13` | Promediar solo las que tienen nota |
| V14 | Iconos gigantes en Convenios: `sm:size-18` son 72px | `frontend/src/pages/tesorero/pages/ConveniosPage.jsx:82` | `sm:size-5` |
| V15 | Etiquetas no unidas a su campo | Formularios de secretaría, tarifas y configuración | `htmlFor` e `id` en todos |
| V16 | Dos marcas: azul `#0A66C2` en login, índigo dentro, verde azulado en cargadores e impresos; títulos de tres estilos distintos | `Login.jsx`, `pdfUtils.js`, `shared/Loader.jsx`, Secciones del coordinador | Un color de marca y un componente de título |
| V17 | Mezcla de idiomas: "evaluaciones upcoming", "Dashboard", "Secure" | `frontend/src/pages/estudiante/Dashboard.jsx:57`, `frontend/src/layouts/Header.jsx:58` | Todo en español; quitar "Secure", no informa de nada |
| V18 | Sin respeto a "reducir movimiento"; el botón de Eva late sin parar | `frontend/src/components/ChatIA.jsx:107`, `frontend/src/index.css:30` | `prefers-reduced-motion` en CSS y Framer Motion |
| V19 | Horario: corta viernes y sábado también a 1280px | `frontend/src/pages/estudiante/pages/HorarioPage.jsx` | Columnas fluidas; en móvil, vista por día |
| V20 | La imagen de fondo del login no existe y se carga desde Unsplash, casi tapada al 90% | `frontend/src/pages/auth/Login.jsx:48-49` | Quitarla: no se ve y cuesta una petición |

### P3. Pulido

- V21. Título único por pantalla en la pestaña, descripción e imagen para compartir (`frontend/index.html`).
- V22. Tres pantallas sin `h1`: perfil de alumno de tesorería, estados de cuenta y certificados.
- V23. Moneda y fechas con tres países mezclados (`es-EC`, `es-VE`, `$231.280`); correos `.edu.es` y `.edu.ec`.
- V24. Frases de carga tipo "Sincronizando con base de datos": usar esqueletos.
- V25. Etiquetas de botón con verbo claro ("Crear sección" en vez de "Crear").
- V26. El aviso de arranque lento del login, más visible cuando de verdad está tardando.

### Auditoría UX (puertas duras)

Perfil: no existe `.ux-profile.md`, se usaron los valores por defecto. Alcance: las 75 pantallas. No se corrigió nada porque esta etapa es solo propuesta.

| Puerta | Resultado | Evidencia |
|---|---|---|
| 1. Sin anti-estética | Falla | Desenfoque detrás de las ventanas, todo en mayúsculas itálicas, degradado en Eva |
| 2. Modal donde bastaba edición en línea | Falla | Editar sección y corregir nota abren ventana |
| 3. Renombrar sin mover filas | No aplica | No existe esa función |
| 4. Confirmación de acciones destructivas | Parcial | Hay `ConfirmModal`; "Activar" período no confirma (leído en código) |
| 5. Textos con verbo y sin culpar | Parcial | "Crear", "Ingresar"; errores genéricos |
| 6. Validación al salir del campo | Falla | Solo al enviar, o nunca |
| 7. Movimiento y reducción | Falla | 0 usos de `prefers-reduced-motion` |
| 8. Patrón de página definido | Parcial | Listas y paneles reconocibles, sin patrón escrito |
| 9. Sin desborde a 375px | Pasa en página, falla en áreas táctiles | 0 desbordes; al menos 2 controles de menos de 40px de alto en 74 de 75 pantallas móviles |
| 10. Acabado visual | Falla | V3, V7, V14 en capturas |

| Skill VectorLab | Resultado | Motivo |
|---|---|---|
| colour-palette | Falla | V1, V16 |
| typography | Falla | V2 |
| spacing | Falla | V3 |
| anti-slop | Falla | Puerta 1 |
| viewports | Parcial | V8, V11 |
| page-patterns | Parcial | Puerta 8 |
| surfaces | Falla | V10 |
| forms, labels, errors, defaults | Falla | V5, V15, M16 |
| keyboard | Parcial | Foco visible en login (probado); Escape falla |
| icon-buttons | Falla | V9 |
| verbs | Parcial | V25 |
| loaders | Parcial | Hay esqueletos y giros mezclados |
| empty-states | Parcial | Existen, pero sin acción y confunden vacío con error |
| motion, transitions, reduced-motion | Falla | V18 |

Sin comprobar: lector de pantalla, foco atrapado en todas las ventanas, tableta de 768px, zoom al 200%.

### Lo que ya está bien

Ninguna pantalla desborda en móvil, el menú se pliega, hay estados vacíos y esqueletos, los textos están en un español claro, el foco de teclado se ve en el login y el acceso por rol de la demo es muy rápido.

## Parte B. Backend y arquitectura

### P1

| # | Propuesta | Gana |
|---|---|---|
| S1 | Estado de pago explícito: `deuda = inscripciones sin pago completado`, y endpoint para confirmar pagos | Cierra C3 y unifica las cuatro versiones de mora |
| S2 | Capa de reglas (`services/`) con una función por regla: mora, deuda, inscribir, cobrar, calificar | Una prueba por regla; hoy está repetido en 8 archivos |
| S3 | Modelos Pydantic estrictos en todas las entradas (`date`, `Literal`, rangos, largos) | Cierra A2, A7, A10, M11 y M13 de una vez |
| S4 | Permisos por dueño del dato, no solo por rol (`puede_ver_alumno`, `puede_editar_usuario`) | Cierra A1, A3 y A4 |
| S5 | Pool con tiempos límite y una conexión por petición | Cierra C1 |
| S6 | Esquema en migraciones (Alembic, ya hecho en `cursor/implement-prd-e6b1`) | Hoy el esquema solo vive en el generador de datos |
| S7 | Pruebas y CI obligatorios para unir cambios | Evita que vuelvan los fallos de A18 |
| S8 | Cambio y recuperación de contraseña | Sin esto no hay producto |

### P2

| # | Propuesta | Gana |
|---|---|---|
| S9 | Tipos del frontend generados desde OpenAPI, con un cliente único (hoy hay 5 servicios y llamadas directas en 42 archivos más) | Los desajustes se ven al compilar |
| S10 | Autenticación en una sola consulta (token revocado + usuario) | Hoy cada petición abre 3 transacciones |
| S11 | Restricciones en la base: `CHECK` de beca y nota, un solo período activo, índice por `lower(email)` | Última defensa |
| S12 | Límite de peticiones con Redis, por cuenta y por IP | Cierra A12 y A15 |
| S13 | Auditoría real en `audit_logs`: quién, qué, antes y después | Notas, becas, pagos y usuarios |
| S14 | Cierre de ciclo completo: promedio, créditos, semestre y nuevo período | Cierra M19 |
| S15 | Paginación común y filtro por período | Cierra M12 y V12 |
| S16 | Registro sin datos personales y con id de petición; Sentry opcional | Ya empezado en las ramas sin unir |

### P3

- S17. Borrar lo que no se usa: función de Supabase, `client.js`, generadores de PDF repetidos, hooks muertos.
- S18. Un solo generador de PDF (hoy hay tres: ReportLab, jsPDF y ventana de impresión).
- S19. README honesto: quitar "Complete" y "strict RBAC on every endpoint" hasta cerrar los P1. Para un reclutador, una lista de problemas encontrados y corregidos vale más.
- S20. Llenar `LICENSE`.
