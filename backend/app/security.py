"""Autenticación (bcrypt + JWT), matriz rol–operación y auditoría."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import config
from .database import get_db
from .models import Auditoria, Usuario

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# Matriz de autorización rol–operación (sección 6.2 del plan).
PERMISOS: dict[str, set[str]] = {
    "alpaca.ver": {"productor", "tecnico", "administrador"},
    "alpaca.crear": {"productor", "tecnico", "administrador"},
    "alpaca.editar": {"productor", "tecnico", "administrador"},
    "alpaca.cambiar_codigo": {"administrador"},
    "alpaca.baja": {"tecnico", "administrador"},
    "sanidad.ver": {"productor", "tecnico", "administrador"},
    "sanidad.registrar": {"productor", "tecnico"},  # productor: solo 'incidencia'
    "sanidad.anular": {"productor", "tecnico", "administrador"},  # productor: solo sus incidencias
    "sanidad.completar": {"tecnico", "administrador"},
    "reproduccion.ver": {"productor", "tecnico", "administrador"},
    "reproduccion.registrar": {"productor", "tecnico", "administrador"},
    "produccion.ver": {"productor", "tecnico", "administrador"},
    "produccion.registrar": {"productor", "tecnico", "administrador"},
    "reportes.ver": {"tecnico", "administrador", "directivo"},
    "dss.ver": {"administrador", "directivo"},
    "dss.configurar": {"administrador"},
    "dss.ejecutar": {"administrador"},
    "dss.decidir": {"administrador"},
    "usuarios.gestionar": {"sistemas"},
    "auditoria.ver": {"sistemas", "administrador"},
    "respaldo.generar": {"sistemas"},
    "demo.reiniciar": {"sistemas"},
}


def permisos_de(rol: str) -> list[str]:
    return sorted(p for p, roles in PERMISOS.items() if rol in roles)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=10)).decode()


def verificar_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def crear_token(usuario: Usuario) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=config.TOKEN_MINUTOS)
    return jwt.encode({"sub": str(usuario.id), "rol": usuario.rol, "exp": exp}, config.SECRET_KEY, "HS256")


def auditar(
    db: Session,
    usuario: Usuario | None,
    accion: str,
    entidad: str | None = None,
    entidad_id: int | None = None,
    resultado: str = "ok",
    detalle: dict | None = None,
    commit: bool = False,
) -> None:
    db.add(
        Auditoria(
            usuario_id=usuario.id if usuario else None,
            username=usuario.username if usuario else None,
            accion=accion,
            entidad=entidad,
            entidad_id=entidad_id,
            resultado=resultado,
            detalle=detalle,
        )
    )
    if commit:
        db.commit()


def usuario_actual(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> Usuario:
    credenciales = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Sesión inválida o expirada", headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=["HS256"])
        usuario = db.get(Usuario, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise credenciales
    if usuario is None or not usuario.activo:
        raise credenciales
    return usuario


def denegar(db: Session, usuario: Usuario, accion: str, motivo: str, entidad=None, entidad_id=None):
    """Registra el intento rechazado en la auditoría y responde 403."""
    auditar(db, usuario, accion, entidad, entidad_id, "denegado", {"motivo": motivo}, commit=True)
    raise HTTPException(status.HTTP_403_FORBIDDEN, motivo)


def requiere(permiso: str):
    def dependencia(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)) -> Usuario:
        if usuario.rol not in PERMISOS[permiso]:
            denegar(db, usuario, permiso, f"El rol '{usuario.rol}' no está autorizado para '{permiso}'.")
        return usuario

    return dependencia
