"""Capa silver: un esquema único, tipos correctos y calidad validada. ¿Qué pasó realmente?

Lo que cambia entre años (nombres de columna, formatos) está en `config.py`; acá solo hay
transformaciones genéricas. Ningún registro se pierde: lo que no pasa los controles va a
cuarentena con su motivo.
"""

import logging
import re

import pandas as pd

from src import config, io_parquet

log = logging.getLogger(__name__)

_SUFIJOS_ID = re.compile(r"(BAEcobici|\.0)$")  # 2019: "9379BAEcobici" · 2024: "992557.0"
# 2019/2024: "005 - Plaza Italia", "288- 11 de septiembre", "- Ciudad Universitaria II"
_PREFIJO_ESTACION = re.compile(r"^\s*(\d+\s*)?-+\s*")
_SIN_TILDES = str.maketrans("ÁÉÍÓÚÜáéíóúü", "AEIOUUaeiouu")  # la Ñ se conserva


# ---------------------------------------------------------------- utilidades de tipos
def tipar(df: pd.DataFrame, esquema: dict[str, str]) -> pd.DataFrame:
    """Ordena las columnas como el esquema y fuerza cada tipo."""
    out = {}
    for col, tipo in esquema.items():
        s = df[col]
        if tipo.startswith("datetime64"):
            # pandas 3 infiere datetime64[us] al parsear texto; el esquema pide [ns].
            s = pd.to_datetime(s).astype(tipo)
        elif tipo == "Int64":
            s = pd.to_numeric(s, errors="coerce").astype("Int64")
        else:
            s = s.astype(tipo)
        out[col] = s
    return pd.DataFrame(out, index=df.index)


def renombrar(df: pd.DataFrame, mapeo: dict[str, str]) -> pd.DataFrame:
    """Pasa a nombres canónicos y descarta lo que no está en el mapeo."""
    return df[list(mapeo)].rename(columns=mapeo)


def limpiar_id(s: pd.Series) -> pd.Series:
    """Ids como texto: sin espacios ni sufijos de exportación; vacío → nulo."""
    s = s.astype("string").str.strip().str.replace(_SUFIJOS_ID, "", regex=True)
    return s.mask(s == "")


def a_fecha(s: pd.Series, formato: str) -> pd.Series:
    """Texto → datetime64[ns] con formato explícito; lo que no encaja queda NaT."""
    return pd.to_datetime(s, format=formato, errors="coerce").astype("datetime64[ns]")


def _por_valor_unico(s: pd.Series, funcion) -> pd.Series:
    """Aplica `funcion` una vez por valor distinto (cientos) en lugar de por fila (millones)."""
    unicos = s.dropna().unique()
    return s.map(dict(zip(unicos, map(funcion, unicos)))).astype("string")


# ---------------------------------------------------------------- normalización
def _normalizar_nombre(valor: str) -> str | None:
    valor = _PREFIJO_ESTACION.sub("", valor).translate(_SIN_TILDES)
    valor = " ".join(valor.upper().split())  # trim + espacios múltiples → uno
    return valor or None


def normalizar_estacion(s: pd.Series) -> pd.Series:
    """'  Pacífico ', 'PACIFICO' y '005 - Pacifico' → 'PACIFICO'. Ver DECISIONES (prefijo y tildes)."""
    return _por_valor_unico(s, _normalizar_nombre)


def normalizar_genero(s: pd.Series) -> pd.Series:
    """Variantes → F / M / OTRO; vacío, nulo o desconocido → DESCONOCIDO."""
    canon = _por_valor_unico(s, lambda v: config.GENERO.get(v.strip().upper(), config.GENERO_DESCONOCIDO))
    return canon.fillna(config.GENERO_DESCONOCIDO)


