CREATE OR REPLACE FUNCTION cafeteria.popularidad(p_desde date, p_hasta date)
RETURNS TABLE (
    producto text, categoria text, ventas bigint, unidades bigint, importe numeric
)
LANGUAGE sql STABLE
AS $$
    SELECT p.nombre, p.categoria, count(*), sum(v.unidades),
           sum(v.unidades * v.precio_unitario)
    FROM cafeteria.ventas AS v
    JOIN cafeteria.productos AS p ON p.sku = v.producto_sku
    WHERE v.fecha BETWEEN p_desde AND p_hasta
      AND v.anulada_en IS NULL
    GROUP BY p.sku, p.nombre, p.categoria
    ORDER BY sum(v.unidades) DESC, p.nombre, p.sku;
$$;

CREATE OR REPLACE FUNCTION cafeteria.resumen_canales(p_desde date, p_hasta date)
RETURNS TABLE (
    canal text, registradas bigint, activas bigint, anuladas bigint,
    tasa_anulacion_pct numeric, importe numeric, ticket_medio numeric, unidades_medias numeric
)
LANGUAGE sql STABLE
AS $$
    SELECT v.canal,
           count(*),
           count(*) FILTER (WHERE v.anulada_en IS NULL),
           count(*) FILTER (WHERE v.anulada_en IS NOT NULL),
           round(100.0 * count(*) FILTER (WHERE v.anulada_en IS NOT NULL) / count(*), 2),
           COALESCE(sum(v.unidades * v.precio_unitario)
               FILTER (WHERE v.anulada_en IS NULL), 0),
           round(avg(v.unidades * v.precio_unitario)
               FILTER (WHERE v.anulada_en IS NULL), 2),
           round(avg(v.unidades)
               FILTER (WHERE v.anulada_en IS NULL), 2)
    FROM cafeteria.ventas AS v
    WHERE v.fecha BETWEEN p_desde AND p_hasta
    GROUP BY v.canal
    ORDER BY v.canal;
$$;
