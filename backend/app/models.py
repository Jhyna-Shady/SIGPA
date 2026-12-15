"""Modelo relacional de SIGPA (TPS + auditoría + DSS)."""
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

ROLES = ("productor", "tecnico", "administrador", "directivo", "sistemas")
GRUPOS = ("A", "B", "C")
TIPOS_SANITARIOS = ("vacunacion", "desparasitacion", "tratamiento", "diagnostico", "incidencia")


# --------------------------------------------------------------------------- maestros
class Productor(Base):
    __tablename__ = "productor"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    grupo: Mapped[str] = mapped_column(String(1))
    __table_args__ = (CheckConstraint("grupo IN ('A','B','C')", name="ck_productor_grupo"),)


class Usuario(Base):
    __tablename__ = "usuario"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    rol: Mapped[str] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(100))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    productor_id: Mapped[int | None] = mapped_column(ForeignKey("productor.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    productor: Mapped[Productor | None] = relationship()
    __table_args__ = (
        CheckConstraint(
            "rol IN ('productor','tecnico','administrador','directivo','sistemas')", name="ck_usuario_rol"
        ),
    )


class Alpaca(Base):
    __tablename__ = "alpaca"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    sexo: Mapped[str] = mapped_column(String(1))
    raza: Mapped[str] = mapped_column(String(10))
    color: Mapped[str | None] = mapped_column(String(30))
    fecha_nacimiento: Mapped[date] = mapped_column(Date)
    fecha_estimada: Mapped[bool] = mapped_column(Boolean, default=False)
    peso_kg: Mapped[float | None] = mapped_column(Float)
    grupo: Mapped[str] = mapped_column(String(1), index=True)
    productor_id: Mapped[int] = mapped_column(ForeignKey("productor.id"))
    madre_id: Mapped[int | None] = mapped_column(ForeignKey("alpaca.id"))
    padre_id: Mapped[int | None] = mapped_column(ForeignKey("alpaca.id"))
    estado: Mapped[str] = mapped_column(String(10), default="activa")
    fecha_baja: Mapped[date | None] = mapped_column(Date)
    motivo_baja: Mapped[str | None] = mapped_column(String(200))
    creado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    productor: Mapped[Productor] = relationship()
    __table_args__ = (
        CheckConstraint("sexo IN ('M','H')", name="ck_alpaca_sexo"),
        CheckConstraint("raza IN ('Huacaya','Suri')", name="ck_alpaca_raza"),
        CheckConstraint("grupo IN ('A','B','C')", name="ck_alpaca_grupo"),
        CheckConstraint("estado IN ('activa','baja')", name="ck_alpaca_estado"),
        CheckConstraint("peso_kg IS NULL OR peso_kg > 0", name="ck_alpaca_peso"),
    )


# --------------------------------------------------------------------------- eventos (TPS)
class EventoSanitario(Base):
    __tablename__ = "evento_sanitario"
    id: Mapped[int] = mapped_column(primary_key=True)
    alpaca_id: Mapped[int] = mapped_column(ForeignKey("alpaca.id"), index=True)
    tipo: Mapped[str] = mapped_column(String(20))
    producto: Mapped[str | None] = mapped_column(String(80))
    dosis: Mapped[str | None] = mapped_column(String(40))
    lote: Mapped[str | None] = mapped_column(String(40))
    responsable: Mapped[str | None] = mapped_column(String(120))
    descripcion: Mapped[str | None] = mapped_column(Text)
    fecha_evento: Mapped[date] = mapped_column(Date, index=True)
    registrado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    anulado: Mapped[bool] = mapped_column(Boolean, default=False)
    motivo_anulacion: Mapped[str | None] = mapped_column(String(200))
    alpaca: Mapped[Alpaca] = relationship()

    @property
    def alpaca_codigo(self) -> str:
        return self.alpaca.codigo

    @property
    def alpaca_grupo(self) -> str:
        return self.alpaca.grupo

    @property
    def campos_faltantes(self) -> list[str]:
        """Reglas de completitud v1: lote y responsable; en vacunación, también producto y dosis."""
        faltan = [c for c in ("lote", "responsable") if not getattr(self, c)]
        if self.tipo == "vacunacion":
            faltan += [c for c in ("producto", "dosis") if not getattr(self, c)]
        return faltan

    @property
    def incompleto(self) -> bool:
        return bool(self.campos_faltantes)

    __table_args__ = (
        CheckConstraint(
            "tipo IN ('vacunacion','desparasitacion','tratamiento','diagnostico','incidencia')",
            name="ck_sanitario_tipo",
        ),
    )


class Empadre(Base):
    __tablename__ = "empadre"
    id: Mapped[int] = mapped_column(primary_key=True)
    hembra_id: Mapped[int] = mapped_column(ForeignKey("alpaca.id"), index=True)
    macho_id: Mapped[int] = mapped_column(ForeignKey("alpaca.id"))
    fecha_empadre: Mapped[date] = mapped_column(Date)
    diagnostico_prenez: Mapped[str | None] = mapped_column(String(10))
    fecha_diagnostico: Mapped[date | None] = mapped_column(Date)
    registrado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    anulado: Mapped[bool] = mapped_column(Boolean, default=False)
    hembra: Mapped[Alpaca] = relationship(foreign_keys=[hembra_id])
    macho: Mapped[Alpaca] = relationship(foreign_keys=[macho_id])

    @property
    def hembra_codigo(self) -> str:
        return self.hembra.codigo

    @property
    def macho_codigo(self) -> str:
        return self.macho.codigo

    __table_args__ = (
        CheckConstraint(
            "diagnostico_prenez IS NULL OR diagnostico_prenez IN ('positivo','negativo')",
            name="ck_empadre_diag",
        ),
        CheckConstraint("hembra_id <> macho_id", name="ck_empadre_distintos"),
    )


class Nacimiento(Base):
    __tablename__ = "nacimiento"
    id: Mapped[int] = mapped_column(primary_key=True)
    madre_id: Mapped[int] = mapped_column(ForeignKey("alpaca.id"), index=True)
    padre_id: Mapped[int | None] = mapped_column(ForeignKey("alpaca.id"))
    empadre_id: Mapped[int | None] = mapped_column(ForeignKey("empadre.id"))
    fecha_nacimiento: Mapped[date] = mapped_column(Date, index=True)
    vivo: Mapped[bool] = mapped_column(Boolean)
    sexo_cria: Mapped[str | None] = mapped_column(String(1))
    cria_id: Mapped[int | None] = mapped_column(ForeignKey("alpaca.id"))
    registrado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    anulado: Mapped[bool] = mapped_column(Boolean, default=False)
    madre: Mapped[Alpaca] = relationship(foreign_keys=[madre_id])
    padre: Mapped[Alpaca | None] = relationship(foreign_keys=[padre_id])
    cria: Mapped[Alpaca | None] = relationship(foreign_keys=[cria_id])

    @property
    def madre_codigo(self) -> str:
        return self.madre.codigo

    @property
    def padre_codigo(self) -> str | None:
        return self.padre.codigo if self.padre else None

    @property
    def cria_codigo(self) -> str | None:
        return self.cria.codigo if self.cria else None


class Esquila(Base):
    __tablename__ = "esquila"
    id: Mapped[int] = mapped_column(primary_key=True)
    alpaca_id: Mapped[int] = mapped_column(ForeignKey("alpaca.id"), index=True)
    fecha_esquila: Mapped[date] = mapped_column(Date, index=True)
    peso_vellon_kg: Mapped[float] = mapped_column(Float)
    tipo_fibra: Mapped[str] = mapped_column(String(10), default="bruta")
    observacion: Mapped[str | None] = mapped_column(String(200))
    registrado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    fecha_registro: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    anulado: Mapped[bool] = mapped_column(Boolean, default=False)
    alpaca: Mapped[Alpaca] = relationship()

    @property
    def alpaca_codigo(self) -> str:
        return self.alpaca.codigo

    __table_args__ = (
        CheckConstraint("peso_vellon_kg > 0", name="ck_esquila_peso"),
        UniqueConstraint("alpaca_id", "fecha_esquila", name="uq_esquila_alpaca_fecha"),
    )


# --------------------------------------------------------------------------- auditoría
class Auditoria(Base):
    __tablename__ = "auditoria"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    username: Mapped[str | None] = mapped_column(String(40))
    accion: Mapped[str] = mapped_column(String(60))
    entidad: Mapped[str | None] = mapped_column(String(40))
    entidad_id: Mapped[int | None] = mapped_column(Integer)
    resultado: Mapped[str] = mapped_column(String(10), default="ok")
    detalle: Mapped[dict | None] = mapped_column(JSON)
    fecha: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


# --------------------------------------------------------------------------- DSS
class ConfiguracionDSS(Base):
    __tablename__ = "dss_configuracion"
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[int] = mapped_column(Integer, unique=True)
    peso_b: Mapped[float] = mapped_column(Float)
    peso_q: Mapped[float] = mapped_column(Float)
    peso_v: Mapped[float] = mapped_column(Float)
    activa: Mapped[bool] = mapped_column(Boolean, default=False)
    nota: Mapped[str | None] = mapped_column(String(200))
    creado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class EscenarioDSS(Base):
    __tablename__ = "dss_escenario"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    fecha_corte: Mapped[date] = mapped_column(Date)
    periodo_inicio: Mapped[date] = mapped_column(Date)
    periodo_fin: Mapped[date] = mapped_column(Date)
    vacuna: Mapped[str] = mapped_column(String(80))
    edad_min_meses: Mapped[int] = mapped_column(Integer)
    capacidad_horas: Mapped[float] = mapped_column(Float)
    horas_por_pendiente: Mapped[float] = mapped_column(Float)
    horas_por_grupo: Mapped[dict | None] = mapped_column(JSON)
    configuracion_id: Mapped[int] = mapped_column(ForeignKey("dss_configuracion.id"))
    pesos: Mapped[dict] = mapped_column(JSON)
    resumen: Mapped[dict | None] = mapped_column(JSON)
    creado_por: Mapped[int | None] = mapped_column(ForeignKey("usuario.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    alternativas: Mapped[list["AlternativaDSS"]] = relationship(
        back_populates="escenario", order_by="AlternativaDSS.grupo", cascade="all, delete-orphan"
    )
    configuracion: Mapped[ConfiguracionDSS] = relationship()


class AlternativaDSS(Base):
    __tablename__ = "dss_alternativa"
    id: Mapped[int] = mapped_column(primary_key=True)
    escenario_id: Mapped[int] = mapped_column(ForeignKey("dss_escenario.id"), index=True)
    grupo: Mapped[str] = mapped_column(String(1))
    elegibles: Mapped[int] = mapped_column(Integer)
    sin_registro: Mapped[int] = mapped_column(Integer)
    registros_evaluados: Mapped[int] = mapped_column(Integer)
    registros_incompletos: Mapped[int] = mapped_column(Integer)
    pendientes: Mapped[int] = mapped_column(Integer)
    b: Mapped[float | None] = mapped_column(Float)
    q: Mapped[float | None] = mapped_column(Float)
    v: Mapped[float | None] = mapped_column(Float)
    puntaje: Mapped[float | None] = mapped_column(Float)
    contribuciones: Mapped[dict | None] = mapped_column(JSON)
    esfuerzo_horas: Mapped[float] = mapped_column(Float)
    posicion: Mapped[int | None] = mapped_column(Integer)
    en_plan: Mapped[bool] = mapped_column(Boolean, default=False)
    estado: Mapped[str] = mapped_column(String(25))
    advertencias: Mapped[list | None] = mapped_column(JSON)
    escenario: Mapped[EscenarioDSS] = relationship(back_populates="alternativas")


class DecisionDSS(Base):
    __tablename__ = "dss_decision"
    id: Mapped[int] = mapped_column(primary_key=True)
    escenario_id: Mapped[int] = mapped_column(ForeignKey("dss_escenario.id"))
    grupos: Mapped[list] = mapped_column(JSON)
    horas_comprometidas: Mapped[float] = mapped_column(Float)
    justificacion: Mapped[str] = mapped_column(Text)
    con_advertencia: Mapped[bool] = mapped_column(Boolean, default=False)
    verificacion_confirmada: Mapped[bool] = mapped_column(Boolean, default=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"))
    fecha: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    escenario: Mapped[EscenarioDSS] = relationship()
    usuario: Mapped[Usuario] = relationship()
