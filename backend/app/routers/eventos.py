"""Módulos TPS: sanidad, reproducción y producción (esquila)."""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alpaca, Empadre, Esquila, EventoSanitario, Nacimiento, Usuario
from ..schemas import (
    Anulacion,
    CompletarSanitario,
    DiagnosticoPrenez,
    EmpadreCrear,
    EmpadreOut,
    EsquilaCrear,
    EsquilaOut,
    NacimientoCrear,
    NacimientoOut,
    SanitarioCrear,
    SanitarioOut,
)
from ..security import auditar, denegar, requiere
from .deps import alpaca_por_codigo, filtro_ambito, verificar_ambito

router = APIRouter(prefix="/api", tags=["Eventos"])

GESTACION_MIN, GESTACION_MAX = 300, 380  # días; parámetro del caso
CONVERSION_KG = {"kg": 1.0, "g": 0.001, "lb": 0.45359237}


def _validar_fecha(fecha: date, alpaca: Alpaca, nombre: str = "del evento"):
    if fecha > date.today():
        raise HTTPException(422, f"La fecha {nombre} no puede ser futura.")
    if fecha < alpaca.fecha_nacimiento:
        raise HTTPException(422, f"La fecha {nombre} es anterior al nacimiento de {alpaca.codigo}.")
    if alpaca.fecha_baja and fecha > alpaca.fecha_baja:
        raise HTTPException(422, f"{alpaca.codigo} estaba dada de baja en esa fecha.")


def _listar(db, modelo, col_alpaca, col_fecha, u, codigo, inicio, fin, limite):
    q = select(modelo).join(Alpaca, Alpaca.id == col_alpaca).where(filtro_ambito(u))
    if codigo:
        q = q.where(Alpaca.codigo == codigo.strip().upper())
    if inicio:
        q = q.where(col_fecha >= inicio)
    if fin:
        q = q.where(col_fecha <= fin)
    return db.scalars(q.order_by(col_fecha.desc(), modelo.id.desc()).limit(limite)).all()


# ---------------------------------------------------------------------- sanidad
@router.get("/sanidad", response_model=list[SanitarioOut])
def listar_sanidad(codigo: str | None = None, tipo: str | None = None, inicio: date | None = None,
                   fin: date | None = None, limite: int = Query(200, le=1000),
                   db: Session = Depends(get_db), u: Usuario = Depends(requiere("sanidad.ver"))):
    filas = _listar(db, EventoSanitario, EventoSanitario.alpaca_id, EventoSanitario.fecha_evento, u, codigo,
                    inicio, fin, limite if not tipo else 1000)
    return [f for f in filas if not tipo or f.tipo == tipo][:limite]


@router.post("/sanidad", response_model=SanitarioOut, status_code=201)
def registrar_sanidad(datos: SanitarioCrear, db: Session = Depends(get_db),
                      u: Usuario = Depends(requiere("sanidad.registrar"))):
    a = alpaca_por_codigo(db, datos.alpaca_codigo)
    verificar_ambito(db, u, a, "sanidad.registrar")
    if u.rol == "productor" and datos.tipo != "incidencia":
        denegar(db, u, "sanidad.registrar",
                "Un productor solo puede registrar incidencias; vacunas, tratamientos y diagnósticos "
                "corresponden al técnico.", "alpaca", a.id)
    _validar_fecha(datos.fecha_evento, a)
    if datos.tipo == "vacunacion" and not datos.producto:
        raise HTTPException(422, "Una vacunación debe indicar el producto (vacuna).")
    campos = datos.model_dump(exclude={"alpaca_codigo"})
    ev = EventoSanitario(**campos, alpaca_id=a.id, registrado_por=u.id)
    db.add(ev)
    db.flush()
    auditar(db, u, "sanidad.registrar", "evento_sanitario", ev.id, detalle={"alpaca": a.codigo, "tipo": ev.tipo})
    db.commit()
    return ev


