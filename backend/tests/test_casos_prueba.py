"""Casos de prueba CP-01 … CP-15 del Anexo A del plan, más pruebas complementarias."""
import pytest

from app.services import dss as motor

from .conftest import ESCENARIO, PERIODO

NUEVA = {"codigo": "AASP-9001", "sexo": "H", "raza": "Suri", "fecha_nacimiento": "2022-03-01", "grupo": "A",
         "productor_id": 1, "peso_kg": 55}


def id_por_codigo(client, h, codigo):
    r = client.get(f"/api/alpacas/codigo/{codigo}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()["id"]


# ----------------------------------------------------------------------------- TPS
def test_cp01_registrar_alpaca_y_recuperar_ficha(client, auth):
    h = auth("tecnico")
    r = client.post("/api/alpacas", json=NUEVA, headers=h)
    assert r.status_code == 201, r.text
    ficha = client.get(f"/api/alpacas/{r.json()['id']}", headers=h).json()
    assert ficha["codigo"] == "AASP-9001" and ficha["raza"] == "Suri" and ficha["productor_nombre"] == "Productor A"


def test_cp02_rechaza_codigo_duplicado(client, auth):
    h = auth("tecnico")
    assert client.post("/api/alpacas", json=NUEVA, headers=h).status_code == 201
    r = client.post("/api/alpacas", json={**NUEVA, "codigo": "aasp-9001 "}, headers=h)  # normaliza mayúsculas
    assert r.status_code == 409 and "duplicado" in r.json()["detail"].lower()


def test_cp03_vacunacion_codigo_inexistente(client, auth):
    r = client.post("/api/sanidad", headers=auth("tecnico"), json={
        "alpaca_codigo": "NO-EXISTE", "tipo": "vacunacion", "producto": "Enterotoxemia", "fecha_evento": "2025-10-01"})
    assert r.status_code == 422 and "integridad referencial" in r.json()["detail"].lower()


def test_cp04_esquila_cantidad_negativa(client, auth):
    h = auth("tecnico")
    r = client.post("/api/esquilas", headers=h, json={
        "alpaca_codigo": "TA-05", "fecha_esquila": "2025-11-25", "cantidad": -2})
    assert r.status_code == 422
    assert client.get("/api/esquilas", params={"codigo": "TA-05"}, headers=h).json()[0]["anulado"] is True


def test_cp05_historial_cronologico_multimodulo(client, auth):
    h = auth("tecnico")
    aid = id_por_codigo(client, h, "TA-01")
    ev = client.get(f"/api/alpacas/{aid}/historial", headers=h).json()["eventos"]
    modulos = {e["modulo"] for e in ev}
    assert {"alpacas", "sanidad", "reproduccion", "produccion"} <= modulos
    fechas = [e["fecha"] for e in ev]
    assert fechas == sorted(fechas)


# ----------------------------------------------------------------------------- MIS
def test_cp06_kpi_denominador_cero_no_calculable(client, auth):
    r = client.get("/api/reportes/kpis", headers=auth("admin"),
                   params={"inicio": "2010-01-01", "fin": "2010-12-31"}).json()["kpis"]
    for k in r.values():
        assert k["valor"] is None and k["estado"] == "no_calculable"
        assert k["mensaje"] == "No calculable / datos insuficientes"


def test_cp07_kpis_coinciden_con_calculo_manual(client, auth):
    r = client.get("/api/reportes/kpis-por-grupo", headers=auth("admin"), params=PERIODO).json()
    cob = r["Total"]["cobertura_vacunacion"]
    assert (cob["numerador"], cob["denominador"], cob["valor"]) == (17, 25, 68.0)  # cría excluida
    assert r["A"]["cobertura_vacunacion"]["valor"] == 80.0
    assert r["Total"]["conformidad_registros"]["valor"] == pytest.approx(14 / 19 * 100, abs=0.01)
    assert r["A"]["fibra_promedio"]["valor"] == 2.5  # esquila anulada excluida
    assert (r["A"]["natalidad"]["numerador"], r["A"]["natalidad"]["denominador"]) == (3, 6)
    assert r["B"]["natalidad"]["valor"] == 0.0  # calculable: hay denominador
    assert r["Total"]["natalidad"]["valor"] == pytest.approx(4 / 18 * 100, abs=0.01)


def test_cp08_rol_no_autorizado_no_modifica_evento_tecnico(client, auth):
    h = auth("tecnico")
    ev = client.get("/api/sanidad", params={"codigo": "TA-01"}, headers=h).json()[0]
    r = client.post(f"/api/sanidad/{ev['id']}/anular", json={"motivo": "intento indebido"}, headers=auth("productora"))
    assert r.status_code == 403
    assert client.get("/api/sanidad", params={"codigo": "TA-01"}, headers=h).json()[0]["anulado"] is False
    log = client.get("/api/admin/auditoria", params={"resultado": "denegado"}, headers=auth("sistemas")).json()
    assert any(a["accion"] == "sanidad.anular" and a["username"] == "productora" for a in log)


def test_cp09_filtrar_tablero_por_periodo(client, auth):
    h = auth("directivo")
    a = client.get("/api/reportes/kpis", headers=h, params=PERIODO).json()["kpis"]["cobertura_vacunacion"]
    b = client.get("/api/reportes/kpis", headers=h,
                   params={"inicio": "2025-01-01", "fin": "2025-06-30"}).json()["kpis"]["cobertura_vacunacion"]
    assert a["valor"] == 68.0 and b["valor"] == 0.0
    assert b["filtros"]["fin"] == "2025-06-30"


def test_cp10_registros_incompletos_se_senalan(client, auth):
    k = client.get("/api/reportes/kpis", headers=auth("admin"), params={**PERIODO, "grupo": "C"}).json()["kpis"]
    cal = k["conformidad_registros"]
    assert (cal["numerador"], cal["denominador"]) == (2, 5)
    assert any("lote y responsable" in x for x in cal["advertencias"])


# ----------------------------------------------------------------------------- DSS
def test_cp11_priorizacion_coincide_con_calculo_manual(client, auth):
    e = client.post("/api/dss/escenarios", headers=auth("admin"), json={**ESCENARIO, "capacidad_horas": 5}).json()
    alt = {a["grupo"]: a for a in e["alternativas"]}
    assert (alt["A"]["b"], alt["A"]["q"], alt["A"]["v"], alt["A"]["puntaje"]) == (0.2, 0.0, 0.25, 0.15)
    assert (alt["B"]["b"], alt["B"]["q"], alt["B"]["v"], alt["B"]["puntaje"]) == (0.6, 0.3333, 1.0, 0.6)
    assert (alt["C"]["b"], alt["C"]["q"], alt["C"]["v"], alt["C"]["puntaje"]) == (0.0, 0.6, 0.375, 0.255)
    assert alt["B"]["contribuciones"] == {"B": 0.3, "Q": 0.1, "V": 0.2}
    assert e["resumen"]["ranking"] == ["B", "C", "A"]


def test_cp12_modificar_pesos_versiona_y_rechaza_suma_invalida(client, auth):
    h = auth("admin")
    mala = client.post("/api/dss/configuraciones", headers=h, json={"peso_b": 0.5, "peso_q": 0.3, "peso_v": 0.3})
    assert mala.status_code == 422 and "100 %" in mala.json()["detail"]
    ok = client.post("/api/dss/configuraciones", headers=h, json={"peso_b": 0.1, "peso_q": 0.8, "peso_v": 0.1})
    assert ok.status_code == 201 and ok.json()["version"] == 2 and ok.json()["activa"]
    e = client.post("/api/dss/escenarios", headers=h, json={**ESCENARIO, "capacidad_horas": 5}).json()
    assert e["pesos"]["version"] == 2
    assert e["resumen"]["ranking"] == ["C", "B", "A"]  # recalculado con los nuevos pesos


def test_cp13_dos_capacidades_respetan_restriccion(client, auth):
    h = auth("admin")
    e5 = client.post("/api/dss/escenarios", headers=h, json={**ESCENARIO, "capacidad_horas": 5}).json()
    e2 = client.post("/api/dss/escenarios", headers=h, json={**ESCENARIO, "capacidad_horas": 2}).json()
    assert e5["resumen"]["plan"] == ["B", "A"] and e5["resumen"]["horas_usadas"] == 5
    assert e5["resumen"]["grupos_no_cubiertos"] == ["C"] and e5["resumen"]["pendientes_no_cubiertos"] == 3
    assert e2["resumen"]["plan"] == ["C"] and e2["resumen"]["horas_usadas"] <= 2
    b2 = next(a for a in e2["alternativas"] if a["grupo"] == "B")
    assert not b2["en_plan"] and any("No factible" in x for x in b2["advertencias"])
    comp = client.get("/api/dss/comparar", params={"a": e5["id"], "b": e2["id"]}, headers=h).json()
    assert comp["mismo_corte_de_datos"] is True


def test_cp14_decision_con_rol_no_autorizado(client, auth):
    e = client.post("/api/dss/escenarios", headers=auth("admin"), json={**ESCENARIO, "capacidad_horas": 5}).json()
    for rol in ("directivo", "tecnico", "productora"):
        r = client.post("/api/dss/decisiones", headers=auth(rol), json={
            "escenario_id": e["id"], "grupos": ["B"], "justificacion": "Intento de decisión sin permiso"})
        assert r.status_code == 403
    log = client.get("/api/admin/auditoria", params={"accion": "dss.decidir"}, headers=auth("sistemas")).json()
    assert sum(1 for a in log if a["resultado"] == "denegado") == 3


def test_cp15_decision_con_datos_insuficientes_exige_verificacion(client, auth):
    h = auth("admin")
    # Con edad mínima de 120 meses ningún animal es elegible: todos los grupos sin datos suficientes.
    e = client.post("/api/dss/escenarios", headers=h,
                    json={**ESCENARIO, "capacidad_horas": 5, "edad_min_meses": 120}).json()
    assert all(a["estado"] == "datos_insuficientes" and a["puntaje"] is None for a in e["alternativas"])
    datos = {"escenario_id": e["id"], "grupos": ["C"], "justificacion": "Revisión documental de prueba del grupo C"}
    r = client.post("/api/dss/decisiones", headers=h, json=datos)
    assert r.status_code == 422 and "no infiere vacunación" in r.json()["detail"]
    r = client.post("/api/dss/decisiones", headers=h, json={**datos, "verificacion_confirmada": True})
    assert r.status_code == 201 and r.json()["con_advertencia"] is True


# ----------------------------------------------------------------------------- complementarias
def test_decision_guardada_con_usuario_fecha_y_version(client, auth):
    h = auth("admin")
    e = client.post("/api/dss/escenarios", headers=h, json={**ESCENARIO, "capacidad_horas": 5}).json()
    r = client.post("/api/dss/decisiones", headers=h, json={
        "escenario_id": e["id"], "grupos": ["B", "A"], "justificacion": "Se sigue el plan factible propuesto por el DSS"})
    assert r.status_code == 201 and r.json()["horas_comprometidas"] == 5
    lista = client.get("/api/dss/decisiones", headers=auth("directivo")).json()
    assert lista[0]["usuario"] == "Admin" and lista[0]["version_pesos"] == 1 and lista[0]["fecha"]


def test_decision_que_excede_capacidad_rechazada(client, auth):
    h = auth("admin")
    e = client.post("/api/dss/escenarios", headers=h, json={**ESCENARIO, "capacidad_horas": 5}).json()
    r = client.post("/api/dss/decisiones", headers=h, json={
        "escenario_id": e["id"], "grupos": ["B", "C"], "justificacion": "Selección que no cabe en la capacidad"})
    assert r.status_code == 422 and "excede" in r.json()["detail"]


def test_sensibilidad_detecta_cambio_de_ranking(client, auth):
    h = auth("admin")
    e = client.post("/api/dss/escenarios", headers=h, json={**ESCENARIO, "capacidad_horas": 5}).json()
    r = client.post(f"/api/dss/escenarios/{e['id']}/sensibilidad", headers=h, json={"pesos": [
        {"peso_b": 0.2, "peso_q": 0.6, "peso_v": 0.2}, {"peso_b": 0.1, "peso_q": 0.8, "peso_v": 0.1}]}).json()
    assert r["base"]["ranking"] == ["B", "C", "A"]
    assert r["variantes"][0]["ranking"] == ["B", "C", "A"] and not r["variantes"][0]["cambia_ranking"]
    assert r["variantes"][1]["ranking"] == ["C", "B", "A"] and r["variantes"][1]["cambia_ranking"]
    assert r["ranking_estable"] is False
    auto = client.post(f"/api/dss/escenarios/{e['id']}/sensibilidad", headers=h, json={}).json()
    assert len(auto["variantes"]) == 6
    for v in auto["variantes"]:
        assert sum(v["pesos"].values()) == pytest.approx(1)


def test_motor_empates_y_sin_pendientes():
    e = [motor.EntradaGrupo("A", 10, 2, 4, 0), motor.EntradaGrupo("B", 10, 2, 4, 0), motor.EntradaGrupo("C", 10, 0, 0, 0)]
    alts, res = motor.calcular(e, {"B": 0.5, "Q": 0.3, "V": 0.2}, 10, 1)
    assert res["ranking"] == ["A", "B", "C"]  # empate A/B resuelto alfabéticamente
    c = next(a for a in alts if a.grupo == "C")
    assert c.puntaje == 0 and not c.en_plan and any("Sin pendientes" in x for x in c.advertencias)
    assert any("Q = 0" in x for x in c.advertencias)


def test_productor_solo_ve_su_hato(client, auth):
    r = client.get("/api/alpacas", params={"limite": 500}, headers=auth("productora")).json()
    assert r["total"] == 10 and all(a["grupo"] == "A" for a in r["items"])
    otra = id_por_codigo(client, auth("tecnico"), "TB-01")
    assert client.get(f"/api/alpacas/{otra}", headers=auth("productora")).status_code == 403


def test_productor_no_registra_vacunacion_pero_si_incidencia(client, auth):
    h = auth("productora")
    base = {"alpaca_codigo": "TA-01", "fecha_evento": "2025-09-01"}
    assert client.post("/api/sanidad", headers=h, json={**base, "tipo": "vacunacion",
                                                        "producto": "Enterotoxemia"}).status_code == 403
    assert client.post("/api/sanidad", headers=h, json={**base, "tipo": "incidencia",
                                                        "descripcion": "Cojera"}).status_code == 201


def test_directivo_sin_edicion_operativa(client, auth):
    assert client.post("/api/alpacas", json=NUEVA, headers=auth("directivo")).status_code == 403


def test_reglas_reproductivas(client, auth):
    h = auth("tecnico")
    r = client.post("/api/empadres", headers=h, json={"hembra_codigo": "TA-07", "macho_codigo": "TA-08",
                                                       "fecha_empadre": "2025-02-01"})
    assert r.status_code == 422  # TA-07 es macho
    r = client.post("/api/empadres", headers=h, json={"hembra_codigo": "TA-05", "macho_codigo": "TA-08",
                                                       "fecha_empadre": "2024-02-01"})
    assert r.status_code == 201
    emp = r.json()["id"]
    malo = client.post("/api/nacimientos", headers=h, json={"madre_codigo": "TA-05", "empadre_id": emp,
                                                             "fecha_nacimiento": "2024-06-01", "vivo": True})
    assert malo.status_code == 422 and "Regla temporal" in malo.json()["detail"]
    ok = client.post("/api/nacimientos", headers=h, json={
        "madre_codigo": "TA-05", "empadre_id": emp, "fecha_nacimiento": "2025-01-12", "vivo": True,
        "sexo_cria": "H", "codigo_cria": "TA-CRIA-1"})
    assert ok.status_code == 201
    cria = client.get("/api/alpacas/codigo/TA-CRIA-1", headers=h).json()
    assert cria["grupo"] == "A" and cria["padre_id"] is not None


def test_esquila_convierte_unidades_y_detecta_duplicado(client, auth):
    h = auth("tecnico")
    r = client.post("/api/esquilas", headers=h, json={"alpaca_codigo": "TB-01", "fecha_esquila": "2025-11-10",
                                                       "cantidad": 2300, "unidad": "g"})
    assert r.status_code == 201 and r.json()["peso_vellon_kg"] == 2.3
    r = client.post("/api/esquilas", headers=h, json={"alpaca_codigo": "TB-01", "fecha_esquila": "2025-11-20",
                                                       "cantidad": 2})
    assert r.status_code == 409


def test_cambio_de_codigo_controlado(client, auth):
    aid = id_por_codigo(client, auth("tecnico"), "TA-01")
    datos = {"nuevo_codigo": "TA-01X", "motivo": "Arete dañado y reemplazado"}
    assert client.post(f"/api/alpacas/{aid}/cambiar-codigo", json=datos, headers=auth("tecnico")).status_code == 403
    assert client.post(f"/api/alpacas/{aid}/cambiar-codigo", json=datos, headers=auth("admin")).status_code == 200
    log = client.get("/api/admin/auditoria", params={"accion": "cambiar_codigo"}, headers=auth("admin")).json()
    assert log[0]["detalle"]["antes"] == "TA-01"


def test_login_incorrecto_y_contrasena_con_hash(client):
    assert client.post("/api/auth/login", data={"username": "admin", "password": "x"}).status_code == 401
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.database import engine
    from app.models import Usuario
    with Session(engine) as db:
        assert db.scalar(select(Usuario.password_hash).where(Usuario.username == "admin")).startswith("$2b$")


def test_respaldo_excluye_hashes(client, auth):
    r = client.get("/api/admin/respaldo", headers=auth("sistemas")).json()
    assert "alpaca" in r["tablas"] and all("password_hash" not in u for u in r["tablas"]["usuario"])
    assert client.get("/api/admin/respaldo", headers=auth("admin")).status_code == 403
