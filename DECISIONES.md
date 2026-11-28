# DECISIONES

## Tarea 1 — Exploración de los archivos

Estructura relevada con `pd.read_csv(..., dtype=str, nrows=1000)`. Los conteos, nulos y formatos
salen de una pasada completa por chunks leyendo todo como texto (`keep_default_na=False`, para ver
los valores literales). Los formatos se resumen reemplazando dígitos por `9` y letras por `a`.

### Recorridos

| Aspecto a revisar | 2016 | 2019 | 2024 |
| :--- | :--- | :--- | :--- |
| Archivo descargado | `recorridos-realizados-2016.zip` | `recorridos-realizados-2019.zip` | `recorridos-realizados-2024.zip` |
| Nombre del archivo dentro del ZIP | `recorridos-realizados-2016.csv` (único) | `trips_2019.csv` (único) | `badata_ecobici_recorridos_realizados_2024.csv` (único) |
| Separador de columnas | `,` | `,` (textos entre comillas) | `,` |
| Codificación / fin de línea | UTF-8, CRLF | UTF-8, CRLF | UTF-8 **con BOM**, LF |
| Nombres de las columnas (15 / 18 / 17) | `periodo`, `genero_usuario`, `fecha_origen_recorrido`, `id_estacion_origen`, `nombre_estacion_origen`, `long_estacion_origen`, `lat_estacion_origen`, `domicilio_estacion_origen`, `duracion_recorrido`, `fecha_destino_recorrido`, `id_estacion_destino`, `nombre_estacion_destino`, `long_estacion_destino`, `lat_estacion_destino`, `domicilio_estacion_destino` | *(sin nombre)* → pandas: `Unnamed: 0`, `Id_recorrido`, `duracion_recorrido`, `fecha_origen_recorrido`, `id_estacion_origen`, `nombre_estacion_origen`, `direccion_estacion_origen`, `long_estacion_origen`, `lat_estacion_origen`, `fecha_destino_recorrido`, `id_estacion_destino`, `nombre_estacion_destino`, `direccion_estacion_destino`, `long_estacion_destino`, `lat_estacion_destino`, `id_usuario`, `modelo_bicicleta`, `género` | `id_recorrido`, `duracion_recorrido`, `fecha_origen_recorrido`, `id_estacion_origen`, `nombre_estacion_origen`, `direccion_estacion_origen`, `long_estacion_origen`, `lat_estacion_origen`, `fecha_destino_recorrido`, `id_estacion_destino`, `nombre_estacion_destino`, `direccion_estacion_destino`, `long_estacion_destino`, `lat_estacion_destino`, `id_usuario`, `modelo_bicicleta`, `genero` |
| Formato de fecha y hora | `%Y-%m-%d %H:%M:%S` | `%Y-%m-%d %H:%M:%S` | `%Y-%m-%d %H:%M:%S` |
| ¿Trae la duración? ¿En qué unidad? | Sí, como timedelta en texto: `0 days 00:16:29.000000000`. **No coincide** con fin − inicio (diferencia mediana −195 s; solo el 3,7 % está a menos de 60 s) | Sí, segundos **con separador de miles**: `2,814`. Coincide al 100 % con fin − inicio | Sí, segundos enteros: `568`. Coincide al 100 % con fin − inicio |
| ¿Trae id de viaje? | **No** | Sí, con sufijo: `9379BAEcobici` | Sí, numérico: `20428222` |
| ¿Trae id de usuario? | **No** (solo `genero_usuario` del viaje) | Sí, con sufijo: `6243BAEcobici` | Sí, como decimal: `992557.0` |
| Id de estación | entero: `11` | entero con sufijo: `5BAEcobici` | entero: `513` |
| Nombre de estación | sin prefijo, con tildes: `Tribunales`, `Pacífico` | con prefijo: `005 - Plaza Italia` (prefijo = id solo en el 49 %) | con prefijo: `308 - SAN MARTIN II` (prefijo = id solo en el 47 %) |
| Faltantes | `fecha_destino_recorrido` vacía en 93.555 (15,7 %) | estación destino vacía en 1.760 (en `long_estacion_destino` aparece el texto `NA`); `género` vacío en 93.571 | `fecha_destino_recorrido` vacía en 3.379; `genero` vacío en 11.946 |
| Ids de viaje repetidos | n/a | 0 | 1 |
| Rango de `fecha_origen` | 2016-01-01 → 2016-12-31 | 2019-02-09 → 2019-12-31 | 2024-01-01 → 2024-12-31 |
| Rango de `fecha_destino` | → 2016-12-27 | → **2020-05-17** | → 2025-01-01 |
| Viajes de más de 24 h / fin < inicio | 0 / 0 | 9.048 / 0 | 687 / 0 (y 34.247 con duración 0) |
| Otras rarezas | — | Las columnas de coordenadas del destino están corridas: `long_` trae la latitud y `lat_` trae `"lat,long"` | — |
| **Cantidad total de filas** | **596.807** | **6.217.004** | **3.559.284** |

