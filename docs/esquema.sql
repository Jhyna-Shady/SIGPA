-- SIGPA: esquema relacional (PostgreSQL). Generado desde app/models.py

CREATE TABLE productor (
	id SERIAL NOT NULL, 
	codigo VARCHAR(20) NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	grupo VARCHAR(1) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_productor_grupo CHECK (grupo IN ('A','B','C')), 
	UNIQUE (codigo)
);

CREATE TABLE usuario (
	id SERIAL NOT NULL, 
	username VARCHAR(40) NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	rol VARCHAR(20) NOT NULL, 
	password_hash VARCHAR(100) NOT NULL, 
	activo BOOLEAN NOT NULL, 
	productor_id INTEGER, 
	creado_en TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_usuario_rol CHECK (rol IN ('productor','tecnico','administrador','directivo','sistemas')), 
	UNIQUE (username), 
	FOREIGN KEY(productor_id) REFERENCES productor (id)
);

CREATE TABLE alpaca (
	id SERIAL NOT NULL, 
	codigo VARCHAR(20) NOT NULL, 
	sexo VARCHAR(1) NOT NULL, 
	raza VARCHAR(10) NOT NULL, 
	color VARCHAR(30), 
	fecha_nacimiento DATE NOT NULL, 
	fecha_estimada BOOLEAN NOT NULL, 
	peso_kg FLOAT, 
	grupo VARCHAR(1) NOT NULL, 
	productor_id INTEGER NOT NULL, 
	madre_id INTEGER, 
	padre_id INTEGER, 
	estado VARCHAR(10) NOT NULL, 
	fecha_baja DATE, 
	motivo_baja VARCHAR(200), 
	creado_por INTEGER, 
	creado_en TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_alpaca_sexo CHECK (sexo IN ('M','H')), 
	CONSTRAINT ck_alpaca_raza CHECK (raza IN ('Huacaya','Suri')), 
	CONSTRAINT ck_alpaca_grupo CHECK (grupo IN ('A','B','C')), 
	CONSTRAINT ck_alpaca_estado CHECK (estado IN ('activa','baja')), 
	CONSTRAINT ck_alpaca_peso CHECK (peso_kg IS NULL OR peso_kg > 0), 
	FOREIGN KEY(productor_id) REFERENCES productor (id), 
	FOREIGN KEY(madre_id) REFERENCES alpaca (id), 
	FOREIGN KEY(padre_id) REFERENCES alpaca (id), 
	FOREIGN KEY(creado_por) REFERENCES usuario (id)
);

CREATE TABLE auditoria (
	id SERIAL NOT NULL, 
	usuario_id INTEGER, 
	username VARCHAR(40), 
	accion VARCHAR(60) NOT NULL, 
	entidad VARCHAR(40), 
	entidad_id INTEGER, 
	resultado VARCHAR(10) NOT NULL, 
	detalle JSON, 
	fecha TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuario (id)
);

CREATE TABLE dss_configuracion (
	id SERIAL NOT NULL, 
	version INTEGER NOT NULL, 
	peso_b FLOAT NOT NULL, 
	peso_q FLOAT NOT NULL, 
	peso_v FLOAT NOT NULL, 
	activa BOOLEAN NOT NULL, 
	nota VARCHAR(200), 
	creado_por INTEGER, 
	creado_en TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (version), 
	FOREIGN KEY(creado_por) REFERENCES usuario (id)
);

CREATE TABLE dss_escenario (
	id SERIAL NOT NULL, 
	nombre VARCHAR(120) NOT NULL, 
	fecha_corte DATE NOT NULL, 
	periodo_inicio DATE NOT NULL, 
	periodo_fin DATE NOT NULL, 
	vacuna VARCHAR(80) NOT NULL, 
	edad_min_meses INTEGER NOT NULL, 
	capacidad_horas FLOAT NOT NULL, 
	horas_por_pendiente FLOAT NOT NULL, 
	horas_por_grupo JSON, 
	configuracion_id INTEGER NOT NULL, 
	pesos JSON NOT NULL, 
	resumen JSON, 
	creado_por INTEGER, 
	creado_en TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(configuracion_id) REFERENCES dss_configuracion (id), 
	FOREIGN KEY(creado_por) REFERENCES usuario (id)
);

