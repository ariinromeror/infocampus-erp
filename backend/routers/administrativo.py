from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Dict, Any, Literal, Optional, List
from datetime import date
import secrets
from decimal import Decimal
import logging
from passlib.context import CryptContext

from auth.dependencies import require_roles
from database import get_db
from schemas.common import PaginationParams, pagination_params, paginated_payload
from utils.errors import GENERIC_ERROR_DETAIL

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)

router = APIRouter(
    prefix="/administrativo",
    tags=["Administrativo"],
    responses={401: {"description": "No autorizado"}, 403: {"description": "Prohibido"}}
)


Rol = Literal['estudiante', 'profesor', 'coordinador', 'administrativo', 'tesorero', 'director', 'admin']
MetodoPago = Literal['efectivo', 'transferencia', 'tarjeta_debito', 'tarjeta_credito']

# Qué roles puede crear o editar cada rol. Nadie gestiona a alguien de mayor rango.
ROLES_GESTIONABLES = {
    'admin': {'estudiante', 'profesor', 'coordinador', 'administrativo', 'tesorero', 'director', 'admin'},
    'director': {'estudiante', 'profesor', 'coordinador', 'administrativo', 'tesorero', 'director'},
    'coordinador': {'estudiante', 'profesor'},
    'administrativo': {'estudiante'},
    'tesorero': {'estudiante'},
}
# Tesorería solo toca lo financiero del alumno.
CAMPOS_TESORERO = {'es_becado', 'porcentaje_beca', 'convenio_activo', 'fecha_limite_convenio'}


def _exigir_rol_gestionable(actor: Dict[str, Any], rol_objetivo: str) -> None:
    if rol_objetivo not in ROLES_GESTIONABLES.get(actor['rol'], set()):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="No puedes gestionar usuarios con ese rol")


class InscripcionRequest(BaseModel):
    estudiante_id: int
    seccion_id: int
    generar_pago: bool = True


class PrimeraMatriculaRequest(BaseModel):
    first_name: str = Field(..., description="Nombre(s) del estudiante")
    last_name: str = Field(..., description="Apellido(s) del estudiante")
    cedula: str = Field(..., description="Cédula de identidad")
    email: str = Field(..., description="Email del estudiante")
    carrera_id: int = Field(..., description="ID de la carrera")
    metodo_pago: MetodoPago = Field(..., description="efectivo, transferencia, tarjeta_debito, tarjeta_credito")
    referencia: Optional[str] = Field(None, description="Número de transacción (opcional)")
    valor_inscripcion: float = Field(50.0, ge=0, description="Valor fijo de inscripción")
    creditos: int = Field(..., ge=0, le=60, description="Número de créditos del primer período")
    precio_credito: float = Field(..., description="Precio por crédito de la carrera")
    es_becado: bool = False
    porcentaje_beca: int = Field(0, ge=0, le=100)


class UsuarioCreateRequest(BaseModel):
    cedula: str
    email: str
    first_name: str
    last_name: str
    password: Optional[str] = Field(None, min_length=8, max_length=72)
    rol: Rol
    carrera_id: Optional[int] = None
    es_becado: bool = False
    porcentaje_beca: int = Field(0, ge=0, le=100)
    titulo_academico: Optional[str] = None
    especialidad: Optional[str] = None


class UsuarioUpdateRequest(BaseModel):
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    carrera_id: Optional[int] = None
    es_becado: Optional[bool] = None
    porcentaje_beca: Optional[int] = Field(None, ge=0, le=100)
    semestre_actual: Optional[int] = None
    activo: Optional[bool] = None
    convenio_activo: Optional[bool] = None
    fecha_limite_convenio: Optional[date] = None


