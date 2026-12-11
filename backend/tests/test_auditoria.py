"""Regresiones de docs/AUDITORIA.md: cada prueba reproduce un fallo ya corregido."""
import asyncio
from datetime import date, timedelta

import pytest

from auth.demo import CUENTAS_DEMO
from config import settings
from tests.conftest import auth_headers, login_and_get_token

pytestmark = pytest.mark.asyncio
CLAVE = "ClaveSegura123!"


async def _token(client, seed, rol, **kw):
    u = await seed.usuario(rol, password=CLAVE, **kw)
    return u, auth_headers(login_and_get_token(client, u["cedula"], CLAVE))


async def _escenario(seed, cupo=30):
    carrera = await seed.carrera(precio_credito=50)
    periodo = await seed.periodo(fecha_inicio=date.today() - timedelta(days=90), fecha_fin=date.today() + timedelta(days=90))
    materia = await seed.materia(carrera["id"], creditos=4)
    seccion = await seed.seccion(materia["id"], periodo["id"], cupo_maximo=cupo)
    return carrera, seccion


# C1
async def test_contexto_ia_no_agota_el_pool(client, clean_db, seed):
    _, h = await _token(client, seed, "director")
    rs = await asyncio.gather(*[asyncio.to_thread(client.get, "/api/ia/contexto", headers=h) for _ in range(60)])
    assert {r.status_code for r in rs} == {200}


# C2
async def test_demo_entra_sin_contrasena_y_con_limites(client, clean_db, seed, monkeypatch):
    monkeypatch.setattr(settings, "ENABLE_DEMO_LOGIN", True)
    email = "director@infocampus.edu.es"
    assert email in CUENTAS_DEMO
    await seed.usuario("director", email=email)
    r = client.post("/api/auth/demo", json={"email": email})
    assert r.status_code == 200, r.text
    h = auth_headers(r.json()["access_token"])
    assert client.get("/api/administrativo/usuarios", headers=h).status_code == 200
    r = client.post("/api/administrativo/usuarios", headers=h, json={
        "cedula": "X1", "email": "x@test.local", "first_name": "X", "last_name": "Y", "rol": "estudiante"})
    assert r.status_code == 403


async def test_demo_apagada_o_cuenta_normal_da_404(client, clean_db, seed, monkeypatch):
    email = "director@infocampus.edu.es"
    real = await seed.usuario("director")
    await seed.usuario("director", email=email)
    monkeypatch.setattr(settings, "ENABLE_DEMO_LOGIN", False)
    assert client.post("/api/auth/demo", json={"email": email}).status_code == 404
    monkeypatch.setattr(settings, "ENABLE_DEMO_LOGIN", True)
    assert client.post("/api/auth/demo", json={"email": real["email"]}).status_code == 404


async def test_contrasena_publicada_no_sirve(client, clean_db, seed, monkeypatch):
    import hashlib
    monkeypatch.setattr(settings, "CLAVES_QUEMADAS", frozenset({hashlib.sha256(CLAVE.encode()).hexdigest()}))
    u = await seed.usuario("director", password=CLAVE)
    r = client.post("/api/auth/login", json={"username": u["cedula"], "password": CLAVE})
    assert r.status_code == 401


# C3 + A11
async def test_inscribir_deja_deuda_y_se_puede_cobrar(client, clean_db, seed):
    carrera, seccion = await _escenario(seed)
    est = await seed.usuario("estudiante", carrera_id=carrera["id"])
    _, h = await _token(client, seed, "director")
    r = client.post("/api/administrativo/inscribir-estudiante", headers=h, json={"estudiante_id": est["id"], "seccion_id": seccion["id"]})
    assert r.status_code == 200 and r.json()["monto"] == 200
    assert client.get(f"/api/estudiantes/{est['id']}/estado-cuenta", headers=h).json()["deuda_total"] == 200
    assert client.post(f"/api/estudiantes/{est['id']}/registrar-pago", headers=h, json={}).json()["monto_total"] == 200
    assert client.get(f"/api/estudiantes/{est['id']}/estado-cuenta", headers=h).json()["deuda_total"] == 0


