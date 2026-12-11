
BEGIN;

CREATE TABLE usuarios (
    id_usuario SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    nombre_usuario VARCHAR(50) UNIQUE NOT NULL,
    contrasena TEXT NOT NULL,
    rol VARCHAR(20) NOT NULL
        CHECK (rol IN ('administrador', 'operador'))
);

CREATE TABLE cajones (
    id_cajon SERIAL PRIMARY KEY,
    codigo VARCHAR(10) UNIQUE NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'disponible'
        CHECK (estado IN ('disponible', 'ocupado', 'fuera_servicio'))
);

CREATE TABLE vehiculos (
    id_vehiculo SERIAL PRIMARY KEY,
    placa VARCHAR(15) UNIQUE NOT NULL,
    tipo VARCHAR(30) NOT NULL
);

CREATE TABLE tarifas (
    id_tarifa SERIAL PRIMARY KEY,
    precio_hora NUMERIC(10,2) NOT NULL CHECK (precio_hora > 0),
    penalizacion NUMERIC(10,2) NOT NULL CHECK (penalizacion >= 0),
    maximo_diario NUMERIC(10,2) CHECK (maximo_diario > 0),
    activa BOOLEAN DEFAULT TRUE NOT NULL
);

CREATE TABLE turnos (
    id_turno SERIAL PRIMARY KEY,
    id_operador INTEGER NOT NULL REFERENCES usuarios(id_usuario),
    fecha_apertura TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    fecha_cierre TIMESTAMPTZ,
    estado VARCHAR(10) DEFAULT 'abierto' NOT NULL
        CHECK (estado IN ('abierto', 'cerrado'))
);

CREATE TABLE estancias (
    id_estancia SERIAL PRIMARY KEY,
    id_vehiculo INTEGER NOT NULL REFERENCES vehiculos(id_vehiculo),
    id_cajon INTEGER NOT NULL REFERENCES cajones(id_cajon),
    id_tarifa INTEGER NOT NULL REFERENCES tarifas(id_tarifa),
    id_turno INTEGER NOT NULL REFERENCES turnos(id_turno),
    fecha_entrada TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    fecha_salida TIMESTAMPTZ,
    estado VARCHAR(15) DEFAULT 'activa' NOT NULL
        CHECK (estado IN ('activa', 'pagada', 'finalizada'))
);

CREATE TABLE boletos (
    id_boleto UUID PRIMARY KEY,
    id_estancia INTEGER UNIQUE NOT NULL REFERENCES estancias(id_estancia)
);

CREATE TABLE pagos (
    id_pago SERIAL PRIMARY KEY,
    id_estancia INTEGER UNIQUE NOT NULL REFERENCES estancias(id_estancia),
    id_turno INTEGER NOT NULL REFERENCES turnos(id_turno),
    monto NUMERIC(10,2) NOT NULL CHECK (monto > 0),
    medio_pago VARCHAR(20) NOT NULL CHECK (medio_pago IN ('efectivo', 'tarjeta')),
    fecha_pago TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX pagos_turno_idx ON pagos(id_turno);

CREATE UNIQUE INDEX estancia_vehiculo_activa
ON estancias (id_vehiculo)
WHERE estado IN ('activa', 'pagada');

CREATE UNIQUE INDEX estancia_cajon_activa
ON estancias (id_cajon)
WHERE estado IN ('activa', 'pagada');

CREATE UNIQUE INDEX turno_operador_abierto
ON turnos (id_operador)
WHERE estado = 'abierto';

CREATE UNIQUE INDEX tarifa_activa
ON tarifas (activa)
WHERE activa = TRUE;

-- Datos iniciales de prueba
INSERT INTO cajones (codigo)
SELECT 'A' || numero
FROM generate_series(1, 20) AS numero;

INSERT INTO tarifas (precio_hora, penalizacion, maximo_diario)
VALUES (20.00, 150.00, 200.00);

COMMIT;
