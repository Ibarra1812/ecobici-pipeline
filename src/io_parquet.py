"""Lectura y escritura de tablas Parquet, compartida por todas las capas.

Cada tabla es una carpeta con un único `data.parquet`. Se escribe primero un `.tmp` y después
se reemplaza el definitivo (`os.replace` es atómico): una re-ejecución siempre pisa el archivo
anterior (idempotencia) y si el proceso se corta no queda un Parquet a medio escribir.
"""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ARCHIVO = "data.parquet"


@contextmanager
def escritor(carpeta: Path, esquema: pa.Schema) -> Iterator[pq.ParquetWriter]:
    """ParquetWriter que escribe a un temporal y lo publica solo si todo salió bien."""
    carpeta.mkdir(parents=True, exist_ok=True)
    final = carpeta / ARCHIVO
    temporal = carpeta / (ARCHIVO + ".tmp")
    writer = pq.ParquetWriter(temporal, esquema)
    try:
        yield writer
        writer.close()
        os.replace(temporal, final)
    except BaseException:
        writer.close()
        temporal.unlink(missing_ok=True)
        raise


def guardar(df: pd.DataFrame, carpeta: Path) -> Path:
    """Guarda un DataFrame completo de forma atómica."""
    tabla = pa.Table.from_pandas(df, preserve_index=False)
    with escritor(carpeta, tabla.schema) as w:
        w.write_table(tabla)
    return carpeta / ARCHIVO


def leer(carpeta: Path, columnas: list[str] | None = None) -> pd.DataFrame:
    return pd.read_parquet(carpeta / ARCHIVO, columns=columnas)


def contar_filas(carpeta: Path) -> int:
    """Filas de la tabla leyendo solo los metadatos (no carga datos)."""
    return pq.ParquetFile(carpeta / ARCHIVO).metadata.num_rows


def columnas(carpeta: Path) -> list[str]:
    """Nombres de columna leyendo solo los metadatos."""
    return pq.ParquetFile(carpeta / ARCHIVO).schema_arrow.names


def validar_esquema(df: pd.DataFrame, esquema: dict[str, str], nombre: str) -> None:
    """Corta si las columnas o los tipos no son exactamente los del esquema."""
    if list(df.columns) != list(esquema):
        raise TypeError(f"{nombre}: columnas {list(df.columns)} ≠ esquema {list(esquema)}")
    distintos = {c: str(df[c].dtype) for c, t in esquema.items() if str(df[c].dtype) != t}
    if distintos:
        detalle = ", ".join(f"{c}: {real} (esperado {esquema[c]})" for c, real in distintos.items())
        raise TypeError(f"{nombre}: tipos incorrectos → {detalle}")
