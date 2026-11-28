"""US-3 — capa silver. DataFrames sintéticos con las columnas originales de cada año."""

import pandas as pd
import pytest

from src import config, silver
from src.io_parquet import validar_esquema


def _bronze_viajes(anio: int, filas: list[dict]) -> pd.DataFrame:
    """Arma un bronze del año con las columnas del mapeo (todo texto)."""
    base = {
        2016: {"fecha_origen_recorrido": "2016-03-15 08:00:00", "fecha_destino_recorrido": "2016-03-15 08:10:00",
               "duracion_recorrido": "0 days 00:99:00.000000000"},
        2019: {"Id_recorrido": "1BAEcobici", "fecha_origen_recorrido": "2019-03-15 08:00:00",
               "fecha_destino_recorrido": "2019-03-15 08:10:00", "duracion_recorrido": "600",
               "id_usuario": "6243BAEcobici"},
        2024: {"id_recorrido": "20428222", "fecha_origen_recorrido": "2024-03-15 08:00:00",
               "fecha_destino_recorrido": "2024-03-15 08:10:00", "duracion_recorrido": "600",
               "id_usuario": "992557.0"},
    }[anio]
    estaciones = {"id_estacion_origen": "14", "nombre_estacion_origen": "Pacifico",
                  "id_estacion_destino": "33", "nombre_estacion_destino": "Facultad de Medicina"}
    if anio == 2019:
        estaciones |= {"id_estacion_origen": "14BAEcobici", "id_estacion_destino": "33BAEcobici"}
    return pd.DataFrame([{**base, **estaciones, **f} for f in filas], dtype="string")


def _viaje(**kw) -> dict:
    """Fila ya en esquema canónico, para probar calidad."""
    fila = dict(id_viaje="1", fecha_hora_inicio=pd.Timestamp("2019-01-01 10:00"),
                fecha_hora_fin=pd.Timestamp("2019-01-01 10:20"), duracion_seg=1200,
                id_estacion_origen=1, nombre_estacion_origen="A", id_estacion_destino=2,
                nombre_estacion_destino="B", id_usuario="9", anio_fuente=2019)
    return fila | kw


def _viajes(*filas) -> pd.DataFrame:
    return silver.tipar(pd.DataFrame(filas), config.ESQUEMA_VIAJES)


# ---------------------------------------------------------------- CA-1 esquema
def test_cp_us3_01_validar_esquema_nombra_la_columna():
    df = _viajes(_viaje())
    validar_esquema(df, config.ESQUEMA_VIAJES, "viajes")
    df["duracion_seg"] = df["duracion_seg"].astype("float64")
    with pytest.raises(TypeError, match="duracion_seg"):
        validar_esquema(df, config.ESQUEMA_VIAJES, "viajes")


@pytest.mark.parametrize("anio", config.ANIOS)
def test_cp_us3_02_cada_anio_llega_al_esquema_canonico(anio):
    df = silver.transformar_viajes(_bronze_viajes(anio, [{}]), anio)
    validar_esquema(df, config.ESQUEMA_VIAJES, f"viajes {anio}")  # no lanza
    assert df["anio_fuente"].iloc[0] == anio
    assert df["fecha_hora_inicio"].iloc[0] == pd.Timestamp(f"{anio}-03-15 08:00:00")


# ---------------------------------------------------------------- CA-2 mapeo / columnas faltantes
def test_cp_us3_03_2016_id_sintetico_duracion_por_fechas_y_sin_usuario():
    df = silver.transformar_viajes(_bronze_viajes(2016, [{}, {}, {}]), 2016)
    assert df["id_viaje"].tolist() == ["2016-1", "2016-2", "2016-3"]
    assert df["duracion_seg"].tolist() == [600] * 3  # no la informada (99 min)
    assert df["id_usuario"].isna().all()


def test_cp_us3_03b_2016_sin_fin_deja_duracion_nula():
    df = silver.transformar_viajes(_bronze_viajes(2016, [{"fecha_destino_recorrido": None}]), 2016)
    assert pd.isna(df["fecha_hora_fin"].iloc[0]) and pd.isna(df["duracion_seg"].iloc[0])


