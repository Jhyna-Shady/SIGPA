"""Exporta el DDL PostgreSQL del modelo de datos (insumo para el DER y el diccionario de datos).

Uso: python -m scripts.exportar_ddl > ../docs/esquema.sql
"""
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from app.database import Base
import app.models  # noqa: F401  (registra las tablas)

print("-- SIGPA: esquema relacional (PostgreSQL). Generado desde app/models.py\n")
for tabla in Base.metadata.sorted_tables:
    print(str(CreateTable(tabla).compile(dialect=postgresql.dialect())).strip() + ";\n")