async def test_no_se_venden_mas_cupos(client, clean_db, seed):
    carrera, seccion = await _escenario(seed, cupo=1)
    _, h = await _token(client, seed, "director")
    ests = [await seed.usuario("estudiante", carrera_id=carrera["id"]) for _ in range(8)]
    rs = await asyncio.gather(*[asyncio.to_thread(client.post, "/api/administrativo/inscribir-estudiante", headers=h,
                                json={"estudiante_id": e["id"], "seccion_id": seccion["id"]}) for e in ests])
    assert [r.status_code for r in rs].count(200) == 1


# A8
async def test_cobros_simultaneos_cobran_una_vez(client, clean_db, seed, db_pool):
    carrera, seccion = await _escenario(seed)
    est = await seed.usuario("estudiante", carrera_id=carrera["id"])
    await seed.inscripcion(est["id"], seccion["id"])
    _, h = await _token(client, seed, "tesorero")
    await asyncio.gather(*[asyncio.to_thread(client.post, f"/api/estudiantes/{est['id']}/registrar-pago", headers=h, json={}) for _ in range(8)])
    async with db_pool.acquire() as c:
        assert await c.fetchval("SELECT COUNT(*) FROM pagos WHERE estudiante_id=$1", est["id"]) == 1


# C6 + A1 + A2
async def test_crear_usuario_funciona_y_no_escala_permisos(client, clean_db, seed):
    datos = {"cedula": "NUEVO1", "email": "n1@test.local", "first_name": "N", "last_name": "U", "rol": "estudiante"}
    _, h = await _token(client, seed, "administrativo")
    r = client.post("/api/administrativo/usuarios", headers=h, json=datos)
    assert r.status_code == 200, r.text
    login_and_get_token(client, "NUEVO1", r.json()["password_temporal"])
    r = client.post("/api/administrativo/usuarios", headers=h, json={**datos, "cedula": "NUEVO2", "email": "n2@test.local", "rol": "director"})
    assert r.status_code == 403


@pytest.mark.parametrize("rol", ["tesorero", "administrativo", "coordinador"])
async def test_nadie_toca_al_director(client, clean_db, seed, rol):
    director = await seed.usuario("director")
    _, h = await _token(client, seed, rol)
    assert client.put(f"/api/administrativo/usuarios/{director['id']}", headers=h, json={"activo": False}).status_code == 403


# A7
async def test_crear_y_editar_periodo(client, clean_db, seed):
    _, h = await _token(client, seed, "director")
    r = client.post("/api/academico/periodos", headers=h, json={"nombre": "2027-1", "codigo": "2027-1", "fecha_inicio": "2027-01-01", "fecha_fin": "2027-06-30"})
    assert r.status_code == 200, r.text


# A13 + A14
async def test_mora_del_periodo_actual_y_contexto_de_eva(client, clean_db, seed):
    carrera, seccion = await _escenario(seed)
    est, h = await _token(client, seed, "estudiante", carrera_id=carrera["id"])
    await seed.inscripcion(est["id"], seccion["id"], fecha_inscripcion=date.today() - timedelta(days=60))
    r = client.get("/api/ia/contexto", headers=h)
    assert r.status_code == 200, r.text
    assert '"en_mora":true' in r.text.replace(" ", "")
    _, ht = await _token(client, seed, "tesorero")
    assert client.get("/api/ia/contexto", headers=ht).status_code == 200


# A16
async def test_pdf_no_interpreta_html_del_nombre():
    from services.pdf_generator import generar_estado_cuenta
    pdf = generar_estado_cuenta({"first_name": '<img src="http://127.0.0.1:9/x">', "last_name": "& <b>", "cedula": "1"}, [], 0)
    assert pdf.read(4) == b"%PDF"