CREATE TABLE empadre (
	id SERIAL NOT NULL, 
	hembra_id INTEGER NOT NULL, 
	macho_id INTEGER NOT NULL, 
	fecha_empadre DATE NOT NULL, 
	diagnostico_prenez VARCHAR(10), 
	fecha_diagnostico DATE, 
	registrado_por INTEGER, 
	fecha_registro TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	anulado BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_empadre_diag CHECK (diagnostico_prenez IS NULL OR diagnostico_prenez IN ('positivo','negativo')), 
	CONSTRAINT ck_empadre_distintos CHECK (hembra_id <> macho_id), 
	FOREIGN KEY(hembra_id) REFERENCES alpaca (id), 
	FOREIGN KEY(macho_id) REFERENCES alpaca (id), 
	FOREIGN KEY(registrado_por) REFERENCES usuario (id)
);

CREATE TABLE esquila (
	id SERIAL NOT NULL, 
	alpaca_id INTEGER NOT NULL, 
	fecha_esquila DATE NOT NULL, 
	peso_vellon_kg FLOAT NOT NULL, 
	tipo_fibra VARCHAR(10) NOT NULL, 
	observacion VARCHAR(200), 
	registrado_por INTEGER, 
	fecha_registro TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	anulado BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_esquila_peso CHECK (peso_vellon_kg > 0), 
	CONSTRAINT uq_esquila_alpaca_fecha UNIQUE (alpaca_id, fecha_esquila), 
	FOREIGN KEY(alpaca_id) REFERENCES alpaca (id), 
	FOREIGN KEY(registrado_por) REFERENCES usuario (id)
);

CREATE TABLE evento_sanitario (
	id SERIAL NOT NULL, 
	alpaca_id INTEGER NOT NULL, 
	tipo VARCHAR(20) NOT NULL, 
	producto VARCHAR(80), 
	dosis VARCHAR(40), 
	lote VARCHAR(40), 
	responsable VARCHAR(120), 
	descripcion TEXT, 
	fecha_evento DATE NOT NULL, 
	registrado_por INTEGER, 
	fecha_registro TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	anulado BOOLEAN NOT NULL, 
	motivo_anulacion VARCHAR(200), 
	PRIMARY KEY (id), 
	CONSTRAINT ck_sanitario_tipo CHECK (tipo IN ('vacunacion','desparasitacion','tratamiento','diagnostico','incidencia')), 
	FOREIGN KEY(alpaca_id) REFERENCES alpaca (id), 
	FOREIGN KEY(registrado_por) REFERENCES usuario (id)
);

CREATE TABLE dss_alternativa (
	id SERIAL NOT NULL, 
	escenario_id INTEGER NOT NULL, 
	grupo VARCHAR(1) NOT NULL, 
	elegibles INTEGER NOT NULL, 
	sin_registro INTEGER NOT NULL, 
	registros_evaluados INTEGER NOT NULL, 
	registros_incompletos INTEGER NOT NULL, 
	pendientes INTEGER NOT NULL, 
	b FLOAT, 
	q FLOAT, 
	v FLOAT, 
	puntaje FLOAT, 
	contribuciones JSON, 
	esfuerzo_horas FLOAT NOT NULL, 
	posicion INTEGER, 
	en_plan BOOLEAN NOT NULL, 
	estado VARCHAR(25) NOT NULL, 
	advertencias JSON, 
	PRIMARY KEY (id), 
	FOREIGN KEY(escenario_id) REFERENCES dss_escenario (id)
);

CREATE TABLE dss_decision (
	id SERIAL NOT NULL, 
	escenario_id INTEGER NOT NULL, 
	grupos JSON NOT NULL, 
	horas_comprometidas FLOAT NOT NULL, 
	justificacion TEXT NOT NULL, 
	con_advertencia BOOLEAN NOT NULL, 
	verificacion_confirmada BOOLEAN NOT NULL, 
	usuario_id INTEGER NOT NULL, 
	fecha TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(escenario_id) REFERENCES dss_escenario (id), 
	FOREIGN KEY(usuario_id) REFERENCES usuario (id)
);

CREATE TABLE nacimiento (
	id SERIAL NOT NULL, 
	madre_id INTEGER NOT NULL, 
	padre_id INTEGER, 
	empadre_id INTEGER, 
	fecha_nacimiento DATE NOT NULL, 
	vivo BOOLEAN NOT NULL, 
	sexo_cria VARCHAR(1), 
	cria_id INTEGER, 
	registrado_por INTEGER, 
	fecha_registro TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
	anulado BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(madre_id) REFERENCES alpaca (id), 
	FOREIGN KEY(padre_id) REFERENCES alpaca (id), 
	FOREIGN KEY(empadre_id) REFERENCES empadre (id), 
	FOREIGN KEY(cria_id) REFERENCES alpaca (id), 
	FOREIGN KEY(registrado_por) REFERENCES usuario (id)
);

