# SIGPA – Sistema de Información para la Gestión Productiva, Sanitaria y Reproductiva de Alpacas

Prototipo académico (Tópicos en Sistemas de Información I – UNA Puno) para la **Asociación Alpaquera Simulada de Puno (AASP)**, una organización ficticia. Todos los datos son sintéticos. El sistema **no realiza diagnósticos veterinarios** ni representa una asociación real.

Integra tres niveles:

| Nivel | Componente | En SIGPA |
|---|---|---|
| Operativo | **TPS** | Alpacas, sanidad, reproducción (empadres y nacimientos) y producción (esquila), con validaciones, permisos y auditoría |
| Táctico | **MIS** | 4 KPI con fórmula, universo, filtros y advertencias, comparación por grupo y tendencias anuales |
| Decisión | **DSS** | Modelo multicriterio (B, Q, V) con pesos versionados, escenarios de capacidad, análisis de sensibilidad y registro de la decisión humana |

## Tecnologías

- **Backend:** Python 3.11+ · FastAPI · SQLAlchemy 2 · PostgreSQL 16 · JWT + bcrypt
- **Frontend:** React 19 · TypeScript · Vite · React Router (gráficos SVG propios, sin librerías externas)
- **Pruebas:** Pytest (27 pruebas, que incluyen los casos CP-01 a CP-15 del plan)

## Estructura

```
sigpa/
├── backend/
│   ├── app/
│   │   ├── models.py          # Modelo relacional (13 tablas)
│   │   ├── schemas.py         # Validación de entrada/salida
│   │   ├── security.py        # Autenticación, matriz rol–operación, auditoría
│   │   ├── services/kpi.py    # Cálculo de indicadores MIS
│   │   ├── services/dss.py    # Motor multicriterio del DSS
│   │   └── routers/           # API REST: auth, alpacas, eventos, reportes, dss, admin
│   ├── scripts/generar_datos.py   # Dataset sintético reproducible (semilla fija)
│   ├── scripts/exportar_ddl.py    # Exporta el esquema SQL
│   └── tests/                     # Dataset de control + casos de prueba
├── frontend/src/                  # Interfaz web (páginas por módulo)
├── datos/                         # Dataset sintético exportado en CSV (para Excel)
├── docs/esquema.sql               # DDL PostgreSQL (insumo para el DER)
├── Dockerfile, docker-compose.yml # Despliegue completo con un comando
├── reset_demo.bat / reset_demo.sh # Regenerar datos de demostración
└── .vscode/tasks.json             # Tareas «SIGPA: iniciar todo», pruebas, evidencia
```

## Instalación y ejecución

### Opción A · Todo con Docker (un solo comando)

Requiere Docker Desktop. Levanta PostgreSQL, compila la interfaz, carga los datos de demostración (solo la primera vez) y sirve todo en un único puerto:

```bash
docker compose up --build
```

Abrir http://localhost:8000. El PostgreSQL del contenedor se publica en el puerto **5433** para no chocar con un PostgreSQL instalado en la computadora.

### Opción B · Visual Studio Code (sin Docker)

