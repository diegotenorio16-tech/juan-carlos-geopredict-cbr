# Modelo reajustado el 25-dic-2026 (base limpia)

Este archivo documenta el modelo del programa tras el reajuste del 25-dic-2026. **Los archivos de modelo (`.pkl`) y los metadatos (`.json`) no forman parte del repositorio** (están excluidos en `.gitignore`); aquí solo se publican sus huellas SHA-256 para que quien los regenere pueda comprobar si obtuvo los mismos archivos.

## Qué se hizo

- Un único ajuste del Random Forest del programa con los mismos hiperparámetros del 22-dic-2026, sin búsqueda: `n_estimators` 241, `max_depth` 16, `min_samples_leaf` 5, `max_features` 0,3, `random_state` 42 (un hilo guardado en el modelo). Se entrenaron con el mismo script los seis modelos de producción (principal, costo-sensible, CBR al 100 %, red neuronal, HBM y regional de Ayacucho).
- Base de entrenamiento: la base limpia del artículo, **2319 ensayos, 246 proyectos** (grupos de validación), 41 ensayos S0 y 289 S1. Huella SHA-256 de ese archivo: `aaf7e1357372255fb52b0eacb0903af8e7b9e8b4bb86a6865bea7b509844bdde`. **La base no se publica** (datos de terceros); la huella solo permite que quien disponga de la misma base compruebe que es la misma.
- Frente a la base del 22-dic-2026 (2370 ensayos, 249 proyectos) se retiraron 51 filas: 40 de resúmenes de calicatas antiguos, 8 inconsistentes no verificables y 3 con el CBR calculado con la densidad del molde.
- Entorno: Python 3.11.9, scikit-learn 1.7.2, CPU, 4 trabajos en paralelo; duración total del entrenamiento 198 s. El modelo principal tiene 30 variables de entrada; el de CBR al 100 %, 29.

## Huellas de los archivos generados (no publicados)

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| `modelos/modelo_oficial_gb.pkl` (principal, CBR al 95 %) | 7796113 | `2e304c0a7152f50556ace69085f800f17bba3be7953b9c55aff2742fce7bd152` |
| `modelos/modelo_cbr100.pkl` | 4625627 | `76d17bab31f6f3de38643d2cc6b265ad5b1a2e829e0052ae8c424bc033606f89` |
| `modelos/modelo_costosensible_gb.pkl` | 7814113 | `44ff674c620a03916f810ee110097992903b14218b4e2dfdbf52773cde653c04` |
| `modelos/modelo_mlp.pkl` | 112545 | `21c23d564ea1ec46285a1a6992c32ce67180173dd6b68e7c9c67fa61741331f4` |
| `modelos/modelo_hbm.pkl` | 2028778 | `cc5ab93a9f0bc47226bbf2cef8d7fd05d0c0c45a9dae88f8b042530168dee1f6` |
| `modelos/regionales/modelo_ayacucho.pkl` | 2324545 | `6f415d017bd058396103363eb439569bb8531097fd66659524d5e9b77029e658` |
| `modelos/metadata_modelos.json` | | `30b7c1c28eb981e11b16b7d35b5812f85086dc27330da25bdb5ba1464aaf7832` |
| `modelos/metadata_cbr100.json` | | `dcd7c1e67f913ad0c86740aff7453c6e848a8722d853043bccdb7461e7e26548` |
| `modelos/regionales/metadata_ayacucho.json` | | `3ae3130c626658fb31f22e06a71b268e60aa477154f80db7d89d2028c733b13b` |

Origen: `SHA256_modelos.txt` y `INFORME.md` de la carpeta de trabajo del reajuste. El modelo guardado es exactamente el de un ajuste de semilla 42 sobre la base indicada (un verificador independiente ajustó el mismo Random Forest y obtuvo predicciones idénticas, diferencia máxima 0,0).

## Validación del modelo principal (en `validacion/`)

Validación dejando fuera un proyecto por vez (LOGO, 246 pliegues), un ajuste con semilla 42: R² 0,582 (IC 95 % por proyecto, bootstrap: 0,472 a 0,653), MAE 6,59, RMSE 9,34. Con otra semilla del bosque el R² cambia en el tercer decimal (entre 0,580 y 0,585 en las semillas probadas por el verificador), de modo que los tres decimales no deben leerse como precisión. **No es anidada** (los hiperparámetros ya habían visto todos los proyectos) y **no es comparable** con la validación anidada de 5 pliegues del protocolo común del artículo: la diferencia de cifra se debe sobre todo a que cada pliegue entrena con todos los proyectos menos uno y no con cerca del 80 %. Las cifras salen de `validacion/validacion_RF.json` y de las demás tablas de `validacion/`, generadas con la base limpia por el script de validación del reajuste.

## Cómo regenerar los modelos

1. Disponer de la base de entrenamiento propia con las columnas que lee `code/analysis/common.py` (el repositorio solo trae un ejemplo sintético, con el que los modelos resultantes son de demostración).
2. Desde `code/analysis`: definir `GEOPREDICT_BASE_CSV` (ruta de la base) y `GEOPREDICT_SOFTWARE_DIR` (carpeta de salida) y ejecutar `entrenar_produccion.py` con Python 3.11 (argumento opcional: número de trabajos en paralelo). Sin `resultados/ganador.json` el script usa `PARAMS_RF` de `common.py`.
3. Comparar las huellas con la tabla anterior.

## Lo que no se pudo comprobar

- Los archivos `.pkl` no se regeneraron desde esta versión del repositorio para esta documentación (no se hizo ningún entrenamiento). Los modelos se entrenaron con la copia de trabajo de los scripts anterior a su publicación; frente a la versión del repositorio, `entrenar_produccion.py` y `common.py` difieren solo en la opción `GEOPREDICT_EXCLUIR_FUENTES` / parámetro `excluir` (en la copia de trabajo se excluía por defecto un expediente que no figura en la base de 2319 filas) y en el campo `es_demostracion_sintetica` de los metadatos. Por esa razón las huellas de los `.json` regenerados pueden no coincidir, y el resultado de los `.pkl` debe coincidir si se usa la misma base, las mismas versiones de librerías y la misma semilla; no está comprobado.
- Con otras versiones de scikit-learn o numpy las huellas de los `.pkl` pueden diferir aunque el modelo sea equivalente.
- No se hizo validación anidada del modelo del programa.
