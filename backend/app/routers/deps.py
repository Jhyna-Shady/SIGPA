"""Utilidades comunes a los routers: búsqueda por código y ámbito del productor."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Alpaca, Usuario
from ..security import denegar


def alpaca_por_codigo(db: Session, codigo: str, campo: str = "alpaca") -> Alpaca:
    a = db.scalar(select(Alpaca).where(Alpaca.codigo == codigo.strip().upper()))
    if a is None:
        raise HTTPException(422, f"Integridad referencial: no existe la {campo} con código '{codigo}'.")
    return a


def verificar_ambito(db: Session, usuario: Usuario, alpaca: Alpaca, accion: str) -> None:
    """Un productor solo opera sobre las alpacas de su propio hato."""
    if usuario.rol == "productor" and alpaca.productor_id != usuario.productor_id:
        denegar(db, usuario, accion, "La alpaca no pertenece a su ámbito de productor.", "alpaca", alpaca.id)


def filtro_ambito(usuario: Usuario):
    if usuario.rol == "productor":
        return Alpaca.productor_id == usuario.productor_id
    return True
