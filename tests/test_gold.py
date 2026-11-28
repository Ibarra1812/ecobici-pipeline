"""US-4 — capa gold."""

import pandas as pd
import pytest

from src import config, gold
from src.io_parquet import validar_esquema
from src.silver import tipar


def _viajes(*filas):
    base = dict(id_viaje="1", fecha_hora_inicio="2019-03-15 08:42:10", fecha_hora_fin="2019-03-15 09:01:55",
                duracion_seg=1185, id_estacion_origen=14, nombre_estacion_origen="PACIFICO", id_estacion_destino=33,
                nombre_estacion_destino="FACULTAD DE MEDICINA", id_usuario="604512", anio_fuente=2019)
    return tipar(pd.DataFrame([base | f for f in filas]), config.ESQUEMA_VIAJES)


def test_cp_us4_01_dim_fecha_continua_y_en_castellano():
    v = _viajes({"fecha_hora_inicio": "2019-03-15 08:00:00"}, {"id_viaje": "2", "fecha_hora_inicio": "2019-03-17 23:00:00"})
    d = gold.construir_dim_fecha(v)
    validar_esquema(d, config.ESQUEMA_DIM_FECHA, "dim_fecha")
    assert d["fecha_key"].tolist() == [20190315, 20190316, 20190317]
    assert d["dia_semana"].tolist() == ["viernes", "sábado", "domingo"]
    assert d["es_fin_de_semana"].tolist() == [False, True, True]
    assert d.loc[0, ["anio", "mes", "dia"]].tolist() == [2019, 3, 15]


def test_cp_us4_02_dim_estacion_nombre_mas_reciente_y_rango_de_anios():
    v = _viajes(
        {"anio_fuente": 2016, "id_estacion_destino": 14, "nombre_estacion_destino": "ZOOLOGICO"},
        {"id_viaje": "2", "anio_fuente": 2024, "id_estacion_origen": 14, "nombre_estacion_origen": "ECOPARQUE"},
    )
    d = gold.construir_dim_estacion(v).set_index("id_estacion")
    validar_esquema(d.reset_index(), config.ESQUEMA_DIM_ESTACION, "dim_estacion")
    assert d.loc[14].tolist() == ["ECOPARQUE", 2016, 2024]
    assert d.loc[33].tolist() == ["FACULTAD DE MEDICINA", 2024, 2024]  # solo aparece en 2024


def test_cp_us4_03_rango_etario_en_los_bordes():
    edades = pd.Series([16, 25, 26, 35, 36, 50, 51, 90, None], dtype="Int64")
    assert gold.rango_etario(edades).tolist() == ["16-25", "16-25", "26-35", "26-35", "36-50", "36-50", "51+", "51+",
                                                  "DESCONOCIDO"]


def test_dim_usuario():
    u = tipar(pd.DataFrame([dict(id_usuario="604512", genero="F", edad=29, fecha_alta="2019-02-01 17:20:00",
                                 anio_fuente=2019)]), config.ESQUEMA_USUARIOS)
    d = gold.construir_dim_usuario(u)
    validar_esquema(d, config.ESQUEMA_DIM_USUARIO, "dim_usuario")
    assert d.iloc[0].tolist() == ["604512", "F", 29, "26-35", 2019]


def test_cp_us4_04_fact_columnas_derivadas():
    v = _viajes({}, {"id_viaje": "2", "fecha_hora_inicio": "2019-03-15 23:59:00", "id_estacion_destino": 14,
                     "id_usuario": None, "duracion_seg": 0})
    f = gold.construir_fact_viajes(v)
    validar_esquema(f, config.ESQUEMA_FACT_VIAJES, "fact_viajes")
    assert f["fecha_key"].tolist() == [20190315, 20190315]
    assert f["hora_inicio"].tolist() == [8, 23]
    assert f["duracion_min"].tolist() == [19.8, 0.0]
    assert f["es_circular"].tolist() == [False, True]
    assert pd.isna(f.loc[1, "id_usuario"])


def test_cp_us4_05_verificar_detecta_estacion_inexistente():
    v = _viajes({})
    dims = dict(dim_fecha=gold.construir_dim_fecha(v), dim_estacion=gold.construir_dim_estacion(v))
    fact = gold.construir_fact_viajes(v)
    gold.verificar(fact, filas_silver=1, **dims)
    fact.loc[0, "id_estacion_destino"] = 999
    with pytest.raises(AssertionError, match="estación"):
        gold.verificar(fact, filas_silver=1, **dims)
    with pytest.raises(AssertionError, match="filas"):
        gold.verificar(gold.construir_fact_viajes(v), filas_silver=2, **dims)


def test_huerfanos_de_usuario_por_anio():
    v = _viajes({}, {"id_viaje": "2", "id_usuario": "X"}, {"id_viaje": "3", "id_usuario": None})
    dim_u = pd.DataFrame({"id_usuario": pd.Series(["604512"], dtype="string")})
    t = gold.huerfanos_de_usuario(gold.construir_fact_viajes(v), dim_u)
    assert t.iloc[0][["anio", "viajes_con_usuario", "sin_match", "usuarios_distintos_sin_match"]].tolist() == [2019, 2, 1, 1]


def test_dim_estacion_anio_conserva_el_nombre_de_cada_anio():
    # id 1 reasignado: FACULTAD DE DERECHO en 2016, ERRONEA en 2019
    v = _viajes(
        {"anio_fuente": 2016, "id_estacion_origen": 1, "nombre_estacion_origen": "FACULTAD DE DERECHO"},
        {"id_viaje": "2", "anio_fuente": 2016, "id_estacion_origen": 1, "nombre_estacion_origen": "FACULTAD DE DERECHO"},
        {"id_viaje": "3", "anio_fuente": 2019, "id_estacion_origen": 1, "nombre_estacion_origen": "ERRONEA"},
    )
    d = gold.construir_dim_estacion_anio(v)
    validar_esquema(d, config.ESQUEMA_DIM_ESTACION_ANIO, "dim_estacion_anio")
    nombres = d[d["id_estacion"] == 1].set_index("anio")["nombre_estacion"].to_dict()
    assert nombres == {2016: "FACULTAD DE DERECHO", 2019: "ERRONEA"}
    assert d[["id_estacion", "anio"]].duplicated().sum() == 0
    # dim_estacion sigue la consigna: una fila por id, nombre más reciente
    assert gold.construir_dim_estacion(v).set_index("id_estacion").loc[1, "nombre_estacion"] == "ERRONEA"
