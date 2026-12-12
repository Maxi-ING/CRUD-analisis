import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

import psycopg
from fastapi import FastAPI, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from app.db import conectar

logger = logging.getLogger(__name__)

Canal = Literal["salon", "recojo", "delivery"]
Estado = Literal["activas", "anuladas", "todas"]
VentaId = Annotated[int, Path(gt=0, le=9223372036854775807)]

app = FastAPI(
    title="CRUD y análisis de ventas",
    description="API local de demostración para una cafetería ficticia de Lima.",
    version="1.0.0",
)


class Producto(BaseModel):
    sku: str
    nombre: str
    categoria: str


class VentaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    fecha: date
    producto_sku: Annotated[str, Field(pattern=r"^[A-Z0-9-]{1,16}$")]
    canal: Canal
    unidades: Annotated[int, Field(strict=True, ge=1, le=200)]
    precio_unitario: Annotated[Decimal, Field(gt=0, max_digits=9, decimal_places=2)]


class Venta(VentaEntrada):
    # Las filas de PostgreSQL pueden tener campos internos que la API omite.
    model_config = ConfigDict(extra="ignore")

    id: int
    creada_en: datetime
    actualizada_en: datetime
    anulada_en: datetime | None


def consultar(sentencia: str, parametros: tuple = ()) -> list[dict]:
    try:
        with conectar() as conexion:
            return conexion.execute(sentencia, parametros).fetchall()
    except psycopg.errors.ForeignKeyViolation as exc:
        raise HTTPException(422, "El SKU no existe en el catálogo.") from exc
    except (psycopg.errors.CheckViolation, psycopg.errors.NumericValueOutOfRange) as exc:
        raise HTTPException(422, "La venta contiene un valor fuera del rango permitido.") from exc
    except (ValueError, psycopg.OperationalError, psycopg.errors.UndefinedTable,
            psycopg.errors.UndefinedFunction) as exc:
        logger.error("PostgreSQL no está disponible o el esquema no está configurado.")
        raise HTTPException(503, "Base de datos no disponible o sin inicializar.") from exc


def venta_encontrada(filas: list[dict]) -> dict:
    if not filas:
        raise HTTPException(404, "No se encontró una venta para la operación solicitada.")
    return filas[0]


@app.get("/productos", response_model=list[Producto])
def listar_productos():
    return consultar("SELECT sku, nombre, categoria FROM cafeteria.productos ORDER BY sku")


@app.post("/ventas", response_model=Venta, status_code=201)
def crear_venta(venta: VentaEntrada, respuesta: Response):
    fila = venta_encontrada(consultar(
        "SELECT * FROM cafeteria.crear_venta(%s, %s, %s, %s, %s)",
        (venta.fecha, venta.producto_sku, venta.canal, venta.unidades, venta.precio_unitario),
    ))
    respuesta.headers["Location"] = f"/ventas/{fila['id']}"
    return fila


@app.get("/ventas", response_model=list[Venta])
def listar_ventas(
    estado: Estado = "activas",
    limite: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
):
    return consultar(
        "SELECT * FROM cafeteria.listar_ventas(%s, %s, %s) ORDER BY id DESC",
        (estado, limite, offset),
    )


@app.get("/ventas/{venta_id}", response_model=Venta)
def obtener_venta(venta_id: VentaId, incluir_anuladas: bool = False):
    return venta_encontrada(consultar(
        "SELECT * FROM cafeteria.obtener_venta(%s, %s)", (venta_id, incluir_anuladas)
    ))


@app.put("/ventas/{venta_id}", response_model=Venta)
def actualizar_venta(venta_id: VentaId, venta: VentaEntrada):
    return venta_encontrada(consultar(
        "SELECT * FROM cafeteria.actualizar_venta(%s, %s, %s, %s, %s, %s)",
        (venta_id, venta.fecha, venta.producto_sku, venta.canal,
         venta.unidades, venta.precio_unitario),
    ))


@app.delete("/ventas/{venta_id}", response_model=Venta)
def anular_venta(venta_id: VentaId):
    return venta_encontrada(consultar(
        "SELECT * FROM cafeteria.cambiar_anulacion(%s, true)", (venta_id,)
    ))


@app.patch("/ventas/{venta_id}/restaurar", response_model=Venta)
def restaurar_venta(venta_id: VentaId):
    return venta_encontrada(consultar(
        "SELECT * FROM cafeteria.cambiar_anulacion(%s, false)", (venta_id,)
    ))
