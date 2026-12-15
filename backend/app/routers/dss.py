"""Módulo DSS: configuración versionada, escenarios, sensibilidad y decisiones."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AlternativaDSS, ConfiguracionDSS, DecisionDSS, EscenarioDSS, Usuario
from ..schemas import (
    ConfiguracionCrear,
    ConfiguracionOut,
    DecisionCrear,
    DecisionOut,
    EscenarioCrear,
    EscenarioOut,
    Sensibilidad,
)
from ..security import auditar, requiere
from ..services import dss as motor

router = APIRouter(prefix="/api/dss", tags=["DSS"])


# ------------------------------------------------------------------ configuración de pesos
@router.get("/configuraciones", response_model=list[ConfiguracionOut])
def configuraciones(db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.ver"))):
    return db.scalars(select(ConfiguracionDSS).order_by(ConfiguracionDSS.version.desc())).all()


@router.post("/configuraciones", response_model=ConfiguracionOut, status_code=201)
def nueva_configuracion(datos: ConfiguracionCrear, db: Session = Depends(get_db),
                        u: Usuario = Depends(requiere("dss.configurar"))):
    try:
        motor.validar_pesos(datos.peso_b, datos.peso_q, datos.peso_v)
    except motor.PesosInvalidos as e:
        auditar(db, u, "dss.configurar", "dss_configuracion", None, "error",
                {"motivo": str(e), **datos.model_dump()}, commit=True)
        raise HTTPException(422, str(e))
    version = (db.scalar(select(func.max(ConfiguracionDSS.version))) or 0) + 1
    db.execute(update(ConfiguracionDSS).values(activa=False))
    c = ConfiguracionDSS(version=version, activa=True, creado_por=u.id, **datos.model_dump())
    db.add(c)
    db.flush()
    auditar(db, u, "dss.configurar", "dss_configuracion", c.id, detalle={"version": version, **datos.model_dump()})
    db.commit()
    return c


@router.post("/configuraciones/{config_id}/activar", response_model=ConfiguracionOut)
def activar(config_id: int, db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.configurar"))):
    c = db.get(ConfiguracionDSS, config_id)
    if c is None:
        raise HTTPException(404, "Configuración no encontrada.")
    db.execute(update(ConfiguracionDSS).values(activa=False))
    c.activa = True
    auditar(db, u, "dss.activar_configuracion", "dss_configuracion", c.id, detalle={"version": c.version})
    db.commit()
    return c


def _config(db: Session, config_id: int | None) -> ConfiguracionDSS:
    if config_id:
        c = db.get(ConfiguracionDSS, config_id)
    else:
        c = db.scalar(select(ConfiguracionDSS).where(ConfiguracionDSS.activa.is_(True)))
    if c is None:
        raise HTTPException(422, "No hay una configuración de pesos DSS activa.")
    return c


# ------------------------------------------------------------------ escenarios
@router.post("/escenarios", response_model=EscenarioOut, status_code=201)
def ejecutar(datos: EscenarioCrear, db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.ejecutar"))):
    if datos.periodo_inicio > datos.periodo_fin:
        raise HTTPException(422, "El inicio del periodo debe ser anterior al fin.")
    if datos.fecha_corte < datos.periodo_inicio:
        raise HTTPException(422, "La fecha de corte no puede ser anterior al inicio del periodo.")
    c = _config(db, datos.configuracion_id)
    pesos = {"B": c.peso_b, "Q": c.peso_q, "V": c.peso_v}
    entradas = motor.recopilar_entradas(db, datos.fecha_corte, datos.periodo_inicio, datos.periodo_fin,
                                        datos.vacuna, datos.edad_min_meses)
    alts, resumen = motor.calcular(entradas, pesos, datos.capacidad_horas, datos.horas_por_pendiente,
                                   datos.horas_por_grupo)
    esc = EscenarioDSS(**datos.model_dump(exclude={"configuracion_id"}), configuracion_id=c.id,
                       pesos={**pesos, "version": c.version}, resumen=resumen, creado_por=u.id)
    esc.alternativas = [AlternativaDSS(**vars(a)) for a in alts]
    db.add(esc)
    db.flush()
    auditar(db, u, "dss.ejecutar", "dss_escenario", esc.id,
            detalle={"capacidad": datos.capacidad_horas, "version_pesos": c.version, "plan": resumen["plan"]})
    db.commit()
    db.refresh(esc)
    return esc


@router.get("/escenarios", response_model=list[EscenarioOut])
def escenarios(limite: int = 30, db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.ver"))):
    return db.scalars(select(EscenarioDSS).order_by(EscenarioDSS.id.desc()).limit(limite)).all()


@router.get("/escenarios/{esc_id}", response_model=EscenarioOut)
def escenario(esc_id: int, db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.ver"))):
    e = db.get(EscenarioDSS, esc_id)
    if e is None:
        raise HTTPException(404, "Escenario no encontrado.")
    return e


def _entradas_guardadas(e: EscenarioDSS) -> list[motor.EntradaGrupo]:
    return [motor.EntradaGrupo(a.grupo, a.elegibles, a.sin_registro, a.registros_evaluados,
                               a.registros_incompletos) for a in e.alternativas]


@router.post("/escenarios/{esc_id}/sensibilidad")
def sensibilidad(esc_id: int, datos: Sensibilidad, db: Session = Depends(get_db),
                 u: Usuario = Depends(requiere("dss.ver"))):
    """Recalcula el escenario guardado (mismo corte de datos) con otros pesos."""
    e = escenario(esc_id, db, u)
    base = {k: e.pesos[k] for k in ("B", "Q", "V")}
    variantes = ([{"etiqueta": f"Personalizado {i + 1}", "pesos": {"B": p.peso_b, "Q": p.peso_q, "V": p.peso_v}}
                  for i, p in enumerate(datos.pesos)] if datos.pesos else motor.variaciones_pesos(base, datos.delta))
    entradas = _entradas_guardadas(e)
    _, res_base = motor.calcular(entradas, base, e.capacidad_horas, e.horas_por_pendiente, e.horas_por_grupo)
    resultados = []
    for var in variantes:
        try:
            alts, res = motor.calcular(entradas, var["pesos"], e.capacidad_horas, e.horas_por_pendiente,
                                       e.horas_por_grupo)
        except motor.PesosInvalidos as ex:
            raise HTTPException(422, f"{var['etiqueta']}: {ex}")
        resultados.append({
            **var,
            "ranking": res["ranking"],
            "plan": res["plan"],
            "puntajes": {a.grupo: a.puntaje for a in alts},
            "cambia_ranking": res["ranking"] != res_base["ranking"],
            "cambia_plan": res["plan"] != res_base["plan"],
        })
    estable = not any(r["cambia_ranking"] for r in resultados)
    return {"escenario_id": e.id, "base": {"pesos": base, "ranking": res_base["ranking"], "plan": res_base["plan"]},
            "variantes": resultados, "ranking_estable": estable}


@router.get("/comparar")
def comparar(a: int, b: int, db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.ver"))):
    ea, eb = escenario(a, db, u), escenario(b, db, u)
    misma_base = (ea.fecha_corte, ea.periodo_inicio, ea.periodo_fin, ea.vacuna) == (
        eb.fecha_corte, eb.periodo_inicio, eb.periodo_fin, eb.vacuna)
    return {
        "mismo_corte_de_datos": misma_base,
        "escenarios": [EscenarioOut.model_validate(x) for x in (ea, eb)],
        "diferencias": {
            "plan": [ea.resumen["plan"], eb.resumen["plan"]],
            "horas_usadas": [ea.resumen["horas_usadas"], eb.resumen["horas_usadas"]],
            "pendientes_no_cubiertos": [ea.resumen["pendientes_no_cubiertos"], eb.resumen["pendientes_no_cubiertos"]],
        },
    }


# ------------------------------------------------------------------ decisiones
@router.post("/decisiones", response_model=DecisionOut, status_code=201)
def decidir(datos: DecisionCrear, db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.decidir"))):
    e = db.get(EscenarioDSS, datos.escenario_id)
    if e is None:
        raise HTTPException(404, "Escenario no encontrado.")
    if len(set(datos.grupos)) != len(datos.grupos):
        raise HTTPException(422, "Hay grupos repetidos en la selección.")
    alts = {a.grupo: a for a in e.alternativas}
    horas = round(sum(alts[g].esfuerzo_horas for g in datos.grupos), 2)
    if horas > e.capacidad_horas + motor.TOLERANCIA:
        raise HTTPException(422, f"La selección requiere {horas} h y excede la capacidad de {e.capacidad_horas} h.")
    insuficientes = list(e.resumen.get("grupos_datos_insuficientes", []))
    pequenas = [g for g in datos.grupos if any("pequeña" in x for x in (alts[g].advertencias or []))]
    con_adv = bool(insuficientes or pequenas)
    if con_adv and not datos.verificacion_confirmada:
        auditar(db, u, "dss.decidir", "dss_escenario", e.id, "error",
                {"motivo": "datos insuficientes sin verificación", "grupos": datos.grupos}, commit=True)
        partes = []
        if insuficientes:
            partes.append(f"grupos sin datos suficientes: {', '.join(insuficientes)}")
        if pequenas:
            partes.append(f"población pequeña en: {', '.join(pequenas)}")
        raise HTTPException(422, f"Datos insuficientes en el escenario ({'; '.join(partes)}). Confirme que la "
                                 "información será verificada por el técnico antes de guardar. El sistema no "
                                 "infiere vacunación ni diagnóstico.")
    d = DecisionDSS(escenario_id=e.id, grupos=datos.grupos, horas_comprometidas=horas,
                    justificacion=datos.justificacion, con_advertencia=con_adv,
                    verificacion_confirmada=datos.verificacion_confirmada, usuario_id=u.id)
    db.add(d)
    db.flush()
    auditar(db, u, "dss.decidir", "dss_decision", d.id,
            detalle={"escenario": e.id, "grupos": datos.grupos, "horas": horas, "version_pesos": e.pesos["version"]})
    db.commit()
    return d


@router.get("/decisiones")
def decisiones(db: Session = Depends(get_db), u: Usuario = Depends(requiere("dss.ver"))):
    filas = db.scalars(select(DecisionDSS).order_by(DecisionDSS.id.desc()).limit(100)).all()
    return [{**DecisionOut.model_validate(d).model_dump(), "usuario": d.usuario.nombre,
             "escenario": d.escenario.nombre, "capacidad_horas": d.escenario.capacidad_horas,
             "version_pesos": d.escenario.pesos.get("version")} for d in filas]
