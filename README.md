# GeoPredict CBR: software (ES / EN)

## English

**What it is.** Companion software of the manuscript *"Subgrade CBR prediction from index and compaction properties with machine learning and grouped validation over 262 Peruvian technical dossiers"* (manuscript in preparation for *Geotechnics*, MDPI; not yet submitted, no DOI). It contains the desktop application (PyQt5), the prediction core `cbr_core`, the gravel-road thickness (NAASRA) and mix-proportioning calculators, and the analysis scripts (leave-one-project-out validation, optimizers, algorithm comparison, prediction intervals). GECOTRAN research group, School of Civil Engineering, Universidad Nacional de San Cristóbal de Huamanga (UNSCH), Ayacucho, Peru.

> **Scope.** The CBR returned by the software is a **pre-design estimate** and **does not replace the laboratory CBR test**, especially for very low CBR soils (class S0, CBR < 3 %), where the model has no demonstrated performance.

### What is NOT included
- **Data.** The test results come from technical dossiers and theses by third parties, whose traceability (entity, nomenclature, CUI) is being completed. They are not redistributed. The full database is available on reasonable request, subject to the terms of the sources.
- **Trained models** (`.pkl`, `.joblib`) and model metadata: train them with `code/analysis/entrenar_produccion.py` (below). The weights of the article's model are available on reasonable request.
- Executables, PDF reports, or supporting maps.

The only data file is `data/ejemplo_sintetico_cbr.csv`: a **synthetic example that does not correspond to any dossier**, produced by `code/analysis/generar_ejemplo_sintetico.py`. It lets the software start and be tested. **It does not reproduce the article's figures** (e.g., R² = 0.568 under project-grouped validation); those are obtained with the full database, available on request. Any R² computed on the synthetic example is meaningless.

### Install
Python 3.11 (CPU is enough): `pip install -r requirements.txt`

### Run the example
```bash
cd code/analysis
python -c "from common import cargar; df, feats, gi = cargar(); print(df.shape, df.GrupoLOGO.nunique(), len(feats))"
python regresion_lineal_baseline.py                      # quick linear baseline, leave-one-project-out
mkdir run && cd run                                      # train demo models into code/geopredict_cbr/modelos (git-ignored)
GEOPREDICT_SOFTWARE_DIR=../../geopredict_cbr PYTHONPATH=.. python ../entrenar_produccion.py 4
cd ../../geopredict_cbr/pyqt5 && python main.py          # open the GUI
```
Point `GEOPREDICT_BASE_CSV` to your own CSV (same column schema, see `data/LEEME_EJEMPLO_SINTETICO.md`) or to the full database (on request). The GUI has no figures written in the code: it reads the metrics (R², recalls, precisions) of the loaded model from `modelos/metadata_modelos.json` and shows "n.d." when they are not available. The article's figures are obtained with the full database.

### Limitations
See `LIMITACIONES_CONOCIDAS.md`. In short: pre-design estimate; moderate performance on new projects; no demonstrated performance for S0; the GUI does not start without `modelos/` (create it with the training step); the map needs online resources; `analysis/` scripts were tested only on the synthetic example or only compiled.

### Citation and license
See `CITATION.cff` (version 0.1.0); cite the article once its DOI exists. Code license: MIT (`LICENSE`). Third-party data from public dossiers are not redistributed; they are available on reasonable request, subject to the terms of the sources.

---

## Español

**Qué es.** Software de acompañamiento del artículo *«Predicción del CBR de subrasante a partir de propiedades índice y de compactación utilizando metodologías de aprendizaje automático en una validación agrupada en 262 expedientes técnicos del Perú»* (manuscrito en preparación para *Geotechnics*, MDPI; aún no enviado, sin DOI). Contiene la aplicación de escritorio (PyQt5), el núcleo de predicción `cbr_core`, las calculadoras de afirmado (NAASRA) y de dosificación de mezclas, y los scripts de análisis (validación dejando fuera un expediente por vez, optimizadores, comparación de algoritmos, intervalos). Grupo de investigación GECOTRAN, Escuela Profesional de Ingeniería Civil, Universidad Nacional de San Cristóbal de Huamanga (UNSCH), Ayacucho, Perú.

> **Alcance.** El CBR que entrega el software es una **estimación de prediseño** y **no reemplaza el ensayo de CBR de laboratorio**, en particular en suelos de CBR muy bajo (categoría S0, CBR < 3 %), donde el modelo no tiene desempeño demostrado.