@router.post("/inscribir-estudiante", summary="Inscribir estudiante a sección")
async def inscribir_estudiante(
    data: InscripcionRequest,
    current_user: Dict[str, Any] = Depends(require_roles(['administrativo', 'director', 'admin', 'coordinador']))
) -> Dict[str, Any]:
    try:
        async with get_db() as conn:
            estudiante = await conn.fetchrow("SELECT id, rol FROM public.usuarios WHERE id = $1", data.estudiante_id)
            if not estudiante or estudiante['rol'] != 'estudiante':
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estudiante no encontrado")

            seccion = await conn.fetchrow("SELECT id, cupo_maximo, cupo_actual FROM public.secciones WHERE id = $1", data.seccion_id)
            if not seccion:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sección no encontrada")

            if await conn.fetchrow("SELECT id FROM public.inscripciones WHERE estudiante_id = $1 AND seccion_id = $2",
                       data.estudiante_id, data.seccion_id):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Estudiante ya inscrito en esta sección")

            # Sin pago no se enlaza nada: `pago_id` significa «ya pagada» en todo el sistema.
            # Reserva atómica del cupo: con peticiones simultáneas solo entra quien cabe.
            if not await conn.fetchrow(
                "UPDATE public.secciones SET cupo_actual = cupo_actual + 1 "
                "WHERE id = $1 AND cupo_actual < cupo_maximo RETURNING id", data.seccion_id):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sección sin cupo disponible")

            pago_id = None
            monto = Decimal('0.00')
            if data.generar_pago:
                est = dict(await conn.fetchrow("""
                    SELECT u.es_becado, u.porcentaje_beca, u.carrera_id, c.precio_credito
                    FROM public.usuarios u
                    LEFT JOIN public.carreras c ON u.carrera_id = c.id
                    WHERE u.id = $1
                """, data.estudiante_id))

                materia_info = dict(await conn.fetchrow("""
                    SELECT m.creditos, s.periodo_id
                    FROM public.secciones s
                    JOIN public.materias m ON s.materia_id = m.id
                    WHERE s.id = $1
                """, data.seccion_id))

                creditos = Decimal(str(materia_info['creditos']))
                precio_credito = Decimal(str(est.get('precio_credito') or 50))
                monto = creditos * precio_credito

                if est.get('es_becado') and est.get('porcentaje_beca', 0) > 0:
                    porcentaje = Decimal(str(est['porcentaje_beca']))
                    monto -= monto * (porcentaje / Decimal('100'))


            insc_row = await conn.fetchrow("""
                INSERT INTO public.inscripciones (estudiante_id, seccion_id, pago_id, estado)
                VALUES ($1, $2, $3, 'activo')
                RETURNING id
            """, data.estudiante_id, data.seccion_id, pago_id)
            inscripcion_id = insc_row['id']

        return {
            "message": "Estudiante inscrito exitosamente",
            "inscripcion_id": inscripcion_id,
            "pago_id": pago_id,
            "monto": float(monto)
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error inscribiendo estudiante: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=GENERIC_ERROR_DETAIL)


@router.get("/usuarios", summary="Listar usuarios del sistema")
async def listar_usuarios(
    rol: Optional[str] = None,
    activo: Optional[bool] = None,
    pagination: PaginationParams = Depends(pagination_params(default_limit=50, max_limit=100)),
    current_user: Dict[str, Any] = Depends(require_roles(['administrativo', 'director', 'admin', 'coordinador']))
) -> Dict[str, Any]:
    try:
        async with get_db() as conn:
            filtros = []
            params = []
            idx = 1
            if rol:
                filtros.append(f"u.rol = ${idx}")
                params.append(rol)
                idx += 1
            if activo is not None:
                filtros.append(f"u.activo = ${idx}")
                params.append(activo)
                idx += 1

            where = f"WHERE {' AND '.join(filtros)}" if filtros else ""

            total_row = await conn.fetchrow(f"SELECT COUNT(*) as total FROM public.usuarios u {where}", *params)
            total = total_row['total']

            param_count = len(params)
            data_params = params + [pagination.limit, pagination.offset]
            rows = await conn.fetch(f"""
                SELECT u.id, u.cedula, u.email, u.first_name, u.last_name,
                    u.rol, u.activo, u.carrera_id, c.nombre as carrera_nombre
                FROM public.usuarios u
                LEFT JOIN public.carreras c ON u.carrera_id = c.id
                {where}
                ORDER BY u.rol, u.last_name
                LIMIT ${param_count + 1} OFFSET ${param_count + 2}
            """, *data_params)

            usuarios = []
            for row in rows:
                r = dict(row)
                usuarios.append({
                    "id":      r['id'],
                    "cedula":  r['cedula'],
                    "email":   r['email'],
                    "nombre":  f"{r['first_name']} {r['last_name']}",
                    "rol":     r['rol'],
                    "activo":  r['activo'],
                    "carrera": r['carrera_nombre']
                })

        return {"data": paginated_payload("usuarios", usuarios, pagination, total)}

    except Exception as e:
        logger.error(f"Error listando usuarios: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=GENERIC_ERROR_DETAIL)


@router.post("/usuarios", summary="Crear nuevo usuario")
async def crear_usuario(
    data: UsuarioCreateRequest,
    current_user: Dict[str, Any] = Depends(require_roles(['director', 'admin', 'coordinador', 'administrativo']))
) -> Dict[str, Any]:
    _exigir_rol_gestionable(current_user, data.rol)
    password_temporal = None if data.password else secrets.token_urlsafe(9)
    try:
        async with get_db() as conn:
            if await conn.fetchrow("SELECT id FROM public.usuarios WHERE cedula = $1 OR email = $2", data.cedula, data.email):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Usuario ya existe (cédula o email duplicado)")

            password_hash = pwd_context.hash(data.password or password_temporal)
            username = data.email.split('@')[0] + '_' + data.cedula[-4:]

            row = await conn.fetchrow("""
                INSERT INTO public.usuarios
                (username, cedula, email, first_name, last_name, password_hash, rol, carrera_id,
                 es_becado, porcentaje_beca, titulo_academico, especialidad, activo, semestre_actual)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, true, 1)
                RETURNING id
            """, username, data.cedula, data.email, data.first_name, data.last_name,
                password_hash, data.rol, data.carrera_id, data.es_becado,
                data.porcentaje_beca, data.titulo_academico, data.especialidad)

            usuario_id = row['id']

        return {"message": "Usuario creado exitosamente", "id": usuario_id, "usuario_id": usuario_id, "cedula": data.cedula,
                "password_temporal": password_temporal}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creando usuario: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=GENERIC_ERROR_DETAIL)


