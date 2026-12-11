"""Cuentas demo (datos ficticios) y lo que una sesión demo no puede hacer."""
import re

CUENTAS_DEMO = frozenset({
    "abigail.vall112@alumnos.infocampus.edu.es",
    "angel.coronado19@alumnos.infocampus.edu.es",
    "armida.valencia98@alumnos.infocampus.edu.es",
    "benjamin.mir1@alumnos.infocampus.edu.es",
    "chelo.flor@infocampus.edu.es",
    "chus.valentin173@alumnos.infocampus.edu.es",
    "ciriaco.arevalo@infocampus.edu.es",
    "coordinador@infocampus.edu.es",
    "demetrio.espana116@alumnos.infocampus.edu.es",
    "director@infocampus.edu.es",
    "dominga.roca@infocampus.edu.es",
    "dora.herrero18@alumnos.infocampus.edu.es",
    "edelmiro.pinedo@infocampus.edu.es",
    "emelina.donoso@infocampus.edu.es",
    "esteban.hidalgo35@alumnos.infocampus.edu.es",
    "estefania.bilbao2@alumnos.infocampus.edu.es",
    "fabiola.pombo65@alumnos.infocampus.edu.es",
    "feliciana.canton@infocampus.edu.es",
    "gabriela.goni81@alumnos.infocampus.edu.es",
    "hector.miranda@infocampus.edu.es",
    "isidoro.morata@infocampus.edu.es",
    "jaime.romeu48@alumnos.infocampus.edu.es",
    "jose.antonio.cobo64@alumnos.infocampus.edu.es",
    "jose.manuel.jodar@infocampus.edu.es",
    "jose.rocamora@infocampus.edu.es",
    "julie.banos@infocampus.edu.es",
    "leopoldo.santana@infocampus.edu.es",
    "lilia.seco66@alumnos.infocampus.edu.es",
    "maria.carmen.pi32@alumnos.infocampus.edu.es",
    "maria.del.carmen.hernandez159@alumnos.infocampus.edu.es",
    "maria.jose.nieto@infocampus.edu.es",
    "maribel.leiva130@alumnos.infocampus.edu.es",
    "renata.morcillo20@alumnos.infocampus.edu.es",
    "ricardo.caballero@infocampus.edu.es",
    "rico.sole@infocampus.edu.es",
    "secretaria@infocampus.edu.es",
    "tesorero@infocampus.edu.es",
})

# La demo es pública: puede mirar todo y hacer lo cotidiano (inscribir, cobrar,
# calificar), pero no tocar cuentas, ciclos, becas, convenios ni configuración.
_PROHIBIDO = re.compile(
    r"^/api/(administrativo/(usuarios|primera-matricula)|periodos|academico/(periodos|carreras)"
    r"|tesorero/becas|director/configuracion|estudiantes/\d+/convenio)(/|$)"
)


def demo_no_puede(metodo: str, ruta: str) -> bool:
    return metodo not in ("GET", "HEAD", "OPTIONS") and bool(_PROHIBIDO.match(ruta))