### Usuarios

| Aspecto a revisar | 2016 | 2019 | 2024 |
| :--- | :--- | :--- | :--- |
| Archivo | `usuarios-ecobici-2016.csv` | `usuarios_ecobici_2019.csv` | `usuarios_ecobici_2024.csv` |
| Separador de columnas | `,` | `,` (textos entre comillas, números sin comillas) | `,` |
| Codificación / fin de línea | UTF-8, CRLF | UTF-8, CRLF | UTF-8 **con BOM**, LF |
| Nombres de las columnas | `id_usuario`, `genero_usuario`, `edad_usuario`, `fecha_alta`, `hora_alta` | **`ID_usuario`**, `genero_usuario`, `edad_usuario`, `fecha_alta`, `hora_alta` | `id_usuario`, `genero_usuario`, `edad_usuario`, `fecha_alta`, `hora_alta` |
| Formato de fecha | `%d-%m-%y` (`01-01-16`) | `%Y-%m-%d` | `%Y-%m-%d` |
| Formato de hora | 12 h con AM/PM y sin cero inicial: `3:45:19 AM` | `%H:%M:%S` | `%H:%M:%S` |
| Valores de género | `M`, `F` | `MALE`, `FEMALE`, `OTHER`, vacío (857) | `MALE`, `FEMALE`, `OTHER` |
| Edad | 16 a 88, sin faltantes | 765 con el texto `NA`; 31 menores de 16 y 15 mayores de 90 (máx. 935) | 9 menores de 16 y 85 mayores de 90 (máx. 2021) |
| Id de usuario | 223.858 → 336.109, únicos | 42 → 628.357, únicos | 1.083.538 → 1.280.619, únicos |
| Rango de `fecha_alta` | 2016-01-01 → 2016-12-31 | 2019-02-16 → 2019-12-31 | 2024-01-01 → 2024-12-31 |
| **Cantidad total de filas** | **39.481** | **83.600** | **197.077** |

### Hallazgos que condicionan las capas siguientes

1. **Cada archivo de usuarios trae solo las altas de ese año.** Solo el 24 % de los viajes de 2019 y el 32 % de los de 2024 tienen un usuario dado de alta en el mismo año. Contando los tres archivos de usuarios, la cobertura sube al 29 % y al 52 %. En gold va a haber muchos viajes cuyo usuario no está en `dim_usuario`.
2. **5.231 ids de usuario aparecen en 2016 y en 2019.** Los rangos de ids de 2016 (223.858 → 336.109) y de 2019 (42 → 628.357) se superponen, y el de 2019 arranca de cero: la numeración se reinició. 2024 no se superpone con ningún otro año.
3. **El id de estación es la clave estable entre años, no el nombre.** Dentro de un año, cada id tiene un solo nombre normalizado. Entre 2019 y 2024 comparten 281 ids y 275 tienen el mismo nombre. Las diferencias son renombres (`DELLA PAOLERA` → `TORRE MACRO`) o correcciones (`BRAUDRACCO` → `BAUDRACCO`). El prefijo `NNN - ` del nombre no es el id.
4. **Normalizar como pide la consigna no alcanza para comparar nombres.** Además de `strip`, mayúsculas y espacios, hay que quitar el prefijo `NNN - ` (2019/2024) y las tildes: 2016 escribe `Pacífico` y 2019 `PACIFICO`.
5. **La duración de 2016 no es confiable.** No coincide con fin − inicio, así que conviene calcularla con las fechas, como sugiere la consigna. En 2019 y 2024 la columna original coincide exactamente.

