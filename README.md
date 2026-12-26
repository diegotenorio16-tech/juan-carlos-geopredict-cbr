# GeoPredict CBR: software de prediseño de CBR de subrasante

Software de acompañamiento del manuscrito sobre la predicción del CBR de subrasante a partir de propiedades índice y de compactación con aprendizaje automático y validación agrupada por proyecto, en preparación para *Geotechnics* (MDPI); aún no enviado, sin DOI. Autores: ver `CITATION.cff`. Trabajo de GECOTRAN, grupo de investigación. El software es de los autores y se publica con licencia MIT (solo el código).

> **Alcance.** El CBR que entrega el programa es una **estimación de prediseño**. **No reemplaza el ensayo de CBR de laboratorio** (MTC E 132 / ASTM D1883).

## Qué hace

- Estima el CBR al 95 % de la máxima densidad seca (MDS) a partir de seis datos de laboratorio (grava, finos, límite líquido, índice plástico, óptimo contenido de humedad y MDS), el índice de grupo AASHTO, el SUCS y la región.
- Clasifica la subrasante en las categorías S0 a S5 del Manual de Carreteras (RD 10-2014-MTC/14) y muestra el texto normativo que corresponde a la categoría.
- Calcula el número de calicatas y ensayos de CBR a partir del IMDA (tabla de elaboración propia a partir de normas del MTC).
- Verifica la aptitud de una cantera o mezcla como sub-base o base solo por CBR, límite líquido, índice plástico y altitud.
- Calcula el espesor de afirmado por el método NAASRA (con redondeo hacia arriba a múltiplos de 50 mm, mínimo 150 mm) y dosifica mezclas de materiales contra el huso granulométrico.
- Genera un informe en PDF desde la interfaz de escritorio (PyQt5).
- Incluye un segundo modelo, de CBR al 100 % de la MDS, y modelos regionales; ambos con validación limitada (ver abajo).

## Qué NO hace

- **No diseña espesores de sub-base ni de base.** Solo verifica aptitud. El único espesor que calcula es el de afirmado (NAASRA).
- **No implementa el método de Rothfuchs** ni otro método de áreas balanceadas; la dosificación es combinación lineal con búsqueda exhaustiva.
- **No entrega intervalos de predicción.** El valor es puntual. El script `code/analysis/intervalos_prediccion.py` es un análisis aparte: usa regresión cuantílica con Gradient Boosting, que no es el modelo puntual (Random Forest), de modo que su cobertura describe otro modelo.
- **Las coordenadas no entran al modelo.** El mapa y la litología (INGEMMET) son informativos; el modelo usa las seis variables, el índice de grupo, el SUCS agrupado y la región.
- **No detecta suelos de CBR muy bajo (S0).** Ver cifras.
- **El CBR predicho no reemplaza el ensayo.** Tampoco verifica abrasión, equivalente de arena, sales ni durabilidad.
- El CBR al 100 % se entrenó solo con calicatas de subrasante (93 proyectos, 1379 ensayos): su aplicación a material de cantera está fuera del dominio de entrenamiento y es orientativa.

## Cifras medidas (modelo de los autores)

El modelo que usa el software es un **Random Forest** (`RandomForestRegressor`, scikit-learn): 241 árboles, profundidad máxima 16, mínimo de 5 ensayos por hoja y 30 % de las variables por división, con un solo hilo guardado en el modelo. Son valores agregados de las corridas del protocolo de comparación; la combinación agregada no se evaluó como tal.

El modelo se entrena con la base limpia del artículo (2319 ensayos, 246 proyectos). Cifras con validación dejando fuera un proyecto completo por vez (LOGO, 246 pliegues), medidas el 25-dic-2026 con ese modelo, un único ajuste con semilla 42 y sin búsqueda de hiperparámetros (origen: `validacion/validacion_RF.json` y los demás archivos de `validacion/`, del reajuste del 25-dic-2026; ver `MODELO_REAJUSTADO_2026-12-25.md`). Los hiperparámetros se eligieron con todas las corridas del protocolo de comparación y cada pliegue entrena con todos los proyectos menos uno, de modo que esta validación **no es anidada**, no es comparable con la validación anidada del protocolo común del artículo y puede ser algo optimista:

| Medida | Valor |
|---|---|
| Base de entrenamiento (ensayos y proyectos) | 2319 ensayos, 246 proyectos (la base limpia del artículo) |
| R² | 0,582 (IC 95 % por expediente: 0,472 a 0,653) |
| MAE | 6,59 puntos de CBR (RMSE 9,34) |
| Ensayos con CBR < 3 % (S0) predichos con CBR < 3 % | 0 de 41 |
| Ensayos con CBR < 6 % (S0 + S1) predichos con CBR ≥ 6 % | 250 de 330 |
| Ensayos S1 asignados a S1 | 61 de 289 |
| Acierto de categoría S0 a S5 | 47,3 % (1097 de 2319); 91,2 % a lo sumo una categoría de diferencia |

