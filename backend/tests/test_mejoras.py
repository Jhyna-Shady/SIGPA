"""Pruebas de las mejoras de usabilidad: cola de pendientes, completar registros, inicio por rol,
mensajes en español, evolución mensual y reinicio de la demo."""
from .conftest import PERIODO


def test_cola_de_pendientes_y_completar_sin_sobrescribir(client, auth):
    h = auth("tecnico")
    cola = client.get("/api/sanidad/pendientes", headers=h).json()
    assert cola["total"] == 5 and cola["por_grupo"] == {"A": 0, "B": 2, "C": 3}
    ev = next(e for e in cola["items"] if e["alpaca_grupo"] == "B")
    assert ev["campos_faltantes"] == ["lote"]

    # No se puede sobrescribir un dato ya registrado.
    r = client.patch(f"/api/sanidad/{ev['id']}/completar", headers=h,
                     json={"lote": "L-9", "responsable": "Otro", "sustento": "Acta de campaña 2025"})
    assert r.status_code == 409 and "responsable" in r.json()["detail"]

    r = client.patch(f"/api/sanidad/{ev['id']}/completar", headers=h,
                     json={"lote": "L-9", "sustento": "Acta de campaña 2025"})
    assert r.status_code == 200 and r.json()["incompleto"] is False
    assert client.get("/api/sanidad/pendientes", headers=h).json()["total"] == 4

    # El KPI de conformidad refleja la corrección (14 → 15 de 19).
    k = client.get("/api/reportes/kpis", headers=auth("admin"), params=PERIODO).json()["kpis"]
    assert k["conformidad_registros"]["numerador"] == 15

    log = client.get("/api/admin/auditoria", params={"accion": "sanidad.completar"}, headers=auth("admin")).json()
    assert log[0]["detalle"]["sustento"] == "Acta de campaña 2025"


def test_productor_no_completa_registros(client, auth):
    assert client.get("/api/sanidad/pendientes", headers=auth("productora")).status_code == 403


def test_mensajes_de_validacion_en_espanol(client, auth):
    r = client.post("/api/esquilas", headers=auth("tecnico"),
                    json={"alpaca_codigo": "TA-01", "fecha_esquila": "no-es-fecha", "cantidad": -1})
    assert r.status_code == 422
    msg = r.json()["detail"]
    assert "Cantidad: debe ser mayor que 0." in msg and "Fecha de esquila: no es una fecha válida." in msg


def test_inicio_adaptado_al_rol(client, auth):
    prod = client.get("/api/inicio", headers=auth("productora")).json()
    assert prod["hato"]["total"] == 10 and "pendientes_sanitarios" not in prod and "ultima_decision" not in prod
    tec = client.get("/api/inicio", headers=auth("tecnico")).json()
    assert tec["pendientes_sanitarios"] == 5
    direc = client.get("/api/inicio", headers=auth("directivo")).json()
    assert "hato" not in direc and direc["ultima_decision"] is None
    sis = client.get("/api/inicio", headers=auth("sistemas")).json()
    assert sis["usuarios_activos"] == 6 and "denegados_24h" in sis


def test_evolucion_mensual(client, auth):
    r = client.get("/api/reportes/evolucion-mensual", headers=auth("directivo"),
                   params={"desde": "2025-01-01", "hasta": "2025-12-31"}).json()
    assert len(r["meses"]) == 12 and r["meses"][9] == "2025-10"
    assert r["series"]["Sanidad"][9] == 17 and r["series"]["Sanidad"][2] == 2  # vacunas oct, desparasitación mar
    assert sum(r["series"]["Esquilas"]) == 3  # la esquila anulada no cuenta


def test_reiniciar_demo_exige_confirmacion_y_rol(client, auth):
    assert client.post("/api/admin/reiniciar-demo", headers=auth("admin"),
                       json={"confirmar": "REINICIAR"}).status_code == 403
    r = client.post("/api/admin/reiniciar-demo", headers=auth("sistemas"), json={"confirmar": "si"})
    assert r.status_code == 422 and "Confirmación" in r.json()["detail"]
    r = client.post("/api/admin/reiniciar-demo", headers=auth("sistemas"), json={"confirmar": "REINICIAR"})
    assert r.status_code == 200 and r.json()["resumen"]["productores"] == 24
    nuevo = client.post("/api/auth/login", data={"username": "admin", "password": "Sigpa2026!"})
    assert nuevo.status_code == 200


def test_salud(client):
    assert client.get("/api/health").json()["estado"] == "ok"
