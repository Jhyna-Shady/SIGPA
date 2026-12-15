# Evidencia de pruebas – SIGPA (Anexo A: CP-01 a CP-15)

- **Fecha de ejecución:** 2026-12-15 17:21
- **Entorno:** Python 3.13.18 · Linux · PostgreSQL (base de pruebas)
- **Datos:** dataset de control sintético con resultados calculados a mano (`backend/tests/conftest.py`).
- **Resultado:** **15/15 casos del Anexo A aprobados** · 34/34 pruebas automatizadas aprobadas en total.

## 1. Casos de prueba del Anexo A

| Código | Módulo | Escenario | Resultado esperado | Resultado | Prueba automatizada |
|---|---|---|---|:---:|---|
| **CP-01** | TPS · Alpacas | Registrar una alpaca con código único y campos válidos | Guarda y recupera la ficha | **APROBADO** | `test_cp01_registrar_alpaca_y_recuperar_ficha` |
| **CP-02** | TPS · Alpacas | Crear otra alpaca con el mismo código | Rechazo explícito por duplicidad (HTTP 409) | **APROBADO** | `test_cp02_rechaza_codigo_duplicado` |
| **CP-03** | TPS · Sanidad | Registrar vacunación para un código inexistente | Rechazo por integridad referencial (HTTP 422) | **APROBADO** | `test_cp03_vacunacion_codigo_inexistente` |
| **CP-04** | TPS · Producción | Registrar esquila con cantidad negativa | Mensaje de validación y no persistencia | **APROBADO** | `test_cp04_esquila_cantidad_negativa` |
| **CP-05** | TPS · Historial | Consultar historial con eventos de varios módulos | Visualización cronológica correcta | **APROBADO** | `test_cp05_historial_cronologico_multimodulo` |
| **CP-06** | MIS · Robustez | Consultar KPI con denominador cero | «No calculable», nunca 0 % | **APROBADO** | `test_cp06_kpi_denominador_cero_no_calculable` |
| **CP-07** | MIS · KPI | Comparar KPI con cálculo manual en datos de control | Cobertura 17/25 = 68 %; fibra 2,5 kg; natalidad 4/18 | **APROBADO** | `test_cp07_kpis_coinciden_con_calculo_manual` |
| **CP-08** | Seguridad | Modificar un evento técnico desde rol no autorizado | HTTP 403 y registro «denegado» en auditoría | **APROBADO** | `test_cp08_rol_no_autorizado_no_modifica_evento_tecnico` |
| **CP-09** | MIS · Filtros | Filtrar el tablero por periodo | Recalcula y muestra el rango usado | **APROBADO** | `test_cp09_filtrar_tablero_por_periodo` |
| **CP-10** | MIS · Calidad | Consultar registros incompletos | Se señalan según la regla documentada (2/5 en grupo C) | **APROBADO** | `test_cp10_registros_incompletos_se_senalan` |
| **CP-11** | DSS · Modelo | Calcular la priorización en un escenario conocido | Ranking B > C > A y contribuciones iguales al cálculo manual | **APROBADO** | `test_cp11_priorizacion_coincide_con_calculo_manual` |
| **CP-12** | DSS · Pesos | Modificar pesos manteniendo suma 100 % | Crea versión nueva; rechaza suma inválida | **APROBADO** | `test_cp12_modificar_pesos_versiona_y_rechaza_suma_invalida` |
| **CP-13** | DSS · Capacidad | Comparar dos capacidades de verificación | 5 h → plan B, A; 2 h → plan C; sin exceder capacidad | **APROBADO** | `test_cp13_dos_capacidades_respetan_restriccion` |
| **CP-14** | DSS · Gobernanza | Guardar decisión con rol no autorizado | HTTP 403 para directivo, técnico y productor; 3 registros denegados | **APROBADO** | `test_cp14_decision_con_rol_no_autorizado` |
| **CP-15** | DSS · Ética | Guardar decisión con datos insuficientes | Exige confirmar verificación; no infiere vacunación ni diagnóstico | **APROBADO** | `test_cp15_decision_con_datos_insuficientes_exige_verificacion` |

## 2. Verificación del DSS con cálculo manual (P = 0,5·B + 0,3·Q + 0,2·V)

Escenario de control: 0,5 h por pendiente; capacidades de 5 h y 2 h.

| # | Grupo | B | Q | V | Aporte B | Aporte Q | Aporte V | P | Esfuerzo | Plan 5 h | Plan 2 h |
|:-:|:-:|--:|--:|--:|--:|--:|--:|--:|--:|:-:|:-:|
| 1 | B | 0.6 | 0.3333 | 1.0 | 0.3 | 0.1 | 0.2 | **0.6** | 4.0 h | Sí | No |
| 2 | C | 0.0 | 0.6 | 0.375 | 0.0 | 0.18 | 0.075 | **0.255** | 1.5 h | No | Sí |
| 3 | A | 0.2 | 0.0 | 0.25 | 0.1 | 0.0 | 0.05 | **0.15** | 1.0 h | Sí | No |

