"""Configuración del pipeline: rutas, archivos por año, esquemas y mapeos.

Todo lo que cambia entre años vive acá. Si llega un año nuevo con otro formato, se agrega
su entrada en los diccionarios de este archivo y las capas no cambian.
"""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
RAW = DATA / "raw"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
REPORTES = GOLD / "reportes"

ANIOS = (2016, 2019, 2024)

# ---------------------------------------------------------------- raw → bronze
RAW_RECORRIDOS = {
    2016: "recorridos-realizados-2016.zip",
    2019: "recorridos-realizados-2019.zip",
    2024: "recorridos-realizados-2024.zip",
}
RAW_USUARIOS = {
    2016: "usuarios-ecobici-2016.csv",
    2019: "usuarios_ecobici_2019.csv",
    2024: "usuarios_ecobici_2024.csv",
}
# Filas relevadas en la Tarea 1 (DECISIONES.md). Solo para avisar si la fuente cambió.
FILAS_TAREA_1 = {
    "recorridos": {2016: 596_807, 2019: 6_217_004, 2024: 3_559_284},
    "usuarios": {2016: 39_481, 2019: 83_600, 2024: 197_077},
}
METADATOS = ["_archivo_origen", "_fecha_ingesta", "_anio"]
CHUNKSIZE = 500_000

# ---------------------------------------------------------------- bronze → silver
ESQUEMA_VIAJES = {
    "id_viaje": "string",
    "fecha_hora_inicio": "datetime64[ns]",
    "fecha_hora_fin": "datetime64[ns]",
    "duracion_seg": "Int64",
    "id_estacion_origen": "Int64",
    "nombre_estacion_origen": "string",
    "id_estacion_destino": "Int64",
    "nombre_estacion_destino": "string",
    "id_usuario": "string",
    "anio_fuente": "Int64",
}
ESQUEMA_VIAJES_CUARENTENA = {**ESQUEMA_VIAJES, "motivo": "string"}
ESQUEMA_USUARIOS = {
    "id_usuario": "string",
    "genero": "string",
    "edad": "Int64",
    "fecha_alta": "datetime64[ns]",
    "anio_fuente": "Int64",
}
ESQUEMA_USUARIOS_CUARENTENA = {**ESQUEMA_USUARIOS, "motivo": "string"}

# Columna original → canónica, por año. Lo que no figura se descarta. Lo que falta se calcula:
#   2016 no trae id de viaje (se genera "2016-<n° de fila>"), ni usuario (nulo), y su duración
#   no es confiable (se calcula fin − inicio). Ver DECISIONES.md.
_ESTACIONES = {
    "id_estacion_origen": "id_estacion_origen",
    "nombre_estacion_origen": "nombre_estacion_origen",
    "id_estacion_destino": "id_estacion_destino",
    "nombre_estacion_destino": "nombre_estacion_destino",
}
MAPEO_VIAJES = {
    2016: {
        "fecha_origen_recorrido": "fecha_hora_inicio",
        "fecha_destino_recorrido": "fecha_hora_fin",
        **_ESTACIONES,
    },
    2019: {
        "Id_recorrido": "id_viaje",
        "fecha_origen_recorrido": "fecha_hora_inicio",
        "fecha_destino_recorrido": "fecha_hora_fin",
        "duracion_recorrido": "duracion_seg",
        **_ESTACIONES,
        "id_usuario": "id_usuario",
    },
    2024: {
        "id_recorrido": "id_viaje",
        "fecha_origen_recorrido": "fecha_hora_inicio",
        "fecha_destino_recorrido": "fecha_hora_fin",
        "duracion_recorrido": "duracion_seg",
        **_ESTACIONES,
        "id_usuario": "id_usuario",
    },
}
FORMATO_FECHA_VIAJES = {2016: "%Y-%m-%d %H:%M:%S", 2019: "%Y-%m-%d %H:%M:%S", 2024: "%Y-%m-%d %H:%M:%S"}

_USUARIOS = {
    "genero_usuario": "genero",
    "edad_usuario": "edad",
    "fecha_alta": "fecha_alta",
    "hora_alta": "hora_alta",  # se une a fecha_alta y se descarta
}
MAPEO_USUARIOS = {
    2016: {"id_usuario": "id_usuario", **_USUARIOS},
    2019: {"ID_usuario": "id_usuario", **_USUARIOS},
    2024: {"id_usuario": "id_usuario", **_USUARIOS},
}
# Formato de "fecha_alta hora_alta" concatenadas.
FORMATO_ALTA = {2016: "%d-%m-%y %I:%M:%S %p", 2019: "%Y-%m-%d %H:%M:%S", 2024: "%Y-%m-%d %H:%M:%S"}

# Valor original (tras strip + upper) → valor canónico. Cualquier otro → DESCONOCIDO.
GENERO = {
    "F": "F", "FEMALE": "F", "FEMENINO": "F", "MUJER": "F",
    "M": "M", "MALE": "M", "MASCULINO": "M", "HOMBRE": "M",
    "OTHER": "OTRO", "OTRO": "OTRO", "X": "OTRO",
}
GENERO_DESCONOCIDO = "DESCONOCIDO"
EDAD_MIN, EDAD_MAX = 16, 90
DURACION_MAX_SEG = 86_400

# ---------------------------------------------------------------- silver → gold
DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]  # dayofweek 0..6
RANGOS_ETARIOS = [(16, 25, "16-25"), (26, 35, "26-35"), (36, 50, "36-50"), (51, None, "51+")]
RANGO_DESCONOCIDO = "DESCONOCIDO"

ESQUEMA_DIM_FECHA = {
    "fecha_key": "Int64", "fecha": "datetime64[ns]", "anio": "Int64", "mes": "Int64", "dia": "Int64",
    "dia_semana": "string", "es_fin_de_semana": "bool",
}
ESQUEMA_DIM_ESTACION = {"id_estacion": "Int64", "nombre_estacion": "string", "primer_anio": "Int64", "ultimo_anio": "Int64"}
ESQUEMA_DIM_ESTACION_ANIO = {"id_estacion": "Int64", "anio": "Int64", "nombre_estacion": "string"}
ESQUEMA_DIM_USUARIO = {"id_usuario": "string", "genero": "string", "edad": "Int64", "rango_etario": "string", "anio_alta": "Int64"}
ESQUEMA_FACT_VIAJES = {
    "id_viaje": "string", "fecha_key": "Int64", "hora_inicio": "Int64", "id_estacion_origen": "Int64",
    "id_estacion_destino": "Int64", "id_usuario": "string", "duracion_min": "Float64", "es_circular": "bool",
}
