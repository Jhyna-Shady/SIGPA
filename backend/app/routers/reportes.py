"""Módulo MIS: indicadores con universo, fórmula y advertencias; tendencias y resumen."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alpaca, Empadre, Esquila, EventoSanitario, Nacimiento, Usuario
from ..security import requiere
from ..services import kpi

router = APIRouter(prefix="/api/reportes", tags=["Reportes MIS"])


def _grupos(grupo: str | None) -> list[str] | None:
    return [grupo] if grupo else None


def _rango(inicio: date, fin: date):
    if inicio > fin:
        raise HTTPException(422, "El inicio del periodo debe ser anterior o igual al fin.")


@router.get("/kpis")
def kpis(inicio: date, fin: date, grupo: str | None = Query(None, pattern="^[ABC]$"),
         vacuna: str = "Enterotoxemia", edad_min_meses: int = Query(6, ge=0, le=240),
         db: Session = Depends(get_db), u: Usuario = Depends(requiere("reportes.ver"))):
    _rango(inicio, fin)
    return {"fecha_consulta": date.today(), "kpis": kpi.todos(db, inicio, fin, _grupos(grupo), vacuna, edad_min_meses)}


@router.get("/kpis-por-grupo")
def kpis_por_grupo(inicio: date, fin: date, vacuna: str = "Enterotoxemia",
                   edad_min_meses: int = Query(6, ge=0, le=240),
                   db: Session = Depends(get_db), u: Usuario = Depends(requiere("reportes.ver"))):
    _rango(inicio, fin)
    return {g or "Total": kpi.todos(db, inicio, fin, _grupos(g), vacuna, edad_min_meses) for g in ("A", "B", "C", None)}


@router.get("/tendencias")
def tendencias(desde: int = Query(2023, ge=2000), hasta: int = Query(2026, le=2100),
               vacuna: str = "Enterotoxemia", db: Session = Depends(get_db),
               u: Usuario = Depends(requiere("reportes.ver"))):
    if desde > hasta or hasta - desde > 15:
        raise HTTPException(422, "Rango de años inválido (máximo 15 años).")
    filas = []
    for anio in range(desde, hasta + 1):
        ini, fin = date(anio, 1, 1), date(anio, 12, 31)
        for g in ("A", "B", "C"):
            r = kpi.todos(db, ini, fin, [g], vacuna)
            filas.append({"anio": anio, "grupo": g, **{k: v["valor"] for k, v in r.items()}})
    return {"vacuna": vacuna, "series": filas}


@router.get("/evolucion-mensual")
def evolucion_mensual(desde: date, hasta: date, grupo: str | None = Query(None, pattern="^[ABC]$"),
                      db: Session = Depends(get_db), u: Usuario = Depends(requiere("reportes.ver"))):
    """Eventos registrados por mes y módulo (registros vigentes, no anulados)."""
    _rango(desde, hasta)
    meses = []
    m = date(desde.year, desde.month, 1)
    while m <= hasta and len(meses) < 60:
        meses.append(m.strftime("%Y-%m"))
        m = date(m.year + (m.month == 12), m.month % 12 + 1, 1)

    def serie(modelo, col_fecha, col_alpaca):
        mes = func.to_char(col_fecha, "YYYY-MM")
        q = (select(mes, func.count(modelo.id)).join(Alpaca, Alpaca.id == col_alpaca)
             .where(modelo.anulado.is_(False), col_fecha.between(desde, hasta)))
        if grupo:
            q = q.where(Alpaca.grupo == grupo)
        datos = dict(db.execute(q.group_by(mes)).all())
        return [datos.get(x, 0) for x in meses]

    return {
        "meses": meses,
        "series": {
            "Sanidad": serie(EventoSanitario, EventoSanitario.fecha_evento, EventoSanitario.alpaca_id),
            "Empadres": serie(Empadre, Empadre.fecha_empadre, Empadre.hembra_id),
            "Nacimientos": serie(Nacimiento, Nacimiento.fecha_nacimiento, Nacimiento.madre_id),
            "Esquilas": serie(Esquila, Esquila.fecha_esquila, Esquila.alpaca_id),
        },
    }


@router.get("/resumen")
def resumen(db: Session = Depends(get_db), u: Usuario = Depends(requiere("reportes.ver"))):
    por_grupo = db.execute(
        select(Alpaca.grupo, Alpaca.sexo, func.count()).where(Alpaca.estado == "activa")
        .group_by(Alpaca.grupo, Alpaca.sexo)
    ).all()
    tabla = {g: {"M": 0, "H": 0} for g in ("A", "B", "C")}
    for g, s, n in por_grupo:
        tabla[g][s] = n

    def contar(modelo):
        return db.scalar(select(func.count(modelo.id)).where(modelo.anulado.is_(False)))

    return {
        "alpacas_activas": sum(v["M"] + v["H"] for v in tabla.values()),
        "alpacas_baja": db.scalar(select(func.count(Alpaca.id)).where(Alpaca.estado == "baja")),
        "por_grupo": tabla,
        "eventos": {
            "sanitarios": contar(EventoSanitario),
            "empadres": contar(Empadre),
            "nacimientos": contar(Nacimiento),
            "esquilas": contar(Esquila),
        },
    }
