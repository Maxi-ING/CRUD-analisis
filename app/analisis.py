import argparse
from datetime import date
from decimal import Decimal

from app.db import conectar


def obtener_metricas(desde: date, hasta: date, database_url: str | None = None):
    with conectar(database_url) as conexion:
        conexion.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        productos = conexion.execute(
            "SELECT * FROM cafeteria.popularidad(%s, %s) ORDER BY unidades DESC, producto, categoria",
            (desde, hasta),
        ).fetchall()
        canales = conexion.execute(
            "SELECT * FROM cafeteria.resumen_canales(%s, %s) ORDER BY canal",
            (desde, hasta),
        ).fetchall()
    return productos, canales


def soles(importe: Decimal | None) -> str:
    return f"S/ {importe:,.2f}" if importe is not None else "—"


def imprimir_reporte(desde: date, hasta: date, productos: list[dict], canales: list[dict]) -> None:
    print(f"# Ventas del {desde} al {hasta}")
    if not canales:
        print("\nSin registros para el periodo.")
        return

    registros = sum(fila["registradas"] for fila in canales)
    activas = sum(fila["activas"] for fila in canales)
    importe = sum(fila["importe"] for fila in canales)
    print(f"\n{registros} registros · {activas} activos · {registros - activas} anulados · "
          f"{soles(importe)} de importe activo.")

    print("\n## Popularidad por unidades activas\n")
    print("| Producto | Categoría | Ventas | Unidades | Importe |")
    print("| --- | --- | ---: | ---: | ---: |")
    for fila in productos:
        print(f"| {fila['producto']} | {fila['categoria']} | {fila['ventas']} | "
              f"{fila['unidades']} | {soles(fila['importe'])} |")

    print("\n## Ventas y anulaciones por canal\n")
    print("| Canal | Registradas | Activas | Anuladas | Tasa | Importe | Ticket medio | Unidades por venta |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for fila in canales:
        unidades_medias = fila["unidades_medias"]
        print(f"| {fila['canal']} | {fila['registradas']} | {fila['activas']} | "
              f"{fila['anuladas']} | {fila['tasa_anulacion_pct']} % | "
              f"{soles(fila['importe'])} | {soles(fila['ticket_medio'])} | "
              f"{unidades_medias if unidades_medias is not None else '—'} |")


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera un reporte Markdown con datos de PostgreSQL.")
    parser.add_argument("--desde", type=date.fromisoformat, default=date(2026, 9, 1))
    parser.add_argument("--hasta", type=date.fromisoformat, default=date(2026, 11, 30))
    args = parser.parse_args()
    if args.desde > args.hasta:
        parser.error("--desde debe ser anterior o igual a --hasta.")
    productos, canales = obtener_metricas(args.desde, args.hasta)
    imprimir_reporte(args.desde, args.hasta, productos, canales)


if __name__ == "__main__":
    main()
