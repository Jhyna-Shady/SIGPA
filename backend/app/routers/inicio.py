"""Pantalla de inicio adaptada al rol: qué tiene que hacer hoy cada usuario."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alpaca, Auditoria, DecisionDSS, Empadre, Esquila, EventoSanitario, Usuario
from ..security import PERMISOS, usuario_actual
from .deps import filtro_ambito

router = APIRouter(prefix="/api", tags=["Inicio"])


def _puede(u: Usuario, permiso: str) -> bool:
    return u.rol in PERMISOS[permiso]


@router.get("/inicio")
def inicio(db: Session = Depends(get_db), u: Usuario = Depends(usuario_actual)):
    out: dict = {"rol": u.rol}

    if _puede(u, "alpaca.ver"):
        filas = db.execute(
            select(Alpaca.grupo, Alpaca.sexo, func.count()).where(Alpaca.estado == "activa", filtro_ambito(u))
            .group_by(Alpaca.grupo, Alpaca.sexo)
        ).all()
        hato = {g: {"M": 0, "H": 0} for g in ("A", "B", "C")}
        for g, s, n in filas:
            hato[g][s] = n
        out["hato"] = {"total": sum(v["M"] + v["H"] for v in hato.values()), "por_grupo": hato}

        # Empadres sin diagnóstico de preñez con más de 30 días: recordatorio práctico.
        limite = datetime.now().date() - timedelta(days=30)
        out["empadres_sin_diagnostico"] = db.scalar(
            select(func.count(Empadre.id)).join(Alpaca, Alpaca.id == Empadre.hembra_id)
            .where(Empadre.anulado.is_(False), Empadre.diagnostico_prenez.is_(None),
                   Empadre.fecha_empadre <= limite, filtro_ambito(u))
        )
        ultimos = db.scalars(
            select(EventoSanitario).join(Alpaca, Alpaca.id == EventoSanitario.alpaca_id)
            .where(filtro_ambito(u), EventoSanitario.anulado.is_(False))
            .order_by(EventoSanitario.fecha_registro.desc(), EventoSanitario.id.desc()).limit(5)
        ).all()
        out["ultimos_sanitarios"] = [
            {"id": e.id, "alpaca_id": e.alpaca_id, "alpaca": e.alpaca_codigo, "tipo": e.tipo,
             "fecha": e.fecha_evento, "incompleto": e.incompleto} for e in ultimos
        ]
        out["esquilas_anio"] = db.scalar(
            select(func.count(Esquila.id)).join(Alpaca, Alpaca.id == Esquila.alpaca_id)
            .where(Esquila.anulado.is_(False), func.extract("year", Esquila.fecha_esquila) == datetime.now().year,
                   filtro_ambito(u))
        )

    if _puede(u, "sanidad.completar"):
        out["pendientes_sanitarios"] = db.scalar(
            select(func.count(EventoSanitario.id)).where(
                EventoSanitario.anulado.is_(False),
                or_(EventoSanitario.lote.is_(None), EventoSanitario.responsable.is_(None),
                    (EventoSanitario.tipo == "vacunacion")
                    & or_(EventoSanitario.producto.is_(None), EventoSanitario.dosis.is_(None))),
            )
        )

    if _puede(u, "dss.ver"):
        d = db.scalar(select(DecisionDSS).order_by(DecisionDSS.id.desc()).limit(1))
        out["ultima_decision"] = None if d is None else {
            "fecha": d.fecha, "grupos": d.grupos, "usuario": d.usuario.nombre, "justificacion": d.justificacion,
            "horas": d.horas_comprometidas,
        }

    if _puede(u, "auditoria.ver"):
        hace = datetime.now() - timedelta(days=1)
        out["denegados_24h"] = db.scalar(
            select(func.count(Auditoria.id)).where(Auditoria.resultado == "denegado", Auditoria.fecha >= hace)
        )
    if _puede(u, "usuarios.gestionar"):
        out["usuarios_activos"] = db.scalar(select(func.count(Usuario.id)).where(Usuario.activo.is_(True)))
    return out
