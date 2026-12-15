"""Ejecuta la suite de pruebas y genera la evidencia del Anexo A (CP-01 a CP-15).

Uso (desde la carpeta backend, con el entorno virtual activo):
    python -m scripts.generar_evidencia

Genera docs/evidencia_pruebas.md y docs/evidencia_pruebas.json en la raíz del proyecto.
Requiere la base de pruebas (SIGPA_TEST_DATABASE_URL, por defecto sigpa_test).
"""
import json
import os
import platform
import sys
from datetime import datetime
from pathlib import Path

import pytest

# Antes de importar la app: las pruebas SIEMPRE usan la base de pruebas, nunca la de trabajo.
os.environ["SIGPA_DATABASE_URL"] = os.getenv(
    "SIGPA_TEST_DATABASE_URL", "postgresql+psycopg://sigpa:sigpa@localhost:5432/sigpa_test"
)

from app.services import dss as motor  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
BACKEND = Path(__file__).resolve().parents[1]

CASOS = {
    "test_cp01_": ("CP-01", "TPS · Alpacas", "Registrar una alpaca con código único y campos válidos", "Guarda y recupera la ficha"),
    "test_cp02_": ("CP-02", "TPS · Alpacas", "Crear otra alpaca con el mismo código", "Rechazo explícito por duplicidad (HTTP 409)"),
    "test_cp03_": ("CP-03", "TPS · Sanidad", "Registrar vacunación para un código inexistente", "Rechazo por integridad referencial (HTTP 422)"),
    "test_cp04_": ("CP-04", "TPS · Producción", "Registrar esquila con cantidad negativa", "Mensaje de validación y no persistencia"),
    "test_cp05_": ("CP-05", "TPS · Historial", "Consultar historial con eventos de varios módulos", "Visualización cronológica correcta"),
    "test_cp06_": ("CP-06", "MIS · Robustez", "Consultar KPI con denominador cero", "«No calculable», nunca 0 %"),
    "test_cp07_": ("CP-07", "MIS · KPI", "Comparar KPI con cálculo manual en datos de control", "Cobertura 17/25 = 68 %; fibra 2,5 kg; natalidad 4/18"),
    "test_cp08_": ("CP-08", "Seguridad", "Modificar un evento técnico desde rol no autorizado", "HTTP 403 y registro «denegado» en auditoría"),
    "test_cp09_": ("CP-09", "MIS · Filtros", "Filtrar el tablero por periodo", "Recalcula y muestra el rango usado"),
    "test_cp10_": ("CP-10", "MIS · Calidad", "Consultar registros incompletos", "Se señalan según la regla documentada (2/5 en grupo C)"),
    "test_cp11_": ("CP-11", "DSS · Modelo", "Calcular la priorización en un escenario conocido", "Ranking B > C > A y contribuciones iguales al cálculo manual"),
    "test_cp12_": ("CP-12", "DSS · Pesos", "Modificar pesos manteniendo suma 100 %", "Crea versión nueva; rechaza suma inválida"),
    "test_cp13_": ("CP-13", "DSS · Capacidad", "Comparar dos capacidades de verificación", "5 h → plan B, A; 2 h → plan C; sin exceder capacidad"),
    "test_cp14_": ("CP-14", "DSS · Gobernanza", "Guardar decisión con rol no autorizado", "HTTP 403 para directivo, técnico y productor; 3 registros denegados"),
    "test_cp15_": ("CP-15", "DSS · Ética", "Guardar decisión con datos insuficientes", "Exige confirmar verificación; no infiere vacunación ni diagnóstico"),
}


class Recolector:
    def __init__(self):
        self.resultados: dict[str, dict] = {}

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
            nombre = report.nodeid.split("::")[-1]
            self.resultados[nombre] = {
                "archivo": report.nodeid.split("::")[0],
                "resultado": "APROBADO" if report.passed else "FALLIDO",
                "duracion_s": round(report.duration, 3),
                "error": None if report.passed else str(report.longrepr)[-600:],
            }


def desglose_dss() -> list[dict]:
    """Recalcula el escenario de control documentado en tests/conftest.py."""
    entradas = [motor.EntradaGrupo("A", 10, 2, 8, 0), motor.EntradaGrupo("B", 10, 6, 6, 2),
                motor.EntradaGrupo("C", 5, 0, 5, 3)]
    pesos = {"B": 0.5, "Q": 0.3, "V": 0.2}
    filas = {}
    for cap in (5, 2):
        alts, res = motor.calcular(entradas, pesos, cap, 0.5)
        for a in alts:
            f = filas.setdefault(a.grupo, {"grupo": a.grupo, "B": a.b, "Q": a.q, "V": a.v, "P": a.puntaje,
                                           "contribuciones": a.contribuciones, "esfuerzo_h": a.esfuerzo_horas,
                                           "posicion": a.posicion})
            f[f"plan_{cap}h"] = a.en_plan
    return sorted(filas.values(), key=lambda f: f["posicion"] or 9)