@router.get("/sanidad/pendientes")
def pendientes_sanidad(grupo: str | None = Query(None, pattern="^[ABC]$"), limite: int = Query(100, le=1000),
                       db: Session = Depends(get_db), u: Usuario = Depends(requiere("sanidad.completar"))):
    """Cola de trabajo del técnico: registros vigentes a los que les falta algún dato obligatorio."""
    q = (select(EventoSanitario).join(Alpaca, Alpaca.id == EventoSanitario.alpaca_id)
         .where(EventoSanitario.anulado.is_(False),
                or_(EventoSanitario.lote.is_(None), EventoSanitario.responsable.is_(None),
                    (EventoSanitario.tipo == "vacunacion")
                    & or_(EventoSanitario.producto.is_(None), EventoSanitario.dosis.is_(None))))
         .order_by(EventoSanitario.fecha_evento.desc(), EventoSanitario.id.desc()))
    if grupo:
        q = q.where(Alpaca.grupo == grupo)
    filas = db.scalars(q).all()
    por_grupo = {g: sum(1 for f in filas if f.alpaca_grupo == g) for g in ("A", "B", "C")}
    return {"total": len(filas), "por_grupo": por_grupo,
            "items": [SanitarioOut.model_validate(f) for f in filas[:limite]]}


@router.patch("/sanidad/{evento_id}/completar", response_model=SanitarioOut)
def completar_sanidad(evento_id: int, datos: CompletarSanitario, db: Session = Depends(get_db),
                      u: Usuario = Depends(requiere("sanidad.completar"))):
    """Rellena datos faltantes con su sustento. No permite cambiar un dato ya registrado."""
    ev = db.get(EventoSanitario, evento_id)
    if ev is None:
        raise HTTPException(404, "Evento no encontrado.")
    if ev.anulado:
        raise HTTPException(409, "No se puede completar un evento anulado.")
    nuevos = datos.model_dump(exclude={"sustento"}, exclude_none=True)
    if not nuevos:
        raise HTTPException(422, "Indique al menos un dato para completar.")
    ocupados = [c for c in nuevos if getattr(ev, c)]
    if ocupados:
        raise HTTPException(409, f"Estos datos ya estaban registrados y no se sobrescriben: {', '.join(ocupados)}. "
                                 "Si son incorrectos, anule el evento y regístrelo de nuevo.")
    for c, v in nuevos.items():
        setattr(ev, c, v.strip())
    auditar(db, u, "sanidad.completar", "evento_sanitario", ev.id,
            detalle={"campos": nuevos, "sustento": datos.sustento, "faltan_aun": ev.campos_faltantes})
    db.commit()
    return ev


@router.post("/sanidad/{evento_id}/anular", response_model=SanitarioOut)
def anular_sanidad(evento_id: int, datos: Anulacion, db: Session = Depends(get_db),
                   u: Usuario = Depends(requiere("sanidad.anular"))):
    """Los eventos no se sobrescriben: se anulan con motivo y quedan en el historial."""
    ev = db.get(EventoSanitario, evento_id)
    if ev is None:
        raise HTTPException(404, "Evento no encontrado.")
    verificar_ambito(db, u, ev.alpaca, "sanidad.anular")
    if u.rol == "productor" and (ev.tipo != "incidencia" or ev.registrado_por != u.id):
        denegar(db, u, "sanidad.anular",
                "Un productor no puede modificar registros técnicos ni eventos de otro usuario.",
                "evento_sanitario", ev.id)
    if ev.anulado:
        raise HTTPException(409, "El evento ya está anulado.")
    ev.anulado, ev.motivo_anulacion = True, datos.motivo
    auditar(db, u, "sanidad.anular", "evento_sanitario", ev.id, detalle={"motivo": datos.motivo})
    db.commit()
    return ev


# ---------------------------------------------------------------------- reproducción
@router.get("/empadres", response_model=list[EmpadreOut])
def listar_empadres(codigo: str | None = None, inicio: date | None = None, fin: date | None = None,
                    limite: int = Query(200, le=1000), db: Session = Depends(get_db),
                    u: Usuario = Depends(requiere("reproduccion.ver"))):
    return _listar(db, Empadre, Empadre.hembra_id, Empadre.fecha_empadre, u, codigo, inicio, fin, limite)


