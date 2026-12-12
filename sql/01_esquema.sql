CREATE SCHEMA IF NOT EXISTS cafeteria;

CREATE TABLE IF NOT EXISTS cafeteria.productos (
    sku text PRIMARY KEY CHECK (sku ~ '^[A-Z0-9-]{1,16}$'),
    nombre text NOT NULL CHECK (length(btrim(nombre)) > 0),
    categoria text NOT NULL CHECK (length(btrim(categoria)) > 0)
);

CREATE TABLE IF NOT EXISTS cafeteria.ventas (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fecha date NOT NULL CHECK (fecha BETWEEN DATE '0001-01-01' AND DATE '9999-12-31'),
    producto_sku text NOT NULL REFERENCES cafeteria.productos(sku),
    canal text NOT NULL CHECK (canal IN ('salon', 'recojo', 'delivery')),
    unidades integer NOT NULL CHECK (unidades BETWEEN 1 AND 200),
    precio_unitario numeric(9, 2) NOT NULL
        CHECK (precio_unitario BETWEEN 0.01 AND 9999999.99),
    creada_en timestamptz NOT NULL DEFAULT statement_timestamp(),
    actualizada_en timestamptz NOT NULL DEFAULT statement_timestamp(),
    anulada_en timestamptz,
    codigo_demo text UNIQUE,
    CHECK (actualizada_en >= creada_en),
    CHECK (anulada_en IS NULL OR anulada_en BETWEEN creada_en AND actualizada_en)
);

CREATE INDEX IF NOT EXISTS ventas_fecha_idx ON cafeteria.ventas (fecha);
CREATE INDEX IF NOT EXISTS ventas_producto_idx ON cafeteria.ventas (producto_sku);
