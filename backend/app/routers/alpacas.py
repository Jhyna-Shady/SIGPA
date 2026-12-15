from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Alpaca, Empadre, Esquila, EventoSanitario, Nacimiento, Productor, Usuario
from ..schemas import (
    AlpacaActualizar,
    AlpacaCrear,
    AlpacaDetalle,
    AlpacaOut,
    Baja,
    CambioCodigo,
    Pagina,
    ProductorOut,
)
from ..security import auditar, denegar, requiere
from ..services.kpi import edad_meses
from .deps import filtro_ambito, verificar_ambito

router = APIRouter(prefix="/api", tags=["Alpacas"])


@router.get("/productores", response_model=list[ProductorOut])
def productores(db: Session = Depends(get_db), u: Usuario = Depends(requiere("alpaca.ver"))):
    q = select(Productor).order_by(Productor.codigo)
    if u.rol == "productor":
        q = q.where(Productor.id == u.productor_id)
    return db.scalars(q).all()


@router.get("/alpacas", response_model=Pagina)
def listar(
    q: str | None = None,
    grupo: str | None = Query(None, pattern="^[ABC]$"),
    sexo: str | None = Query(None, pattern="^[MH]$"),
    estado: str | None = Query(None, pattern="^(activa|baja)$"),
    limite: int = Query(50, ge=1, le=500),
    desde: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    u: Usuario = Depends(requiere("alpaca.ver")),
):
    filtros = [filtro_ambito(u)]
    if q:
        filtros.append(or_(Alpaca.codigo.ilike(f"%{q.strip()}%"), Alpaca.color.ilike(f"%{q.strip()}%")))
    if grupo:
        filtros.append(Alpaca.grupo == grupo)
    if sexo:
        filtros.append(Alpaca.sexo == sexo)
    if estado:
        filtros.append(Alpaca.estado == estado)
    total = db.scalar(select(func.count(Alpaca.id)).where(*filtros))
    items = db.scalars(select(Alpaca).where(*filtros).order_by(Alpaca.codigo).offset(desde).limit(limite)).all()
    return Pagina(total=total, items=items)


def _validar_progenitores(db: Session, madre_id, padre_id, nacimiento: date):
    for pid, sexo, nombre in ((madre_id, "H", "madre"), (padre_id, "M", "padre")):
        if pid is None:
            continue
        p = db.get(Alpaca, pid)
        if p is None:
            raise HTTPException(422, f"Integridad referencial: la {nombre} indicada no existe.")
        if p.sexo != sexo:
            raise HTTPException(422, f"La {nombre} indicada debe ser de sexo '{sexo}'.")
        if p.fecha_nacimiento >= nacimiento:
            raise HTTPException(422, f"La {nombre} debe haber nacido antes que la cría.")


@router.post("/alpacas", response_model=AlpacaOut, status_code=201)
def crear(datos: AlpacaCrear, db: Session = Depends(get_db), u: Usuario = Depends(requiere("alpaca.crear"))):
    if u.rol == "productor" and datos.productor_id != u.productor_id:
        denegar(db, u, "alpaca.crear", "Un productor solo puede registrar alpacas de su propio hato.")
    if db.scalar(select(Alpaca.id).where(Alpaca.codigo == datos.codigo)):
        auditar(db, u, "alpaca.crear", "alpaca", None, "error", {"codigo": datos.codigo, "motivo": "duplicado"},
                commit=True)
        raise HTTPException(409, f"Código duplicado: ya existe una alpaca con el código '{datos.codigo}'.")
    if datos.fecha_nacimiento > date.today():
        raise HTTPException(422, "La fecha de nacimiento no puede ser futura.")
    if db.get(Productor, datos.productor_id) is None:
        raise HTTPException(422, "Integridad referencial: el productor indicado no existe.")
    _validar_progenitores(db, datos.madre_id, datos.padre_id, datos.fecha_nacimiento)
    a = Alpaca(**datos.model_dump(), creado_por=u.id)
    db.add(a)
    db.flush()
    auditar(db, u, "alpaca.crear", "alpaca", a.id, detalle={"codigo": a.codigo})
    db.commit()
    return a


def _obtener(db: Session, u: Usuario, alpaca_id: int, accion: str) -> Alpaca:
    a = db.get(Alpaca, alpaca_id)
    if a is None:
        raise HTTPException(404, "Alpaca no encontrada.")
    verificar_ambito(db, u, a, accion)
    return a


@router.get("/alpacas/codigo/{codigo}", response_model=AlpacaOut)
def por_codigo(codigo: str, db: Session = Depends(get_db), u: Usuario = Depends(requiere("alpaca.ver"))):
    a = db.scalar(select(Alpaca).where(Alpaca.codigo == codigo.strip().upper()))
    if a is None:
        raise HTTPException(404, "Alpaca no encontrada.")
    verificar_ambito(db, u, a, "alpaca.ver")
    return a


@router.get("/alpacas/{alpaca_id}", response_model=AlpacaDetalle)
def detalle(alpaca_id: int, db: Session = Depends(get_db), u: Usuario = Depends(requiere("alpaca.ver"))):
    a = _obtener(db, u, alpaca_id, "alpaca.ver")
    madre = db.get(Alpaca, a.madre_id) if a.madre_id else None
    padre = db.get(Alpaca, a.padre_id) if a.padre_id else None
    ref = a.fecha_baja or date.today()
    return AlpacaDetalle(
        **AlpacaOut.model_validate(a).model_dump(),
        productor_nombre=a.productor.nombre,
        madre_codigo=madre.codigo if madre else None,
        padre_codigo=padre.codigo if padre else None,
        edad_meses=edad_meses(a.fecha_nacimiento, ref),
    )


