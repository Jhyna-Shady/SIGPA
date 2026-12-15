"""Entorno de prueba: base PostgreSQL separada y un dataset de control calculado a mano.

Dataset de control (periodo 2025, corte 2025-12-31, vacuna Enterotoxemia, edad mínima 6 meses):

  Grupo A: 10 alpacas elegibles (6 H, 4 M); 8 vacunadas con registros completos.
           3 partos vivos + 1 muerto de madres A en 2025. Esquilas: 2,0 / 2,5 / 3,0 kg
           (+ 1 esquila anulada de 10 kg que no debe contarse).
  Grupo B: 10 alpacas elegibles (7 H, 3 M); 4 vacunadas (2 completas, 2 sin lote)
           + 2 desparasitaciones completas.
  Grupo C: 5 hembras elegibles, las 5 vacunadas (3 sin responsable);
           1 cría nacida el 2025-08-01 (no elegible: < 6 meses al corte).

Cálculo manual del DSS (pesos 0,5 / 0,3 / 0,2):
  A: B=2/10=0,2  Q=0/8=0      pend=2  V=2/8=0,25   P=0,15
  B: B=6/10=0,6  Q=2/6=0,3333 pend=8  V=1          P=0,60
  C: B=0/5=0     Q=3/5=0,6    pend=3  V=0,375      P=0,255
  Ranking: B > C > A.
"""
import os
from datetime import date

os.environ["SIGPA_DATABASE_URL"] = os.getenv(
    "SIGPA_TEST_DATABASE_URL", "postgresql+psycopg://sigpa:sigpa@localhost:5432/sigpa_test"
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

# Protección: las pruebas borran y recrean tablas; jamás deben tocar la base de trabajo.
if "test" not in (engine.url.database or ""):
    raise RuntimeError(
        f"Las pruebas deben usar una base cuyo nombre contenga 'test' (se intentó usar '{engine.url.database}'). "
        "Configure SIGPA_TEST_DATABASE_URL."
    )
from app.models import (  # noqa: E402
    Alpaca,
    ConfiguracionDSS,
    Esquila,
    EventoSanitario,
    Nacimiento,
    Productor,
    Usuario,
)
from app.security import hash_password  # noqa: E402

PASSWORD = "Prueba2026!"
HASH = hash_password(PASSWORD)
PERIODO = {"inicio": "2025-01-01", "fin": "2025-12-31"}


def cargar_control(db: Session) -> None:
    prods = {g: Productor(codigo=f"P{g}", nombre=f"Productor {g}", grupo=g) for g in "ABC"}
    db.add_all(prods.values())
    db.flush()
    db.add_all([
        Usuario(username="admin", nombre="Admin", rol="administrador", password_hash=HASH),
        Usuario(username="tecnico", nombre="Técnico", rol="tecnico", password_hash=HASH),
        Usuario(username="directivo", nombre="Directivo", rol="directivo", password_hash=HASH),
        Usuario(username="sistemas", nombre="Sistemas", rol="sistemas", password_hash=HASH),
        Usuario(username="productora", nombre="Prod A", rol="productor", password_hash=HASH,
                productor_id=prods["A"].id),
        Usuario(username="productorb", nombre="Prod B", rol="productor", password_hash=HASH,
                productor_id=prods["B"].id),
    ])
    db.flush()
    tec = db.query(Usuario).filter_by(username="tecnico").one()

    def alpacas(g, n_h, n_m):
        out = []
        for i in range(n_h + n_m):
            a = Alpaca(codigo=f"T{g}-{i + 1:02d}", sexo="H" if i < n_h else "M", raza="Huacaya",
                       fecha_nacimiento=date(2020, 5, 1), grupo=g, productor_id=prods[g].id)
            out.append(a)
        db.add_all(out)
        db.flush()
        return out

    A, B, C = alpacas("A", 6, 4), alpacas("B", 7, 3), alpacas("C", 5, 0)

    def vac(a, completo=True, falta="lote"):
        db.add(EventoSanitario(
            alpaca_id=a.id, tipo="vacunacion", producto="Enterotoxemia", dosis="2 ml",
            lote=None if (not completo and falta == "lote") else "L-1",
            responsable=None if (not completo and falta == "responsable") else "Téc. X",
            fecha_evento=date(2025, 10, 15), registrado_por=tec.id))

    for a in A[:8]:
        vac(a)
    for i, a in enumerate(B[:4]):
        vac(a, completo=i < 2)
    for a in B[4:6]:
        db.add(EventoSanitario(alpaca_id=a.id, tipo="desparasitacion", producto="Ivermectina", lote="D-1",
                               responsable="Téc. X", fecha_evento=date(2025, 3, 10), registrado_por=tec.id))
    for i, a in enumerate(C):
        vac(a, completo=i >= 3, falta="responsable")

    for madre, vivo in ((A[0], True), (A[1], True), (A[2], True), (A[3], False)):
        db.add(Nacimiento(madre_id=madre.id, fecha_nacimiento=date(2025, 2, 10), vivo=vivo, registrado_por=tec.id))
    cria = Alpaca(codigo="TC-CRIA", sexo="H", raza="Huacaya", fecha_nacimiento=date(2025, 8, 1), grupo="C",
                  productor_id=prods["C"].id, madre_id=C[0].id)
    db.add(cria)
    db.flush()
    db.add(Nacimiento(madre_id=C[0].id, fecha_nacimiento=date(2025, 8, 1), vivo=True, cria_id=cria.id,
                      registrado_por=tec.id))

    for a, kg in zip(A[:3], (2.0, 2.5, 3.0)):
        db.add(Esquila(alpaca_id=a.id, fecha_esquila=date(2025, 11, 20), peso_vellon_kg=kg, registrado_por=tec.id))
    db.add(Esquila(alpaca_id=A[4].id, fecha_esquila=date(2025, 11, 21), peso_vellon_kg=10, anulado=True,
                   registrado_por=tec.id))

    db.add(ConfiguracionDSS(version=1, peso_b=0.5, peso_q=0.3, peso_v=0.2, activa=True, nota="control"))
    db.commit()


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        cargar_control(db)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def auth(client):
    cache = {}

    def headers(username: str) -> dict:
        if username not in cache:
            r = client.post("/api/auth/login", data={"username": username, "password": PASSWORD})
            assert r.status_code == 200, r.text
            cache[username] = {"Authorization": f"Bearer {r.json()['access_token']}"}
        return cache[username]

    return headers


ESCENARIO = {
    "nombre": "Control",
    "fecha_corte": "2025-12-31",
    "periodo_inicio": "2025-01-01",
    "periodo_fin": "2025-12-31",
    "vacuna": "Enterotoxemia",
    "edad_min_meses": 6,
    "horas_por_pendiente": 0.5,
}