@router.post("/empadres", response_model=EmpadreOut, status_code=201)
def registrar_empadre(datos: EmpadreCrear, db: Session = Depends(get_db),
                      u: Usuario = Depends(requiere("reproduccion.registrar"))):
    h = alpaca_por_codigo(db, datos.hembra_codigo, "hembra")
    m = alpaca_por_codigo(db, datos.macho_codigo, "macho")
    verificar_ambito(db, u, h, "reproduccion.registrar")
    if h.sexo != "H" or m.sexo != "M":
        raise HTTPException(422, "El empadre requiere una hembra (H) y un macho (M).")
    _validar_fecha(datos.fecha_empadre, h, "de empadre")
    _validar_fecha(datos.fecha_empadre, m, "de empadre")
    if (datos.diagnostico_prenez is None) != (datos.fecha_diagnostico is None):
        raise HTTPException(422, "Diagnóstico de preñez y su fecha deben registrarse juntos.")
    if datos.fecha_diagnostico and not (datos.fecha_empadre <= datos.fecha_diagnostico <= date.today()):
        raise HTTPException(422, "La fecha de diagnóstico debe estar entre el empadre y hoy.")
    e = Empadre(hembra_id=h.id, macho_id=m.id, fecha_empadre=datos.fecha_empadre,
                diagnostico_prenez=datos.diagnostico_prenez, fecha_diagnostico=datos.fecha_diagnostico,
                registrado_por=u.id)
    db.add(e)
    db.flush()
    auditar(db, u, "reproduccion.empadre", "empadre", e.id, detalle={"hembra": h.codigo, "macho": m.codigo})
    db.commit()
    return e


@router.post("/empadres/{empadre_id}/diagnostico", response_model=EmpadreOut)
def diagnosticar(empadre_id: int, datos: DiagnosticoPrenez, db: Session = Depends(get_db),
                 u: Usuario = Depends(requiere("reproduccion.registrar"))):
    e = db.get(Empadre, empadre_id)
    if e is None or e.anulado:
        raise HTTPException(404, "Empadre no encontrado.")
    verificar_ambito(db, u, db.get(Alpaca, e.hembra_id), "reproduccion.registrar")
    if not (e.fecha_empadre <= datos.fecha_diagnostico <= date.today()):
        raise HTTPException(422, "La fecha de diagnóstico debe estar entre el empadre y hoy.")
    e.diagnostico_prenez, e.fecha_diagnostico = datos.diagnostico_prenez, datos.fecha_diagnostico
    auditar(db, u, "reproduccion.diagnostico", "empadre", e.id, detalle=datos.model_dump(mode="json"))
    db.commit()
    return e


@router.get("/nacimientos", response_model=list[NacimientoOut])
def listar_nacimientos(codigo: str | None = None, inicio: date | None = None, fin: date | None = None,
                       limite: int = Query(200, le=1000), db: Session = Depends(get_db),
                       u: Usuario = Depends(requiere("reproduccion.ver"))):
    return _listar(db, Nacimiento, Nacimiento.madre_id, Nacimiento.fecha_nacimiento, u, codigo, inicio, fin,
                   limite)


