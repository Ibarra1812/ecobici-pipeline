"""US-5 — reportes, sobre un gold sintético chico."""

import pandas as pd
import pytest

from src import config, gold, reportes
from src.silver import tipar


@pytest.fixture
def g():
    def v(i, inicio, o, d, u, seg):
        return dict(id_viaje=str(i), fecha_hora_inicio=inicio, fecha_hora_fin=inicio, duracion_seg=seg,
                    id_estacion_origen=o, nombre_estacion_origen=f"E{o}", id_estacion_destino=d,
                    nombre_estacion_destino=f"E{d}", id_usuario=u, anio_fuente=int(inicio[:4]))
    viajes = tipar(pd.DataFrame([
        v(1, "2019-01-05 10:00", 1, 2, "a", 600),
        v(2, "2019-01-20 10:00", 2, 2, "b", 1200),
        v(3, "2019-02-01 10:00", 3, 3, "a", 300),
        v(4, "2024-03-01 10:00", 1, 1, "zz", 60),   # usuario fuera de dim_usuario
        v(5, "2024-03-02 10:00", 2, 1, None, 60),
        v(6, "2024-03-03 10:00", 2, 3, "b", 900),
    ]), config.ESQUEMA_VIAJES)
    # id 1 reasignado: en 2019 se llamaba VIEJA, en 2024 NUEVA
    viajes.loc[viajes["anio_fuente"] == 2019, "nombre_estacion_origen"] = viajes["nombre_estacion_origen"].where(
        viajes["id_estacion_origen"] != 1, "VIEJA")
    viajes.loc[viajes["anio_fuente"] == 2024, ["nombre_estacion_origen", "nombre_estacion_destino"]] = (
        viajes[["nombre_estacion_origen", "nombre_estacion_destino"]].replace("E1", "NUEVA"))
    usuarios = tipar(pd.DataFrame([
        dict(id_usuario="a", genero="F", edad=20, fecha_alta="2019-01-01", anio_fuente=2019),
        dict(id_usuario="b", genero="M", edad=40, fecha_alta="2019-01-01", anio_fuente=2019),
    ]), config.ESQUEMA_USUARIOS)
    return dict(fact=gold.construir_fact_viajes(viajes), dim_fecha=gold.construir_dim_fecha(viajes),
                dim_estacion_anio=gold.construir_dim_estacion_anio(viajes), dim_usuario=gold.construir_dim_usuario(usuarios))


def test_cp_us5_01_viajes_por_mes(g):
    r = reportes.viajes_por_mes(g["fact"], g["dim_fecha"])
    assert list(r.columns) == ["anio", "mes", "cantidad_viajes"]
    assert r.values.tolist() == [[2019, 1, 2], [2019, 2, 1], [2024, 3, 3]]
    assert r["cantidad_viajes"].sum() == len(g["fact"])


def test_cp_us5_02_top_estaciones_por_anio(g):
    r = reportes.top_estaciones_por_anio(g["fact"], g["dim_fecha"], g["dim_estacion_anio"], n=2)
    assert list(r.columns) == ["anio", "ranking", "nombre_estacion", "cantidad_viajes"]
    # 2019: VIEJA (id 1), E2, E3 con 1 viaje cada una → desempate por nombre: E2, E3
    # 2024: E2 (2), id 1 con el nombre de ese año: NUEVA (1)
    assert r.values.tolist() == [[2019, 1, "E2", 1], [2019, 2, "E3", 1], [2024, 1, "E2", 2], [2024, 2, "NUEVA", 1]]


def test_cp_us5_03_duracion_por_rango_y_genero(g):
    r = reportes.duracion_por_rango_y_genero(g["fact"], g["dim_usuario"])
    assert list(r.columns) == ["rango_etario", "genero", "cantidad_viajes", "duracion_promedio_min"]
    # a (16-25, F): 10 y 5 min → 7.5 · b (36-50, M): 20 y 15 min → 17.5 · "zz" y nulo no cuentan
    assert r.values.tolist() == [["16-25", "F", 2, 7.5], ["36-50", "M", 2, 17.5]]


def test_cp_us5_04_viajes_circulares(g):
    r = reportes.viajes_circulares(g["fact"], g["dim_fecha"])
    assert list(r.columns) == ["anio", "total_viajes", "viajes_circulares", "porcentaje_circulares"]
    assert r.values.tolist() == [[2019, 3, 2, 66.7], [2024, 3, 1, 33.3]]


def test_cp_us5_05_calidad_por_anio():
    r = reportes.calidad_por_anio({2016: 1000, 2019: 3}, {2016: 843, 2019: 3}, {2016: 157})
    assert list(r.columns) == ["anio", "filas_bronze", "filas_silver", "filas_cuarentena", "porcentaje_cuarentena"]
    assert r.values.tolist() == [[2016, 1000, 843, 157, 15.7], [2019, 3, 3, 0, 0.0]]


def test_cp_us5_06_ejecutar_escribe_los_cinco_csv(g, tmp_path):
    rutas = reportes.escribir({"x": pd.DataFrame({"a": [1.5, 2.0]})}, tmp_path)
    assert rutas[0].read_text() == "a\n1.5\n2.0\n"
