from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Usuario
from ..schemas import Token, UsuarioMe
from ..security import auditar, crear_token, permisos_de, usuario_actual, verificar_password

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


def a_me(u: Usuario) -> UsuarioMe:
    return UsuarioMe(
        id=u.id, username=u.username, nombre=u.nombre, rol=u.rol, activo=u.activo,
        productor_id=u.productor_id, permisos=permisos_de(u.rol),
    )


@router.post("/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    u = db.scalar(select(Usuario).where(Usuario.username == form.username.strip().lower()))
    if u is None or not u.activo or not verificar_password(form.password, u.password_hash):
        auditar(db, u, "auth.login", "usuario", u.id if u else None, "denegado",
                {"username": form.username}, commit=True)
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    auditar(db, u, "auth.login", "usuario", u.id, commit=True)
    return Token(access_token=crear_token(u), usuario=a_me(u))


@router.get("/me", response_model=UsuarioMe)
def me(u: Usuario = Depends(usuario_actual)):
    return a_me(u)
