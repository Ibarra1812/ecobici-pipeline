"""Capa bronze: copia fiel de data/raw en Parquet. ¿Qué llegó?

Sin limpieza, sin tipos, sin renombrar. Solo se agregan tres columnas de metadatos.
"""

import logging
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import BinaryIO

import pandas as pd
import pyarrow as pa

from src import config, io_parquet

log = logging.getLogger(__name__)

# Lectura fiel: todo texto; solo la celda vacía es nulo. Con los valores por defecto pandas
# convertiría "NA", "null", "None"… en nulos, y eso ya es interpretar el dato (DECISIONES).
# utf-8-sig descarta el BOM (marca de codificación, no dato) de los archivos 2024.
OPCIONES_LECTURA = dict(dtype=str, keep_default_na=False, na_values=[""], encoding="utf-8-sig")


def _csvs_en_zip(z: zipfile.ZipFile) -> list[str]:
    """CSV de datos dentro del ZIP, sin carpetas ni archivos ocultos (p. ej. __MACOSX/._x.csv)."""
    return [
        n for n in z.namelist()
        if n.lower().endswith(".csv")
        and not n.startswith("__MACOSX/")
        and not PurePosixPath(n).name.startswith(".")
    ]


def abrir_origen(ruta: Path) -> tuple[BinaryIO, str]:
    """Abre el archivo raw en binario. Para un ZIP devuelve el único CSV de datos que contiene."""
    if ruta.suffix.lower() != ".zip":
        return open(ruta, "rb"), ruta.name
    z = zipfile.ZipFile(ruta)
    csvs = _csvs_en_zip(z)
    if len(csvs) != 1:
        z.close()
        motivo = "más de un CSV" if csvs else "ningún CSV"
        raise ValueError(f"{ruta.name}: el ZIP tiene {motivo}: {z.namelist()}")
    return z.open(csvs[0]), csvs[0]


def ingestar_archivo(ruta: Path, anio: int, destino: Path, chunksize: int = config.CHUNKSIZE) -> int:
    """Ingesta un archivo raw a destino/anio=<anio>/data.parquet. Devuelve las filas escritas."""
    fecha_ingesta = datetime.now().isoformat(timespec="seconds")
    flujo, interno = abrir_origen(ruta)
    filas = 0
    with flujo:
        lector = pd.read_csv(flujo, chunksize=chunksize, **OPCIONES_LECTURA)
        primero = next(lector)
        # Esquema explícito todo-string: un chunk con una columna toda vacía no cambia el tipo.
        esquema = pa.schema([(c, pa.string()) for c in [*primero.columns, *config.METADATOS]])
        with io_parquet.escritor(destino / f"anio={anio}", esquema) as w:
            for chunk in _con_primero(primero, lector):
                chunk["_archivo_origen"] = ruta.name
                chunk["_fecha_ingesta"] = fecha_ingesta
                chunk["_anio"] = str(anio)
                w.write_table(pa.Table.from_pandas(chunk, schema=esquema, preserve_index=False))
                filas += len(chunk)
    log.info("bronze %s (%s) → %s filas", ruta.name, interno, f"{filas:,}".replace(",", "."))
    return filas


def _con_primero(primero, resto):
    yield primero
    yield from resto


def columnas_originales(ruta: Path) -> list[str]:
    flujo, _ = abrir_origen(ruta)
    with flujo:
        return list(pd.read_csv(flujo, nrows=0, **OPCIONES_LECTURA).columns)


def verificar(ruta: Path, anio: int, destino: Path, filas_leidas: int, filas_tarea_1: int | None = None) -> None:
    """Corta si bronze no es fiel al original; avisa si la fuente cambió desde la Tarea 1."""
    carpeta = destino / f"anio={anio}"
    filas = io_parquet.contar_filas(carpeta)
    assert filas == filas_leidas, f"{ruta.name}: bronze tiene {filas} filas, se leyeron {filas_leidas}"
    columnas = io_parquet.columnas(carpeta)
    esperadas = columnas_originales(ruta) + config.METADATOS
    assert columnas == esperadas, f"{ruta.name}: columnas {columnas} ≠ {esperadas}"
    if filas_tarea_1 is not None and filas != filas_tarea_1:
        log.warning("%s: %s filas, la Tarea 1 relevó %s (¿cambió la fuente?)", ruta.name, filas, filas_tarea_1)


def ejecutar() -> dict[str, dict[int, int]]:
    """Ingesta los recorridos y usuarios de todos los años. Devuelve las filas por dataset y año."""
    resultado: dict[str, dict[int, int]] = {}
    for dataset, archivos in (("recorridos", config.RAW_RECORRIDOS), ("usuarios", config.RAW_USUARIOS)):
        resultado[dataset] = {}
        for anio, nombre in archivos.items():
            ruta = config.RAW / nombre
            destino = config.BRONZE / dataset
            filas = ingestar_archivo(ruta, anio, destino)
            verificar(ruta, anio, destino, filas, config.FILAS_TAREA_1[dataset].get(anio))
            resultado[dataset][anio] = filas
    return resultado