# ---------------------------------------------------------------- viajes
def transformar_viajes(df: pd.DataFrame, anio: int) -> pd.DataFrame:
    """Bronze de un año → esquema canónico (sin filtrar: la calidad se aplica después)."""
    mapeo = config.MAPEO_VIAJES[anio]
    df = renombrar(df, mapeo).reset_index(drop=True)
    formato = config.FORMATO_FECHA_VIAJES[anio]
    df["fecha_hora_inicio"] = a_fecha(df["fecha_hora_inicio"], formato)
    df["fecha_hora_fin"] = a_fecha(df["fecha_hora_fin"], formato)

    if "id_viaje" in df:
        df["id_viaje"] = limpiar_id(df["id_viaje"])
    else:  # 2016: id determinístico por posición en bronze (DECISIONES #2)
        df["id_viaje"] = pd.Series(range(1, len(df) + 1), dtype="string").radd(f"{anio}-")

    if "duracion_seg" in df:  # 2019 trae separador de miles: "2,814"
        df["duracion_seg"] = pd.to_numeric(df["duracion_seg"].str.replace(",", "", regex=False), errors="coerce")
    else:  # 2016: la informada no coincide con las fechas (DECISIONES #5)
        df["duracion_seg"] = (df["fecha_hora_fin"] - df["fecha_hora_inicio"]).dt.total_seconds().round()

    df["id_usuario"] = limpiar_id(df["id_usuario"]) if "id_usuario" in df else pd.NA
    for lado in ("origen", "destino"):
        df[f"id_estacion_{lado}"] = limpiar_id(df[f"id_estacion_{lado}"])
        df[f"nombre_estacion_{lado}"] = normalizar_estacion(df[f"nombre_estacion_{lado}"])
    df["anio_fuente"] = anio
    return tipar(df, config.ESQUEMA_VIAJES)


