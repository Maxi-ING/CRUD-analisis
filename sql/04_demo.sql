INSERT INTO cafeteria.productos (sku, nombre, categoria)
VALUES
    ('COMBO', 'Combo café + sánguche', 'Combos'),
    ('LATTE', 'Café latte', 'Bebidas'),
    ('AMER', 'Café americano', 'Bebidas'),
    ('SANG', 'Sánguche de pollo', 'Comida'),
    ('BROWN', 'Brownie de chocolate', 'Postres'),
    ('CHICHA', 'Chicha morada', 'Bebidas')
ON CONFLICT (sku) DO NOTHING;

-- Se generan 10 registros por día durante 91 días. El hash permite repetir la muestra.
WITH muestra AS (
    SELECT n, DATE '2026-09-01' + (n - 1) / 10 AS fecha,
           decode(md5('cafeteria-lima-v1-' || n), 'hex') AS hash
    FROM generate_series(1, 910) AS serie(n)
), preferencias AS (
    SELECT n, fecha,
           CASE
               WHEN get_byte(hash, 0) % 100 < 45 THEN 'salon'
               WHEN get_byte(hash, 0) % 100 < 72 THEN 'recojo'
               ELSE 'delivery'
           END AS canal,
           get_byte(hash, 1) % 100 AS preferencia,
           get_byte(hash, 2) % 100 AS tamano,
           get_byte(hash, 3) % 100 AS incidencia
    FROM muestra
), seleccion AS (
    SELECT n, fecha, canal,
           CASE
               WHEN preferencia < 32 THEN 'COMBO'
               WHEN preferencia < 51 THEN 'LATTE'
               WHEN preferencia < 67 THEN 'AMER'
               WHEN preferencia < 81 THEN 'SANG'
               WHEN preferencia < 93 THEN 'BROWN'
               ELSE 'CHICHA'
           END AS sku,
           CASE
               WHEN canal = 'delivery' AND tamano < 18 THEN 3
               WHEN canal = 'delivery' AND tamano < 63 THEN 2
               WHEN tamano < 24 THEN 2
               ELSE 1
           END AS unidades,
           incidencia < CASE canal WHEN 'delivery' THEN 14 WHEN 'recojo' THEN 6 ELSE 3 END
               AS anulada,
           (fecha::timestamp + interval '11 hours') AT TIME ZONE 'America/Lima' AS registrada
    FROM preferencias
)
INSERT INTO cafeteria.ventas (
    fecha, producto_sku, canal, unidades, precio_unitario, creada_en, actualizada_en,
    anulada_en, codigo_demo
)
SELECT s.fecha, s.sku, s.canal, s.unidades, precios.precio, s.registrada,
       CASE WHEN s.anulada THEN s.registrada + interval '30 minutes' ELSE s.registrada END,
       CASE WHEN s.anulada THEN s.registrada + interval '30 minutes' END,
       'LIMA-2026-' || lpad(s.n::text, 4, '0')
FROM seleccion AS s
JOIN (VALUES ('COMBO', 18.00), ('LATTE', 10.00), ('AMER', 7.00),
             ('SANG', 13.00), ('BROWN', 8.00), ('CHICHA', 6.00)) AS precios(sku, precio)
  ON precios.sku = s.sku
WHERE NOT EXISTS (
    SELECT 1
    FROM cafeteria.ventas AS v
    WHERE v.codigo_demo = 'LIMA-2026-' || lpad(s.n::text, 4, '0')
)
ORDER BY s.n
ON CONFLICT (codigo_demo) DO NOTHING;