## Mapeo de columnas (silver)

Definido en `MAPEO_VIAJES` y `MAPEO_USUARIOS` (`src/config.py`). Las columnas que no figuran se descartan: coordenadas, direcciones, `periodo`, `modelo_bicicleta`, el género del viaje y `Unnamed: 0` (2019).

### Viajes

| Canónica | 2016 | 2019 | 2024 | Tratamiento |
| :--- | :--- | :--- | :--- | :--- |
| `id_viaje` | — *(no existe)* | `Id_recorrido` | `id_recorrido` | 2019: se quita el sufijo `BAEcobici`. 2016: se genera `2016-<n>` (decisión 2) |
| `fecha_hora_inicio` | `fecha_origen_recorrido` | `fecha_origen_recorrido` | `fecha_origen_recorrido` | `%Y-%m-%d %H:%M:%S`, `errors="coerce"`, `datetime64[ns]` |
| `fecha_hora_fin` | `fecha_destino_recorrido` | `fecha_destino_recorrido` | `fecha_destino_recorrido` | ídem |
| `duracion_seg` | — *(se calcula)* | `duracion_recorrido` | `duracion_recorrido` | 2019: se quita la coma de miles. 2016: fin − inicio (decisión 5) |
| `id_estacion_origen` | `id_estacion_origen` | `id_estacion_origen` | `id_estacion_origen` | 2019: se quita `BAEcobici`; `Int64` |
| `nombre_estacion_origen` | `nombre_estacion_origen` | `nombre_estacion_origen` | `nombre_estacion_origen` | Se normaliza (decisión 4) |
| `id_estacion_destino` | `id_estacion_destino` | `id_estacion_destino` | `id_estacion_destino` | ídem origen |
| `nombre_estacion_destino` | `nombre_estacion_destino` | `nombre_estacion_destino` | `nombre_estacion_destino` | ídem origen |
| `id_usuario` | — *(nulo)* | `id_usuario` | `id_usuario` | 2019: se quita `BAEcobici`. 2024: se quita `.0` |
| `anio_fuente` | — | — | — | Año del archivo |

### Usuarios

| Canónica | 2016 | 2019 | 2024 | Tratamiento |
| :--- | :--- | :--- | :--- | :--- |
| `id_usuario` | `id_usuario` | `ID_usuario` | `id_usuario` | Texto sin espacios |
| `genero` | `genero_usuario` | `genero_usuario` | `genero_usuario` | Mapeo de género (abajo) |
| `edad` | `edad_usuario` | `edad_usuario` | `edad_usuario` | `Int64`; `NA` del origen y edades < 16 o > 90 → nulo |
| `fecha_alta` | `fecha_alta` + `hora_alta` | `fecha_alta` + `hora_alta` | `fecha_alta` + `hora_alta` | Se concatenan. 2016: `%d-%m-%y %I:%M:%S %p`. 2019/2024: `%Y-%m-%d %H:%M:%S` |
| `anio_fuente` | — | — | — | Año del archivo |

## Mapeo de valores de género

Valores reales vistos con `value_counts()`: 2016 `M`, `F`. 2019 `MALE`, `FEMALE`, `OTHER` y 857 vacíos. 2024 `MALE`, `FEMALE`, `OTHER`. La comparación se hace después de `strip()` + `upper()`. Se agregan las variantes en español de la consigna por robustez (`config.GENERO`).

| Valor original | Silver |
| :--- | :--- |
| `F`, `FEMALE`, `FEMENINO`, `MUJER` | `F` |
| `M`, `MALE`, `MASCULINO`, `HOMBRE` | `M` |
| `OTHER`, `OTRO`, `X` | `OTRO` |
| vacío, nulo o cualquier otro valor | `DESCONOCIDO` |