def main() -> int:
    rec = Recolector()
    codigo = pytest.main(["-q", "-p", "no:cacheprovider", str(BACKEND / "tests")], plugins=[rec])
    ahora = datetime.now().strftime("%Y-%m-%d %H:%M")
    casos = []
    for prefijo, (cp, modulo, escenario, esperado) in CASOS.items():
        nombre, r = next(((n, r) for n, r in rec.resultados.items() if n.startswith(prefijo)), (None, None))
        casos.append({"codigo": cp, "modulo": modulo, "escenario": escenario, "esperado": esperado,
                      "prueba": nombre, "resultado": r["resultado"] if r else "NO EJECUTADO",
                      "duracion_s": r["duracion_s"] if r else None})
    aprobados_cp = sum(c["resultado"] == "APROBADO" for c in casos)
    total = len(rec.resultados)
    aprobados = sum(r["resultado"] == "APROBADO" for r in rec.resultados.values())
    dss = desglose_dss()

    datos = {"generado": ahora, "python": platform.python_version(), "casos_anexo_a": casos,
             "resumen": {"cp_aprobados": aprobados_cp, "cp_total": len(casos), "pruebas_aprobadas": aprobados,
                         "pruebas_total": total},
             "todas_las_pruebas": rec.resultados, "dss_control": dss}
    docs = RAIZ / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "evidencia_pruebas.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")

    si = lambda v: "Sí" if v else "No"  # noqa: E731
    md = [
        "# Evidencia de pruebas – SIGPA (Anexo A: CP-01 a CP-15)", "",
        f"- **Fecha de ejecución:** {ahora}",
        f"- **Entorno:** Python {platform.python_version()} · {platform.system()} · PostgreSQL (base de pruebas)",
        "- **Datos:** dataset de control sintético con resultados calculados a mano (`backend/tests/conftest.py`).",
        f"- **Resultado:** **{aprobados_cp}/{len(casos)} casos del Anexo A aprobados** · "
        f"{aprobados}/{total} pruebas automatizadas aprobadas en total.", "",
        "## 1. Casos de prueba del Anexo A", "",
        "| Código | Módulo | Escenario | Resultado esperado | Resultado | Prueba automatizada |",
        "|---|---|---|---|:---:|---|",
    ]
    md += [f"| **{c['codigo']}** | {c['modulo']} | {c['escenario']} | {c['esperado']} | **{c['resultado']}** | "
           f"`{c['prueba']}` |" for c in casos]
    md += ["", "## 2. Verificación del DSS con cálculo manual (P = 0,5·B + 0,3·Q + 0,2·V)", "",
           "Escenario de control: 0,5 h por pendiente; capacidades de 5 h y 2 h.", "",
           "| # | Grupo | B | Q | V | Aporte B | Aporte Q | Aporte V | P | Esfuerzo | Plan 5 h | Plan 2 h |",
           "|:-:|:-:|--:|--:|--:|--:|--:|--:|--:|--:|:-:|:-:|"]
    for f in dss:
        c = f["contribuciones"]
        md.append(f"| {f['posicion']} | {f['grupo']} | {f['B']} | {f['Q']} | {f['V']} | {c['B']} | {c['Q']} | {c['V']} | "
                  f"**{f['P']}** | {f['esfuerzo_h']} h | {si(f['plan_5h'])} | {si(f['plan_2h'])} |")
    md += ["", "## 3. Todas las pruebas automatizadas", "", "| Prueba | Archivo | Resultado | Tiempo (s) |",
           "|---|---|:---:|--:|"]
    md += [f"| `{n}` | {r['archivo']} | {r['resultado']} | {r['duracion_s']} |" for n, r in rec.resultados.items()]
    md += ["", "> Los indicadores y simulaciones son de apoyo administrativo con datos sintéticos; "
               "no constituyen diagnóstico veterinario."]
    (docs / "evidencia_pruebas.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nEvidencia generada en {docs / 'evidencia_pruebas.md'} ({aprobados_cp}/{len(casos)} CP aprobados)")
    return int(codigo)


if __name__ == "__main__":
    sys.exit(main())
