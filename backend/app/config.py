"""Configuración de SIGPA leída desde variables de entorno."""
import os
from pathlib import Path

# Carga opcional de un archivo .env (raíz del proyecto o carpeta backend).
try:
    from dotenv import load_dotenv

    for _env in (Path(__file__).resolve().parents[2] / ".env", Path(__file__).resolve().parents[1] / ".env"):
        if _env.exists():
            load_dotenv(_env, override=False)
except ImportError:  # python-dotenv es opcional
    pass

DATABASE_URL = os.getenv(
    "SIGPA_DATABASE_URL", "postgresql+psycopg://sigpa:sigpa@localhost:5432/sigpa"
)
SECRET_KEY = os.getenv("SIGPA_SECRET_KEY", "cambiar-esta-clave-en-produccion-sigpa-2026")
TOKEN_MINUTOS = int(os.getenv("SIGPA_TOKEN_MINUTOS", "480"))
CORS_ORIGENES = os.getenv("SIGPA_CORS", "http://localhost:5173").split(",")