Resultado en `silver/usuarios`: 2016 F 15.474 · M 18.776. 2019 F 24.285 · M 41.107 · OTRO 17.351 · DESCONOCIDO 857. 2024 F 79.310 · M 88.655 · OTRO 29.112.

## Resultados del pipeline

### Silver: conciliación (bronze = silver + cuarentena)

| Año | Bronze | Silver | Cuarentena | Motivos |
| :--- | ---: | ---: | ---: | :--- |
| 2016 | 596.807 | 503.252 | 93.555 | FECHA_INVALIDA 93.555 |
| 2019 | 6.217.004 | 6.207.851 | 9.153 | DURACION_MAYOR_24H 7.393 · ESTACION_NULA 1.760 |
| 2024 | 3.559.284 | 3.555.217 | 4.067 | FECHA_INVALIDA 3.379 · DURACION_MAYOR_24H 687 · DUPLICADO 1 |

`id_viaje` es único en `silver/viajes`. Usuarios: 2016 39.481 → 34.250 válidos + 5.231 en cuarentena (`DUPLICADO`, decisión 3); 2019 y 2024 sin rechazos. Edades anuladas (texto `NA` o fuera de 16-90): 2019 811 · 2024 94.

### Gold

| Tabla | Filas | Detalle |
| :--- | ---: | :--- |
| `dim_fecha` | 3.288 | Calendario continuo 2016-01-01 → 2024-12-31 |
| `dim_estacion` | 532 | 96 ids en 2016, 412 en 2019, 398 en 2024 |
| `dim_estacion_anio` | 906 | Nombre de cada estación en cada año en que aparece (decisión 20) |
| `dim_usuario` | 314.927 | 16-25: 106.906 · 26-35: 104.019 · 36-50: 73.608 · 51+: 29.489 · DESCONOCIDO: 905 |
| `fact_viajes` | 10.266.320 | = filas de `silver/viajes` |

Todo `fecha_key` de `fact_viajes` existe en `dim_fecha` y todo id de estación (origen y destino) existe en `dim_estacion`. Las claves de las dimensiones son únicas y no nulas.

### Viajes con `id_usuario` que no está en `dim_usuario`

| Año | Viajes con `id_usuario` | Sin match | % | Usuarios distintos sin match |
| :--- | ---: | ---: | ---: | ---: |
| 2016 | 0 *(el archivo no trae usuario)* | — | — | — |
| 2019 | 6.207.851 | 4.410.500 | 71,0 % | 328.513 |
| 2024 | 3.555.217 | 1.710.135 | 48,1 % | 97.704 |

**Explicación posible:** cada archivo de usuarios trae solo las **altas de ese año**, y los viajes los hacen también usuarios dados de alta antes.
- **2024:** el 100 % de los ids sin match es menor al primer id del archivo de usuarios 2024 (1.083.538). Son usuarios dados de alta en 2020-2023, años que no forman parte del ejercicio. El espacio de ids es continuo: 692.483 viajes de 2024 los hacen usuarios del archivo 2019.
- **2019:** el 99,99 % de los ids sin match cae dentro del rango de ids del archivo 2019 (42 → 628.357), pero ese archivo tiene solo 83.600 usuarios para unos 628.000 ids posibles (13 %). La numeración se reinició en 2019 (decisión 3). La hipótesis es que los usuarios migrados del sistema anterior recibieron un id nuevo pero no figuran como altas de 2019.

Consecuencia: el reporte 3 (duración por rango etario y género) se calcula con los 3.642.433 viajes cuyo usuario está en `dim_usuario` (35 % de `fact_viajes`).

## Decisiones no indicadas en el enunciado

