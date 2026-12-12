import os
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.analisis import obtener_metricas
from app.inicializar import inicializar
from app.main import app


class VentasIntegracion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        url = os.getenv("TEST_DATABASE_URL")
        if not url:
            raise unittest.SkipTest("Define TEST_DATABASE_URL para una base de pruebas independiente.")
        # TestClient y el reporte deben apuntar a la misma base de pruebas.
        configuracion = patch.dict(os.environ, {"DATABASE_URL": url})
        configuracion.start()
        cls.addClassCleanup(configuracion.stop)
        cls.url = url
        inicializar(demo=True, database_url=url)
        cls.cliente = TestClient(app)
        cls.addClassCleanup(cls.cliente.close)

    def test_crud_anulacion_reversible_idempotente(self):
        datos = {
            "fecha": "2027-01-10", "producto_sku": "LATTE", "canal": "salon",
            "unidades": 2, "precio_unitario": "10.50",
        }
        creacion = self.cliente.post("/ventas", json=datos)
        self.assertEqual(creacion.status_code, 201, creacion.text)
        id_venta = creacion.json()["id"]
        ruta = creacion.headers["location"]
        self.assertEqual(ruta, f"/ventas/{id_venta}")
        self.assertEqual(self.cliente.get(ruta).json()["precio_unitario"], "10.50")
        self.assertEqual(self.cliente.get("/ventas?limite=1").json()[0]["id"], id_venta)

        edicion = self.cliente.put(ruta, json={**datos, "unidades": 4})
        self.assertEqual(edicion.status_code, 200, edicion.text)
        self.assertEqual(edicion.json()["unidades"], 4)
        anulacion = self.cliente.delete(ruta)
        self.assertEqual(anulacion.status_code, 200, anulacion.text)
        fecha_anulacion = anulacion.json()["anulada_en"]
        self.assertIsNotNone(fecha_anulacion)
        self.assertEqual(self.cliente.delete(ruta).json()["anulada_en"], fecha_anulacion)
        self.assertEqual(self.cliente.get(ruta).status_code, 404)
        self.assertEqual(self.cliente.get(f"{ruta}?incluir_anuladas=true").json()["unidades"], 4)
        self.assertEqual(self.cliente.put(ruta, json=datos).status_code, 404)
        self.assertEqual(self.cliente.get("/ventas?estado=anuladas&limite=1").json()[0]["id"], id_venta)
        self.assertEqual(self.cliente.get("/ventas?estado=todas&limite=1").json()[0]["id"], id_venta)

        restauracion = self.cliente.patch(f"{ruta}/restaurar")
        self.assertEqual(restauracion.status_code, 200, restauracion.text)
        self.assertIsNone(restauracion.json()["anulada_en"])
        self.assertEqual(self.cliente.get(ruta).json()["id"], id_venta)
        self.assertEqual(
            self.cliente.patch(f"{ruta}/restaurar").json()["actualizada_en"],
            restauracion.json()["actualizada_en"],
        )

    def test_validaciones_y_catalogo(self):
        datos = {
            "fecha": "2027-01-11", "producto_sku": "COMBO", "canal": "delivery",
            "unidades": 1, "precio_unitario": "18.00",
        }
        for cambio in (
            {"unidades": 0}, {"precio_unitario": "18.001"}, {"canal": "otro"},
            {"fecha": "2027-02-30"}, {"producto_sku": "INEXISTENTE"}, {"anulada_en": None},
        ):
            with self.subTest(cambio=cambio):
                self.assertEqual(self.cliente.post("/ventas", json={**datos, **cambio}).status_code, 422)
        self.assertEqual(self.cliente.get("/ventas/9223372036854775807").status_code, 404)
        self.assertEqual(self.cliente.delete("/ventas/9223372036854775807").status_code, 404)
        self.assertEqual(self.cliente.get("/ventas?limite=101").status_code, 422)
        self.assertIn("COMBO", {p["sku"] for p in self.cliente.get("/productos").json()})

    def test_muestra_repetible(self):
        inicializar(demo=True, database_url=self.url)
        productos, canales = obtener_metricas(date(2026, 9, 1), date(2026, 11, 30), self.url)
        self.assertEqual(sum(fila["registradas"] for fila in canales), 910)
        self.assertEqual(productos[0]["producto"], "Combo café + sánguche")
        self.assertEqual(sum(fila["ventas"] for fila in productos), sum(fila["activas"] for fila in canales))

    def test_anulacion_afecta_ventas_y_conserva_indicador(self):
        dia = date(2027, 1, 12)
        _, canales = obtener_metricas(dia, dia, self.url)
        anuladas_previas = sum(fila["anuladas"] for fila in canales)
        alta = self.cliente.post("/ventas", json={
            "fecha": dia.isoformat(), "producto_sku": "BROWN", "canal": "recojo",
            "unidades": 2, "precio_unitario": "8.00",
        })
        self.assertEqual(alta.status_code, 201, alta.text)
        ruta = alta.headers["location"]
        productos, canales = obtener_metricas(dia, dia, self.url)
        self.assertEqual(productos[0]["unidades"], 2)
        self.assertEqual(canales[0]["ticket_medio"], Decimal("16.00"))

        self.assertEqual(self.cliente.delete(ruta).status_code, 200)
        productos, canales = obtener_metricas(dia, dia, self.url)
        self.assertEqual(productos, [])
        self.assertEqual(canales[0]["anuladas"], anuladas_previas + 1)
        self.assertEqual(canales[0]["tasa_anulacion_pct"], Decimal("100.00"))
        self.assertIsNone(canales[0]["ticket_medio"])
