CREATE OR REPLACE FUNCTION cafeteria.crear_venta(
    p_fecha date, p_sku text, p_canal text, p_unidades integer, p_precio numeric
)
RETURNS SETOF cafeteria.ventas
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    INSERT INTO cafeteria.ventas (fecha, producto_sku, canal, unidades, precio_unitario)
    VALUES (p_fecha, p_sku, p_canal, p_unidades, p_precio)
    RETURNING *;
END;
$$;

CREATE OR REPLACE FUNCTION cafeteria.obtener_venta(p_id bigint, p_incluir_anuladas boolean)
RETURNS SETOF cafeteria.ventas
LANGUAGE plpgsql STABLE
AS $$
BEGIN
    RETURN QUERY
    SELECT v.*
    FROM cafeteria.ventas AS v
    WHERE v.id = p_id
      AND (p_incluir_anuladas OR v.anulada_en IS NULL);
END;
$$;

CREATE OR REPLACE FUNCTION cafeteria.listar_ventas(p_estado text, p_limite integer, p_offset integer)
RETURNS SETOF cafeteria.ventas
LANGUAGE plpgsql STABLE
AS $$
BEGIN
    RETURN QUERY
    SELECT v.*
    FROM cafeteria.ventas AS v
    WHERE p_estado = 'todas'
       OR (p_estado = 'activas' AND v.anulada_en IS NULL)
       OR (p_estado = 'anuladas' AND v.anulada_en IS NOT NULL)
    ORDER BY v.id DESC
    LIMIT p_limite OFFSET p_offset;
END;
$$;

CREATE OR REPLACE FUNCTION cafeteria.actualizar_venta(
    p_id bigint, p_fecha date, p_sku text, p_canal text, p_unidades integer, p_precio numeric
)
RETURNS SETOF cafeteria.ventas
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    UPDATE cafeteria.ventas AS v
    SET fecha = p_fecha,
        producto_sku = p_sku,
        canal = p_canal,
        unidades = p_unidades,
        precio_unitario = p_precio,
        actualizada_en = GREATEST(v.actualizada_en, clock_timestamp())
    WHERE v.id = p_id AND v.anulada_en IS NULL
    RETURNING v.*;
END;
$$;

CREATE OR REPLACE FUNCTION cafeteria.cambiar_anulacion(p_id bigint, p_anular boolean)
RETURNS SETOF cafeteria.ventas
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    UPDATE cafeteria.ventas AS v
    SET anulada_en = CASE
            WHEN p_anular THEN COALESCE(v.anulada_en, GREATEST(v.actualizada_en, statement_timestamp()))
        END,
        actualizada_en = CASE
            WHEN p_anular = (v.anulada_en IS NOT NULL) THEN v.actualizada_en
            ELSE GREATEST(v.actualizada_en, statement_timestamp())
        END
    WHERE v.id = p_id
    RETURNING v.*;
END;
$$;