@router.patch("/alpacas/{alpaca_id}", response_model=AlpacaOut)
def actualizar(alpaca_id: int, datos: AlpacaActualizar, db: Session = Depends(get_db),
               u: Usuario = Depends(requiere("alpaca.editar"))):
    a = _obtener(db, u, alpaca_id, "alpaca.editar")
    cambios = {}
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        if getattr(a, campo) != valor:
            cambios[campo] = {"antes": getattr(a, campo), "despues": valor}
            setattr(a, campo, valor)
    if cambios:
        auditar(db, u, "alpaca.editar", "alpaca", a.id, detalle=cambios)
        db.commit()
    return a


@router.post("/alpacas/{alpaca_id}/cambiar-codigo", response_model=AlpacaOut)
def cambiar_codigo(alpaca_id: int, datos: CambioCodigo, db: Session = Depends(get_db),
                   u: Usuario = Depends(requiere("alpaca.cambiar_codigo"))):
    """Procedimiento controlado: solo administrador, con motivo y auditoría."""
    a = _obtener(db, u, alpaca_id, "alpaca.cambiar_codigo")
    if db.scalar(select(Alpaca.id).where(Alpaca.codigo == datos.nuevo_codigo)):
        raise HTTPException(409, f"Código duplicado: '{datos.nuevo_codigo}' ya está asignado.")
    anterior = a.codigo
    a.codigo = datos.nuevo_codigo
    auditar(db, u, "alpaca.cambiar_codigo", "alpaca", a.id,
            detalle={"antes": anterior, "despues": a.codigo, "motivo": datos.motivo})
    db.commit()
    return a


@router.post("/alpacas/{alpaca_id}/baja", response_model=AlpacaOut)
def dar_baja(alpaca_id: int, datos: Baja, db: Session = Depends(get_db),
             u: Usuario = Depends(requiere("alpaca.baja"))):
    a = _obtener(db, u, alpaca_id, "alpaca.baja")
    if a.estado == "baja":
        raise HTTPException(409, "La alpaca ya está dada de baja.")
    if datos.fecha_baja < a.fecha_nacimiento or datos.fecha_baja > date.today():
        raise HTTPException(422, "Fecha de baja fuera de rango.")
    a.estado, a.fecha_baja, a.motivo_baja = "baja", datos.fecha_baja, datos.motivo
    auditar(db, u, "alpaca.baja", "alpaca", a.id, detalle=datos.model_dump(mode="json"))
    db.commit()
    return a


@router.get("/alpacas/{alpaca_id}/historial")
def historial(alpaca_id: int, db: Session = Depends(get_db), u: Usuario = Depends(requiere("alpaca.ver"))):
    """Historial cronológico integrado de todos los módulos (CP-05)."""
    a = _obtener(db, u, alpaca_id, "alpaca.ver")
    codigos = dict(db.execute(select(Alpaca.id, Alpaca.codigo)).all())
    ev = []
    ev.append({"fecha": a.fecha_nacimiento, "modulo": "alpacas", "tipo": "nacimiento",
               "detalle": "Fecha de nacimiento" + (" (estimada)" if a.fecha_estimada else ""), "anulado": False})
    for s in db.scalars(select(EventoSanitario).where(EventoSanitario.alpaca_id == a.id)):
        partes = [s.producto, s.dosis and f"dosis {s.dosis}", s.lote and f"lote {s.lote}", s.descripcion]
        ev.append({"fecha": s.fecha_evento, "modulo": "sanidad", "tipo": s.tipo, "id": s.id,
                   "detalle": " · ".join(p for p in partes if p) or "—", "responsable": s.responsable,
                   "anulado": s.anulado})
    for e in db.scalars(select(Empadre).where(or_(Empadre.hembra_id == a.id, Empadre.macho_id == a.id))):
        otro = e.macho_id if e.hembra_id == a.id else e.hembra_id
        diag = f" · preñez {e.diagnostico_prenez}" if e.diagnostico_prenez else ""
        ev.append({"fecha": e.fecha_empadre, "modulo": "reproduccion", "tipo": "empadre", "id": e.id,
                   "detalle": f"Con {codigos.get(otro)}{diag}", "anulado": e.anulado})
    for n in db.scalars(select(Nacimiento).where(Nacimiento.madre_id == a.id)):
        cria = f" · cría {codigos.get(n.cria_id)}" if n.cria_id else ""
        ev.append({"fecha": n.fecha_nacimiento, "modulo": "reproduccion", "tipo": "parto", "id": n.id,
                   "detalle": ("Cría viva" if n.vivo else "Cría muerta") + cria, "anulado": n.anulado})
    for s in db.scalars(select(Esquila).where(Esquila.alpaca_id == a.id)):
        ev.append({"fecha": s.fecha_esquila, "modulo": "produccion", "tipo": "esquila", "id": s.id,
                   "detalle": f"{s.peso_vellon_kg} kg de fibra {s.tipo_fibra}", "anulado": s.anulado})
    if a.fecha_baja:
        ev.append({"fecha": a.fecha_baja, "modulo": "alpacas", "tipo": "baja", "detalle": a.motivo_baja,
                   "anulado": False})
    ev.sort(key=lambda x: (x["fecha"], x["modulo"]))
    return {"alpaca_id": a.id, "codigo": a.codigo, "eventos": ev}