### Qué NO se incluye
- **Datos.** Los ensayos del artículo provienen de expedientes técnicos y tesis de terceros, cuya trazabilidad (entidad, nomenclatura, CUI) se está completando. No se redistribuyen. La base completa está disponible a solicitud razonable, sujeta a las condiciones de las fuentes.
- **Modelos entrenados** (`.pkl`, `.joblib`) y sus metadatos: se entrenan con `code/analysis/entrenar_produccion.py` (ver abajo). Los pesos del modelo del artículo están disponibles a solicitud razonable.
- Ejecutables, informes PDF ni mapas de apoyo.

Lo único que se publica como dato es `data/ejemplo_sintetico_cbr.csv`: **ejemplo sintético, no corresponde a ningún expediente**, generado por `code/analysis/generar_ejemplo_sintetico.py`. Sirve para arrancar y probar el software. **Con él no se reproducen las cifras del artículo** (por ejemplo, R² = 0,568 en validación por expediente): esas cifras se obtienen con la base completa, disponible a solicitud. Cualquier R² calculado sobre el ejemplo sintético carece de significado.

### Contenido
```
data/
  ejemplo_sintetico_cbr.csv     ejemplo sintético (274 filas, 24 grupos); esquema de columnas en LEEME_EJEMPLO_SINTETICO.md
code/
  geopredict_cbr/               aplicación y lógica: app/ (cbr_core), afirmado/ (NAASRA), dosificacion/, pyqt5/ (interfaz), scripts/
  analysis/                     validación por expediente (LOGO), optimizadores PSO/GA/GWO, comparación, intervalos, entrenamiento
LIMITACIONES_CONOCIDAS.md       inconsistencias internas, sin corregir
MANIFIESTO.md                   cada archivo con tamaño y SHA-256
```

### Instalación
Python 3.11 (CPU suficiente).
```bash
pip install -r requirements.txt
```

### Cómo correr el ejemplo
```bash
# 1. Cargar el ejemplo sintético y armar las variables del modelo (no entrena)
cd code/analysis
python -c "from common import cargar; df, feats, gi = cargar(); print(df.shape, df.GrupoLOGO.nunique(), len(feats))"

# 2. Línea base lineal con validación por expediente (rápida)
python regresion_lineal_baseline.py

# 3. Entrenar modelos de demostración con el ejemplo y generar modelos/ (ignorado por git)
mkdir run && cd run
GEOPREDICT_SOFTWARE_DIR=../../geopredict_cbr PYTHONPATH=.. python ../entrenar_produccion.py 4
#   (en Windows PowerShell: $env:GEOPREDICT_SOFTWARE_DIR="..\..\geopredict_cbr"; $env:PYTHONPATH=".."; python ..\entrenar_produccion.py 4)

# 4. Abrir la interfaz
cd ../../geopredict_cbr/pyqt5 && python main.py
```
Con una base propia o con la base completa (a solicitud), se apunta a su CSV con la variable `GEOPREDICT_BASE_CSV` (mismo esquema de columnas). Los optimizadores (`optimizadores_pso_ga_gwo.py <GB|XGB> <PSO|GA|GWO|GridSearch> <semilla>`) son largos y no se ejecutaron al preparar este repositorio. La interfaz no lleva cifras escritas en el código: lee las métricas (R², recalls, precisiones) del modelo cargado, desde `modelos/metadata_modelos.json`, y muestra «n.d.» si no están disponibles. Las cifras del artículo se obtienen con la base completa.

### Limitaciones
Ver `LIMITACIONES_CONOCIDAS.md`. En resumen: estimación de prediseño; desempeño moderado en proyectos nuevos; sin desempeño demostrado en S0; la interfaz no arranca sin `modelos/` (se generan con el paso 3); el mapa usa recursos en línea; los scripts de `analysis/` se probaron solo con el ejemplo sintético o solo por compilación.

### Cómo citar
Ver `CITATION.cff` (versión 0.1.0). Cuando exista el DOI del artículo, citar el artículo. Licencia del código: MIT (`LICENSE`).

### Datos de terceros
Los datos proceden de expedientes técnicos y tesis de terceros, cuya trazabilidad (entidad, nomenclatura, CUI) se está completando; no se redistribuyen. Se facilitan a solicitud razonable, sujetos a las condiciones de las fuentes. Contacto: a través del autor de correspondencia del artículo.