@router.post("/nacimientos", response_model=NacimientoOut, status_code=201)
def registrar_nacimiento(datos: NacimientoCrear, db: Session = Depends(get_db),
                         u: Usuario = Depends(requiere("reproduccion.registrar"))):
    madre = alpaca_por_codigo(db, datos.madre_codigo, "madre")
    verificar_ambito(db, u, madre, "reproduccion.registrar")
    if madre.sexo != "H":
        raise HTTPException(422, "La madre debe ser hembra.")
    _validar_fecha(datos.fecha_nacimiento, madre, "de nacimiento")
    padre = alpaca_por_codigo(db, datos.padre_codigo, "padre") if datos.padre_codigo else None
    if padre and padre.sexo != "M":
        raise HTTPException(422, "El padre debe ser macho.")
    if datos.empadre_id:
        e = db.get(Empadre, datos.empadre_id)
        if e is None or e.anulado or e.hembra_id != madre.id:
            raise HTTPException(422, "El empadre indicado no existe o no corresponde a la madre.")
        dias = (datos.fecha_nacimiento - e.fecha_empadre).days
        if not GESTACION_MIN <= dias <= GESTACION_MAX:
            raise HTTPException(
                422, f"Regla temporal: el parto ocurre {dias} días tras el empadre "
                     f"(rango aceptado {GESTACION_MIN}–{GESTACION_MAX}).")
        if padre is None:
            padre = db.get(Alpaca, e.macho_id)
    cria = None
    if datos.codigo_cria:
        if not datos.vivo:
            raise HTTPException(422, "Solo se registra como alpaca una cría viva.")
        if not datos.sexo_cria:
            raise HTTPException(422, "Indique el sexo de la cría para registrarla.")
        if db.scalar(select(Alpaca.id).where(Alpaca.codigo == datos.codigo_cria)):
            raise HTTPException(409, f"Código duplicado: '{datos.codigo_cria}' ya existe.")
        cria = Alpaca(codigo=datos.codigo_cria, sexo=datos.sexo_cria, raza=datos.raza_cria or madre.raza,
                      fecha_nacimiento=datos.fecha_nacimiento, grupo=madre.grupo, productor_id=madre.productor_id,
                      madre_id=madre.id, padre_id=padre.id if padre else None, creado_por=u.id)
        db.add(cria)
        db.flush()
    n = Nacimiento(madre_id=madre.id, padre_id=padre.id if padre else None, empadre_id=datos.empadre_id,
                   fecha_nacimiento=datos.fecha_nacimiento, vivo=datos.vivo, sexo_cria=datos.sexo_cria,
                   cria_id=cria.id if cria else None, registrado_por=u.id)
    db.add(n)
    db.flush()
    auditar(db, u, "reproduccion.nacimiento", "nacimiento", n.id,
            detalle={"madre": madre.codigo, "vivo": datos.vivo, "cria": datos.codigo_cria})
    db.commit()
    return n


# ---------------------------------------------------------------------- producción
@router.get("/esquilas", response_model=list[EsquilaOut])
def listar_esquilas(codigo: str | None = None, inicio: date | None = None, fin: date | None = None,
                    limite: int = Query(200, le=1000), db: Session = Depends(get_db),
                    u: Usuario = Depends(requiere("produccion.ver"))):
    return _listar(db, Esquila, Esquila.alpaca_id, Esquila.fecha_esquila, u, codigo, inicio, fin, limite)


@router.post("/esquilas", response_model=EsquilaOut, status_code=201)
def registrar_esquila(datos: EsquilaCrear, db: Session = Depends(get_db),
                      u: Usuario = Depends(requiere("produccion.registrar"))):
    a = alpaca_por_codigo(db, datos.alpaca_codigo)
    verificar_ambito(db, u, a, "produccion.registrar")
    _validar_fecha(datos.fecha_esquila, a, "de esquila")
    kg = round(datos.cantidad * CONVERSION_KG[datos.unidad], 3)
    if kg > 15:
        raise HTTPException(422, f"Cantidad fuera de rango verosímil para un vellón ({kg} kg > 15 kg).")
    previa = db.scalar(select(Esquila.id).where(
        Esquila.alpaca_id == a.id, Esquila.anulado.is_(False),
        Esquila.fecha_esquila.between(datos.fecha_esquila - timedelta(days=90),
                                      datos.fecha_esquila + timedelta(days=90))))
    if previa:
        raise HTTPException(409, "Posible duplicado: ya existe una esquila de esta alpaca a menos de 90 días.")
    s = Esquila(alpaca_id=a.id, fecha_esquila=datos.fecha_esquila, peso_vellon_kg=kg, tipo_fibra=datos.tipo_fibra,
                observacion=datos.observacion, registrado_por=u.id)
    db.add(s)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Esquila duplicada para la misma alpaca y fecha.")
    auditar(db, u, "produccion.esquila", "esquila", s.id, detalle={"alpaca": a.codigo, "kg": kg})
    db.commit()
    return s