def aplicar_calidad(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reglas en orden; cada fila rechazada guarda solo el primer motivo. Devuelve (validos, cuarentena)."""
    reglas = [
        ("FECHA_INVALIDA", df["fecha_hora_inicio"].isna() | df["fecha_hora_fin"].isna()),
        ("ESTACION_NULA", df["id_estacion_origen"].isna() | df["id_estacion_destino"].isna()),
        ("FIN_ANTERIOR_A_INICIO", df["fecha_hora_fin"] < df["fecha_hora_inicio"]),
        ("DURACION_MAYOR_24H", (df["duracion_seg"] > config.DURACION_MAX_SEG).fillna(False)),
        # Literal: el id ya apareció en una fila anterior, cualquiera sea su suerte (DECISIONES).
        ("DUPLICADO", df["id_viaje"].duplicated(keep="first")),
    ]
    motivo = pd.Series(pd.NA, index=df.index, dtype="string")
    for nombre, condicion in reglas:
        motivo = motivo.mask(motivo.isna() & condicion.astype(bool), nombre)
    rechazo = motivo.notna()
    validos = df[~rechazo].reset_index(drop=True)
    cuarentena = df[rechazo].assign(motivo=motivo[rechazo]).reset_index(drop=True)
    return validos, cuarentena


# ---------------------------------------------------------------- usuarios
def transformar_usuarios(df: pd.DataFrame, anio: int) -> pd.DataFrame:
    df = renombrar(df, config.MAPEO_USUARIOS[anio]).reset_index(drop=True)
    df["id_usuario"] = limpiar_id(df["id_usuario"])
    df["genero"] = normalizar_genero(df["genero"])
    edad = pd.to_numeric(df["edad"], errors="coerce").astype("Int64")  # "NA" del origen → nulo
    df["edad"] = edad.mask((edad < config.EDAD_MIN) | (edad > config.EDAD_MAX))  # DECISIONES
    alta = df["fecha_alta"].str.strip() + " " + df["hora_alta"].str.strip()
    df["fecha_alta"] = a_fecha(alta, config.FORMATO_ALTA[anio])
    df["anio_fuente"] = anio
    return tipar(df, config.ESQUEMA_USUARIOS)


def calidad_usuarios(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """id no nulo; si se repite, queda el de fecha_alta más reciente. Devuelve (validos, cuarentena)."""
    motivo = pd.Series(pd.NA, index=df.index, dtype="string").mask(df["id_usuario"].isna(), "ID_NULO")
    con_id = df[df["id_usuario"].notna()]
    # Más reciente primero (empate: año de archivo más nuevo); NaT al final.
    orden = con_id.sort_values(["fecha_alta", "anio_fuente"], ascending=False, kind="stable", na_position="last")
    repetidos = orden.index[orden["id_usuario"].duplicated(keep="first")]
    motivo.loc[repetidos] = "DUPLICADO"
    rechazo = motivo.notna()
    validos = df[~rechazo].reset_index(drop=True)
    cuarentena = df[rechazo].assign(motivo=motivo[rechazo]).reset_index(drop=True)
    return validos, cuarentena


# ---------------------------------------------------------------- verificación y orquestación
def conciliar(bronze: dict[int, int], validos: pd.DataFrame, cuarentena: pd.DataFrame) -> pd.DataFrame:
    """bronze = silver + cuarentena por año; corta si no cierra."""
    tabla = pd.DataFrame({
        "anio": list(bronze),
        "bronze": list(bronze.values()),
        "silver": [int((validos["anio_fuente"] == a).sum()) for a in bronze],
        "cuarentena": [int((cuarentena["anio_fuente"] == a).sum()) for a in bronze],
    })
    descuadre = tabla[tabla["bronze"] != tabla["silver"] + tabla["cuarentena"]]
    assert descuadre.empty, f"conciliación fallida:\n{descuadre.to_string(index=False)}"
    return tabla


def _procesar(dataset: str, mapeo: dict, transformar, calidad, esquema, esquema_cuarentena):
    partes, bronze = [], {}
    for anio in config.ANIOS:
        carpeta = config.BRONZE / dataset / f"anio={anio}"
        df = io_parquet.leer(carpeta, columnas=list(mapeo[anio]))  # solo lo que se usa
        bronze[anio] = len(df)
        partes.append(transformar(df, anio))
        del df
    todos = pd.concat(partes, ignore_index=True)
    del partes
    validos, cuarentena = calidad(todos)
    del todos
    io_parquet.validar_esquema(validos, esquema, dataset)
    io_parquet.validar_esquema(cuarentena, esquema_cuarentena, f"{dataset}_cuarentena")
    tabla = conciliar(bronze, validos, cuarentena)
    return validos, cuarentena, tabla


def ejecutar() -> dict[str, pd.DataFrame]:
    viajes, cuarentena, tabla_v = _procesar("recorridos", config.MAPEO_VIAJES, transformar_viajes, aplicar_calidad,
                                            config.ESQUEMA_VIAJES, config.ESQUEMA_VIAJES_CUARENTENA)
    assert viajes["id_viaje"].is_unique, "id_viaje repetido en silver/viajes"
    motivos = cuarentena.groupby(["anio_fuente", "motivo"]).size()
    io_parquet.guardar(viajes, config.SILVER / "viajes")
    io_parquet.guardar(cuarentena, config.SILVER / "viajes_cuarentena")
    log.info("silver viajes:\n%s\nmotivos:\n%s", tabla_v.to_string(index=False), motivos.to_string())
    del viajes, cuarentena

    usuarios, cuarentena_u, tabla_u = _procesar("usuarios", config.MAPEO_USUARIOS, transformar_usuarios,
                                                calidad_usuarios, config.ESQUEMA_USUARIOS,
                                                config.ESQUEMA_USUARIOS_CUARENTENA)
    assert usuarios["id_usuario"].is_unique, "id_usuario repetido en silver/usuarios"
    io_parquet.guardar(usuarios, config.SILVER / "usuarios")
    io_parquet.guardar(cuarentena_u, config.SILVER / "usuarios_cuarentena")
    log.info("silver usuarios:\n%s\nmotivos:\n%s\nedad nula por año:\n%s\ngénero:\n%s",
             tabla_u.to_string(index=False), cuarentena_u.groupby(["anio_fuente", "motivo"]).size().to_string(),
             usuarios.groupby("anio_fuente")["edad"].apply(lambda e: e.isna().sum()).to_string(),
             usuarios.groupby(["anio_fuente", "genero"]).size().to_string())
    return {"viajes": tabla_v, "usuarios": tabla_u, "motivos": motivos.reset_index(name="filas")}
