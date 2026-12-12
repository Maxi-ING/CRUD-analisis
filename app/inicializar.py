import argparse

from app.db import RAIZ, conectar

ARCHIVOS_BASE = ("01_esquema.sql", "02_crud.sql", "03_analisis.sql")


def inicializar(demo: bool, database_url: str | None = None) -> None:
    archivos = (*ARCHIVOS_BASE, "04_demo.sql") if demo else ARCHIVOS_BASE
    with conectar(database_url) as conexion:
        # Evita que dos inicializaciones intenten modificar el esquema a la vez.
        conexion.execute("SELECT pg_advisory_xact_lock(501742630)")
        for archivo in archivos:
            instrucciones = (RAIZ / "sql" / archivo).read_text(encoding="utf-8")
            conexion.execute(instrucciones, prepare=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inicializa PostgreSQL para el proyecto.")
    parser.add_argument("--demo", action="store_true", help="Carga el catálogo y las ventas ficticias.")
    args = parser.parse_args()
    inicializar(args.demo)
    print("Esquema listo. Datos de demostración cargados." if args.demo else "Esquema listo.")


if __name__ == "__main__":
    main()
