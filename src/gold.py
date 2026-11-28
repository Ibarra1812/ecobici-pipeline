"""Capa gold: modelo estrella listo para el negocio. ¿Qué significa?

Sin lógica de limpieza: todo lo que llega de silver ya es válido. Claves naturales.
"""

import logging

import pandas as pd

from src import config, io_parquet
from src.silver import tipar

log = logging.getLogger(__name__)


def fecha_key(fechas: pd.Series) -> pd.Series:
    """datetime → entero AAAAMMDD."""
    return (fechas.dt.year * 10_000 + fechas.dt.month * 100 + fechas.dt.day).astype("Int64")


def construir_dim_fecha(viajes: pd.DataFrame) -> pd.DataFrame:
    """Calendario continuo del primer al último día de inicio (incluye días sin viajes)."""
    inicio = viajes["fecha_hora_inicio"]
    dias = pd.Series(pd.date_range(inicio.min().normalize(), inicio.max().normalize(), freq="D"))
    dim = pd.DataFrame({
        "fecha_key": fecha_key(dias),
        "fecha": dias,
        "anio": dias.dt.year,
        "mes": dias.dt.month,
        "dia": dias.dt.day,
        # Diccionario propio: strftime("%A") depende del idioma de la máquina.
        "dia_semana": dias.dt.day_of_week.map(dict(enumerate(config.DIAS_SEMANA))),
        "es_fin_de_semana": dias.dt.day_of_week >= 5,
    })
    return tipar(dim, config.ESQUEMA_DIM_FECHA)


def _nombre_por_anio(viajes: pd.DataFrame) -> pd.DataFrame:
    """(id_estacion, anio) → nombre de ese año, contando orígenes y destinos.
    Si un id tuviera varios nombres en el mismo año, gana el más frecuente (y luego el alfabético)."""
    apariciones = pd.concat([
        viajes[[f"id_estacion_{lado}", f"nombre_estacion_{lado}", "anio_fuente"]]
        .set_axis(["id_estacion", "nombre_estacion", "anio"], axis=1)
        for lado in ("origen", "destino")
    ])
    conteo = apariciones.groupby(["id_estacion", "anio", "nombre_estacion"], observed=True).size().rename("n").reset_index()
    return (conteo.sort_values(["id_estacion", "anio", "n", "nombre_estacion"], ascending=[True, True, False, True])
            .drop_duplicates(["id_estacion", "anio"])[["id_estacion", "anio", "nombre_estacion"]])


def construir_dim_estacion(viajes: pd.DataFrame) -> pd.DataFrame:
    """Una fila por estación (origen ∪ destino), con el nombre del año más reciente (consigna)."""
    por_anio = _nombre_por_anio(viajes)
    anios = por_anio.groupby("id_estacion")["anio"].agg(primer_anio="min", ultimo_anio="max")
    nombre = por_anio.drop_duplicates("id_estacion", keep="last").set_index("id_estacion")["nombre_estacion"]
    return tipar(anios.join(nombre).reset_index(), config.ESQUEMA_DIM_ESTACION)


def construir_dim_estacion_anio(viajes: pd.DataFrame) -> pd.DataFrame:
    """Nombre de cada estación en cada año. Hay ids que se reasignaron a otra estación en 2019
    (id 1: FACULTAD DE DERECHO → ERRONEA); los reportes por año usan el nombre de ese año (DECISIONES)."""
    return tipar(_nombre_por_anio(viajes), config.ESQUEMA_DIM_ESTACION_ANIO)


def rango_etario(edad: pd.Series) -> pd.Series:
    rango = pd.Series(config.RANGO_DESCONOCIDO, index=edad.index, dtype="string")
    for desde, hasta, etiqueta in config.RANGOS_ETARIOS:
        dentro = (edad >= desde) if hasta is None else edad.between(desde, hasta)
        rango = rango.mask(dentro.fillna(False).astype(bool), etiqueta)
    return rango


def construir_dim_usuario(usuarios: pd.DataFrame) -> pd.DataFrame:
    dim = usuarios[["id_usuario", "genero", "edad"]].assign(
        rango_etario=rango_etario(usuarios["edad"]),
        anio_alta=usuarios["fecha_alta"].dt.year,
    )
    return tipar(dim, config.ESQUEMA_DIM_USUARIO)


