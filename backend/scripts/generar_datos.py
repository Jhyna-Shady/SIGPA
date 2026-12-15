"""Generador reproducible del dataset sintético de la AASP (sección 13.6 del plan).

Uso:
    python -m scripts.generar_datos --reset            # semilla por defecto 2026
    python -m scripts.generar_datos --reset --semilla 7 --csv ../datos

Todos los datos son ficticios. Parámetros del caso (ajustables abajo):
  24 productores (8 por grupo), 276 alpacas fundadoras + crías nacidas en 2022–2026,
  campañas anuales de vacunación (Enterotoxemia), desparasitación, empadres, partos y esquilas.
"""
import argparse
import csv
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import Base, engine
from app.models import (
    Alpaca,
    Auditoria,
    ConfiguracionDSS,
    Empadre,
    Esquila,
    EventoSanitario,
    Nacimiento,
    Productor,
    Usuario,
)
from app.security import hash_password

HOY = date(2026, 12, 15)
PASSWORD_DEMO = "Sigpa2026!"
ANIOS = range(2022, 2027)
FUNDADORAS_POR_GRUPO = 92

# Parámetros por grupo: cobertura de vacunación, tasa de registros incompletos,
# probabilidad de preñez y ajuste de fibra (kg). Diferencias intencionales del escenario.
PARAM = {
    "A": {"cobertura": 0.88, "incompleto": 0.04, "prenez": 0.80, "fibra": 0.15},
    "B": {"cobertura": 0.55, "incompleto": 0.10, "prenez": 0.66, "fibra": 0.00},
    "C": {"cobertura": 0.72, "incompleto": 0.30, "prenez": 0.72, "fibra": -0.10},
}
NOMBRES = ["Rosa", "Juan", "Marcelina", "Teófilo", "Lucía", "Fermín", "Eusebia", "Hilario", "Nilda", "Saturnino",
           "Gregoria", "Valentín", "Felícitas", "Cirilo", "Agripina", "Leoncio", "Paulina", "Toribio", "Benita",
           "Celestino", "Dominga", "Rufino", "Justina", "Anselmo"]
APELLIDOS = ["Quispe", "Mamani", "Condori", "Huanca", "Choque", "Apaza", "Ccama", "Flores", "Ticona", "Calla",
             "Pari", "Yupanqui", "Cutipa", "Larico", "Machaca", "Coaquira"]
COLORES = ["blanco", "blanco", "blanco", "LF", "café", "negro", "gris", "vicuña", "manchado"]
TECNICOS = ["Téc. Ana Coila", "Téc. Rubén Mamani", None]


def entre(rng: random.Random, a: date, b: date) -> date:
    return a + timedelta(days=rng.randint(0, max((b - a).days, 0)))


def registro(fecha: date, rng: random.Random) -> datetime:
    d = min(fecha + timedelta(days=rng.randint(0, 6)), HOY)
    return datetime.combine(d, time(rng.randint(7, 18), rng.randint(0, 59)))


def edad_ok(a: Alpaca, ref: date, meses: int) -> bool:
    return (ref - a.fecha_nacimiento).days >= meses * 30.44


def viva(a: Alpaca, ref: date) -> bool:
    return a.fecha_nacimiento <= ref and (a.fecha_baja is None or a.fecha_baja > ref)


