"""SIGPA – Sistema de Información para la Gestión Productiva, Sanitaria y Reproductiva de Alpacas.

Prototipo académico con datos sintéticos (Asociación Alpaquera Simulada de Puno, AASP).
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .database import Base, engine
from .routers import admin, alpacas, auth, dss, eventos, reportes


@asynccontextmanager
async def ciclo_de_vida(_app):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    lifespan=ciclo_de_vida,
    title="SIGPA API",
    version="1.0.0",
    description="TPS + MIS + DSS para un caso académico simulado. No realiza diagnósticos veterinarios.",
)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGENES, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth, alpacas, eventos, reportes, dss, admin):
    app.include_router(r.router)


@app.get("/api/salud", tags=["Sistema"])
def salud():
    return {"estado": "ok", "sistema": "SIGPA", "version": app.version}


# Si existe el frontend compilado (frontend/dist), se sirve desde el mismo servidor.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def spa(ruta: str):
        archivo = DIST / ruta
        return FileResponse(archivo if ruta and archivo.is_file() else DIST / "index.html")