| # | Capa | Decisión | Justificación |
| :--- | :--- | :--- | :--- |
| 1 | Silver | Los 93.555 viajes de 2016 sin `fecha_destino_recorrido` (15,7 % del año) van a cuarentena con motivo `FECHA_INVALIDA`; **no** se reconstruye el fin como inicio + duración. | Es la regla 1 de la consigna. Reconstruir el fin dependería de `duracion_recorrido`, que en 2016 no coincide con fin − inicio: la diferencia mediana es −195 s y solo el 3,7 % de los viajes está a menos de 60 s (Tarea 1, hallazgo 5). Quedan en cuarentena, así que se podrían recuperar si se decidiera otra cosa. |
| 2 | Silver | En 2016, `id_viaje` se genera como `"2016-<n>"`, con `n` el número de fila (desde 1) en bronze. | El archivo no trae id de viaje y el esquema canónico lo exige. Bronze conserva el orden del original, así que el id sale siempre igual (idempotente). El prefijo impide choques con los ids numéricos de 2019 y 2024. |
| 3 | Silver | Usuarios: se aplica la regla de la consigna (id no nulo; si un id se repite, gana el de `fecha_alta` más reciente). Los descartados se guardan en `silver/usuarios_cuarentena` con `motivo` (`ID_NULO` o `DUPLICADO`). | Hay 5.231 ids que están en 2016 y en 2019. La numeración se reinició en 2019 (ids desde 42), así que probablemente son personas distintas. Se respeta la regla literal y no se pierde ningún registro, igual que con los viajes. No afecta los joins: los viajes de 2016 no traen `id_usuario`. |
| 4 | Silver | La normalización de nombres de estación, además de lo pedido (trim, mayúsculas, espacios simples), quita el prefijo `NNN - ` y las tildes. | En 2019 y 2024 los nombres traen un código delante (`005 - Plaza Italia`), y 2016 usa tildes (`Pacífico`) mientras 2019 no (`PACIFICO`). Sin esto, la misma estación quedaría con nombres distintos según el año. |
| 5 | Silver | En 2016, `duracion_seg` se calcula como fin − inicio y se ignora `duracion_recorrido`; en 2019 y 2024 se usa la columna original (en 2019, sin la coma de miles). | La consigna lo indica para duraciones en otra unidad; además, la de 2016 no coincide con las fechas. En 2019 y 2024 coincide al 100 % con fin − inicio. |
| 6 | Silver | Los viajes con `duracion_seg = 0` (34.247 en 2024) son válidos. | No violan ninguna regla: un fin igual al inicio no es un fin anterior al inicio. Probablemente sean retiros cancelados; queda para el análisis. |
| 7 | Entrega | Se entregan tests automáticos en `tests/` (pytest, datos sintéticos chicos) además de la estructura pedida. | Verifican cada regla de calidad, la normalización y la idempotencia sin tener que correr el pipeline sobre 10 M de filas. |
| 8 | Bronze | Se lee con `keep_default_na=False, na_values=[""]`: solo la celda vacía es nulo; textos como `NA` o `null` se guardan literales. | Con los valores por defecto, pandas convierte `"NA"` en nulo, y eso ya es interpretar el dato. Caso real: 2019 escribe `NA` sin comillas en `edad_usuario` (765) y `long_estacion_destino` (1.760). Silver los convierte a nulo. |
| 9 | Bronze | Se lee con `encoding="utf-8-sig"`. | Los archivos de 2024 empiezan con BOM, que es una marca de codificación y no un dato. Sin esto, la primera columna se llamaría `\ufeffid_recorrido`. |
| 10 | Bronze | Lectura por chunks de 500.000 filas, escritura incremental con `pyarrow.ParquetWriter` y esquema explícito todo `string`. | El CSV de 2019 pesa 1,9 GB. Así bronze usa como máximo ~1,1 GB de RAM. El esquema fijo evita que un chunk con una columna toda vacía cambie su tipo. |
| 11 | Todas | Cada tabla es `<capa>/<tabla>/data.parquet` y se escribe primero a `data.parquet.tmp`, que después reemplaza al definitivo (`os.replace`). | Idempotencia: cada ejecución pisa el archivo anterior y nunca agrega. Si el proceso se corta, no queda un Parquet a medio escribir. Verificado: dos corridas dan reportes idénticos byte a byte. |
| 12 | Bronze | Si un ZIP tuviera más de un CSV de datos (ignorando `__MACOSX/` y archivos ocultos), el pipeline corta con un error en lugar de adivinar. | Hoy cada ZIP tiene uno solo. Elegir uno al azar podría ingestar el archivo equivocado sin aviso. |
| 13 | Bronze | `_archivo_origen` guarda el nombre del archivo en `data/raw/` (el ZIP, no el CSV interno) y `_fecha_ingesta` es una sola marca por archivo y ejecución. | Sigue el ejemplo de la consigna. El CSV interno de cada ZIP queda en la tabla de la Tarea 1. |
| 14 | Silver | La normalización de estación también quita guiones sueltos al inicio (`- Ciudad Universitaria II`, `288- 11 de septiembre`). Los nombres que en el origen son solo un número (`175`, `234`, ids 300 y 350 de 2019) se dejan así. | Son errores de carga del origen. El guion se puede quitar sin perder información; el nombre real de `175` no se puede deducir. |
| 15 | Silver | La regla `DUPLICADO` se aplica literal: un `id_viaje` que ya apareció en una fila anterior (orden 2016 → 2019 → 2024, y orden de fila) se rechaza, salvo que antes haya fallado otra regla. | Es el texto de la consigna. Hay un solo caso (2024, id 22425357, dos filas idénticas). |
| 16 | Silver | Fechas `datetime64[ns]` y textos `string` se fuerzan de forma explícita (`silver.tipar`). | pandas 3 parsea por defecto a `datetime64[us]` y usa el tipo `str`. Sin la conversión, el esquema canónico no coincidiría. `validar_esquema` lo controla antes de guardar. |
| 17 | Silver | Una `fecha_alta` de usuario que no se pueda interpretar queda `NaT` y no se rechaza. | La consigna no lo pide como regla. En los datos actuales no hay casos. |
| 18 | Gold | `dim_fecha` es un calendario continuo entre el primer y el último día de inicio (2016-01-01 → 2024-12-31), incluidos 2017-2018 y los días sin viajes. | "Una fila por cada día del período cubierto". Un calendario completo permite ver los huecos y no depende de qué días tuvieron datos. |
| 19 | Gold | `dia_semana` sale de un diccionario propio (`lunes` … `domingo`) y no de `strftime("%A")`. | `strftime` depende del idioma configurado en la máquina; así el resultado es siempre el mismo. |
| 20 | Gold | `dim_estacion` respeta la consigna: una fila por id, con el nombre del año más reciente (si ese año hubiera varios, el más frecuente y después el alfabético). Además se agrega `dim_estacion_anio` (`id_estacion`, `anio`, `nombre_estacion`) con el nombre que tenía cada estación **en cada año**, y el top 10 por año usa esa tabla. | De los 96 ids de 2016, 22 cambian de nombre después. Algunos son renombres de la misma estación (`ZOOLOGICO` → `ECOPARQUE`, `RETIRO` → `RETIRO I`), pero otros son ids **reasignados a otra estación** cuando el sistema cambió en 2019. Por ejemplo, el id 1 era `FACULTAD DE DERECHO` en 2016 (12.600 viajes) y en 2019 es `ERRONEA` (132 viajes); la Facultad de Derecho pasó al id 202. Lo mismo con el id 10: `PUERTO MADERO - UCA` → `KP1808000368`. Con solo `dim_estacion`, el top 10 de 2016 mostraba `ERRONEA` y `KP1808000368` para viajes que salieron de la Facultad de Derecho y de Puerto Madero. Los conteos eran correctos; el nombre mostrado no. `dim_estacion_anio` sigue siendo una tabla de gold, así que los reportes se siguen calculando solo con gold. |
| 21 | Gold | `fecha_key` y `hora_inicio` salen de `fecha_hora_inicio`; `duracion_min = round(duracion_seg / 60, 1)`; `es_circular` compara ids, no nombres. | Un cambio de nombre no cambia la estación. Los viajes que terminan al año siguiente (2024-12-31 → 2025-01-01) cuentan en el año de inicio. |
| 22 | Reportes | El año de los reportes 1, 2 y 4 sale de `dim_fecha` (fecha de inicio). El nombre del top 10 sale de `dim_estacion_anio` para ese año (decisión 20). El top 10 ordena por cantidad descendente y, ante un empate, alfabéticamente; `ranking` va de 1 a 10 sin repetir. | Los reportes se calculan solo con gold, que no tiene `anio_fuente`. El desempate hace que el resultado no dependa del orden de las filas. |
| 23 | Reportes | El reporte 3 usa inner join con `dim_usuario` e incluye el género y el rango `DESCONOCIDO`. Porcentajes: circulares con 1 decimal, cuarentena con 2 (como en los ejemplos). CSV con coma, punto decimal y sin separador de miles. | Un viaje sin usuario conocido no tiene ni edad ni género. Mostrar los desconocidos deja ver cuánto pesan. |

