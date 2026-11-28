"""US-2 — capa bronze. Archivos sintéticos chicos en tmp_path."""

import zipfile

import pandas as pd
import pytest

from src import bronze

CSV = 'id,duracion,edad,nombre\n"007","2,814",NA,  Pacifico \n2,10,,X\n3,11,40,Y\n4,12,41,Z\n5,13,42,W\n'


def _zip(ruta, archivos: dict[str, str]):
    with zipfile.ZipFile(ruta, "w") as z:
        for nombre, contenido in archivos.items():
            z.writestr(nombre, contenido)
    return ruta


def _leer(destino, anio=2019):
    return pd.read_parquet(destino / f"anio={anio}" / "data.parquet")


def test_cp_us2_01_lee_directo_del_zip(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"datos.csv": CSV})
    filas = bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")
    assert filas == 5
    assert not (tmp_path / "datos.csv").exists()  # no se descomprimió a disco


def test_cp_us2_02_elige_el_csv_correcto_si_hay_varios(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"__MACOSX/._datos.csv": "basura", "LEEME.txt": "x", "datos.csv": CSV})
    assert bronze.ingestar_archivo(ruta, 2019, tmp_path / "out") == 5


def test_cp_us2_02b_zip_ambiguo_falla(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"a.csv": CSV, "b.csv": CSV})
    with pytest.raises(ValueError, match="más de un CSV"):
        bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")


def test_cp_us2_03_valores_literales(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"datos.csv": CSV})
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")
    df = _leer(tmp_path / "out")
    fila = df.iloc[0]
    assert fila["id"] == "007"
    assert fila["duracion"] == "2,814"
    assert fila["edad"] == "NA"  # texto del origen, no nulo
    assert fila["nombre"] == "  Pacifico "  # sin trim
    assert pd.isna(df.iloc[1]["edad"])  # celda vacía → nulo


def test_cp_us2_04_columnas_y_metadatos(tmp_path):
    ruta = _zip(tmp_path / "recorridos-x.zip", {"datos.csv": CSV})
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")
    df = _leer(tmp_path / "out")
    assert list(df.columns) == ["id", "duracion", "edad", "nombre", "_archivo_origen", "_fecha_ingesta", "_anio"]
    assert all(pd.api.types.is_string_dtype(t) for t in df.dtypes)
    assert set(df["_archivo_origen"]) == {"recorridos-x.zip"}
    assert set(df["_anio"]) == {"2019"}
    assert df["_fecha_ingesta"].str.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d").all()


def test_cp_us2_05_chunks_conservan_filas_y_orden(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"datos.csv": CSV})
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out", chunksize=2)
    assert _leer(tmp_path / "out")["id"].tolist() == ["007", "2", "3", "4", "5"]


def test_cp_us2_05b_chunk_con_columna_toda_vacia(tmp_path):
    # el 2º chunk tiene 'edad' toda vacía: no debe cambiar el esquema
    ruta = _zip(tmp_path / "rec.zip", {"d.csv": "a,edad\n1,30\n2,31\n3,\n4,\n"})
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out", chunksize=2)
    assert _leer(tmp_path / "out")["edad"].isna().sum() == 2


def test_cp_us2_06_idempotente(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"datos.csv": CSV})
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")
    carpeta = tmp_path / "out" / "anio=2019"
    assert [p.name for p in carpeta.iterdir()] == ["data.parquet"]
    assert len(_leer(tmp_path / "out")) == 5


def test_cp_us2_07_csv_plano_con_bom(tmp_path):
    ruta = tmp_path / "usuarios.csv"
    ruta.write_bytes("\ufeffid_usuario,edad\r\n1,30\r\n".encode("utf-8"))
    bronze.ingestar_archivo(ruta, 2024, tmp_path / "out")
    df = _leer(tmp_path / "out", 2024)
    assert df.columns[0] == "id_usuario"
    assert df.iloc[0]["edad"] == "30"


def test_verificar_detecta_diferencia(tmp_path):
    ruta = _zip(tmp_path / "rec.zip", {"datos.csv": CSV})
    bronze.ingestar_archivo(ruta, 2019, tmp_path / "out")
    bronze.verificar(ruta, 2019, tmp_path / "out", filas_leidas=5)
    with pytest.raises(AssertionError):
        bronze.verificar(ruta, 2019, tmp_path / "out", filas_leidas=6)