@router.put("/usuarios/{usuario_id}", summary="Actualizar usuario")
async def actualizar_usuario(
    usuario_id: int,
    data: UsuarioUpdateRequest,
    current_user: Dict[str, Any] = Depends(require_roles(['director', 'admin', 'coordinador', 'tesorero', 'administrativo']))
) -> Dict[str, Any]:
    try:
        async with get_db() as conn:
            objetivo = await conn.fetchrow("SELECT id, rol FROM public.usuarios WHERE id = $1", usuario_id)
            if not objetivo:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
            _exigir_rol_gestionable(current_user, objetivo['rol'])
            if current_user['rol'] == 'tesorero' and set(data.model_dump(exclude_none=True)) - CAMPOS_TESORERO:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                    detail="Tesorería solo puede cambiar becas y convenios")

            updates = []
            params = []

            field_map = {
                'email': data.email,
                'first_name': data.first_name,
                'last_name': data.last_name,
                'carrera_id': data.carrera_id,
                'semestre_actual': data.semestre_actual,
            }
            idx = 1
            for col, val in field_map.items():
                if val is not None:
                    updates.append(f"{col} = ${idx}")
                    params.append(val)
                    idx += 1

            bool_fields = {
                'es_becado': data.es_becado,
                'porcentaje_beca': data.porcentaje_beca,
                'activo': data.activo,
                'convenio_activo': data.convenio_activo,
                'fecha_limite_convenio': data.fecha_limite_convenio,
            }
            for col, val in bool_fields.items():
                if val is not None:
                    updates.append(f"{col} = ${idx}")
                    params.append(val)
                    idx += 1

            if not updates:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No hay campos para actualizar")

            params.append(usuario_id)
            await conn.execute(f"UPDATE public.usuarios SET {', '.join(updates)} WHERE id = ${idx}", *params)

        return {"message": "Usuario actualizado exitosamente"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error actualizando usuario: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=GENERIC_ERROR_DETAIL)


@router.post("/primera-matricula", summary="Crear estudiante y registrar pago de primera matrícula")
async def registrar_primera_matricula(
    data: PrimeraMatriculaRequest,
    current_user: Dict[str, Any] = Depends(require_roles(['administrativo', 'director', 'admin', 'coordinador']))
) -> Dict[str, Any]:
    try:
        async with get_db() as conn:
            if await conn.fetchrow("SELECT id FROM public.usuarios WHERE cedula = $1 OR email = $2", data.cedula, data.email):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ya existe un usuario con esa cédula o email")

            carrera = await conn.fetchrow("SELECT id, nombre, precio_credito FROM public.carreras WHERE id = $1", data.carrera_id)
            if not carrera:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrera no encontrada")

            password_temp = secrets.token_urlsafe(9)
            password_hash = pwd_context.hash(password_temp)
            username = f"{data.email.split('@')[0]}_{data.cedula[-4:]}"

            est_row = await conn.fetchrow("""
                INSERT INTO public.usuarios
                (username, cedula, email, first_name, last_name, password_hash, rol, carrera_id,
                 es_becado, porcentaje_beca, activo, semestre_actual)
                VALUES ($1, $2, $3, $4, $5, $6, 'estudiante', $7, $8, $9, true, 1)
                RETURNING id
            """, username, data.cedula, data.email, data.first_name, data.last_name,
                password_hash, data.carrera_id, data.es_becado, data.porcentaje_beca)
            estudiante_id = est_row['id']

            monto_creditos = Decimal(data.creditos) * Decimal(str(carrera['precio_credito']))
            monto_total = Decimal(str(data.valor_inscripcion)) + monto_creditos

            if data.es_becado and data.porcentaje_beca > 0:
                descuento = monto_total * Decimal(str(data.porcentaje_beca)) / Decimal('100')
                monto_total -= descuento

            periodo = await conn.fetchrow("SELECT id FROM public.periodos_lectivos WHERE activo = true LIMIT 1")
            periodo_id = periodo['id'] if periodo else None

            pago_row = await conn.fetchrow("""
                INSERT INTO public.pagos
                (estudiante_id, monto, metodo_pago, fecha_pago, estado, referencia, concepto, periodo_id)
                VALUES ($1, $2, $3, NOW(), 'completado', $4, $5, $6)
                RETURNING id
            """, estudiante_id, monto_total, data.metodo_pago, data.referencia,
                f'Primera Matrícula - {data.creditos} créditos - {carrera["nombre"]}',
                periodo_id)
            pago_id = pago_row['id']

        return {
            "message": "Primera matrícula registrada exitosamente",
            "estudiante": {
                "id":      estudiante_id,
                "nombre":  f"{data.first_name} {data.last_name}",
                "cedula":  data.cedula,
                "email":   data.email,
                "carrera": carrera['nombre'],
                "password_temporal": password_temp,
            },
            "pago": {
                "id":              pago_id,
                "total_pagado":    float(monto_total),
                "metodo_pago":     data.metodo_pago,
                "referencia":      data.referencia,
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error registrando primera matrícula: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=GENERIC_ERROR_DETAIL)