def test_cp_us3_04_limpieza_de_ids_y_duracion():
    d19 = silver.transformar_viajes(_bronze_viajes(2019, [{"duracion_recorrido": "2,814"}]), 2019)
    assert d19.loc[0, "id_viaje"] == "1"
    assert d19.loc[0, "id_usuario"] == "6243"
    assert d19.loc[0, "id_estacion_origen"] == 14
    assert d19.loc[0, "duracion_seg"] == 2814
    d24 = silver.transformar_viajes(_bronze_viajes(2024, [{}]), 2024)
    assert d24.loc[0, "id_usuario"] == "992557"


def test_fecha_con_formato_inesperado_queda_nat():
    df = silver.transformar_viajes(_bronze_viajes(2019, [{"fecha_origen_recorrido": "15/03/2019 08:00"}]), 2019)
    assert pd.isna(df.loc[0, "fecha_hora_inicio"])


# ---------------------------------------------------------------- CA-3 normalización
def test_cp_us3_05_normalizar_estacion():
    s = pd.Series(["  Pacifico ", "PACIFICO", "Pacífico", "005 - Plaza  Italia", "Peña", None, "  ",
                   "288- 11 de septiembre", "- Ciudad Universitaria II", "112 - 9 de Julio", "9 de Julio"],
                  dtype="string")
    assert silver.normalizar_estacion(s).tolist() == ["PACIFICO", "PACIFICO", "PACIFICO", "PLAZA ITALIA",
                                                      "PEÑA", pd.NA, pd.NA, "11 DE SEPTIEMBRE",
                                                      "CIUDAD UNIVERSITARIA II", "9 DE JULIO", "9 DE JULIO"]


def test_cp_us3_06_normalizar_genero():
    s = pd.Series(["FEMALE", "Female", "F", "Femenino", " male ", "OTHER", "Otro", "X", "", None, "??"], dtype="string")
    assert silver.normalizar_genero(s).tolist() == ["F", "F", "F", "F", "M", "OTRO", "OTRO", "OTRO",
                                                    "DESCONOCIDO", "DESCONOCIDO", "DESCONOCIDO"]


# ---------------------------------------------------------------- CA-4 calidad viajes
def _motivos(df):
    validos, cuarentena = silver.aplicar_calidad(df)
    assert len(validos) + len(cuarentena) == len(df)
    return validos, dict(zip(cuarentena["id_viaje"], cuarentena["motivo"]))


def test_cp_us3_07_una_regla_por_fila():
    df = _viajes(
        _viaje(id_viaje="ok"),
        _viaje(id_viaje="r1", fecha_hora_fin=pd.NaT, duracion_seg=None),
        _viaje(id_viaje="r2", id_estacion_destino=None),
        _viaje(id_viaje="r3", fecha_hora_fin=pd.Timestamp("2019-01-01 09:00"), duracion_seg=-3600),
        _viaje(id_viaje="r4", fecha_hora_fin=pd.Timestamp("2019-01-03 10:00"), duracion_seg=172_800),
        _viaje(id_viaje="ok"),
    )
    validos, motivos = _motivos(df)
    assert validos["id_viaje"].tolist() == ["ok"]
    assert motivos == {"r1": "FECHA_INVALIDA", "r2": "ESTACION_NULA", "r3": "FIN_ANTERIOR_A_INICIO",
                       "r4": "DURACION_MAYOR_24H", "ok": "DUPLICADO"}
    _, cuarentena = silver.aplicar_calidad(df)
    validar_esquema(cuarentena, config.ESQUEMA_VIAJES_CUARENTENA, "cuarentena")


def test_cp_us3_08_primer_motivo_gana():
    df = _viajes(_viaje(id_viaje="x", fecha_hora_inicio=pd.NaT, id_estacion_origen=None, duracion_seg=99_999))
    assert _motivos(df)[1] == {"x": "FECHA_INVALIDA"}


