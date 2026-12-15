"""Cálculo de indicadores MIS con reglas de inclusión documentadas (sección 14.5 del plan).

Regla general: si el denominador es 0 el KPI se informa como «No calculable / datos
insuficientes» (valor = None), nunca como 0 %.
"""
from calendar import monthrange
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import Alpaca, Esquila, EventoSanitario, Nacimiento

EDAD_REPRODUCTORA_MESES = 24


def restar_meses(d: date, meses: int) -> date:
    total = d.year * 12 + (d.month - 1) - meses
    anio, mes = divmod(total, 12)
    mes += 1
    return date(anio, mes, min(d.day, monthrange(anio, mes)[1]))


def edad_meses(nacimiento: date, ref: date) -> int:
    meses = (ref.year - nacimiento.year) * 12 + ref.month - nacimiento.month
    if ref.day < nacimiento.day:
        meses -= 1
    return max(meses, 0)


def filtro_grupos(grupos: list[str] | None):
    return Alpaca.grupo.in_(grupos) if grupos else True


def activas_en(fecha_ref: date):
    """Alpacas nacidas hasta la fecha y no dadas de baja antes de ella."""
    return (Alpaca.fecha_nacimiento <= fecha_ref) & or_(
        Alpaca.fecha_baja.is_(None), Alpaca.fecha_baja > fecha_ref
    )


def ids_elegibles_vacuna(db: Session, grupos: list[str] | None, fecha_ref: date, edad_min_meses: int) -> set[int]:
    limite = restar_meses(fecha_ref, edad_min_meses)
    q = select(Alpaca.id).where(activas_en(fecha_ref), Alpaca.fecha_nacimiento <= limite, filtro_grupos(grupos))
    return set(db.scalars(q))


def ids_vacunados(db: Session, ids: set[int], vacuna: str, inicio: date, fin: date) -> set[int]:
    if not ids:
        return set()
    q = select(EventoSanitario.alpaca_id).where(
        EventoSanitario.alpaca_id.in_(ids),
        EventoSanitario.tipo == "vacunacion",
        func.lower(EventoSanitario.producto) == vacuna.strip().lower(),
        EventoSanitario.fecha_evento.between(inicio, fin),
        EventoSanitario.anulado.is_(False),
    )
    return set(db.scalars(q))


def es_registro_incompleto(ev: EventoSanitario) -> bool:
    """Regla de completitud de un evento sanitario (versión 1 de los controles)."""
    if not ev.responsable or not ev.lote:
        return True
    if ev.tipo == "vacunacion" and (not ev.producto or not ev.dosis):
        return True
    return False


def _resultado(nombre, unidad, num, den, valor, universo, filtros, advertencias, formula):
    calculable = den > 0 and valor is not None
    return {
        "nombre": nombre,
        "unidad": unidad,
        "formula": formula,
        "numerador": num,
        "denominador": den,
        "valor": round(valor, 2) if calculable else None,
        "estado": "ok" if calculable else "no_calculable",
        "mensaje": None if calculable else "No calculable / datos insuficientes",
        "universo": universo,
        "filtros": filtros,
        "advertencias": advertencias,
    }


def kpi_cobertura(db, inicio, fin, grupos=None, vacuna="Enterotoxemia", edad_min_meses=6):
    elegibles = ids_elegibles_vacuna(db, grupos, fin, edad_min_meses)
    vacunados = ids_vacunados(db, elegibles, vacuna, inicio, fin)
    den, num = len(elegibles), len(vacunados)
    return _resultado(
        "Cobertura de vacunación específica",
        "%",
        num,
        den,
        num / den * 100 if den else None,
        f"Alpacas activas al {fin.isoformat()} con al menos {edad_min_meses} meses de edad",
        {"inicio": inicio, "fin": fin, "grupos": grupos or ["A", "B", "C"], "vacuna": vacuna},
        [
            "Cuenta alpacas distintas, no dosis; excluye registros anulados.",
            "«Sin registro de vacunación» no equivale a «animal no vacunado».",
            "La elegibilidad es un parámetro sintético del caso; requiere validación veterinaria.",
        ],
        "(alpacas elegibles con registro válido de la vacuna en el periodo / alpacas elegibles) × 100",
    )