**Base de entrenamiento:** el modelo titular se entrena con la base limpia del artículo (2319 ensayos, 246 proyectos); se indica con la variable de entorno `GEOPREDICT_BASE_CSV`. El modelo se reajustó con ella el 25-dic-2026 y las cifras de la tabla son de ese modelo. El modelo del 22-dic-2026 se había entrenado con una base de 2370 ensayos y 249 proyectos (R² 0,559 con el mismo esquema de validación); no se debe mezclar con las cifras de arriba. El programa anterior (Gradient Boosting) se entrenó con una base de 2383 ensayos; sus cifras no se reproducen aquí porque corresponden a otro modelo, otra base y otro esquema de validación.

Estas cifras saldrán de la base completa, que no se publica; con el ejemplo sintético no se reproducen y cualquier R² calculado sobre él carece de significado. Con Random Forest ningún ensayo de CBR < 3 % se predijo por debajo de 3 % (0 de 41), de modo que el aviso «sin desempeño demostrado por debajo de 3 %» se mantiene.

## Filas de procedencia dudosa (declaradas)

- **40 filas de resúmenes de calicatas antiguos (retiradas).** La base de 2370 ensayos del 22-dic-2026 incluía 40 filas de resúmenes de calicatas de laboratorio de versiones antiguas de la base; en ellas, 34 de los 40 valores de CBR al 100 % eran múltiplos enteros de un mismo número y su procedencia no pudo contrastarse con hojas de laboratorio. Esas 40 filas se retiraron de la base limpia del 25-dic-2026 (junto con 8 filas inconsistentes no verificables y 3 filas cuyo CBR se había calculado con la densidad del molde: 51 filas en total, de 2370 a 2319), y el modelo se reajustó sin ellas.
- **Filas coincidentes con hojas de laboratorio revisadas aparte** (16 en la base de 2370 ensayos; 13 en la de 2319). Ver `LIMITACIONES_CONOCIDAS.md`.

## Disponibilidad

- **Se publica:** el código (MIT), un **ejemplo sintético** (`data/ejemplo_sintetico_cbr.csv`) y los scripts de análisis.
- **No se publica:** los datos originales, porque son de terceros (expedientes técnicos y tesis). Deben consultarse en sus fuentes originales. La tabla de procedencia por fuente está en `PROCEDENCIA_DATOS.md`.
- **No se publican los modelos entrenados** ni ejecutables ni informes PDF.
- No se distribuye ejecutable: PyQt5 es GPL v3 o licencia comercial, y un binario que lo empaquete debe cumplir esa licencia. Solo se publica el código fuente.

## Instalación

Python 3.11, solo CPU. En Windows, con el lanzador `py`:

```powershell
py -3.11 -m pip install -r requirements.txt
```

Los modelos guardados (`.pkl`) solo se cargan con la misma versión de scikit-learn con que se entrenaron (la de las pruebas es 1.7.2); cada usuario entrena los suyos.

Para dejar fuera de la base alguna fuente por su código (por ejemplo, si la tabla propia trae una fuente que no corresponde), `entrenar_produccion.py` lee la variable de entorno `GEOPREDICT_EXCLUIR_FUENTES` (códigos separados por coma). Sin ella se usan todas las filas válidas.

## Cómo correrlo

```powershell
# 1. Entrenar modelos de demostración (Random Forest) con el ejemplo sintético (unos 15 s). Se escriben en
#    code/geopredict_cbr/modelos/ (ignorada por git).
cd code\analysis
mkdir run; cd run
$env:OMP_NUM_THREADS="2"; $env:GEOPREDICT_SOFTWARE_DIR="..\..\geopredict_cbr"; $env:PYTHONPATH=".."
py -3.11 -P ..\entrenar_produccion.py 2
cd ..\..\..

# 2. Ejemplo de entrada y salida sin interfaz
py -3.11 -P code\geopredict_cbr\ejemplo_entrada_salida.py

# 3. Interfaz de escritorio (PyQt5)
py -3.11 code\geopredict_cbr\pyqt5\main.py
```

En Windows también sirve `ABRIR_GEOPREDICT_CBR.bat` (paso 3). En Linux o macOS: `python3.11` en lugar de `py -3.11` y `export` en lugar de `$env:`. El manual de uso está en `USO.md`. Las predicciones con modelos entrenados sobre el ejemplo sintético no tienen validez de ingeniería.

## Contenido

```
data/                         ejemplo sintético y descripción de columnas
code/geopredict_cbr/          app/ (cbr_core), afirmado/, dosificacion/, pyqt5/ (interfaz), scripts/
code/analysis/                validación por proyecto, optimizadores, comparación, entrenamiento
validacion/                   cifras de validación del Random Forest (CSV y JSON agregados, sin datos de terceros)
USO.md                        manual breve con ejemplo de entrada y salida
PROCEDENCIA_DATOS.md          procedencia de las fuentes de datos (tabla por fuente y por grupo de fuentes)
LIMITACIONES_CONOCIDAS.md     limitaciones y puntos sin resolver
MANIFIESTO.md                 archivos con tamaño y SHA-256
```

## Agradecimientos

Los autores agradecen a la Universidad Nacional de San Cristóbal de Huamanga por el apoyo recibido para realizar este trabajo.

## Cómo citar y licencia

Ver `CITATION.cff` (versión 0.1.0); cuando exista el DOI del artículo, citar el artículo. Titularidad del software: de los autores. Licencia del código: MIT (`LICENSE`); la licencia cubre solo el código, no los datos de terceros ni modelos entrenados.