## Lectura de los reportes

### Cobertura temporal (`viajes_por_mes.csv`)

Los archivos no cubren los años en forma pareja. Antes de comparar meses o años conviene tener en cuenta:

| Año | Primer viaje | Viajes en silver | Observación |
| :--- | :--- | ---: | :--- |
| 2016 | 2016-01-01 | 503.252 | Muy desparejo: de 2.509 viajes en abril a 91.458 en octubre; de enero a mayo hay menos de 18.000 por mes. Además falta el 15,7 % del año, en cuarentena por no tener fecha de fin (decisión 1). |
| 2019 | **2019-02-09** | 6.207.851 | **No hay enero**, y febrero tiene solo 11.375 viajes (empieza el día 9). Marzo y abril rondan los 200.000; de mayo a noviembre, entre 560.000 y 860.000. Coincide con el cambio de sistema de 2019 (decisión 3). |
| 2024 | 2024-01-01 | 3.555.217 | Año completo y parejo: entre 238.000 y 373.000 viajes por mes. |

Son características de los datos publicados, no del pipeline: la conciliación de silver confirma que no se perdió ninguna fila. Por eso, una comparación de volumen entre años (por ejemplo, 2019 contra 2024) debería hacerse por mes y no por total anual.

### ¿Cambian las 10 estaciones más usadas de un año a otro? (`top10_estaciones_por_anio.csv`)