def kpi_natalidad(db, inicio, fin, grupos=None):
    limite = restar_meses(inicio, EDAD_REPRODUCTORA_MESES)
    hembras = set(
        db.scalars(
            select(Alpaca.id).where(
                Alpaca.sexo == "H", activas_en(inicio), Alpaca.fecha_nacimiento <= limite, filtro_grupos(grupos)
            )
        )
    )
    num = 0
    if hembras:
        num = db.scalar(
            select(func.count(Nacimiento.id)).where(
                Nacimiento.madre_id.in_(hembras),
                Nacimiento.vivo.is_(True),
                Nacimiento.anulado.is_(False),
                Nacimiento.fecha_nacimiento.between(inicio, fin),
            )
        )
    den = len(hembras)
    return _resultado(
        "Índice preliminar de natalidad",
        "%",
        num,
        den,
        num / den * 100 if den else None,
        f"Hembras activas al {inicio.isoformat()} con al menos {EDAD_REPRODUCTORA_MESES} meses",
        {"inicio": inicio, "fin": fin, "grupos": grupos or ["A", "B", "C"]},
        [
            "Cada registro de nacimiento vivo cuenta como una cría.",
            "Solo cuentan nacimientos de madres de la población de referencia.",
            "Indicador descriptivo; su interpretación requiere validación técnica.",
        ],
        "(nacimientos vivos del periodo / hembras reproductoras elegibles al inicio) × 100",
    )


def kpi_fibra(db, inicio, fin, grupos=None):
    q = (
        select(func.coalesce(func.sum(Esquila.peso_vellon_kg), 0), func.count(func.distinct(Esquila.alpaca_id)))
        .join(Alpaca, Alpaca.id == Esquila.alpaca_id)
        .where(Esquila.anulado.is_(False), Esquila.fecha_esquila.between(inicio, fin), filtro_grupos(grupos))
    )
    total, animales = db.execute(q).one()
    total = float(total)
    return _resultado(
        "Producción promedio de fibra",
        "kg/alpaca",
        round(total, 2),
        animales,
        total / animales if animales else None,
        "Alpacas distintas con esquila válida en el periodo",
        {"inicio": inicio, "fin": fin, "grupos": grupos or ["A", "B", "C"]},
        [
            "Fibra bruta en kg (las unidades g y lb se convierten al registrar).",
            "Varias esquilas de una alpaca en el periodo se suman a esa alpaca.",
            "No implica calidad comercial de la fibra.",
        ],
        "kg de fibra en esquilas válidas del periodo / alpacas distintas con esquila válida",
    )


def kpi_calidad(db, inicio, fin, grupos=None):
    eventos = db.scalars(
        select(EventoSanitario)
        .join(Alpaca, Alpaca.id == EventoSanitario.alpaca_id)
        .where(
            EventoSanitario.anulado.is_(False),
            EventoSanitario.fecha_evento.between(inicio, fin),
            filtro_grupos(grupos),
        )
    ).all()
    den = len(eventos)
    num = sum(0 if es_registro_incompleto(e) else 1 for e in eventos)
    return _resultado(
        "Conformidad de registros sanitarios almacenados",
        "%",
        num,
        den,
        num / den * 100 if den else None,
        "Eventos sanitarios guardados (no anulados) en el periodo",
        {"inicio": inicio, "fin": fin, "grupos": grupos or ["A", "B", "C"]},
        [
            "Controles v1: lote y responsable obligatorios; en vacunación, también producto y dosis.",
            "Solo mide registros aceptados: no es la calidad integral de captura.",
        ],
        "(registros que cumplen las reglas obligatorias / registros evaluados) × 100",
    )


def todos(db, inicio, fin, grupos=None, vacuna="Enterotoxemia", edad_min_meses=6):
    return {
        "cobertura_vacunacion": kpi_cobertura(db, inicio, fin, grupos, vacuna, edad_min_meses),
        "natalidad": kpi_natalidad(db, inicio, fin, grupos),
        "fibra_promedio": kpi_fibra(db, inicio, fin, grupos),
        "conformidad_registros": kpi_calidad(db, inicio, fin, grupos),
    }