## 3. Todas las pruebas automatizadas

| Prueba | Archivo | Resultado | Tiempo (s) |
|---|---|:---:|--:|
| `test_cp01_registrar_alpaca_y_recuperar_ficha` | tests/test_casos_prueba.py | APROBADO | 0.142 |
| `test_cp02_rechaza_codigo_duplicado` | tests/test_casos_prueba.py | APROBADO | 0.113 |
| `test_cp03_vacunacion_codigo_inexistente` | tests/test_casos_prueba.py | APROBADO | 0.121 |
| `test_cp04_esquila_cantidad_negativa` | tests/test_casos_prueba.py | APROBADO | 0.105 |
| `test_cp05_historial_cronologico_multimodulo` | tests/test_casos_prueba.py | APROBADO | 0.108 |
| `test_cp06_kpi_denominador_cero_no_calculable` | tests/test_casos_prueba.py | APROBADO | 0.114 |
| `test_cp07_kpis_coinciden_con_calculo_manual` | tests/test_casos_prueba.py | APROBADO | 0.158 |
| `test_cp08_rol_no_autorizado_no_modifica_evento_tecnico` | tests/test_casos_prueba.py | APROBADO | 0.362 |
| `test_cp09_filtrar_tablero_por_periodo` | tests/test_casos_prueba.py | APROBADO | 0.124 |
| `test_cp10_registros_incompletos_se_senalan` | tests/test_casos_prueba.py | APROBADO | 0.112 |
| `test_cp11_priorizacion_coincide_con_calculo_manual` | tests/test_casos_prueba.py | APROBADO | 0.141 |
| `test_cp12_modificar_pesos_versiona_y_rechaza_suma_invalida` | tests/test_casos_prueba.py | APROBADO | 0.144 |
| `test_cp13_dos_capacidades_respetan_restriccion` | tests/test_casos_prueba.py | APROBADO | 0.173 |
| `test_cp14_decision_con_rol_no_autorizado` | tests/test_casos_prueba.py | APROBADO | 0.512 |
| `test_cp15_decision_con_datos_insuficientes_exige_verificacion` | tests/test_casos_prueba.py | APROBADO | 0.169 |
| `test_decision_guardada_con_usuario_fecha_y_version` | tests/test_casos_prueba.py | APROBADO | 0.252 |
| `test_decision_que_excede_capacidad_rechazada` | tests/test_casos_prueba.py | APROBADO | 0.134 |
| `test_sensibilidad_detecta_cambio_de_ranking` | tests/test_casos_prueba.py | APROBADO | 0.137 |
| `test_motor_empates_y_sin_pendientes` | tests/test_casos_prueba.py | APROBADO | 0.0 |
| `test_productor_solo_ve_su_hato` | tests/test_casos_prueba.py | APROBADO | 0.217 |
| `test_productor_no_registra_vacunacion_pero_si_incidencia` | tests/test_casos_prueba.py | APROBADO | 0.122 |
| `test_directivo_sin_edicion_operativa` | tests/test_casos_prueba.py | APROBADO | 0.101 |
| `test_reglas_reproductivas` | tests/test_casos_prueba.py | APROBADO | 0.288 |
| `test_esquila_convierte_unidades_y_detecta_duplicado` | tests/test_casos_prueba.py | APROBADO | 0.182 |
| `test_cambio_de_codigo_controlado` | tests/test_casos_prueba.py | APROBADO | 0.222 |
| `test_login_incorrecto_y_contrasena_con_hash` | tests/test_casos_prueba.py | APROBADO | 0.097 |
| `test_respaldo_excluye_hashes` | tests/test_casos_prueba.py | APROBADO | 0.225 |
| `test_cola_de_pendientes_y_completar_sin_sobrescribir` | tests/test_mejoras.py | APROBADO | 0.253 |
| `test_productor_no_completa_registros` | tests/test_mejoras.py | APROBADO | 0.092 |
| `test_mensajes_de_validacion_en_espanol` | tests/test_mejoras.py | APROBADO | 0.096 |
| `test_inicio_adaptado_al_rol` | tests/test_mejoras.py | APROBADO | 0.471 |
| `test_evolucion_mensual` | tests/test_mejoras.py | APROBADO | 0.118 |
| `test_reiniciar_demo_exige_confirmacion_y_rol` | tests/test_mejoras.py | APROBADO | 2.537 |
| `test_salud` | tests/test_mejoras.py | APROBADO | 0.003 |

> Los indicadores y simulaciones son de apoyo administrativo con datos sintéticos; no constituyen diagnóstico veterinario.
