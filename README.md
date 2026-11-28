# Pipeline Ecobici — Bronze, Silver y Gold

Pipeline de datos en Python + pandas sobre los viajes del sistema de bicicletas públicas Ecobici
(Ciudad de Buenos Aires), años 2016, 2019 y 2024, con arquitectura medallion:

```
data/raw ──▶ bronze ──▶ silver ──▶ gold ──▶ gold/reportes
 (ZIP/CSV)   copia fiel  esquema único  modelo     5 CSV
             todo texto  + cuarentena   estrella
```

## Requisitos

- **Python 3.14** (probado con 3.14.10).
- Librerías: `pandas` ≥ 3.0 y `pyarrow` ≥ 20 (en `requirements.txt`). Probado con pandas 3.1.1 y pyarrow 26.0.1.
- ~4 GB de RAM libres y ~1 GB de disco para las capas generadas.

```bash
python -m venv .venv
source .venv/bin/activate          # Linux / macOS
# .venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

## Datos de entrada

Descargar del portal de datos abiertos, dataset
[Bicicletas Públicas](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas), los recorridos
(ZIP) y los usuarios (CSV) de cada año, y guardarlos **sin descomprimir ni modificar** en `data/raw/`:

```
data/raw/
├── recorridos-realizados-2016.zip
├── recorridos-realizados-2019.zip
├── recorridos-realizados-2024.zip
├── usuarios-ecobici-2016.csv
├── usuarios_ecobici_2019.csv
└── usuarios_ecobici_2024.csv
```

Los nombres esperados están en `src/config.py` (`RAW_RECORRIDOS`, `RAW_USUARIOS`).

## Ejecución

```bash
python main.py
```

Corre todo de punta a punta, sin pasos manuales (~2-3 minutos):

| Paso | Genera |
| :--- | :--- |
| bronze | `data/bronze/{recorridos,usuarios}/anio=AAAA/data.parquet` |
| silver | `data/silver/{viajes,viajes_cuarentena,usuarios,usuarios_cuarentena}/data.parquet` |
| gold | `data/gold/{dim_fecha,dim_estacion,dim_estacion_anio,dim_usuario,fact_viajes}/data.parquet` |
| reportes | `data/gold/reportes/*.csv` |

Es idempotente: ejecutarlo de nuevo reemplaza cada tabla y produce los mismos resultados.
Si una verificación falla (por ejemplo, la conciliación bronze = silver + cuarentena), el pipeline
se detiene con un error que indica qué no cerró.

## Estructura

```
├── data/              raw/ (entrada) · bronze/ · silver/ · gold/ · gold/reportes/
├── src/
│   ├── config.py      rutas, archivos por año, esquemas y mapeos (todo lo que cambia entre años)
│   ├── io_parquet.py  escritura atómica, lectura, conteo y validación de esquema
│   ├── bronze.py
│   ├── silver.py
│   ├── gold.py        dim_fecha, dim_estacion, dim_estacion_anio, dim_usuario, fact_viajes
│   └── reportes.py
├── tests/             tests automáticos (pytest) con datos sintéticos
├── main.py
├── DECISIONES.md      exploración (Tarea 1), mapeos, resultados y decisiones
└── README.md
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Usan datos sintéticos chicos (no necesitan `data/raw/`) y cubren cada regla de calidad, la
normalización, los mapeos por año, el modelo estrella y los reportes.