**Sí, bastante.** Solo 3 estaciones están en el top 10 de los tres años: `PACIFICO`, `PLAZA ITALIA` y `CONGRESO`. Entre 2016 y 2019 se repiten 5 de las 10, y entre 2019 y 2024 otras 5.

| | 2016 | 2019 | 2024 |
| :--- | :--- | :--- | :--- |
| 1.º | PARQUE LAS HERAS | CONSTITUCION | CONSTITUCION |
| 2.º | RETIRO | PACIFICO | PACIFICO |
| 3.º | PACIFICO | PARQUE LAS HERAS | PLAZA DE LA SHOA |

- **La red creció:** de 96 estaciones con viajes en 2016 a 412 en 2019 y 398 en 2024. Con más estaciones para elegir, aparecen nuevas cabeceras y los viajes se reparten más.
- **Los nodos de transporte ganan peso:** `CONSTITUCION` (estación de trenes y colectivos) no existía en los datos de 2016 y es la primera en 2019 y en 2024. `RETIRO`, segunda en 2016, en 2019 y 2024 aparece dividida en dos estaciones (`RETIRO I` y `RETIRO II`), y solo `RETIRO II` entra al top.
- **Tres fijas:** `PACIFICO` (centro), `PLAZA ITALIA` (Palermo) y `CONGRESO` siguen en el top en los tres años.
- **En 2024 cambia la segunda mitad del top:** entra `PLAZA DE LA SHOA`, que no aparece en 2019, y suben `JULIETA LANTERI`, `BARRANCAS DE BELGRANO`, `HOSPITAL DE CLINICAS` y `FACULTAD DE DERECHO`, que ya existían en 2019 pero no estaban entre las diez primeras.
- **Volumen:** la primera estación de 2019 tiene más del doble de viajes que la de 2024 (86.798 contra 38.213), en línea con el total anual (6,2 M contra 3,6 M).

Cada estación figura con el nombre que tenía ese año (decisión 20). Sin eso, el top 10 de 2016 mostraría `ERRONEA` y `KP1808000368` en los puestos 7 y 8.
