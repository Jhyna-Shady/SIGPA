"""Administración del sistema: cuentas, auditoría y respaldo del entorno de prueba."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import Base, get_db
from ..models import Auditoria, Productor, Usuario
from ..schemas import ReinicioDemo, UsuarioActualizar, UsuarioCrear, UsuarioOut
from ..security import auditar, hash_password, requiere

router = APIRouter(prefix="/api/admin", tags=["Administración"])


@router.get("/usuarios", response_model=list[UsuarioOut])
def usuarios(db: Session = Depends(get_db), u: Usuario = Depends(requiere("usuarios.gestionar"))):
    return db.scalars(select(Usuario).order_by(Usuario.rol, Usuario.username)).all()


@router.post("/usuarios", response_model=UsuarioOut, status_code=201)
def crear_usuario(datos: UsuarioCrear, db: Session = Depends(get_db),
                  u: Usuario = Depends(requiere("usuarios.gestionar"))):
    if db.scalar(select(Usuario.id).where(Usuario.username == datos.username)):
        raise HTTPException(409, "El nombre de usuario ya existe.")
    if datos.rol == "productor":
        if not datos.productor_id or db.get(Productor, datos.productor_id) is None:
            raise HTTPException(422, "Una cuenta de productor debe vincularse a un productor existente.")
    elif datos.productor_id:
        raise HTTPException(422, "Solo las cuentas de productor se vinculan a un productor.")
    nuevo = Usuario(username=datos.username, nombre=datos.nombre, rol=datos.rol,
                    password_hash=hash_password(datos.password), productor_id=datos.productor_id)
    db.add(nuevo)
    db.flush()
    auditar(db, u, "usuarios.crear", "usuario", nuevo.id, detalle={"username": nuevo.username, "rol": nuevo.rol})
    db.commit()
    return nuevo


@router.patch("/usuarios/{usuario_id}", response_model=UsuarioOut)
def actualizar_usuario(usuario_id: int, datos: UsuarioActualizar, db: Session = Depends(get_db),
                       u: Usuario = Depends(requiere("usuarios.gestionar"))):
    obj = db.get(Usuario, usuario_id)
    if obj is None:
        raise HTTPException(404, "Usuario no encontrado.")
    if obj.id == u.id and (datos.activo is False or (datos.rol and datos.rol != u.rol)):
        raise HTTPException(422, "No puede desactivar ni cambiar el rol de su propia cuenta.")
    if datos.rol and datos.rol != obj.rol and (datos.rol == "productor" or obj.rol == "productor"):
        raise HTTPException(422, "El rol productor no se asigna ni se retira por edición; cree otra cuenta.")
    detalle = {}
    if datos.activo is not None:
        obj.activo = datos.activo
        detalle["activo"] = datos.activo
    if datos.rol:
        detalle["rol"] = {"antes": obj.rol, "despues": datos.rol}
        obj.rol = datos.rol
    if datos.password:
        obj.password_hash = hash_password(datos.password)
        detalle["password"] = "restablecida"
    auditar(db, u, "usuarios.editar", "usuario", obj.id, detalle=detalle)
    db.commit()
    return obj


@router.get("/auditoria")
def auditoria(accion: str | None = None, resultado: str | None = Query(None, pattern="^(ok|denegado|error)$"),
              username: str | None = None, limite: int = Query(200, le=1000),
              db: Session = Depends(get_db), u: Usuario = Depends(requiere("auditoria.ver"))):
    q = select(Auditoria).order_by(Auditoria.id.desc()).limit(limite)
    if accion:
        q = q.where(Auditoria.accion.ilike(f"%{accion}%"))
    if resultado:
        q = q.where(Auditoria.resultado == resultado)
    if username:
        q = q.where(Auditoria.username == username)
    return [
        {"id": a.id, "fecha": a.fecha, "username": a.username, "accion": a.accion, "entidad": a.entidad,
         "entidad_id": a.entidad_id, "resultado": a.resultado, "detalle": a.detalle}
        for a in db.scalars(q)
    ]


@router.get("/respaldo")
def respaldo(db: Session = Depends(get_db), u: Usuario = Depends(requiere("respaldo.generar"))):
    """Exporta todas las tablas del entorno de prueba en JSON (sin hashes de contraseña)."""
    datos = {}
    for tabla in Base.metadata.sorted_tables:
        filas = [dict(r._mapping) for r in db.execute(tabla.select())]
        if tabla.name == "usuario":
            for f in filas:
                f.pop("password_hash", None)
        datos[tabla.name] = filas
    auditar(db, u, "respaldo.generar", detalle={t: len(f) for t, f in datos.items()}, commit=True)
    return jsonable_encoder({"generado": datetime.now(), "sistema": "SIGPA", "fecha": date.today(), "tablas": datos})


@router.post("/reiniciar-demo")
def reiniciar_demo(datos: ReinicioDemo, db: Session = Depends(get_db),
                   u: Usuario = Depends(requiere("demo.reiniciar"))):
    """Restaura la base al dataset sintético de la semilla indicada (antes de una sustentación)."""
    from scripts.generar_datos import reiniciar

    username = u.username
    db.rollback()
    db.close()  # libera la conexión para poder borrar las tablas
    resumen = reiniciar(datos.semilla)
    nuevo = db.scalar(select(Usuario).where(Usuario.username == username))
    auditar(db, nuevo, "demo.reiniciar", detalle=resumen, commit=True)
    return {"mensaje": f"Datos de demostración restaurados (semilla {datos.semilla}). Vuelva a iniciar sesión.",
            "resumen": resumen}
