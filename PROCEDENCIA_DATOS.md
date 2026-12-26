# Procedencia de los datos

Los ensayos con los que se entrenó y validó el modelo provienen de estudios de suelos de expedientes técnicos de obra y de tesis de terceros. **No se redistribuyen.** Esta página declara la procedencia de los datos con códigos anónimos; la correspondencia con los nombres reales de proyectos, documentos y laboratorios no se publica.

**Alcance.** 282 fuentes, 88 documentos, 262 grupos de validación (proyectos), 2383 ensayos (modelo) y 2370 ensayos (P_principal, 249 grupos). «Fuente» es la unidad del maestro (columna `Fuente`): una tesis puede reunir muchas fuentes (un proyecto cada una) y un expediente suele ser una sola. «Grupo de validación» es la unidad de la validación por proyecto completo. «Documento» es el archivo del que se tomaron los datos.

**Nota del 25-dic-2026 sobre la base del modelo.** Esta tabla describe la base del 22-dic-2026 (2383 ensayos del modelo y 2370 de P_principal). El modelo del programa se reajustó el 25-dic-2026 con la base limpia de 2319 ensayos y 246 grupos de validación, que es P_principal sin 51 filas (40 de resúmenes de calicatas antiguos, 8 inconsistentes no verificables y 3 con el CBR calculado con la densidad del molde). La tabla no se regeneró para esa base: los números de ensayos, de grupos y de fuentes de las filas son, por tanto, cotas superiores de lo que contiene la base de 2319 y los totales de 2383 y 2370 no aplican a ella. En la declaración de limitaciones de más abajo, las 40 filas antiguas ya no forman parte de la base del modelo y quedan 13 de las 16 filas coincidentes.

## Cómo se presenta la tabla

- **Fuentes con 4 ensayos o más** (146 fuentes): una fila por fuente, con código S###, región o corredor, tipo de documento, rango de años y número de ensayos.
- **Fuentes con 1 a 3 ensayos** (136 fuentes, 258 ensayos): no se listan una a una. Se reúnen en 14 grupos de fuentes (GR01 a GR14) por región y tipo de documento; cada grupo reúne al menos 3 fuentes y 4 ensayos. Si una región no alcanzaba ese mínimo para un tipo de documento, sus fuentes pasan a un grupo de la zona (Norte, Centro o Sur) y, si aun así no alcanzaba, a un grupo de varias zonas o de varios tipos. Cada fila de grupo da el número de fuentes, de documentos, de proyectos de validación y el rango del número de ensayos por fuente.
- **Años en rangos** (2014-2017, 2018-2020, 2021-2023, 2024-2026), no el año exacto. «No determinado» indica que el documento no permitió fijar el año. En los grupos, el rango va del primer al último bloque de sus fuentes.
- **Tipo de documento**: tesis; estudio de suelos de expediente técnico; base de datos derivada de una tesis (CSV). La base derivada solo aporta los datos del CSV, no el documento original.
- **Proyectos de validación.** Los 262 proyectos (249 en P_principal) se cuentan sin repetir en el conjunto completo. Como un proyecto puede tener fuentes en filas distintas, la suma de la columna `n_grupos_validacion` de las filas (277) es mayor que 262; el total correcto es 262 (y 249 para P_principal, columna `n_grupos_validacion_P`: suma de filas 264).
- **Número de ensayos por tramos.** En las filas con 11 o más ensayos el número se da por tramos (11-30, 31-100, más de 100), en las columnas de modelo, de P_principal y de rango por fuente; las filas con 4 a 10 ensayos llevan el número exacto. Por eso las columnas ya no se pueden sumar. Los totales exactos son 2383 (modelo) y 2370 (P_principal), y los exactos por región, tipo de documento y estado de lectura están en los resúmenes de este texto.

## Lo que esta tabla no afirma

El estado de verificación de la lectura es el de la revisión documental del 21 y 22 de diciembre de 2026: revisión del texto por palabras clave y, en documentos escaneados, lectura por OCR sin verificar en la imagen. **No** significa que cada fila se haya releído en su hoja de laboratorio. «Leído (texto digital)» quiere decir revisado por palabras clave, no leído página por página.

## Limitaciones declaradas

