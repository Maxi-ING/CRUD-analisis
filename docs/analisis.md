# Análisis de ventas de la cafetería

**Periodo:** del 1 de septiembre al 30 de noviembre de 2026. **Muestra:** 910 ventas registradas, 846 activas y 64 anuladas. Las activas suman **1 169 unidades** y **S/ 14,561.00** a precios de venta.

## 1. ¿Qué producto es más popular?

El **combo de café + sánguche** lideró con **436 unidades**, el **37.3 %** de las unidades activas. Se registró en **316 ventas** y sumó **S/ 7,848.00**. El café latte quedó segundo, con 241 unidades.

| Producto | Ventas activas | Unidades | Importe activo |
| --- | ---: | ---: | ---: |
| Combo café + sánguche | 316 | 436 | S/ 7,848.00 |
| Café latte | 174 | 241 | S/ 2,410.00 |
| Café americano | 132 | 180 | S/ 1,260.00 |
| Sánguche de pollo | 95 | 135 | S/ 1,755.00 |
| Brownie de chocolate | 84 | 113 | S/ 904.00 |
| Chicha morada | 45 | 64 | S/ 384.00 |

## 2. ¿Qué relación hay entre el canal y el importe por venta?

**Delivery tuvo el mayor ticket medio**, con **S/ 23.71** y **1.89 unidades por venta activa**. En salón, el promedio fue **S/ 15.44** y **1.23 unidades**. El salón concentró el mayor importe total, **S/ 6,965.00**, con 451 ventas activas. El generador asigna más unidades por registro a delivery, así que esta asociación describe el comportamiento diseñado para la muestra.

| Canal | Registradas | Activas | Anuladas | Tasa de anulación | Importe activo | Ticket medio | Unidades por venta |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Delivery | 194 | 163 | 31 | 15.98 % | S/ 3,864.00 | S/ 23.71 | 1.89 |
| Recojo | 248 | 232 | 16 | 6.45 % | S/ 3,732.00 | S/ 16.09 | 1.31 |
| Salón | 468 | 451 | 17 | 3.63 % | S/ 6,965.00 | S/ 15.44 | 1.23 |

## 3. ¿Qué se puede hacer para mejorar?

**Priorizar las anulaciones en delivery.** El canal tuvo **31 de las 64 anulaciones** y su tasa fue **15.98 %**, frente a **6.45 %** en recojo y **3.63 %** en salón. En un caso real, el primer paso sería registrar el motivo de cada anulación durante cuatro semanas. Si se repiten los casos de falta de stock, probar una confirmación de inventario antes de aceptar el pedido.

Para evaluar el piloto, usar como meta una **tasa inferior al 10 %** y vigilar a la vez el volumen de ventas activas y el ticket medio. El objetivo es un criterio de seguimiento propuesto. La muestra carece de motivos de anulación, costos y datos de entrega.

## Cómo se calcularon las métricas

- **Popularidad** por suma de unidades de ventas activas.
- **Importe activo** por la suma de `unidades × precio unitario` de ventas activas.
- **Ticket medio** por importe activo dividido entre el número de ventas activas. Una fila representa un único producto y su cantidad.
- **Tasa de anulación** por ventas anuladas divididas entre todas las registradas en el mismo canal y periodo, multiplicada por 100.
- **Unidades por venta** por promedio de unidades en las ventas activas del canal.

El origen es un [generador SQL con reglas fijas](../sql/04_demo.sql). Simula diez registros diarios durante 91 días, con preferencias por producto, mezcla de canales y tasas de anulación incorporadas al escenario. Las conclusiones ilustran cómo analizar una cafetería. Su aplicación a un negocio real requiere medir las métricas con datos de ese negocio.

Los resultados corresponden a una carga inicial: el reporte toma la fecha comercial de cada venta y su estado al momento de consultar. Las ediciones o restauraciones que afecten al periodo cambian los resultados.

```bash
python -m app.analisis --desde 2026-09-01 --hasta 2026-11-30
```