def construir_fact_viajes(viajes: pd.DataFrame) -> pd.DataFrame:
    fact = pd.DataFrame({
        "id_viaje": viajes["id_viaje"],
        "fecha_key": fecha_key(viajes["fecha_hora_inicio"]),
        "hora_inicio": viajes["fecha_hora_inicio"].dt.hour,
        "id_estacion_origen": viajes["id_estacion_origen"],
        "id_estacion_destino": viajes["id_estacion_destino"],
        "id_usuario": viajes["id_usuario"],
        "duracion_min": (viajes["duracion_seg"] / 60).round(1),
        # Por id y no por nombre: un cambio de nombre no cambia la estación.
        "es_circular": viajes["id_estacion_origen"] == viajes["id_estacion_destino"],
    })
    return tipar(fact, config.ESQUEMA_FACT_VIAJES)


def verificar(fact, dim_fecha, dim_estacion, filas_silver: int, dim_usuario=None) -> None:
    assert len(fact) == filas_silver, f"fact_viajes tiene {len(fact)} filas y silver/viajes {filas_silver}"
    for nombre, dim, clave in (("dim_fecha", dim_fecha, "fecha_key"), ("dim_estacion", dim_estacion, "id_estacion"),
                               ("dim_usuario", dim_usuario, "id_usuario")):
        if dim is not None:
            assert dim[clave].notna().all() and dim[clave].is_unique, f"{nombre}: clave {clave} nula o repetida"
    assert fact["fecha_key"].isin(dim_fecha["fecha_key"]).all(), "fecha_key sin fila en dim_fecha"
    for lado in ("origen", "destino"):
        faltan = ~fact[f"id_estacion_{lado}"].isin(dim_estacion["id_estacion"])
        assert not faltan.any(), f"{faltan.sum()} viajes con estación de {lado} sin fila en dim_estacion"


def huerfanos_de_usuario(fact: pd.DataFrame, dim_usuario: pd.DataFrame) -> pd.DataFrame:
    """Por año: viajes con id_usuario que no está en dim_usuario (no es error; se documenta)."""
    con_usuario = fact[fact["id_usuario"].notna()]
    sin_match = con_usuario[~con_usuario["id_usuario"].isin(dim_usuario["id_usuario"])]
    anio = lambda df: df["fecha_key"] // 10_000  # noqa: E731
    t = pd.DataFrame({
        "viajes_con_usuario": con_usuario.groupby(anio(con_usuario)).size(),
        "sin_match": sin_match.groupby(anio(sin_match)).size(),
        "usuarios_distintos_sin_match": sin_match.groupby(anio(sin_match))["id_usuario"].nunique(),
    }).fillna(0).astype(int)
    t["porcentaje"] = (100 * t["sin_match"] / t["viajes_con_usuario"]).round(1)
    return t.rename_axis("anio").reset_index()


def ejecutar() -> None:
    viajes = io_parquet.leer(config.SILVER / "viajes")
    usuarios = io_parquet.leer(config.SILVER / "usuarios")

    dim_fecha = construir_dim_fecha(viajes)
    dim_estacion = construir_dim_estacion(viajes)
    dim_estacion_anio = construir_dim_estacion_anio(viajes)
    dim_usuario = construir_dim_usuario(usuarios)
    fact = construir_fact_viajes(viajes)
    filas_silver = len(viajes)
    del viajes, usuarios

    verificar(fact, dim_fecha, dim_estacion, filas_silver, dim_usuario)
    assert dim_estacion_anio["id_estacion"].isin(dim_estacion["id_estacion"]).all()
    assert not dim_estacion_anio[["id_estacion", "anio"]].duplicated().any(), "dim_estacion_anio: clave repetida"
    for nombre, df in (("dim_fecha", dim_fecha), ("dim_estacion", dim_estacion),
                       ("dim_estacion_anio", dim_estacion_anio), ("dim_usuario", dim_usuario), ("fact_viajes", fact)):
        io_parquet.validar_esquema(df, getattr(config, f"ESQUEMA_{nombre.upper()}"), nombre)
        io_parquet.guardar(df, config.GOLD / nombre)
        log.info("gold %s → %s filas", nombre, f"{len(df):,}".replace(",", "."))

    presentes = {a: int(((dim_estacion["primer_anio"] <= a) & (dim_estacion["ultimo_anio"] >= a)).sum())
                 for a in config.ANIOS}
    log.info("dim_estacion: estaciones entre primer y último año %s", presentes)
    log.info("dim_usuario por rango:\n%s", dim_usuario["rango_etario"].value_counts().sort_index().to_string())
    log.info("viajes con id_usuario ausente en dim_usuario:\n%s",
             huerfanos_de_usuario(fact, dim_usuario).to_string(index=False))
