"""Configuración de SIGPA leída desde variables de entorno."""
import os

DATABASE_URL = os.getenv(
    "SIGPA_DATABASE_URL", "postgresql+psycopg://sigpa:sigpa@localhost:5432/sigpa"
)
SECRET_KEY = os.getenv("SIGPA_SECRET_KEY", "cambiar-esta-clave-en-produccion-sigpa-2026")
TOKEN_MINUTOS = int(os.getenv("SIGPA_TOKEN_MINUTOS", "480"))
CORS_ORIGENES = os.getenv("SIGPA_CORS", "http://localhost:5173").split(",")
