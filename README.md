# CRUD y análisis de ventas de una cafetería

API en **Python y FastAPI** con **PostgreSQL 16**. Las operaciones de ventas se ejecutan en funciones **PL/pgSQL**. El mismo proyecto incluye datos sintéticos y un reporte reproducible de popularidad, ticket medio y anulaciones.

El caso simula una cafetería de Lima que vende por salón, recojo y delivery. Usa soles peruanos y un catálogo de seis productos. Cada fila registra una venta de un producto con una o varias unidades. La muestra contiene **910 registros** entre el 1 de septiembre y el 30 de noviembre de 2026.

[Ver el análisis y las tres respuestas](docs/analisis.md)

## Puesta en marcha

Requisitos: Python 3.11 o superior y Docker con Docker Compose. También puedes usar una instancia existente de PostgreSQL 16 configurando `DATABASE_URL`.

```bash
git clone https://github.com/Maxi-ING/CRUD-analisis.git
cd CRUD-analisis
```

**Windows (PowerShell)**

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS y Linux**

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
```

Desde la raíz del repositorio, con el entorno virtual activo:

```bash
python -m pip install -r requirements.txt
docker compose up -d --wait
python -m app.inicializar --demo
python -m uvicorn app.main:app
```

Abre [Swagger en localhost](http://127.0.0.1:8000/docs) y prueba las operaciones con **Try it out**. Si ya tienes un servidor PostgreSQL, omite Docker y apunta `DATABASE_URL` a una base que puedas inicializar. Si el puerto local 5432 está ocupado, cambia `POSTGRES_PORT` y el puerto en `DATABASE_URL` al mismo valor. Si PowerShell bloquea la activación, ejecuta los comandos Python con `.\.venv\Scripts\python.exe`.

`python -m app.inicializar` aplica el esquema y las funciones. La opción `--demo` añade el catálogo ficticio y sus ventas. Puedes volver a cargar la muestra sin duplicar sus registros ni sustituir cambios hechos sobre ellos.

## API de ventas

| Acción | Método y ruta | Resultado |
| --- | --- | --- |
| Consultar catálogo | `GET /productos` | Lista los SKU, nombres y categorías. |
| Crear | `POST /ventas` | Devuelve `201`, la fila creada y su ruta en `Location`. |
| Listar | `GET /ventas` | Por defecto lista ventas activas. Admite `estado=activas`, `anuladas` o `todas`, más `limite` y `offset`. |
| Consultar por ID | `GET /ventas/{id}` | Devuelve una venta activa. Usa `?incluir_anuladas=true` para consultar una anulada. |
| Actualizar | `PUT /ventas/{id}` | Sustituye los cinco campos editables de una venta activa. |
| Anular | `DELETE /ventas/{id}` | Devuelve la fila con la fecha de anulación. |
| Restaurar | `PATCH /ventas/{id}/restaurar` | Devuelve la misma fila como activa. |

Ejemplo de cuerpo para `POST` y `PUT`:

```json
{
  "fecha": "2026-12-01",
  "producto_sku": "COMBO",
  "canal": "delivery",
  "unidades": 2,
  "precio_unitario": "18.00"
}
```

Crea una venta y conserva el ID de la respuesta. Consulta ese ID, edita `unidades` con `PUT`, anula la venta y vuelve a consultarla con `?incluir_anuladas=true`. Finalmente, restáurala y consulta el mismo ID otra vez. La API responde con `404` cuando la fila no está disponible para la operación, `422` para datos inválidos y `503` si PostgreSQL está inaccesible o el esquema requiere inicialización. La API sirve como demo local y carece de autenticación.

## Modelo de datos y borrado lógico

```mermaid
erDiagram
    PRODUCTOS ||--o{ VENTAS : referencia
    PRODUCTOS {
        text sku PK
        text nombre
        text categoria
    }
    VENTAS {
        bigint id PK
        text producto_sku FK
        date fecha
        text canal
        int unidades
        numeric precio_unitario
        timestamptz creada_en
        timestamptz actualizada_en
        timestamptz anulada_en
        text codigo_demo UK
    }
```

| Campo | Significado |
| --- | --- |
| `fecha` | Día comercial utilizado para filtrar el reporte. |
| `producto_sku` | Referencia obligatoria al catálogo. |
| `canal` | `salon`, `recojo` o `delivery`. |
| `unidades` | Entre 1 y 200 por registro. |
| `precio_unitario` | Precio en soles aplicado al registrar la venta. PostgreSQL lo guarda como `numeric(9,2)` y la API lo devuelve como cadena decimal. |
| `creada_en`, `actualizada_en` | Fechas de creación y última modificación, con zona horaria. |
| `anulada_en` | `NULL` indica una venta activa. Una fecha indica una venta anulada. |
| `codigo_demo` | Identificador interno para evitar duplicados al cargar la muestra. |

La petición HTTP `DELETE` ejecuta un **`UPDATE`** en PL/pgSQL que asigna `anulada_en` y conserva el ID y el contenido de la venta. Restaurar vuelve a poner el campo en `NULL`. Repetir cualquiera de las dos operaciones conserva el estado y sus fechas. Las métricas de ventas excluyen las filas anuladas y la tasa de anulación las cuenta. El modelo conserva el estado actual y la última modificación de cada fila. Un historial de cada transición requeriría una tabla de auditoría.

## Reproducir el análisis

```bash
python -m app.analisis
python -m app.analisis --desde 2026-10-01 --hasta 2026-10-31
```

El comando devuelve tablas Markdown calculadas directamente en PostgreSQL. Ambas fechas se incluyen. Sin argumentos usa el periodo completo de la muestra. Consulta las preguntas, los resultados y sus límites en el [informe de análisis](docs/analisis.md).

## Pruebas de integración

Las pruebas comprueban la API y las métricas contra PostgreSQL. Usa una base independiente, ya que las pruebas crean ventas allí. Con la instancia Docker de ejemplo activa:

```bash
python -m pip install -r requirements-dev.txt
docker compose exec db createdb -U cafeteria cafeteria_test
```

Asigna esta URL a la variable `TEST_DATABASE_URL`. En PowerShell, usa `$env:TEST_DATABASE_URL = "postgresql://cafeteria:cafeteria_demo@127.0.0.1:5432/cafeteria_test"`. En Bash, usa `export TEST_DATABASE_URL="postgresql://cafeteria:cafeteria_demo@127.0.0.1:5432/cafeteria_test"`. Ajusta el puerto si lo cambiaste.

```bash
python -m unittest discover -s tests -v
```

## Código fuente

| Ruta | Contenido |
| --- | --- |
| [app/main.py](app/main.py) | Rutas HTTP, modelos y validación de entradas. |
| [app/db.py](app/db.py) y [app/inicializar.py](app/inicializar.py) | Conexión por variables de entorno y carga transaccional. |
| [sql/01_esquema.sql](sql/01_esquema.sql) | Tablas, restricciones, relación e índices. |
| [sql/02_crud.sql](sql/02_crud.sql) | Funciones PL/pgSQL de registro, consulta, actualización y anulación. |
| [sql/03_analisis.sql](sql/03_analisis.sql) y [app/analisis.py](app/analisis.py) | Agregaciones SQL y salida Markdown. |
| [sql/04_demo.sql](sql/04_demo.sql) | Catálogo y generación de datos sintéticos. |
| [tests/test_integracion.py](tests/test_integracion.py) | Pruebas de CRUD, validación, carga repetible y efecto de la anulación. |

Referencias técnicas: [PostgreSQL 16 y PL/pgSQL](https://www.postgresql.org/docs/16/plpgsql.html), [PostgreSQL y RETURNING](https://www.postgresql.org/docs/16/dml-returning.html) y [Psycopg 3](https://www.psycopg.org/psycopg3/docs/basic/usage.html).