1. Crear en PostgreSQL local el usuario `sigpa` (clave `sigpa`) y las bases `sigpa` y `sigpa_test` (`docs/crear_bd_pruebas.sql`).
2. Copiar `.env.example` a `.env` si se necesita otra conexión (`SIGPA_DATABASE_URL`).
3. Preparar el backend una sola vez:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.generar_datos --reset --csv ../datos
```

4. Preparar el frontend una sola vez: `cd frontend` y `npm install`.
5. En VS Code: **Terminal → Ejecutar tarea… → «SIGPA: iniciar todo»** (abre backend y frontend a la vez). También hay tareas para reiniciar datos, correr pruebas y generar evidencia.

Manualmente: `uvicorn app.main:app --reload --port 8000` (en `backend`) y `npm run dev` (en `frontend`). Abrir http://localhost:5173. La API documentada está en http://localhost:8000/docs.

### Reiniciar los datos de demostración

- Desde la interfaz: entrar como `sistemas` → Administración → **Respaldo y demo → Reiniciar datos de demostración** (pide escribir REINICIAR).
- Desde la terminal: `reset_demo.bat` (Windows) o `./reset_demo.sh`.

### Cuentas de demostración

Contraseña de todas: **`Sigpa2026!`**. En la pantalla de ingreso hay botones para entrar con un clic con cada perfil.

| Usuario | Rol | Puede |
|---|---|---|
| `admin` | Administrador | Ver todo el hato, reportes, ejecutar el DSS, configurar pesos, registrar decisiones, cambiar códigos |
| `tecnico1`, `tecnico2` | Técnico veterinario | Registrar, anular y **completar** eventos sanitarios (cola «Por completar»), reproducción, esquila; ver reportes |
| `directivo` | Directivo | Ver reportes y resultados del DSS (sin edición operativa) |
| `sistemas` | Responsable del sistema | Gestionar cuentas, ver auditoría, generar respaldos, reiniciar la demo |
| `productor01` … `productor24` | Productor | Solo su hato: registrar alpacas, incidencias, reproducción y esquilas |

## Pruebas

```bash
cd backend
pytest -v
```

Para generar la evidencia del Anexo A (tabla CP-01…CP-15 con resultado esperado/obtenido): `python -m scripts.generar_evidencia` → `docs/evidencia_pruebas.md` y `.json`.

Las pruebas usan la base `sigpa_test` (variable `SIGPA_TEST_DATABASE_URL`) y un **dataset de control** con resultados calculados a mano (ver `tests/conftest.py`).

| Caso del plan | Prueba |
|---|---|
| CP-01 Registrar alpaca válida | `test_cp01_registrar_alpaca_y_recuperar_ficha` |
| CP-02 Código duplicado | `test_cp02_rechaza_codigo_duplicado` |
| CP-03 Vacunación de código inexistente | `test_cp03_vacunacion_codigo_inexistente` |
| CP-04 Esquila con cantidad negativa | `test_cp04_esquila_cantidad_negativa` |
| CP-05 Historial multimódulo cronológico | `test_cp05_historial_cronologico_multimodulo` |
| CP-06 KPI con denominador cero | `test_cp06_kpi_denominador_cero_no_calculable` |
| CP-07 KPI frente a cálculo manual | `test_cp07_kpis_coinciden_con_calculo_manual` |
| CP-08 Rol no autorizado modifica evento técnico | `test_cp08_rol_no_autorizado_no_modifica_evento_tecnico` |
| CP-09 Filtro por periodo | `test_cp09_filtrar_tablero_por_periodo` |
| CP-10 Registros incompletos | `test_cp10_registros_incompletos_se_senalan` |
| CP-11 Priorización DSS frente a cálculo manual | `test_cp11_priorizacion_coincide_con_calculo_manual` |
| CP-12 Pesos versionados y suma inválida | `test_cp12_modificar_pesos_versiona_y_rechaza_suma_invalida` |
| CP-13 Dos capacidades de revisión | `test_cp13_dos_capacidades_respetan_restriccion` |
| CP-14 Decisión con rol no autorizado | `test_cp14_decision_con_rol_no_autorizado` |
| CP-15 Decisión con datos insuficientes | `test_cp15_decision_con_datos_insuficientes_exige_verificacion` |

Pruebas complementarias: empates del motor, sensibilidad, capacidad excedida, ámbito del productor, reglas reproductivas (300–380 días), conversión de unidades, cambio de código controlado, hash de contraseñas y respaldo.

## Diseño de la interfaz

Barra lateral oscura con íconos y el nivel de cada módulo (Nivel 1 · TPS, Nivel 2 · MIS, Nivel 3 · DSS), acento esmeralda, tipografía Inter y tarjetas redondeadas. La pantalla de **Inicio** muestra:

- **Indicadores clave (KPI)** del 1 de enero a hoy, con medidor, fracción numerador/denominador, variación frente al mismo periodo del año anterior y qué significa cada uno (roles con acceso a reportes).
- Avisos en lenguaje sencillo cuando un KPI no es calculable o la calidad del registro baja del 90 %.
- **Puntos clave del sistema**: arquitectura TPS → MIS → DSS, fórmula del DSS, registros inmutables, acceso por rol y alcance académico.

## Facilidad de uso por rol

| Rol | Qué encuentra al entrar | Ayudas |
|---|---|---|
| Productor | «Mi hato», empadres sin diagnóstico, accesos a reportar incidencia, parto o esquila | Formulario de incidencia simplificado; solo ve sus alpacas |
| Técnico | Contador de **registros por completar** y accesos de registro | Cola por grupo con botón «Completar» (exige sustento, nunca sobrescribe); el formulario conserva vacuna, dosis, lote y responsable para registrar campañas seguidas y avisa si el registro quedará incompleto |
| Administrador | Indicadores, priorización y última decisión | Explicación en lenguaje sencillo del modelo DSS (B, Q, V, capacidad, sensibilidad) |
| Directivo | Indicadores y decisiones tomadas | Solo consulta |
| Responsable del sistema | Cuentas activas y accesos denegados en 24 h | Restablecer contraseñas y reiniciar la demo con confirmación escrita |

En todos los formularios el código de alpaca se busca **mientras se escribe** (muestra sexo, raza y grupo, y filtra hembras/machos donde corresponde). Los errores de validación llegan en español («Cantidad: debe ser mayor que 0.»). Las anulaciones se hacen en una ventana que pide el motivo. En celular, el menú se abre con el botón «Menú». Reportes incluye la **actividad de registro por mes** de cada módulo, con vista de tabla.

## Modelo DSS

**Decisión:** ¿qué grupos (A, B, C) conviene revisar primero para verificar la documentación sanitaria pendiente con una capacidad de horas dada?

| Criterio | Definición (escala 0–1) |
|---|---|
| **B** | alpacas elegibles sin registro válido de la vacuna / alpacas elegibles |
| **Q** | registros sanitarios incompletos / registros evaluados en el periodo |
| **V** | pendientes del grupo / máximo de pendientes entre grupos (pendientes = sin registro + incompletos) |

**P = wB·B + wQ·Q + wV·V**, con pesos que suman 100 %. Los pesos iniciales son 50 / 30 / 20 y cada cambio crea una versión nueva.

Reglas documentadas:

- Un grupo sin alpacas elegibles queda en **«datos insuficientes»**: no recibe puntaje y requiere verificación.
- Sin registros evaluados, Q = 0, con advertencia.
- Los empates se resuelven por mayor número de pendientes y luego por orden alfabético.
- **Esfuerzo** = pendientes × horas por pendiente (0,15 h por defecto), o las horas fijadas para el grupo.
- **Plan:** se recorre el ranking y se incluye cada grupo que cabe en la capacidad restante. Es una solución factible, no un óptimo global.
- La **sensibilidad** varía cada peso ±10, 20 o 30 puntos porcentuales sobre el mismo corte de datos y avisa si cambia el ranking.
- Para guardar una **decisión** se exige rol de administrador, una justificación y que las horas no excedan la capacidad. Con datos insuficientes, además, se exige confirmar que la información será verificada.

## Indicadores MIS

| KPI | Fórmula |
|---|---|
| Cobertura de vacunación (%) | alpacas elegibles con registro válido de la vacuna en el periodo / alpacas elegibles |
| Natalidad (%) | nacimientos vivos del periodo / hembras de 24 meses o más activas al inicio |
| Fibra promedio (kg/alpaca) | kg en esquilas válidas / alpacas distintas esquiladas |
| Conformidad de registros (%) | registros sanitarios que cumplen las reglas / registros evaluados |

Si el denominador es 0, el indicador se muestra como **«No calculable / datos insuficientes»**, nunca como 0 %.

## Limitaciones

- Los datos, los parámetros de elegibilidad, los pesos y las horas son **supuestos del caso simulado**.
- No se ha validado con productores ni veterinarios reales; no hay modo sin conexión, RFID ni predicción.
- El plan del DSS es voraz (factible, no óptimo). La autenticación usa JWT sin renovación de token.