def generar(db: Session, semilla: int) -> dict:
    rng = random.Random(semilla)

    # ------------------------------------------------------------ productores y cuentas
    productores = []
    for i in range(24):
        g = "ABC"[i // 8]
        p = Productor(codigo=f"P{i + 1:02d}", grupo=g,
                      nombre=f"{NOMBRES[i]} {rng.choice(APELLIDOS)} {rng.choice(APELLIDOS)}")
        productores.append(p)
    db.add_all(productores)
    db.flush()

    h = hash_password(PASSWORD_DEMO)
    cuentas = [("admin", "Administrador AASP", "administrador"),
               ("tecnico1", "Ana Coila", "tecnico"),
               ("tecnico2", "Rubén Mamani", "tecnico"),
               ("directivo", "Presidencia AASP", "directivo"),
               ("sistemas", "Responsable del sistema", "sistemas")]
    usuarios = [Usuario(username=u, nombre=n, rol=r, password_hash=h) for u, n, r in cuentas]
    usuarios += [Usuario(username=f"productor{p.codigo[1:]}", nombre=p.nombre, rol="productor", password_hash=h,
                         productor_id=p.id) for p in productores]
    db.add_all(usuarios)
    db.flush()
    tecnicos = [u for u in usuarios if u.rol == "tecnico"]
    admin = usuarios[0]

    # ------------------------------------------------------------ alpacas fundadoras
    herd: list[Alpaca] = []
    seq = 0

    def nueva_alpaca(**kw) -> Alpaca:
        nonlocal seq
        seq += 1
        a = Alpaca(codigo=f"AASP-{seq:04d}", creado_por=admin.id, **kw)
        herd.append(a)
        return a

    for g in "ABC":
        prods = [p for p in productores if p.grupo == g]
        for _ in range(FUNDADORAS_POR_GRUPO):
            sexo = "H" if rng.random() < 0.72 else "M"
            nac = entre(rng, date(2013, 1, 1), date(2021, 3, 31))
            nueva_alpaca(sexo=sexo, raza="Huacaya" if rng.random() < 0.85 else "Suri", color=rng.choice(COLORES),
                         fecha_nacimiento=nac, fecha_estimada=nac.year < 2016 and rng.random() < 0.5,
                         peso_kg=None if rng.random() < 0.05 else round(rng.uniform(48, 75), 1), grupo=g,
                         productor_id=rng.choice(prods).id)
    db.add_all(herd)
    db.flush()

    def asignar_baja(a: Alpaca):
        for anio in range(max(a.fecha_nacimiento.year, 2022), 2027):
            if rng.random() < 0.06:
                f = entre(rng, max(date(anio, 1, 1), a.fecha_nacimiento + timedelta(days=30)), date(anio, 12, 10))
                if f < HOY:
                    a.estado, a.fecha_baja = "baja", f
                    a.motivo_baja = rng.choice(["Muerte (causa no determinada)", "Venta", "Saca por edad"])
                return

    for a in herd:
        asignar_baja(a)

    sanitarios, empadres, nacimientos, esquilas = [], [], [], []

    def sanitario(a: Alpaca, tipo: str, fecha: date, producto=None, dosis=None, descripcion=None):
        incompleto = rng.random() < PARAM[a.grupo]["incompleto"]
        responsable = rng.choice(TECNICOS[:2])
        lote = f"L{fecha.year}-{rng.randint(100, 999)}" if tipo in ("vacunacion", "desparasitacion") else "N/A"
        if incompleto:
            falta = rng.choice(["lote", "responsable", "dosis"])
            lote = None if falta == "lote" else lote
            responsable = None if falta == "responsable" else responsable
            dosis = None if falta == "dosis" and tipo == "vacunacion" else dosis
            if falta == "dosis" and tipo != "vacunacion":
                lote = None
        sanitarios.append(EventoSanitario(alpaca_id=a.id, tipo=tipo, producto=producto, dosis=dosis, lote=lote,
                                          responsable=responsable, descripcion=descripcion, fecha_evento=fecha,
                                          registrado_por=rng.choice(tecnicos).id, fecha_registro=registro(fecha, rng)))

    for anio in ANIOS:
        # -------------------------------------------- reproducción (empadre feb–abr, parto ~11 meses después)
        machos_por_grupo = {g: [m for m in herd if m.sexo == "M" and m.grupo == g] for g in "ABC"}
        for hembra in [x for x in herd if x.sexo == "H"]:
            ini = date(anio, 2, 1)  # temporada de empadre feb–abr: partos ene–mar del año siguiente
            if not viva(hembra, ini) or not edad_ok(hembra, ini, 24) or rng.random() > 0.85:
                continue
            fecha_e = entre(rng, ini, date(anio, 4, 15))
            if fecha_e >= HOY:
                continue
            machos = [m for m in machos_por_grupo[hembra.grupo] if viva(m, fecha_e) and edad_ok(m, fecha_e, 36)]
            if not machos:
                continue
            macho = rng.choice(machos)
            diag_f = fecha_e + timedelta(days=rng.randint(30, 45))
            positivo = rng.random() < PARAM[hembra.grupo]["prenez"]
            emp = Empadre(hembra_id=hembra.id, macho_id=macho.id, fecha_empadre=fecha_e,
                          diagnostico_prenez=("positivo" if positivo else "negativo") if diag_f < HOY else None,
                          fecha_diagnostico=diag_f if diag_f < HOY else None, registrado_por=rng.choice(tecnicos).id,
                          fecha_registro=registro(fecha_e, rng))
            empadres.append(emp)
            db.add(emp)
            db.flush()
            parto = fecha_e + timedelta(days=rng.randint(335, 350))
            if not positivo or parto >= HOY or not viva(hembra, parto):
                continue
            vivo = rng.random() < 0.93
            sexo_c = rng.choice("MH")
            cria = None
            if vivo:
                cria = nueva_alpaca(sexo=sexo_c, raza=hembra.raza, color=rng.choice(COLORES), fecha_nacimiento=parto,
                                    peso_kg=round(rng.uniform(6.5, 9.5), 1), grupo=hembra.grupo,
                                    productor_id=hembra.productor_id, madre_id=hembra.id, padre_id=macho.id)
                db.add(cria)
                db.flush()
                if rng.random() < 0.06:  # mortalidad de crías
                    f = parto + timedelta(days=rng.randint(5, 150))
                    if f < HOY:
                        cria.estado, cria.fecha_baja, cria.motivo_baja = "baja", f, "Muerte de cría"
                elif sexo_c == "M" and rng.random() < 0.8:  # venta de machos tras el destete
                    f = parto + timedelta(days=rng.randint(300, 480))
                    if f < HOY:
                        cria.estado, cria.fecha_baja, cria.motivo_baja = "baja", f, "Venta de macho joven"
                elif rng.random() < 0.35:  # venta de hembras de reemplazo excedentes
                    f = parto + timedelta(days=rng.randint(400, 600))
                    if f < HOY:
                        cria.estado, cria.fecha_baja, cria.motivo_baja = "baja", f, "Venta de hembra de reemplazo"
            nacimientos.append(Nacimiento(madre_id=hembra.id, padre_id=macho.id, empadre_id=emp.id,
                                          fecha_nacimiento=parto, vivo=vivo, sexo_cria=sexo_c,
                                          cria_id=cria.id if cria else None, registrado_por=rng.choice(tecnicos).id,
                                          fecha_registro=registro(parto, rng)))

        # -------------------------------------------- sanidad
        for a in list(herd):
            camp = entre(rng, date(anio, 10, 1), date(anio, 11, 30))
            if camp < HOY and viva(a, camp) and edad_ok(a, camp, 6) and rng.random() < PARAM[a.grupo]["cobertura"]:
                sanitario(a, "vacunacion", camp, "Enterotoxemia", "2 ml")
            desp = entre(rng, date(anio, 3, 1), date(anio, 4, 30))
            if desp < HOY and viva(a, desp) and edad_ok(a, desp, 3) and rng.random() < 0.6:
                sanitario(a, "desparasitacion", desp, "Ivermectina 1 %", "1 ml/50 kg")
            if rng.random() < 0.06:
                f = entre(rng, date(anio, 1, 1), date(anio, 12, 31))
                if f < HOY and viva(a, f):
                    tipo = rng.choice(["incidencia", "diagnostico", "tratamiento"])
                    sanitario(a, tipo, f, descripcion=rng.choice(
                        ["Diarrea leve observada", "Cojera", "Sarna en zona ventral", "Conjuntivitis"]))

        # -------------------------------------------- esquila (campaña nov–dic)
        for a in herd:
            f = entre(rng, date(anio, 11, 3), date(anio, 12, 10))
            if f < HOY and viva(a, f) and edad_ok(a, f, 12) and rng.random() < 0.7:
                base = 2.3 if a.raza == "Huacaya" else 2.0
                kg = round(min(5.0, max(0.8, rng.gauss(base + PARAM[a.grupo]["fibra"], 0.45))), 2)
                esquilas.append(Esquila(alpaca_id=a.id, fecha_esquila=f, peso_vellon_kg=kg, tipo_fibra="bruta",
                                        registrado_por=rng.choice(tecnicos).id, fecha_registro=registro(f, rng)))

    db.add_all(sanitarios + nacimientos + esquilas)
    db.add(ConfiguracionDSS(version=1, peso_b=0.5, peso_q=0.3, peso_v=0.2, activa=True, creado_por=admin.id,
                            nota="Pesos iniciales ilustrativos del plan (sección 14.7)"))
    resumen = {"semilla": semilla, "productores": len(productores), "usuarios": len(usuarios),
               "alpacas": len(herd), "alpacas_activas": sum(1 for a in herd if a.estado == "activa"),
               "eventos_sanitarios": len(sanitarios), "empadres": len(empadres), "nacimientos": len(nacimientos),
               "esquilas": len(esquilas)}
    db.add(Auditoria(usuario_id=admin.id, username="admin", accion="datos.generar", resultado="ok", detalle=resumen))
    db.commit()
    return resumen


def exportar_csv(db: Session, carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    for tabla in Base.metadata.sorted_tables:
        filas = db.execute(tabla.select()).mappings().all()
        cols = [c.name for c in tabla.columns if c.name != "password_hash"]
        with open(carpeta / f"{tabla.name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for fila in filas:
                w.writerow([fila[c] for c in cols])


def reiniciar(semilla: int = 2026) -> dict:
    """Borra todas las tablas y regenera el dataset (usado por el botón «Reiniciar demo»)."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        return generar(db, semilla)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--reset", action="store_true", help="Borra y recrea todas las tablas")
    ap.add_argument("--si-vacia", action="store_true", help="Genera datos solo si la base está vacía (Docker)")
    ap.add_argument("--csv", type=Path, help="Carpeta donde exportar el dataset en CSV")
    args = ap.parse_args()
    if args.reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if db.query(Usuario).count():
            if args.si_vacia:
                print("La base ya tiene datos; no se regeneran.")
                return
            raise SystemExit("La base ya tiene datos. Use --reset para regenerarla.")
        r = generar(db, args.semilla)
        if args.csv:
            exportar_csv(db, args.csv)
    for k, v in r.items():
        print(f"{k:>20}: {v}")
    print(f"\nCuentas de demostración (contraseña: {PASSWORD_DEMO}): admin, tecnico1, tecnico2, directivo, "
          "sistemas, productor01 … productor24")


if __name__ == "__main__":
    main()
