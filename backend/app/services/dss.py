"""Motor DSS multicriterio de priorización de verificación documental (sección 14.7 del plan).

Decisión: ¿qué grupos (A, B, C) conviene revisar primero para verificar la documentación
sanitaria pendiente bajo una capacidad de horas definida?

Criterios (escala 0–1, por grupo):
  B = alpacas elegibles sin registro válido de la vacuna / alpacas elegibles
  Q = registros sanitarios incompletos / registros sanitarios evaluados en el periodo
  V = pendientes del grupo / máximo de pendientes entre los grupos con datos
      donde pendientes = alpacas sin registro + registros incompletos
Puntaje: P = wB·B + wQ·Q + wV·V con wB + wQ + wV = 1.

Reglas documentadas:
  * Sin alpacas elegibles → «datos_insuficientes»: no recibe puntaje ni entra al plan
    (requiere verificación).
  * Sin registros evaluados → Q = 0 (no hay registros incompletos) con advertencia.
  * Si ningún grupo tiene pendientes → V = 0 para todos.
  * Empates: mayor número de pendientes y luego orden alfabético del grupo.
  * Esfuerzo = horas fijadas para el grupo o pendientes × horas_por_pendiente.
  * Plan: se recorre el ranking y se incluye cada grupo si su esfuerzo cabe en la
    capacidad restante (solución factible por regla voraz, no óptimo global).
  * Ninguna salida es riesgo clínico ni infiere vacunación o diagnóstico.
"""
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import EventoSanitario
from . import kpi

TOLERANCIA = 1e-6
POBLACION_MINIMA = 10


class PesosInvalidos(ValueError):
    pass


@dataclass
class EntradaGrupo:
    grupo: str
    elegibles: int
    sin_registro: int
    registros_evaluados: int
    registros_incompletos: int


@dataclass
class Alternativa:
    grupo: str
    elegibles: int
    sin_registro: int
    registros_evaluados: int
    registros_incompletos: int
    pendientes: int
    b: float | None = None
    q: float | None = None
    v: float | None = None
    puntaje: float | None = None
    contribuciones: dict | None = None
    esfuerzo_horas: float = 0.0
    posicion: int | None = None
    en_plan: bool = False
    estado: str = "ok"
    advertencias: list = field(default_factory=list)


def validar_pesos(wb: float, wq: float, wv: float) -> dict:
    for w in (wb, wq, wv):
        if w < 0 or w > 1:
            raise PesosInvalidos("Cada peso debe estar entre 0 y 1.")
    if abs(wb + wq + wv - 1) > TOLERANCIA:
        raise PesosInvalidos(f"Los pesos deben sumar 100 % (suman {round((wb + wq + wv) * 100, 4)} %).")
    return {"B": wb, "Q": wq, "V": wv}


