"""Esquemas de entrada/salida (validación en servidor)."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Grupo = Literal["A", "B", "C"]


class Orm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ------------------------------------------------------------------ usuarios
class UsuarioOut(Orm):
    id: int
    username: str
    nombre: str
    rol: str
    activo: bool
    productor_id: int | None


class UsuarioMe(UsuarioOut):
    permisos: list[str]


class UsuarioCrear(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-z0-9_.]+$")
    nombre: str = Field(min_length=3, max_length=120)
    rol: Literal["productor", "tecnico", "administrador", "directivo", "sistemas"]
    password: str = Field(min_length=8, max_length=72)
    productor_id: int | None = None


class UsuarioActualizar(BaseModel):
    activo: bool | None = None
    rol: Literal["productor", "tecnico", "administrador", "directivo", "sistemas"] | None = None
    password: str | None = Field(default=None, min_length=8, max_length=72)


class ReinicioDemo(BaseModel):
    confirmar: Literal["REINICIAR"] = Field(description="Escriba REINICIAR para confirmar")
    semilla: int = Field(default=2026, ge=1, le=999999)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioMe


class ProductorOut(Orm):
    id: int
    codigo: str
    nombre: str
    grupo: str


# ------------------------------------------------------------------ alpacas
class AlpacaBase(BaseModel):
    sexo: Literal["M", "H"]
    raza: Literal["Huacaya", "Suri"]
    color: str | None = Field(default=None, max_length=30)
    fecha_nacimiento: date
    fecha_estimada: bool = False
    peso_kg: float | None = Field(default=None, gt=0, le=120)
    grupo: Grupo
    productor_id: int
    madre_id: int | None = None
    padre_id: int | None = None


class AlpacaCrear(AlpacaBase):
    codigo: str = Field(min_length=3, max_length=20, pattern=r"^[A-Z0-9-]+$")

    @field_validator("codigo", mode="before")
    @classmethod
    def normalizar(cls, v: str) -> str:
        return v.strip().upper() if isinstance(v, str) else v


class AlpacaActualizar(BaseModel):
    color: str | None = Field(default=None, max_length=30)
    peso_kg: float | None = Field(default=None, gt=0, le=120)
    grupo: Grupo | None = None


class CambioCodigo(BaseModel):
    nuevo_codigo: str = Field(min_length=3, max_length=20, pattern=r"^[A-Z0-9-]+$")
    motivo: str = Field(min_length=10, max_length=200)

    @field_validator("nuevo_codigo", mode="before")
    @classmethod
    def normalizar(cls, v: str) -> str:
        return v.strip().upper() if isinstance(v, str) else v


class Baja(BaseModel):
    fecha_baja: date
    motivo: str = Field(min_length=3, max_length=200)


class AlpacaOut(Orm):
    id: int
    codigo: str
    sexo: str
    raza: str
    color: str | None
    fecha_nacimiento: date
    fecha_estimada: bool
    peso_kg: float | None
    grupo: str
    productor_id: int
    madre_id: int | None
    padre_id: int | None
    estado: str
    fecha_baja: date | None
    motivo_baja: str | None


class AlpacaDetalle(AlpacaOut):
    productor_nombre: str
    madre_codigo: str | None
    padre_codigo: str | None
    edad_meses: int


class Pagina(BaseModel):
    total: int
    items: list[AlpacaOut]


# ------------------------------------------------------------------ sanidad
class SanitarioCrear(BaseModel):
    alpaca_codigo: str
    tipo: Literal["vacunacion", "desparasitacion", "tratamiento", "diagnostico", "incidencia"]
    producto: str | None = Field(default=None, max_length=80)
    dosis: str | None = Field(default=None, max_length=40)
    lote: str | None = Field(default=None, max_length=40)
    responsable: str | None = Field(default=None, max_length=120)
    descripcion: str | None = Field(default=None, max_length=2000)
    fecha_evento: date


class CompletarSanitario(BaseModel):
    """Solo rellena campos vacíos; nunca sobrescribe un dato ya registrado."""
    producto: str | None = Field(default=None, min_length=1, max_length=80)
    dosis: str | None = Field(default=None, min_length=1, max_length=40)
    lote: str | None = Field(default=None, min_length=1, max_length=40)
    responsable: str | None = Field(default=None, min_length=1, max_length=120)
    sustento: str = Field(min_length=5, max_length=200, description="Documento o motivo que respalda el dato")


class Anulacion(BaseModel):
    motivo: str = Field(min_length=5, max_length=200)


class SanitarioOut(Orm):
    id: int
    alpaca_id: int
    alpaca_codigo: str
    alpaca_grupo: str
    incompleto: bool
    campos_faltantes: list[str]
    tipo: str
    producto: str | None
    dosis: str | None
    lote: str | None
    responsable: str | None
    descripcion: str | None
    fecha_evento: date
    registrado_por: int | None
    fecha_registro: datetime
    anulado: bool
    motivo_anulacion: str | None


# ------------------------------------------------------------------ reproducción
class EmpadreCrear(BaseModel):
    hembra_codigo: str
    macho_codigo: str
    fecha_empadre: date
    diagnostico_prenez: Literal["positivo", "negativo"] | None = None
    fecha_diagnostico: date | None = None


class DiagnosticoPrenez(BaseModel):
    diagnostico_prenez: Literal["positivo", "negativo"]
    fecha_diagnostico: date


class EmpadreOut(Orm):
    id: int
    hembra_id: int
    macho_id: int
    hembra_codigo: str
    macho_codigo: str
    fecha_empadre: date
    diagnostico_prenez: str | None
    fecha_diagnostico: date | None
    anulado: bool


class NacimientoCrear(BaseModel):
    madre_codigo: str
    padre_codigo: str | None = None
    empadre_id: int | None = None
    fecha_nacimiento: date
    vivo: bool
    sexo_cria: Literal["M", "H"] | None = None
    codigo_cria: str | None = Field(default=None, max_length=20, pattern=r"^[A-Z0-9-]+$")
    raza_cria: Literal["Huacaya", "Suri"] | None = None


class NacimientoOut(Orm):
    id: int
    madre_id: int
    padre_id: int | None
    empadre_id: int | None
    fecha_nacimiento: date
    vivo: bool
    sexo_cria: str | None
    cria_id: int | None
    madre_codigo: str
    padre_codigo: str | None
    cria_codigo: str | None
    anulado: bool


# ------------------------------------------------------------------ producción
class EsquilaCrear(BaseModel):
    alpaca_codigo: str
    fecha_esquila: date
    cantidad: float = Field(gt=0, description="Cantidad de fibra (debe ser positiva)")
    unidad: Literal["kg", "g", "lb"] = "kg"
    tipo_fibra: Literal["bruta", "limpia"] = "bruta"
    observacion: str | None = Field(default=None, max_length=200)


class EsquilaOut(Orm):
    id: int
    alpaca_id: int
    alpaca_codigo: str
    fecha_esquila: date
    peso_vellon_kg: float
    tipo_fibra: str
    observacion: str | None
    anulado: bool


# ------------------------------------------------------------------ DSS
class ConfiguracionCrear(BaseModel):
    peso_b: float = Field(ge=0, le=1)
    peso_q: float = Field(ge=0, le=1)
    peso_v: float = Field(ge=0, le=1)
    nota: str | None = Field(default=None, max_length=200)


class ConfiguracionOut(Orm):
    id: int
    version: int
    peso_b: float
    peso_q: float
    peso_v: float
    activa: bool
    nota: str | None
    creado_en: datetime


class EscenarioCrear(BaseModel):
    nombre: str = Field(min_length=3, max_length=120)
    fecha_corte: date
    periodo_inicio: date
    periodo_fin: date
    vacuna: str = Field(min_length=2, max_length=80)
    edad_min_meses: int = Field(default=6, ge=0, le=240)
    capacidad_horas: float = Field(gt=0, le=1000)
    horas_por_pendiente: float = Field(default=0.15, gt=0, le=24)
    horas_por_grupo: dict[Grupo, float] | None = None
    configuracion_id: int | None = None


class AlternativaOut(Orm):
    grupo: str
    elegibles: int
    sin_registro: int
    registros_evaluados: int
    registros_incompletos: int
    pendientes: int
    b: float | None
    q: float | None
    v: float | None
    puntaje: float | None
    contribuciones: dict | None
    esfuerzo_horas: float
    posicion: int | None
    en_plan: bool
    estado: str
    advertencias: list | None


class EscenarioOut(Orm):
    id: int
    nombre: str
    fecha_corte: date
    periodo_inicio: date
    periodo_fin: date
    vacuna: str
    edad_min_meses: int
    capacidad_horas: float
    horas_por_pendiente: float
    horas_por_grupo: dict | None
    configuracion_id: int
    pesos: dict
    resumen: dict | None
    creado_en: datetime
    alternativas: list[AlternativaOut]


class Sensibilidad(BaseModel):
    pesos: list[ConfiguracionCrear] | None = None
    delta: float = Field(default=0.2, gt=0, lt=1)


class DecisionCrear(BaseModel):
    escenario_id: int
    grupos: list[Grupo] = Field(min_length=1)
    justificacion: str = Field(min_length=15, max_length=2000)
    verificacion_confirmada: bool = False


class DecisionOut(Orm):
    id: int
    escenario_id: int
    grupos: list
    horas_comprometidas: float
    justificacion: str
    con_advertencia: bool
    verificacion_confirmada: bool
    usuario_id: int
    fecha: datetime