- **Lecturas de laboratorio sin contrastar.** Dentro de los 2383 ensayos del modelo hay 40 filas antiguas cuyas lecturas de laboratorio no se pudieron contrastar con el registro crudo, y 16 filas cuyos valores coinciden con hojas de laboratorio auditadas (patrones repetidos en las lecturas). Las dos listas no se solapan. Estas cifras se declaran solo como totales; la tabla no las marca por fuente.
- **Laboratorio no determinado.** En la auditoría de laboratorio, 58 fuentes (259 filas) quedaron con el laboratorio no determinado porque el mapa de fuentes del 22 de octubre no daba una ruta utilizable al documento. La cifra no significa que el documento sea ilegible ni que los datos no se hayan usado, y no coincide con el criterio de «no legible o no revisado» de la tabla (ver el resumen por estado de verificación).
- **Nivel de compactación.** En las tesis donde el documento no declara si el CBR se midió al 95 % o al 100 % de la MDS, se tomó un supuesto; la columna de observaciones lo indica.
- **Agrupación.** Al reunir las fuentes de 1 a 3 ensayos se pierde el detalle por fuente en esas filas; los estados de lectura y las observaciones de los grupos se dan como recuentos de fuentes.

## Resumen por región o corredor (ensayos)

Las regiones y corredores con pocas fuentes, o con una sola fila en tramo, se reúnen en «Otras regiones y corredores» (Piura, Ica, Callao, Cusco, Cajamarca, Huancavelica y los corredores Ayacucho-Apurímac, Cusco-Puno y Lima-Huánuco) para que ningún total regional permita deducir el número de ensayos de una fuente.

| region_o_corredor | ensayos_2383 | ensayos_2370 |
|---|---|---|
| Huánuco | 856 | 856 |
| Ayacucho | 705 | 705 |
| Otras regiones y corredores | 379 | 377 |
| Junín | 364 | 363 |
| Apurímac | 37 | 30 |
| Puno | 12 | 11 |
| La Libertad | 11 | 10 |
| Lima | 9 | 9 |
| San Martín | 4 | 4 |
| Pasco | 3 | 3 |
| Límite Cusco/Junín (sin asignar) | 1 | 1 |
| Tacna | 1 | 0 |
| Áncash | 1 | 1 |

## Resumen por tipo de documento

| tipo | fuentes | documentos | ensayos_2383 | ensayos_2370 |
|---|---|---|---|---|
| tesis | 197 | 17 | 1883 | 1883 |
| estudio de suelos de expediente técnico | 72 | 70 | 487 | 487 |
| base de datos derivada de una tesis (CSV) | 13 | 1 | 13 | 0 |

## Resumen por estado de verificación de la lectura

| estado_verificacion_lectura | fuentes | ensayos_2383 | ensayos_2370 |
|---|---|---|---|
| leído (texto digital) | 73 | 1214 | 1214 |
| no legible o no revisado | 13 | 13 | 0 |
| parcial | 196 | 1156 | 1156 |

Definiciones: **leído (texto digital)**, el documento tiene texto digital y se revisó por palabras clave; **parcial**, el documento es un escaneado leído por OCR de 100 ppp sin verificar en imagen, o solo parte de sus páginas tiene texto, o solo una parte de los valores se halló; **no legible o no revisado**, el documento no se pudo abrir o no se localizó (solo se dispone de la base derivada).

## Tabla de fuentes y grupos de fuentes

