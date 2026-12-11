"""
Configuración global del proyecto Info Campus ERP
Migrado desde Django settings
"""
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    """
    Configuración del sistema usando variables de entorno
    """
    # Database - PostgreSQL
    DATABASE_URL: str
    
    # JWT Configuration
    SECRET_KEY_AUTH: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60  # 60 minutos (antes: 1440 = 24 horas)
    
    # CORS
    ALLOWED_ORIGINS: str = "https://ariinromeror-infocampus-erp.vercel.app"

    # AI / Groq
    GROQ_API_KEY: str = ""

    # Observability (RQ-10) — opcional: sin DSN, Sentry queda deshabilitado
    # y el resto de la app funciona exactamente igual.
    SENTRY_DSN: str = ""
    ENVIRONMENT: str = "development"

    # Acceso demo de un clic (POST /api/auth/demo), sin contraseña. Apagado por defecto.
    ENABLE_DEMO_LOGIN: bool = False
    DEMO_TOKEN_MINUTES: int = 45

    # sha256 de contraseñas que fueron públicas: ninguna cuenta puede entrar con ellas.
    CLAVES_QUEMADAS: frozenset[str] = frozenset({
        "4055b225f1bc15eb68e708e7acc195b22791943f43655131c70fb00f23a280dd",
    })

    # App Info
    APP_NAME: str = "Info Campus ERP API"
    APP_VERSION: str = "2.0.0"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  

@lru_cache()
def get_settings() -> Settings:
    """
    Retorna instancia cacheada de settings
    """
    return Settings()

settings = get_settings()