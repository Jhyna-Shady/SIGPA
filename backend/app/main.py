"""SIGPA – Sistema de Información para la Gestión Productiva, Sanitaria y Reproductiva de Alpacas.

Prototipo académico con datos sintéticos (Asociación Alpaquera Simulada de Puno, AASP).
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .database import Base, engine
from .routers import admin, alpacas, auth, dss, eventos, inicio, reportes
from .validacion import traducir_errores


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

for r in (auth, inicio, alpacas, eventos, reportes, dss, admin):
    app.include_router(r.router)


@app.exception_handler(RequestValidationError)
async def errores_en_espanol(_req: Request, exc: RequestValidationError):
    """Convierte los errores de validación en un mensaje claro en español para el usuario."""
    return JSONResponse(status_code=422, content={"detail": traducir_errores(exc.errors()),
                                                  "errores": jsonable_errors(exc.errors())})


def jsonable_errors(errores):
    return [{"campo": ".".join(str(x) for x in e.get("loc", [])[1:]), "tipo": e.get("type")} for e in errores]


@app.get("/api/salud", tags=["Sistema"])
@app.get("/api/health", include_in_schema=False)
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