| codigo | unidad | region_o_zona | tipo_de_documento | rango_de_anios | n_fuentes | n_documentos | n_grupos_validacion | n_ensayos_modelo_2383 | n_ensayos_P_principal_2370 | n_grupos_validacion_P | rango_n_por_fuente | estado_verificacion_lectura | protocolo_CBR_declarado_en_documento | observaciones |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S001 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S003 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S006 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S008 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S010 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S011 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S012 | fuente | Junín | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado |  |
| S013 | fuente | Cusco | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 4 | 4 | 1 | 4 | leído (texto digital) | no declarado |  |
| S015 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S017 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S018 | fuente | Corredor Ayacucho-Apurímac | tesis | 2018-2020 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | solo formato | datos recopilados de otra fuente; protocolo de ensayo no declarado |
| S020 | fuente | Corredor Lima-Huánuco | tesis | 2018-2020 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | solo formato | datos recopilados de otra fuente; protocolo de ensayo no declarado |
| S022 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S023 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S026 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S028 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S032 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S033 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S036 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S040 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S041 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S043 | fuente | San Martín | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado |  |
| S045 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S050 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S052 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S053 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S054 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S056 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S062 | fuente | Piura | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | declarado |  |
| S065 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | leído (texto digital) | no declarado |  |
| S066 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S067 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S069 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | no declarado |  |
| S072 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S074 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S075 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | leído (texto digital) | no declarado |  |
| S076 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S085 | fuente | La Libertad | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | declarado |  |
| S086 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S087 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S088 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S091 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S092 | fuente | Junín | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 10 | 10 | 1 | 10 | parcial | no declarado |  |
| S094 | fuente | Junín | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | no declarado |  |
| S096 | fuente | Callao | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | parcial | no declarado |  |
| S097 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S098 | fuente | Huancavelica | estudio de suelos de expediente técnico | 2018-2020 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado |  |
| S099 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S100 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S104 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S106 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S107 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S108 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | leído (texto digital) | solo formato |  |
| S110 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 9 | 9 | 1 | 9 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S113 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S114 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S118 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | leído (texto digital) | no declarado |  |
| S121 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | leído (texto digital) | no declarado |  |
| S122 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S124 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S125 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S127 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S128 | fuente | Callao | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado |  |
| S131 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S134 | fuente | Ica | estudio de suelos de expediente técnico | 2014-2017 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | declarado |  |
| S135 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S139 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S141 | fuente | Corredor Cusco-Puno | tesis | 2018-2020 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | solo formato | datos recopilados de otra fuente; protocolo de ensayo no declarado |
| S144 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S145 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S147 | fuente | Junín | tesis | 2024-2026 | 1 | 1 | 1 | >100 | >100 | 1 | >100 | leído (texto digital) | no declarado |  |
| S148 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S149 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S152 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | declarado |  |
| S153 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S156 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S160 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S163 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S166 | fuente | Piura | tesis | 2014-2017 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | leído (texto digital) | declarado | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S168 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S170 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S171 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S172 | fuente | Ayacucho | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado |  |
| S173 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 9 | 9 | 1 | 9 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S176 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S177 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S179 | fuente | Huancavelica | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado |  |
| S180 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S181 | fuente | Callao | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | solo formato |  |
| S183 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | >100 | >100 | 1 | >100 | leído (texto digital) | no declarado |  |
| S184 | fuente | Apurímac | estudio de suelos de expediente técnico | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | declarado |  |
| S187 | fuente | Apurímac | estudio de suelos de expediente técnico | 2018-2020 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | declarado |  |
| S188 | fuente | Junín | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | solo formato |  |
| S190 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S191 | fuente | La Libertad | tesis | 2018-2020 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | leído (texto digital) | declarado |  |
| S193 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S199 | fuente | Ayacucho | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | declarado |  |
| S200 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S201 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | leído (texto digital) | solo formato |  |
| S203 | fuente | Junín | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado |  |
| S204 | fuente | Junín | tesis | 2014-2017 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | leído (texto digital) | declarado |  |
| S206 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S207 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | leído (texto digital) | no declarado |  |
| S209 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S210 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | leído (texto digital) | no declarado |  |
| S213 | fuente | Junín | estudio de suelos de expediente técnico | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | declarado |  |
| S215 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S216 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S218 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S219 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | parcial | solo formato |  |
| S221 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S222 | fuente | Cajamarca | tesis | 2018-2020 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | solo formato | datos recopilados de otra fuente; protocolo de ensayo no declarado |
| S223 | fuente | Apurímac | estudio de suelos de expediente técnico | 2024-2026 | 1 | 1 | 1 | 8 | 8 | 1 | 8 | leído (texto digital) | solo formato |  |
| S224 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S225 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | leído (texto digital) | no declarado |  |
| S226 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S227 | fuente | Cusco | tesis | 2018-2020 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | solo formato | datos recopilados de otra fuente; protocolo de ensayo no declarado |
| S228 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S230 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S231 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S232 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S234 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | parcial | no declarado |  |
| S236 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S238 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S239 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S240 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S243 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | no declarado |  |
| S245 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S246 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S247 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S248 | fuente | Apurímac | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 5 | 5 | 1 | 5 | parcial | no declarado |  |
| S250 | fuente | Ayacucho | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | declarado |  |
| S251 | fuente | Junín | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 9 | 9 | 1 | 9 | parcial | declarado |  |
| S252 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S253 | fuente | Ayacucho | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | no declarado |  |
| S254 | fuente | Junín | estudio de suelos de expediente técnico | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | leído (texto digital) | no declarado |  |
| S255 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S258 | fuente | Junín | estudio de suelos de expediente técnico | 2021-2023 | 1 | 1 | 1 | 10 | 10 | 1 | 10 | parcial | no declarado |  |
| S259 | fuente | Junín | estudio de suelos de expediente técnico | no determinado | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado |  |
| S264 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 11-30 | 11-30 | 1 | 11-30 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S265 | fuente | Cajamarca | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | leído (texto digital) | no declarado |  |
| S268 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 7 | 7 | 1 | 7 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S270 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 4 | 4 | 1 | 4 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S271 | fuente | Ayacucho | tesis | 2021-2023 | 1 | 1 | 1 | 31-100 | 31-100 | 1 | 31-100 | leído (texto digital) | no declarado |  |
| S280 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| S281 | fuente | Huánuco | tesis | 2024-2026 | 1 | 1 | 1 | 6 | 6 | 1 | 6 | parcial | no declarado | anexo de ensayos en imagen, no leído; nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto |
| GR01 | grupo de fuentes | Apurímac | base de datos derivada de una tesis (CSV) | no determinado | 7 | 1 | 7 | 7 | 0 | 0 | 1 | no legible o no revisado (7) | no revisado (7) | documento original no abierto; solo la base derivada (7 de 7 fuentes) |
| GR02 | grupo de fuentes | Apurímac | estudio de suelos de expediente técnico | 2018-2023 (sin año en 1 de 3 fuentes) | 3 | 3 | 3 | 6 | 6 | 3 | 1-3 | parcial (3) | no declarado (2); declarado (1) |  |
| GR03 | grupo de fuentes | Ayacucho | estudio de suelos de expediente técnico | 2024-2026 (sin año en 2 de 11 fuentes) | 11 | 11 | 9 | 11-30 | 11-30 | 9 | 1-3 | parcial (8); leído (texto digital) (3) | declarado (9); no declarado (2) |  |
| GR04 | grupo de fuentes | Huánuco | tesis | 2024-2026 | 66 | 2 | 63 | >100 | >100 | 63 | 1-3 | parcial (65); leído (texto digital) (1) | no declarado (66) | anexo de ensayos en imagen, no leído (65 de 66 fuentes); nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto (65 de 66 fuentes) |
| GR05 | grupo de fuentes | Junín | estudio de suelos de expediente técnico | 2021-2026 (sin año en 2 de 6 fuentes) | 6 | 6 | 6 | 11-30 | 11-30 | 6 | 2-3 | parcial (6) | no declarado (5); solo formato (1) |  |
| GR06 | grupo de fuentes | Lima | estudio de suelos de expediente técnico | no determinado | 4 | 4 | 4 | 9 | 9 | 4 | 1-3 | parcial (4) | no declarado (4) |  |
| GR07 | grupo de fuentes | Piura | estudio de suelos de expediente técnico | no determinado | 3 | 1 | 3 | 6 | 6 | 3 | 2 | parcial (3) | no revisado (3) |  |
| GR08 | grupo de fuentes | Piura | tesis | 2014-2017 | 12 | 1 | 12 | 11-30 | 11-30 | 12 | 1-3 | leído (texto digital) (12) | declarado (12) | nivel de compactación (95 o 100 % de la MDS) no declarado en el documento; supuesto (12 de 12 fuentes) |
| GR09 | grupo de fuentes | Puno | tesis | 2018-2026 | 4 | 4 | 4 | 7 | 7 | 4 | 1-3 | leído (texto digital) (4) | declarado (4) |  |
| GR10 | grupo de fuentes | zona Centro | estudio de suelos de expediente técnico | no determinado | 4 | 4 | 4 | 8 | 8 | 4 | 2 | parcial (3); leído (texto digital) (1) | no declarado (2); solo formato (2) |  |
| GR11 | grupo de fuentes | zona Sur | base de datos derivada de una tesis (CSV) | no determinado | 4 | 1 | 4 | 4 | 0 | 0 | 1 | no legible o no revisado (4) | no revisado (4) | documento original no abierto; solo la base derivada (4 de 4 fuentes) |
| GR12 | grupo de fuentes | zona Sur | estudio de suelos de expediente técnico | 2018-2026 (sin año en 2 de 5 fuentes) | 5 | 5 | 5 | 7 | 7 | 5 | 1-2 | parcial (4); leído (texto digital) (1) | no declarado (3); no revisado (2) |  |
| GR13 | grupo de fuentes | zona Norte | varios tipos | 2018-2023 (sin año en 1 de 4 fuentes) | 4 | 4 | 4 | 5 | 4 | 3 | 1-2 | leído (texto digital) (2); no legible o no revisado (1); parcial (1) | declarado (3); no revisado (1) | documento original no abierto; solo la base derivada (1 de 4 fuentes) |
| GR14 | grupo de fuentes | varias zonas | varios tipos | 2018-2026 (sin año en 1 de 3 fuentes) | 3 | 3 | 3 | 5 | 4 | 2 | 1-3 | leído (texto digital) (2); no legible o no revisado (1) | no revisado (1); solo formato (1); declarado (1) | documento original no abierto; solo la base derivada (1 de 3 fuentes) |