def calcular(
    entradas: list[EntradaGrupo],
    pesos: dict,
    capacidad_horas: float,
    horas_por_pendiente: float,
    horas_por_grupo: dict | None = None,
) -> tuple[list[Alternativa], dict]:
    validar_pesos(pesos["B"], pesos["Q"], pesos["V"])
    horas_por_grupo = horas_por_grupo or {}
    alts: list[Alternativa] = []
    for e in entradas:
        a = Alternativa(
            grupo=e.grupo,
            elegibles=e.elegibles,
            sin_registro=e.sin_registro,
            registros_evaluados=e.registros_evaluados,
            registros_incompletos=e.registros_incompletos,
            pendientes=e.sin_registro + e.registros_incompletos,
        )
        if e.elegibles == 0:
            a.estado = "datos_insuficientes"
            a.advertencias.append("Sin alpacas elegibles en el corte: requiere verificación, no recibe puntaje.")
        else:
            a.b = e.sin_registro / e.elegibles
            if e.registros_evaluados == 0:
                a.q = 0.0
                a.advertencias.append("Sin registros sanitarios evaluados en el periodo: Q = 0 por regla.")
            else:
                a.q = e.registros_incompletos / e.registros_evaluados
            if e.elegibles < POBLACION_MINIMA:
                a.advertencias.append(f"Población elegible pequeña (< {POBLACION_MINIMA}): resultado poco estable.")
        fijo = horas_por_grupo.get(e.grupo)
        a.esfuerzo_horas = round(float(fijo) if fijo is not None else a.pendientes * horas_por_pendiente, 2)
        alts.append(a)

    validas = [a for a in alts if a.estado == "ok"]
    max_pend = max((a.pendientes for a in validas), default=0)
    for a in validas:
        a.v = a.pendientes / max_pend if max_pend else 0.0
        c = {"B": pesos["B"] * a.b, "Q": pesos["Q"] * a.q, "V": pesos["V"] * a.v}
        a.contribuciones = {k: round(x, 4) for k, x in c.items()}
        a.puntaje = round(sum(c.values()), 4)
        a.b, a.q, a.v = round(a.b, 4), round(a.q, 4), round(a.v, 4)

    ranking = sorted(validas, key=lambda a: (-a.puntaje, -a.pendientes, a.grupo))
    restante = capacidad_horas
    plan = []
    for pos, a in enumerate(ranking, start=1):
        a.posicion = pos
        if a.pendientes == 0:
            a.advertencias.append("Sin pendientes de verificación en el grupo.")
        elif a.esfuerzo_horas > capacidad_horas:
            a.advertencias.append(
                f"No factible: requiere {a.esfuerzo_horas} h y la capacidad total es {capacidad_horas} h."
            )
        elif a.esfuerzo_horas <= restante + TOLERANCIA:
            a.en_plan = True
            restante -= a.esfuerzo_horas
            plan.append(a.grupo)
        else:
            a.advertencias.append(
                f"No cabe en la capacidad restante ({round(restante, 2)} h de {capacidad_horas} h)."
            )

    no_cubiertos = [a for a in alts if not a.en_plan and a.pendientes > 0]
    resumen = {
        "plan": plan,
        "ranking": [a.grupo for a in ranking],
        "horas_usadas": round(capacidad_horas - restante, 2),
        "horas_restantes": round(restante, 2),
        "grupos_no_cubiertos": [a.grupo for a in no_cubiertos],
        "pendientes_no_cubiertos": sum(a.pendientes for a in no_cubiertos),
        "horas_no_cubiertas": round(sum(a.esfuerzo_horas for a in no_cubiertos), 2),
        "grupos_datos_insuficientes": [a.grupo for a in alts if a.estado != "ok"],
        "advertencia_general": "Priorización administrativa de revisión documental; no es diagnóstico ni riesgo clínico.",
    }
    return alts, resumen


def recopilar_entradas(db: Session, fecha_corte, inicio, fin, vacuna, edad_min_meses) -> list[EntradaGrupo]:
    """Obtiene del TPS los insumos por grupo con el mismo corte de datos."""
    fin_efectivo = min(fin, fecha_corte)
    entradas = []
    for g in ("A", "B", "C"):
        elegibles = kpi.ids_elegibles_vacuna(db, [g], fecha_corte, edad_min_meses)
        vacunados = kpi.ids_vacunados(db, elegibles, vacuna, inicio, fin_efectivo)
        eventos = []
        if elegibles:
            eventos = db.scalars(
                select(EventoSanitario).where(
                    EventoSanitario.alpaca_id.in_(elegibles),
                    EventoSanitario.anulado.is_(False),
                    EventoSanitario.fecha_evento.between(inicio, fin_efectivo),
                )
            ).all()
        entradas.append(
            EntradaGrupo(
                grupo=g,
                elegibles=len(elegibles),
                sin_registro=len(elegibles - vacunados),
                registros_evaluados=len(eventos),
                registros_incompletos=sum(1 for ev in eventos if kpi.es_registro_incompleto(ev)),
            )
        )
    return entradas


def variaciones_pesos(pesos: dict, delta: float) -> list[dict]:
    """Sube y baja cada criterio en ±delta y reparte el resto proporcionalmente."""
    out = []
    for c in ("B", "Q", "V"):
        for signo in (1, -1):
            nuevo = min(1.0, max(0.0, pesos[c] + signo * delta))
            if abs(nuevo - pesos[c]) < TOLERANCIA:
                continue
            otros = [k for k in ("B", "Q", "V") if k != c]
            suma_otros = sum(pesos[k] for k in otros)
            resto = 1 - nuevo
            w = {c: nuevo}
            for k in otros:
                w[k] = resto * (pesos[k] / suma_otros) if suma_otros else resto / 2
            w = {k: round(x, 4) for k, x in w.items()}
            w[otros[-1]] = round(1 - w[c] - w[otros[0]], 4)
            out.append({"etiqueta": f"{c} {'+' if signo > 0 else '−'}{int(delta * 100)} pp", "pesos": w})
    return out