def test_cp_us3_09_limite_de_24_horas_y_duracion_cero():
    df = _viajes(_viaje(id_viaje="24h", duracion_seg=86_400), _viaje(id_viaje="mas", duracion_seg=86_401),
                 _viaje(id_viaje="cero", duracion_seg=0, fecha_hora_fin=pd.Timestamp("2019-01-01 10:00")))
    validos, motivos = _motivos(df)
    assert sorted(validos["id_viaje"]) == ["24h", "cero"]
    assert motivos == {"mas": "DURACION_MAYOR_24H"}


def test_cp_us3_10_duplicado_conserva_la_primera_aparicion():
    df = _viajes(_viaje(id_viaje="7", anio_fuente=2019), _viaje(id_viaje="7", anio_fuente=2024))
    validos, motivos = _motivos(df)
    assert validos["anio_fuente"].tolist() == [2019] and motivos == {"7": "DUPLICADO"}


# ---------------------------------------------------------------- CA-5 usuarios
def _bronze_usuarios(anio, filas):
    idcol = "ID_usuario" if anio == 2019 else "id_usuario"
    base = {idcol: "1", "genero_usuario": "FEMALE", "edad_usuario": "30", "fecha_alta": "2019-02-01",
            "hora_alta": "17:20:00"}
    return pd.DataFrame([base | {(idcol if k == "id" else k): v for k, v in f.items()} for f in filas], dtype="string")


def test_cp_us3_11_usuario_repetido_gana_el_alta_mas_reciente():
    df = pd.concat([
        silver.transformar_usuarios(_bronze_usuarios(2019, [{"id": "5", "fecha_alta": "2019-02-01"}]), 2019),
        silver.transformar_usuarios(_bronze_usuarios(2024, [{"id": "5", "fecha_alta": "2024-06-01"},
                                                            {"id": None}]), 2024),
    ], ignore_index=True)
    validos, cuarentena = silver.calidad_usuarios(df)
    assert validos["anio_fuente"].tolist() == [2024]
    assert sorted(cuarentena["motivo"]) == ["DUPLICADO", "ID_NULO"]
    validar_esquema(validos, config.ESQUEMA_USUARIOS, "usuarios")
    validar_esquema(cuarentena, config.ESQUEMA_USUARIOS_CUARENTENA, "usuarios_cuarentena")


def test_cp_us3_12_edades_fuera_de_rango_quedan_nulas():
    filas = [{"id": str(i), "edad_usuario": e} for i, e in enumerate(["15", "16", "90", "91", "NA", "2021"])]
    df = silver.transformar_usuarios(_bronze_usuarios(2019, filas), 2019)
    assert df["edad"].tolist() == [pd.NA, 16, 90, pd.NA, pd.NA, pd.NA]


def test_cp_us3_13_alta_2016_en_formato_12_horas():
    df = silver.transformar_usuarios(_bronze_usuarios(2016, [
        {"fecha_alta": "01-01-16", "hora_alta": "3:45:19 PM"},
        {"id": "2", "fecha_alta": "31-12-16", "hora_alta": "12:05:00 AM"},
    ]), 2016)
    assert df["fecha_alta"].tolist() == [pd.Timestamp("2016-01-01 15:45:19"), pd.Timestamp("2016-12-31 00:05:00")]
    validar_esquema(df, config.ESQUEMA_USUARIOS, "usuarios 2016")


def test_genero_y_anio_en_usuarios():
    df = silver.transformar_usuarios(_bronze_usuarios(2016, [{"genero_usuario": "M", "fecha_alta": "01-01-16",
                                                              "hora_alta": "1:00:00 AM"}]), 2016)
    assert df.loc[0, "genero"] == "M" and df.loc[0, "anio_fuente"] == 2016


# ---------------------------------------------------------------- CA-6 conciliación
def test_cp_us3_14_conciliacion_detecta_perdidas():
    validos = _viajes(_viaje(id_viaje="a"), _viaje(id_viaje="b"))
    cuarentena = silver.aplicar_calidad(_viajes(_viaje(id_viaje="c", fecha_hora_inicio=pd.NaT)))[1]
    tabla = silver.conciliar({2019: 3}, validos, cuarentena)
    assert tabla.loc[0, ["bronze", "silver", "cuarentena"]].tolist() == [3, 2, 1]
    with pytest.raises(AssertionError, match="2019"):
        silver.conciliar({2019: 4}, validos, cuarentena)
