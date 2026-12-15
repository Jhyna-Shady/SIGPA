"""Traducción de errores de validación (Pydantic) a mensajes comprensibles en español."""

NOMBRES = {
    "alpaca_codigo": "Código de alpaca", "codigo": "Código", "nuevo_codigo": "Nuevo código",
    "hembra_codigo": "Hembra", "macho_codigo": "Macho", "madre_codigo": "Madre", "padre_codigo": "Padre",
    "codigo_cria": "Código de la cría", "sexo": "Sexo", "sexo_cria": "Sexo de la cría", "raza": "Raza",
    "fecha_nacimiento": "Fecha de nacimiento", "fecha_evento": "Fecha del evento", "fecha_empadre": "Fecha de empadre",
    "fecha_esquila": "Fecha de esquila", "fecha_diagnostico": "Fecha de diagnóstico", "fecha_baja": "Fecha de baja",
    "fecha_corte": "Fecha de corte", "periodo_inicio": "Inicio del periodo", "periodo_fin": "Fin del periodo",
    "inicio": "Desde", "fin": "Hasta", "peso_kg": "Peso", "cantidad": "Cantidad", "unidad": "Unidad",
    "grupo": "Grupo", "productor_id": "Productor", "tipo": "Tipo", "producto": "Producto", "dosis": "Dosis",
    "lote": "Lote", "responsable": "Responsable", "motivo": "Motivo", "justificacion": "Justificación",
    "grupos": "Grupos", "capacidad_horas": "Capacidad (horas)", "horas_por_pendiente": "Horas por pendiente",
    "peso_b": "Peso B", "peso_q": "Peso Q", "peso_v": "Peso V", "username": "Usuario", "password": "Contraseña",
    "nombre": "Nombre", "rol": "Rol", "edad_min_meses": "Edad mínima", "vacuna": "Vacuna", "sustento": "Sustento",
    "confirmar": "Confirmación",
}


def _mensaje(e: dict) -> str:
    t, ctx = e.get("type", ""), e.get("ctx") or {}
    if t == "missing":
        return "es obligatorio"
    if t == "greater_than":
        return f"debe ser mayor que {ctx.get('gt')}"
    if t == "greater_than_equal":
        return f"debe ser mayor o igual que {ctx.get('ge')}"
    if t == "less_than":
        return f"debe ser menor que {ctx.get('lt')}"
    if t == "less_than_equal":
        return f"debe ser menor o igual que {ctx.get('le')}"
    if t == "string_too_short":
        return f"debe tener al menos {ctx.get('min_length')} caracteres"
    if t == "string_too_long":
        return f"debe tener como máximo {ctx.get('max_length')} caracteres"
    if t == "string_pattern_mismatch":
        return "tiene un formato no válido (use letras mayúsculas, números y guiones)"
    if t == "literal_error":
        return f"debe ser uno de: {ctx.get('expected', '').replace(' or ', ', ')}"
    if t.startswith("date") or t.startswith("datetime"):
        return "no es una fecha válida"
    if t in ("float_parsing", "int_parsing", "float_type", "int_type", "int_from_float"):
        return "debe ser un número"
    if t == "too_short":
        return "debe tener al menos un elemento"
    if t == "bool_parsing":
        return "debe ser sí o no"
    return e.get("msg", "valor no válido")


def traducir_errores(errores: list[dict]) -> str:
    partes = []
    for e in errores:
        loc = [str(x) for x in e.get("loc", []) if x not in ("body", "query", "path")]
        campo = NOMBRES.get(loc[-1], loc[-1].replace("_", " ").capitalize()) if loc else "Dato"
        partes.append(f"{campo}: {_mensaje(e)}.")
    return " ".join(partes) or "Datos no válidos."
