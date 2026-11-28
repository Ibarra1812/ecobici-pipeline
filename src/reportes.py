"""Reportes CSV en data/gold/reportes/, calculados solo con tablas gold.

Excepción (la indica la consigna): `calidad_por_anio` usa los conteos de bronze, silver y cuarentena.
"""

import logging
from pathlib import Path

import pandas as pd

from src import config, io_parquet

log = logging.getLogger(__name__)

_ORDEN_RANGOS = [r[2] for r in config.RANGOS_ETARIOS] + [config.RANGO_DESCONOCIDO]


def _anio(fact: pd.DataFrame, dim_fecha: pd.DataFrame) -> pd.Series:
    """Año del viaje según dim_fecha (fecha de inicio)."""
    return fact["fecha_key"].map(dim_fecha.set_index("fecha_key")["anio"]).rename("anio")


def viajes_por_mes(fact: pd.DataFrame, dim_fecha: pd.DataFrame) -> pd.DataFrame:
    calendario = dim_fecha.set_index("fecha_key")[["anio", "mes"]]
    por_dia = fact.groupby("fecha_key").size().rename("cantidad_viajes")
    return (calendario.join(por_dia, how="inner").groupby(["anio", "mes"])["cantidad_viajes"].sum()
            .astype(int).reset_index())


def top_estaciones_por_anio(fact, dim_fecha, dim_estacion_anio, n: int = 10) -> pd.DataFrame:
    """Las n estaciones con más viajes iniciados por año, con el nombre que tenían ESE año
    (dim_estacion_anio: hay ids reasignados entre 2016 y 2019). Empate: orden alfabético."""
    conteo = (fact.groupby([_anio(fact, dim_fecha), fact["id_estacion_origen"].rename("id_estacion")])
              .size().rename("cantidad_viajes").reset_index()
              .merge(dim_estacion_anio, on=["id_estacion", "anio"], how="left"))
    assert conteo["nombre_estacion"].notna().all(), "estación sin nombre para su año en dim_estacion_anio"
    top = (conteo.sort_values(["anio", "cantidad_viajes", "nombre_estacion"], ascending=[True, False, True])
           .groupby("anio").head(n).copy())
    top["ranking"] = top.groupby("anio").cumcount() + 1
    return top[["anio", "ranking", "nombre_estacion", "cantidad_viajes"]].astype({"nombre_estacion": object}).reset_index(drop=True)


def duracion_por_rango_y_genero(fact: pd.DataFrame, dim_usuario: pd.DataFrame) -> pd.DataFrame:
    """Solo viajes cuyo usuario está en dim_usuario (inner join): 2016 no trae usuario."""
    unido = fact[["id_usuario", "duracion_min"]].merge(dim_usuario[["id_usuario", "rango_etario", "genero"]],
                                                       on="id_usuario", how="inner")
    r = (unido.groupby(["rango_etario", "genero"], observed=True)["duracion_min"]
         .agg(cantidad_viajes="size", duracion_promedio_min="mean").reset_index())
    r["duracion_promedio_min"] = r["duracion_promedio_min"].astype(float).round(1)
    r["orden"] = r["rango_etario"].map({v: i for i, v in enumerate(_ORDEN_RANGOS)})
    r = r.sort_values(["orden", "genero"]).drop(columns="orden").reset_index(drop=True)
    return r.astype({"rango_etario": object, "genero": object, "cantidad_viajes": int})


def viajes_circulares(fact: pd.DataFrame, dim_fecha: pd.DataFrame) -> pd.DataFrame:
    r = (fact["es_circular"].groupby(_anio(fact, dim_fecha))
         .agg(total_viajes="size", viajes_circulares="sum").reset_index())
    r["porcentaje_circulares"] = (100 * r["viajes_circulares"] / r["total_viajes"]).round(1)
    return r.astype({"anio": int, "total_viajes": int, "viajes_circulares": int})


def calidad_por_anio(bronze: dict, silver: dict, cuarentena: dict) -> pd.DataFrame:
    r = pd.DataFrame({"anio": list(bronze), "filas_bronze": list(bronze.values())})
    r["filas_silver"] = r["anio"].map(silver).fillna(0).astype(int)
    r["filas_cuarentena"] = r["anio"].map(cuarentena).fillna(0).astype(int)
    r["porcentaje_cuarentena"] = (100 * r["filas_cuarentena"] / r["filas_bronze"]).round(2)
    return r


def escribir(tablas: dict[str, pd.DataFrame], carpeta: Path) -> list[Path]:
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = []
    for nombre, df in tablas.items():
        ruta = carpeta / f"{nombre}.csv"
        df.to_csv(ruta, index=False, encoding="utf-8", lineterminator="\n")
        rutas.append(ruta)
    return rutas


def _conteo_por_anio(carpeta: Path) -> dict[int, int]:
    return io_parquet.leer(carpeta, ["anio_fuente"])["anio_fuente"].value_counts().astype(int).to_dict()


def ejecutar() -> list[Path]:
    fact = io_parquet.leer(config.GOLD / "fact_viajes")
    dim_fecha = io_parquet.leer(config.GOLD / "dim_fecha")
    dim_estacion_anio = io_parquet.leer(config.GOLD / "dim_estacion_anio")
    dim_usuario = io_parquet.leer(config.GOLD / "dim_usuario")

    tablas = {
        "viajes_por_mes": viajes_por_mes(fact, dim_fecha),
        "top10_estaciones_por_anio": top_estaciones_por_anio(fact, dim_fecha, dim_estacion_anio),
        "duracion_por_rango_y_genero": duracion_por_rango_y_genero(fact, dim_usuario),
        "viajes_circulares": viajes_circulares(fact, dim_fecha),
        "calidad_por_anio": calidad_por_anio(
            {a: io_parquet.contar_filas(config.BRONZE / "recorridos" / f"anio={a}") for a in config.ANIOS},
            _conteo_por_anio(config.SILVER / "viajes"),
            _conteo_por_anio(config.SILVER / "viajes_cuarentena"),
        ),
    }
    assert tablas["viajes_por_mes"]["cantidad_viajes"].sum() == len(fact), "viajes_por_mes no suma fact_viajes"
    rutas = escribir(tablas, config.REPORTES)
    for ruta in rutas:
        log.info("reporte %s", ruta.relative_to(config.RAIZ))
    return rutas
