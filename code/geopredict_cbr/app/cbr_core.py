# -*- coding: utf-8 -*-
"""
cbr_core.py -- Logica de negocio COMPARTIDA del Predictor de CBR (GeoPredict CBR).

Extraida de app/predictor_cbr.py (version Streamlit, que ahora importa este
modulo en vez de duplicar la logica) para que la version PyQt5
(carpeta pyqt5/) reutilice EXACTAMENTE el mismo preprocesamiento,
construccion del vector de features y validacion de rangos/extrapolacion.
No depende de Streamlit ni de PyQt5 -- solo joblib/json/numpy.

Metricas de validacion: los valores por defecto son None ("n.d."). La interfaz muestra las
metricas del modelo cargado, leidas de modelos/metadata_modelos.json (bloque 'metricas_validacion'),
y "n.d." si ese archivo no existe. Con el ejemplo sintetico del repositorio las metricas que se
calculan carecen de significado y no reproducen las del articulo.
Prediccion nacional: el modelo principal es el de tipo indicado en metadata_modelos.json
(por defecto RF, Random Forest); el MLP(64,32) se calcula como verificacion cruzada y se muestra cuando el
CBR estimado cae en la zona de riesgo (S0/S1/S2). Las capas de alerta (costo-sensible, HBM)
son opcionales.
"""
from __future__ import annotations

import json
import re
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np

APP_DIR = Path(__file__).resolve().parent
# Empaquetado con PyInstaller: cbr_core.py
# deja de vivir en una carpeta "app/" real -- queda embebido junto al
# resto del codigo dentro del .exe. BASE_DIR debe entonces apuntar a la
# carpeta que contiene al .exe (ahi es donde se copian modelos/,
# data_gis/, dosificacion/ como carpetas externas, en el mismo lugar
# relativo que ocupaban en el arbol de desarrollo).
BASE_DIR = (Path(sys.executable).resolve().parent.parent
            if getattr(sys, "frozen", False) else APP_DIR.parent)
MODELOS_DIR = BASE_DIR / "modelos"
REGIONALES_DIR = MODELOS_DIR / "regionales"
DOSIFICACION_DIR = BASE_DIR / "dosificacion"

# ---------------------------------------------------------------------------
# Constantes de dominio (iguales a las del script de preparacion de datos
# del modelo)
# ---------------------------------------------------------------------------
BASE_FEATURES = ["Grava_pct", "Finos_pct", "LL", "IP", "OCH_pct", "MDS_gr_cm3"]

ETIQUETAS = {
    "Grava_pct": "Grava (%, retenido malla N°4)",
    "Finos_pct": "Finos (%, pasante malla N°200)",
    "LL": "Límite Líquido LL (%)",
    "IP": "Índice Plástico IP (%)",
    "OCH_pct": "Óptimo Contenido de Humedad OCH (%)",
    "MDS_gr_cm3": "Máxima Densidad Seca MDS (gr/cm³)",
}

# Rango físico válido de cada variable: fuera de esto se
# RECHAZA el input.
RANGOS_FISICOS = {
    "Grava_pct": (0.0, 100.0),
    "Finos_pct": (0.0, 100.0),
    "LL": (0.0, 100.0),
    "IP": (0.0, 60.0),
    "OCH_pct": (0.0, 50.0),
    "MDS_gr_cm3": (1.0, 3.2),
}

VALOR_DEFECTO = {
    "Grava_pct": 30.0, "Finos_pct": 36.0, "LL": 28.0, "IP": 9.0,
    "OCH_pct": 11.5, "MDS_gr_cm3": 1.93,
}

# ---------------------------------------------------------------------------
# Metricas de validacion LOGO-CV (validacion por expediente). Valores por defecto: None ("n.d.").
# Se completan con las del modelo cargado (modelos/metadata_modelos.json, bloque 'metricas_validacion'),
# asi la pantalla, el reporte y el modelo nunca se contradicen.
# ---------------------------------------------------------------------------
# --- MLP(64,32) nacional (verificacion cruzada) ---
MAE_MLP = None
R2_MLP = None
RMSE_MLP = None
# Precision/recall del PROPIO MLP al asignar categoria MTC (categoria_mtc
# sobre su prediccion numerica), no de una capa de alerta separada.
RECALL_S0_MLP = None
RECALL_S1_MLP = None
PRECISION_S0_MLP = None
PRECISION_S1_MLP = None

# --- Modelo principal nacional (RF por defecto; GB o XGB segun metadata_modelos.json) ---
# Nota: desde el cambio a Random Forest (22-dic-2026) se CONSERVAN los nombres internos *_GB, 'gb_*' y 'gb' (claves,
# archivos .pkl y campos del JSON) para no tocar el esquema; designan «el modelo principal», sea cual sea su tipo.
MAE_NACIONAL_GB = None
R2_NACIONAL_GB = None

# --- Capas de alerta adicionales/opcionales (umbral binario, no prediccion
# numerica de categoria): costo-sensible para S1, HBM para S0. ---
RECALL_S1_COSTOSENSIBLE = None
PRECISION_S1_COSTOSENSIBLE = None
RECALL_S0_HBM = None
PRECISION_S0_HBM = None

N_NACIONAL_GB = None
RMSE_NACIONAL_GB = None
R2_KFOLD_ALEATORIO = None
R2_SELECCION_CIRCULAR = None


def fmt(valor, spec=".3f", nd="n.d."):
    """Formatea una metrica; devuelve 'n.d.' si no hay valor (modelo sin metricas de validacion)."""
    return nd if valor is None else format(valor, spec)


TIPO_MODELO_PRINCIPAL = "RF"
# True si el modelo cargado se entrenó con el ejemplo sintético del repositorio: sus métricas son
# solo de demostración y no corresponden a las del artículo.
ES_DEMOSTRACION = False
DATASET_ENTRENAMIENTO = None
try:
    with open(MODELOS_DIR / "metadata_modelos.json", encoding="utf-8") as _f:
        _mv = json.load(_f).get("metricas_validacion")
    if _mv:
        _p, _m = _mv["principal"], _mv["mlp"]
        R2_NACIONAL_GB, MAE_NACIONAL_GB = round(_p["R2"], 3), round(_p["MAE"], 2)
        RMSE_NACIONAL_GB, N_NACIONAL_GB = round(_p["RMSE"], 2), int(_p["n"])
        R2_MLP, MAE_MLP, RMSE_MLP = round(_m["R2"], 3), round(_m["MAE"], 2), round(_m["RMSE"], 2)
        RECALL_S0_MLP, RECALL_S1_MLP = _m["S0"]["recall"], _m["S1"]["recall"]
        PRECISION_S0_MLP, PRECISION_S1_MLP = _m["S0"]["precision"], _m["S1"]["precision"]
        RECALL_S1_COSTOSENSIBLE = _mv["costosensible"]["S1"]["recall"]
        PRECISION_S1_COSTOSENSIBLE = _mv["costosensible"]["S1"]["precision"]
        RECALL_S0_HBM, PRECISION_S0_HBM = _mv["hbm"]["S0"]["recall"], _mv["hbm"]["S0"]["precision"]
        R2_KFOLD_ALEATORIO = round(_mv["kfold_aleatorio_R2"], 3)
        R2_SELECCION_CIRCULAR = round(_mv["seleccion_circular"]["R2"], 3)
    with open(MODELOS_DIR / "metadata_modelos.json", encoding="utf-8") as _f:
        _meta_all = json.load(_f)
        TIPO_MODELO_PRINCIPAL = _meta_all.get("tipo_modelo", "RF")
        DATASET_ENTRENAMIENTO = _meta_all.get("dataset_entrenamiento")
        ES_DEMOSTRACION = bool(_meta_all.get("es_demostracion_sintetica",
                                             "sintetico" in str(DATASET_ENTRENAMIENTO).lower()))
except (OSError, KeyError, ValueError):
    pass

TEXTO_LIMITACION_OBLIGATORIO = (
    "Este software es una herramienta de apoyo, no un sustituto del ensayo "
    "de laboratorio de CBR. La predicción es menos confiable en suelos muy "
    "pobres (CBR por debajo de 6%, categorías S0/S1). Ante un proyecto "
    "crítico, se debe confirmar siempre con el ensayo físico de CBR."
)

TEXTO_RESTRICCION_S0_S1 = (
    "⚠️ Esta predicción cae en categoría {categoria} (subrasante insuficiente/"
    "inadecuada). El modelo MLP (64,32) tiene precisión limitada en este "
    f"rango (S0: {fmt(PRECISION_S0_MLP, '.1%')} de precisión, S1: {fmt(PRECISION_S1_MLP, '.1%')} de precisión, "
    "según la validación por expediente del modelo). "
    "Este resultado es orientativo y NO reemplaza el ensayo de "
    "laboratorio físico (CBR ASTM D-1883 / MTC E-132). Se recomienda "
    "verificación en campo antes de cualquier decisión de diseño."
)

# Alcance nacional siempre; los alcances regionales solo se ofrecen si sus
# metadatos y modelos existen en modelos/regionales (no vienen en este repositorio:
# se generan con analysis/entrenar_produccion.py y la base autorizada).
ALCANCES = {"Nacional": None}
for _nombre, _clave in (("Ayacucho", "ayacucho"),):
    if (REGIONALES_DIR / f"metadata_{_clave}.json").exists():
        ALCANCES[_nombre] = _clave


# ---------------------------------------------------------------------------
# Carga de modelos y metadata (sin cache -- cada capa de UI decide como
# cachear: Streamlit usa st.cache_resource sobre estas mismas funciones,
# PyQt5 las llama una vez al construir la ventana principal).
# ---------------------------------------------------------------------------
def cargar_json(ruta: Path) -> dict:
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def cargar_json_opcional(ruta: Path) -> dict | None:
    """Devuelve el JSON o None si el archivo no existe (p. ej. el metadato del
    modelo de CBR al 100 %, que no se distribuye en el repositorio)."""
    return cargar_json(ruta) if ruta.exists() else None


def cargar_modelo(ruta: Path):
    return joblib.load(ruta)


_CLASE_POR_TIPO = {"RF": "RandomForestRegressor", "GB": "GradientBoostingRegressor", "XGB": "XGBRegressor"}
_NOMBRE_POR_TIPO = {"RF": "Random Forest", "GB": "Gradient Boosting", "XGB": "XGBoost"}


def nombre_modelo_principal(con_clase: bool = False) -> str:
    """Rotulo del modelo principal segun el tipo cargado. Con con_clase=True agrega la clase de scikit-learn."""
    t = TIPO_MODELO_PRINCIPAL
    nombre = _NOMBRE_POR_TIPO.get(t, str(t))
    return f"{nombre} ({_CLASE_POR_TIPO[t]})" if (con_clase and t in _CLASE_POR_TIPO) else nombre


def _verificar_tipo(modelo) -> None:
    """Evita rotular con un tipo que no es: si la clase del modelo cargado no corresponde al
    'tipo_modelo' del metadato, el rotulo se toma de la clase real y se avisa."""
    global TIPO_MODELO_PRINCIPAL
    real = type(modelo).__name__
    if real != _CLASE_POR_TIPO.get(TIPO_MODELO_PRINCIPAL):
        tipo_real = next((t for t, c in _CLASE_POR_TIPO.items() if c == real), real)
        warnings.warn(f"El metadato indica tipo_modelo={TIPO_MODELO_PRINCIPAL!r} pero el modelo cargado es {real}; "
                      f"se rotula como {tipo_real}.")
        TIPO_MODELO_PRINCIPAL = tipo_real


def cargar_recursos_nacionales() -> dict:
    meta100 = cargar_json_opcional(MODELOS_DIR / "metadata_cbr100.json")
    pkl100 = MODELOS_DIR / "modelo_cbr100.pkl"
    modelo_principal = cargar_modelo(MODELOS_DIR / "modelo_oficial_gb.pkl")   # nombre de archivo conservado (ver nota arriba)
    _verificar_tipo(modelo_principal)
    return {
        "metadata": cargar_json(MODELOS_DIR / "metadata_modelos.json"),
        "gb_oficial": modelo_principal,
        "gb_costosensible": cargar_modelo(MODELOS_DIR / "modelo_costosensible_gb.pkl"),
        "hbm": cargar_modelo(MODELOS_DIR / "modelo_hbm.pkl"),
        "mlp": cargar_modelo(MODELOS_DIR / "modelo_mlp.pkl"),
        # Sin metadato o sin modelo, el CBR al 100 % queda desactivado (None).
        "metadata_cbr100": meta100 if pkl100.exists() else None,
        "gb_cbr100": cargar_modelo(pkl100)["modelo"] if (meta100 and pkl100.exists()) else None,
    }


def cargar_recursos_regionales(clave: str) -> dict:
    return {
        "metadata": cargar_json(REGIONALES_DIR / f"metadata_{clave}.json"),
        "gb": cargar_modelo(REGIONALES_DIR / f"modelo_{clave}.pkl"),
    }


# ---------------------------------------------------------------------------
# Preprocesamiento (replica EXACTA del script de preparacion del modelo, pero
# para UNA fila nueva en vez de un dataset completo)
# ---------------------------------------------------------------------------
def region_desde_departamento(departamento: str, categorias_validas: list[str]) -> str:
    """Infiere automaticamente la variable 'Region' del modelo (una de las
    30 features, dummies region_Apurimac/Ayacucho/Huanuco/Junin/Lima/Otro)
    a partir del Departamento ya escrito en la Etapa 1 -- evita pedirselo
    al usuario por segunda vez en un campo aparte. Coincidencia por nombre
    normalizado (sin tildes, mayusculas); si no coincide con ninguna de
    las categorias del dataset de entrenamiento, usa 'Otro' (nunca inventa
    una region nueva)."""
    import unicodedata
    d = unicodedata.normalize("NFKD", (departamento or "").strip()).encode(
        "ascii", "ignore").decode("ascii").upper()
    for cat in categorias_validas:
        cat_norm = unicodedata.normalize("NFKD", cat).encode(
            "ascii", "ignore").decode("ascii").upper()
        if cat_norm != "OTRO" and cat_norm == d:
            return cat
    return "Otro" if "Otro" in categorias_validas else categorias_validas[-1]


def extraer_gi(aashto: str) -> float | None:
    if not aashto or not aashto.strip():
        return None
    m = re.search(r"\((\d+(?:\.\d+)?)\)", aashto)
    return float(m.group(1)) if m else None


def clasificar_aashto_automatico(finos_pct: float, ll: float, ip: float) -> str:
    """Clasificacion AASHTO M145/ASTM D3282 automatica a partir de los 3
    datos de laboratorio que el software SI tiene como input directo
    (Finos_pct, LL, IP).

    Suelos finos (Finos_pct > 35%, Tabla 7.2.1 AASHTO): se calcula EXACTO
    (grupo + subgrupo A-7-5/A-7-6), via las reglas estandar LL/IP:
      A-4: LL<=40, IP<=10   | A-5: LL>40, IP<=10
      A-6: LL<=40, IP>10    | A-7-5: LL>40, IP>10, IP<=LL-30
      A-7-6: LL>40, IP>10, IP>LL-30
    Indice de grupo GI = (F-35)*(0.2+0.005*(LL-40)) + 0.01*(F-15)*(IP-10),
    con cada termino truncado a >=0 y GI final redondeado (>=0).

    Suelos granulares (Finos_pct <= 35%): el grupo EXACTO (A-1-a/A-1-b/
    A-2-4.../A-3) depende tambien del %pasa malla N10 y N40, que este
    software NO tiene como input (serian 2 variables de entrada
    adicionales) -- se devuelve el grupo general sin subgrupo, tal como
    se acordo explicitamente con el proyecto."""
    f = float(finos_pct)
    if f <= 35:
        return "A-1 / A-2 / A-3 (grupo granular, subgrupo exacto requiere %pasa N°10/N°40, no disponible)"

    ll, ip = float(ll), float(ip)
    if ll <= 40 and ip <= 10:
        grupo = "A-4"
    elif ll > 40 and ip <= 10:
        grupo = "A-5"
    elif ll <= 40 and ip > 10:
        grupo = "A-6"
    else:
        grupo = "A-7-5" if ip <= (ll - 30) else "A-7-6"

    t1 = max(0.0, min(f - 35, 40)) * (0.2 + 0.005 * max(0.0, min(ll - 40, 20)))
    t2 = 0.01 * max(0.0, min(f - 15, 60)) * max(0.0, min(ip - 10, 30))
    gi = max(0, round(t1 + t2))
    return f"{grupo}({gi})"


# Catalogo SUCS completo (simbolos estandar, Norma ASTM D2487), ordenado de
# mas gravoso a mas fino -- orden criterio de diseno "asi como aparecen mis
# tablas" (Tabla 2.10 AASHTO-Unificado + su planilla GRA). Los 17 marcados
# abajo SON columnas dummy reales con las que se entreno el modelo oficial
# (metadata["sucs_categorias_frecuentes_agrupadas"]); los demas simbolos
# estandar (SW, SP, SW-SM, SW-SC, SP-SM, SP-SC, OL, OH) NO tuvieron >=15
# filas en el dataset de entrenamiento y se agruparon en "Otro_SUCS" --
# por eso, al construir el vector, un codigo fuera de los 17 entrenados
# se mapea a Otro_SUCS (la misma regla que se aplico al armar el dataset
# de entrenamiento), en vez de dejarse en cero silenciosamente.
ORDEN_SUCS_COMPLETO = [
    "GW", "GP", "GW-GM", "GW-GC", "GP-GM", "GP-GC", "GC-GM", "GM", "GC",
    "SW", "SP", "SW-SM", "SW-SC", "SP-SM", "SP-SC", "SC-SM", "SM", "SC",
    "ML", "CL", "CL-ML", "OL", "MH", "CH", "OH",
    "Otro_SUCS", "Desconocido",
]


def construir_vector_nacional(valores: dict, sucs_elegido: str, region_elegida: str,
                               gi_valor: float, metadata: dict) -> np.ndarray:
    orden = metadata["features_modelo_gb_orden_exacto"]
    fila = {c: 0.0 for c in orden}
    for c in BASE_FEATURES:
        fila[c] = float(valores[c])
    fila["GI"] = float(gi_valor)
    col_sucs = f"sucs_{sucs_elegido}"
    if col_sucs in fila:
        fila[col_sucs] = 1.0
    elif sucs_elegido != "Desconocido" and "sucs_Otro_SUCS" in fila:
        # Simbolo SUCS valido pero sin columna dummy propia entrenada
        # (<15 filas en el dataset) -- se mapea a Otro_SUCS, igual regla
        # que se uso para construir el dataset de entrenamiento.
        fila["sucs_Otro_SUCS"] = 1.0
    col_region = f"region_{region_elegida}"
    if col_region in fila:
        fila[col_region] = 1.0
    return np.array([[fila[c] for c in orden]])


def construir_vector_regional(valores: dict, metadata: dict) -> np.ndarray:
    orden = metadata["base_features"]
    return np.array([[float(valores[c]) for c in orden]])


def predecir_hbm_poblacional(modelo_hbm, valores: dict, metadata: dict) -> float:
    """Prediccion de efectos fijos (poblacional) del HBM: el caso nuevo no
    tiene un GrupoLOGO conocido, asi que se usa SOLO la parte fija del
    modelo (Intercept + coeficientes de las 6 variables estandarizadas)."""
    media = metadata["hbm_z_score_media"]
    desv = metadata["hbm_z_score_desv_std"]
    fe = modelo_hbm.fe_params
    pred = fe["Intercept"]
    for c in BASE_FEATURES:
        z = (float(valores[c]) - media[c]) / desv[c]
        pred += fe[f"{c}_z"] * z
    return float(pred)


CUADRO_12_4_FILAS = [
    ("S0 : Subrasante Inadecuada", "CBR < 3%"),
    ("S1 : Subrasante Insuficiente", "De CBR ≥ 3% a CBR < 6%"),
    ("S2 : Subrasante Regular", "De CBR ≥ 6% a CBR < 10%"),
    ("S3 : Subrasante Buena", "De CBR ≥ 10% a CBR < 20%"),
    ("S4 : Subrasante Muy Buena", "De CBR ≥ 20% a CBR < 30%"),
    ("S5 : Subrasante Excelente", "CBR ≥ 30%"),
]
# Nombres actualizados  a los que usa el Cuadro 4.11, p.35 de la
# version vigente del Manual de Carreteras (RD N 10-2014-MTC/14): S1
# "Insuficiente" (antes "Pobre") y S5 "Excelente" (antes "Extraordinaria",
# nombre que venia de la version RD N 05-2013-MTC/14).


def indice_categoria_mtc(cbr: float) -> int:
    """Indice de fila (0-5) en CUADRO_12_4_FILAS para un CBR dado."""
    if cbr < 3:
        return 0
    if cbr < 6:
        return 1
    if cbr < 10:
        return 2
    if cbr < 20:
        return 3
    if cbr < 30:
        return 4
    return 5


def texto_napa_freatica(cbr: float) -> str:
    """Altura minima de la subrasante sobre el nivel freatico, por rango de
    CBR, segun el Manual de Carreteras "Suelos, Geologia, Geotecnia y
    Pavimentos" (RD N 10-2014-MTC/14, pag. 42) -- corregido  la
    version anterior citaba una fuente secundaria y asignaba S3
    ("buena", CBR 10-20%) a 0.60 m en vez de 0.80 m, y no distinguia S5."""
    if cbr >= 20:
        altura = "0.60 m"
    elif cbr >= 6:
        altura = "0.80 m"
    elif cbr >= 3:
        altura = "1.00 m"
    else:
        altura = "1.20 m"
    return (
        f"La subrasante debe mantenerse por encima del nivel de la napa freática "
        f"una distancia mínima de {altura} para un CBR de {cbr:.1f}%, según el Manual "
        "de Carreteras \"Suelos, Geología, Geotecnia y Pavimentos\" (RD N° "
        "10-2014-MTC/14, pág. 41): 0.60 m para CBR ≥ 20% (S4/S5), 0.80 m para "
        "6% ≤ CBR < 20% (S2/S3), 1.00 m para 3% ≤ CBR < 6% (S1) y 1.20 m para "
        "CBR < 3% (S0).")


TEXTO_COMPACTACION_95 = (
    "La subrasante debe compactarse como mínimo al 95% de su Máxima Densidad Seca "
    "(Proctor Modificado), conformándose en capas de 0.15 m según el Manual de "
    "Carreteras \"Suelos, Geología, Geotecnia y Pavimentos\" (RD N° 10-2014-MTC/14, "
    "págs. 20-21). Por esto el CBR que predice este software es, precisamente, el CBR al "
    "95% de la MDS (ver subtítulo del software).")


def texto_accion_categoria(cbr: float, tipo_proyecto: str | None = None) -> str:
    """Recomendacion de accion segun el CBR predicho.

    Fuentes, citadas por separado para no mezclarlas:
    - CBR>=6% apto para subrasante / <6% requiere estabilizacion: Manual de
      Carreteras "Suelos, Geologia, Geotecnia y Pavimentos", version vigente
      (RD N 10-2014-MTC/14), pp. 41-42 (actualizado  desde la cita
      anterior a la RD N 05-2013-MTC/14, pag. 151, version corregida por la
      RD N 10-2014-MTC/14; cita oficial completa con alternativas de
      estabilizacion: mecanica, reemplazo, quimica, geosinteticos, elevacion
      de rasante, cambio de trazo).
    - El detalle practico "se elimina la capa inadecuada y se coloca
      material granular con CBR>6%" es un criterio practico de un texto de apoyo
      no publicado; NO es una norma MTC oficial.
    - El umbral CBR>=40% para apto-como-subbase viene de la Tabla 402-02 del
      EG-2013 (requisito "CBR (1) ... 40% min.", tabla distinta del Cuadro
      12.4) -- verificado . Exige ademas granulometria (Tabla
      403-01), abrasion, limites de Atterberg, etc. (Etapa 7, Dosificacion).
    """
    idx = indice_categoria_mtc(cbr)
    if idx <= 1:
        return (
            "⚠️ Subrasante insuficiente o inadecuada (S0/S1, CBR < 6%): requiere MEJORAMIENTO "
            "antes de construir el pavimento.\n\n"
            "Según el Manual de Carreteras (RD N° 10-2014-MTC/14, pág. 40): "
            "\"Se considerarán como materiales aptos para las capas de la sub rasante "
            "suelos con CBR ≥ 6%. En caso de ser menor (sub rasante pobre o sub "
            "rasante inadecuada), se procederá a la estabilización de los suelos, para "
            "lo cual se analizarán alternativas de solución, de acuerdo a la naturaleza "
            "del suelo, como la estabilización mecánica, el reemplazo del suelo de "
            "cimentación, estabilización química de suelos, estabilización con "
            "geosintéticos, elevación de la rasante, cambiar el trazo vial, eligiéndose "
            "la mas conveniente técnica y económica.\"\n\n"
            "Además, el Capítulo 9 (Estabilización de suelos), numeral 9.1 Criterios "
            "geotécnicos (Manual de Carreteras, RD N° 10-2014-MTC/14, pág. 92), indica que "
            "los suelos con CBR menor de 6% serán materia de un Estudio Especial para la "
            "estabilización, mejoramiento o reemplazo.\n\n"
            "Alternativas típicas de estabilización química: cemento, emulsiones "
            "asfálticas, cal, cloruro de sodio/calcio/magnesio (EG-2013 Sección 9). "
            "Alternativa práctica adicional, documentada a partir de experiencia de "
            "obra: eliminar la capa de material inadecuado "
            "y reemplazarla con material granular de CBR > 6%.\n\n"
            "Para elegir el estabilizador más adecuado según el tipo de suelo (clasificación "
            "SUCS) y sus límites de Atterberg, consulte el Cuadro 9.1 \"Guía Referencial para "
            "la Selección del Tipo de Estabilizador\" y el Cuadro 9.2 (Documento Técnico "
            "\"Soluciones Básicas en Carreteras No Pavimentadas\", RD-003-2015-MTC/14), "
            "este software no evalúa automáticamente los estabilizadores, solo lo señala "
            "como referencia normativa.")
    es_afirmado = tipo_proyecto is not None and tipo_proyecto.startswith("Afirmado")
    if es_afirmado:
        return (
            "Subrasante con CBR ≥ 6%: no requiere mejoramiento previo. Proceda al "
            "diseño del espesor de la capa de afirmado por el método NAASRA, "
            "disponible en la Etapa 6 (Afirmado / NAASRA) del software, usando este "
            "mismo valor de CBR como dato de entrada.")
    if cbr >= 40:
        return (
            "ℹ️ CBR ≥ 40% cumple el requisito MÍNIMO de CBR para material de sub-base "
            "granular (Tabla 402-02 EG-2013: \"CBR ≥ 40% mín.\"). Esto NO basta por sí "
            "solo: el material debe cumplir además la franja granulométrica (Tabla "
            "402-01/403-01), límites de Atterberg y demás ensayos de calidad (Tabla "
            "402-02/403-03/403-04), ver Etapa 7 (Dosificación) para verificar esos "
            "criterios con la curva granulométrica real del material.")
    return (
        "Subrasante aceptable para el diseño directo del pavimento según su categoría "
        "(ver cuadro). No se evalúa aquí su aptitud como material de sub-base/base "
        "(requiere CBR ≥ 40% y otros criterios, ver Etapa 7).")


def umbral_cbr_minimo_requisito(texto_requisito: str,
                                tipo_proyecto: str | None = None) -> float | None:
    """CORRECCION 2026-12-22 (2). Extrae el CBR minimo de un texto de la tabla
    de requisitos. Para un rango "30-40% min.*" (sub-base, CE.010 Tabla 5)
    devuelve 30 si el proyecto es Pavimento Rigido o Adoquinado y 40 en los
    demas casos (flexible, o sin tipo), igual que aptitud_capas_por_cbr.
    Antes la tabla usaba re.findall(r"(\d+)% m[ií]n")[0], que sobre
    "30-40% min.*" devolvia siempre 40."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*% m[ií]n", texto_requisito)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return lo if tipo_proyecto in ("Pavimento Rígido", "Adoquinado") else hi
    m = re.search(r"(\d+(?:\.\d+)?)\s*% m[ií]n", texto_requisito)
    return float(m.group(1)) if m else None


TIPOS_PROYECTO_URBANO = [
    "Pavimento Flexible",
    "Pavimento Rígido",
    "Adoquinado",
    "Afirmado (vía no pavimentada)",
]


def aptitud_capas_por_cbr(cbr: float, tipo_proyecto: str = "Pavimento Flexible",
                           ip: float | None = None, ll: float | None = None,
                           altitud_msnm: float | None = None,
                           capa_objetivo: str = "ambas") -> list[dict]:
    """Aptitud de la capa SOLO por el criterio de CBR, verificado 
    contra fuentes oficiales DISTINTAS para ambito rural (EG-2013) y urbano
    (CE.010 Pavimentos Urbanos). Actualizado  el estudio esta
    cambiando su titulo de "zonas urbanas en la ciudad de Ayacucho" a un
    alcance general de carreteras, por lo que EG-2013 pasa a ser la norma
    PRIMARIA de este modulo y CE.010 queda como referencia/corroboracion
    para el caso urbano (se invierte el orden de cita respecto a la version
    anterior).

    ADVERTENCIA DE DOMINIO: este modulo evalua si un
    CBR es apto como material de sub-base, base o afirmado -- es decir,
    material de CANTERA -- pero el modelo de aprendizaje automatico de este
    estudio se entreno unicamente con suelos de CALICATA (subrasante natural).
    Si el CBR que se evalua aqui proviene de la prediccion del modelo (no de
    un ensayo de laboratorio real sobre el material de cantera), el
    resultado esta FUERA del dominio de aplicabilidad del modelo y debe
    tratarse como orientativo, nunca como verificacion normativa valida.
    La advertencia correspondiente ya esta en los textos que la interfaz
    (pyqt5/main.py) muestra junto al CBR@100% para material de
    cantera.

    Sub-base granular (EG-2013 Tabla 402-02, norma primaria): el requisito
    de CBR SI depende del tipo de pavimento:
      - Pavimento Flexible: CBR >= 40% (EG-2013 no distingue tipo de
        pavimento y exige 40% siempre; coincide con NTP 339.145:1999)
      - Pavimento Rigido o Adoquinado: CBR >= 30% (CE.010 Pavimentos
        Urbanos, Tabla 5, pag. 7 -- referencia para ambito urbano, EG-2013
        no distingue este caso)
    Afirmado (vía no pavimentada, no es parte de CE.010 que es solo para
    vías pavimentadas urbanas): CBR >= 40% (Manual de Carreteras, Cuadro
    11.2, pag. 143, fuente AASHTO M 147).

    Base granular: el requisito NO depende del tipo de pavimento sino de
    la clasificacion vial / trafico -- se muestran ambos casos, verificados
    en dos fuentes independientes que coinciden:
      - EG-2013 Tabla 403-02 (pag. 370, norma primaria): trafico < 10^6 EE
        >= 80%, trafico >= 10^6 EE >= 100%.
      - CE.010 Tabla 7 (pag. 8, referencia urbana): Vias Locales y
        Colectoras >= 80%, Vias Arteriales y Expresas >= 100%.

    IMPORTANTE: el CBR es NECESARIO pero no SUFICIENTE. Cada capa exige
    ademas granulometria, limites de Atterberg, abrasion Los Angeles, etc.
    (ver Etapa 7, Dosificacion, para sub-base/base; la granulometria de
    afirmado -- Cuadro 11.2 -- aun no esta implementada como verificador
    automatico en el software, se menciona el umbral de CBR unicamente).

    `capa_objetivo` ("subbase", "base" o "ambas"): un pavimento FLEXIBLE
    tiene sub-base Y base como capas separadas, pero un pavimento RIGIDO
    (losa de concreto) generalmente NO lleva una capa de base granular
    aparte -- apoya directo sobre sub-base. Por eso no deben mostrarse ni
    evaluarse juntas por defecto: el llamador (Etapa 7) elige que capa
    esta evaluando. Si se pide "base" con tipo_proyecto="Pavimento
    Rígido", se agrega una nota de advertencia en vez de ocultarlo
    silenciosamente (no se asume aptitud ni se inventa una capa que la
    norma no pide)."""
    filas = []
    incluir_subbase = capa_objetivo in ("subbase", "ambas")
    incluir_base = capa_objetivo in ("base", "ambas")

    if tipo_proyecto == "Afirmado (vía no pavimentada)":
        if incluir_subbase:
            filas.append(
                {"capa": "Afirmado", "cumple": cbr >= 40,
                 "detalle": "CBR ≥ 40% referido al 100% de la MDS y penetración 0.1\" "
                            "(Manual de Carreteras, Cuadro 11.2 / MTC E 132, AASHTO M 147)."})
            if ll is not None:
                filas.append({
                    "capa": "Afirmado: Límite Líquido",
                    "cumple": ll <= 35,
                    "detalle": f"LL = {ll:g}% (máx. 35%, Manual de Carreteras Cuadro 11.2, "
                               "MTC E 110).",
                })
            if ip is not None:
                filas.append({
                    "capa": "Afirmado: Índice de Plasticidad",
                    "cumple": 4 <= ip <= 9,
                    "detalle": f"IP = {ip:g}% (rango exigido 4%-9%, Manual de Carreteras "
                               "Cuadro 11.2, MTC E 111).",
                })
    elif incluir_subbase:
        umbral_subbase = 30 if tipo_proyecto in ("Pavimento Rígido", "Adoquinado") else 40
        fuente_subbase = ("CE.010 Pavimentos Urbanos, Tabla 5: pavimento rígido/adoquinado "
                           "(EG-2013 no distingue este caso)"
                           if umbral_subbase == 30 else
                           "EG-2013 Tabla 402-02: pavimento flexible, norma primaria "
                           "(coincide con NTP 339.145:1999 y con CE.010 Pavimentos Urbanos "
                           "Tabla 5 para el caso urbano)")
        filas.append(
            {"capa": "Sub-base granular", "cumple": cbr >= umbral_subbase,
             "detalle": f"CBR ≥ {umbral_subbase}% ({fuente_subbase})."})

    if incluir_base and tipo_proyecto != "Afirmado (vía no pavimentada)":
        if tipo_proyecto == "Pavimento Rígido":
            filas.append({
                "capa": "Base granular", "cumple": None,
                "detalle": "⚠️ Un pavimento RÍGIDO (losa de concreto) generalmente NO lleva "
                           "una capa de base granular aparte, la losa apoya directo sobre "
                           "la sub-base. Verifique en los planos/EETT de este proyecto "
                           "específico si corresponde evaluar esta capa.",
            })
        filas += [
            {"capa": "Base granular (tráfico < 10^6 EE)", "cumple": cbr >= 80,
             "detalle": "CBR ≥ 80% (EG-2013 Tabla 403-02, norma primaria; coincide con CE.010 "
                        "Tabla 7, vías locales/colectoras, para el caso urbano)."},
            {"capa": "Base granular (tráfico ≥ 10^6 EE)", "cumple": cbr >= 100,
             "detalle": "CBR ≥ 100% (EG-2013 Tabla 403-02, norma primaria; coincide con CE.010 "
                        "Tabla 7, vías arteriales/expresas, para el caso urbano)."},
        ]

    # Verificacion de IP/LL, dependiente de altitud -- el modelo SI conoce
    # estos dos valores (son inputs directos de la Etapa 2), a diferencia
    # de la abrasion. Umbrales verificados . NORMA PRIMARIA:
    # CE.010 Pavimentos Urbanos (ambito urbano, coincide con el titulo de
    # el estudio), tabla consolidada "1.5.7 Requisito de base y sub base en
    # vias urbanas" (texto de apoyo de pavimentos (no publicado), pag. 35):
    #   Sub-base: IP <= 6% (<3000msnm) / <= 4% (>=3000msnm); LL <= 25%
    #     (ambas alturas).
    #   Base: IP <= 4% (<3000msnm) / <= 2% (>=3000msnm) -- AMBOS maximos.
    # DIVERGENCIA DETECTADA con EG-2013 (ambito rural/carreteras) Tabla
    # 403-04 (pag. 371): esa tabla dice literalmente "IP >= 2% MINIMO" (no
    # maximo) para Base a >=3000msnm -- releida dos veces, no es error de
    # lectura. La propia fuente CE.010 aclara: "Son menos exigentes que el
    # EG-2013 ya que se considera menos trafico de transporte pesado". Se
    # usa CE.010 (urbano, mas aplicable al alcance de este estudio) como
    # criterio principal; EG-2013 queda documentado como referencia rural
    # divergente, no como error a corregir.
    if altitud_msnm is not None:
        zona_alta = altitud_msnm >= 3000
        etiqueta_altitud = f"{altitud_msnm:g} msnm ({'≥3000' if zona_alta else '<3000'} msnm)"
        if incluir_subbase and ip is not None and tipo_proyecto != "Afirmado (vía no pavimentada)":
            ip_max_subbase = 4 if zona_alta else 6
            filas.append({
                "capa": "Sub-base granular: Índice de Plasticidad",
                "cumple": ip <= ip_max_subbase,
                "detalle": f"IP = {ip:g}% (máx. {ip_max_subbase}% a {etiqueta_altitud}, "
                           "EG-2013 Tabla 402-02).",
            })
        if incluir_subbase and ll is not None and tipo_proyecto != "Afirmado (vía no pavimentada)":
            filas.append({
                "capa": "Sub-base granular: Límite Líquido",
                "cumple": ll <= 25,
                "detalle": f"LL = {ll:g}% (máx. 25% en ambas altitudes, EG-2013 Tabla 402-02).",
            })
        if incluir_base and ip is not None and tipo_proyecto != "Afirmado (vía no pavimentada)":
            ip_max_base = 2 if zona_alta else 4
            cumple_ip_base = ip <= ip_max_base
            detalle_ip_base = (
                f"IP = {ip:g}% (máx. {ip_max_base}% a {etiqueta_altitud}, CE.010 §1.5.7 "
                "\"Requisito de base y sub base en vías urbanas\"; EG-2013 Tabla 403-04 "
                "(ámbito rural) exige en cambio MÍNIMO 2% a esta altitud, divergencia "
                "real entre normas, no error de lectura).")
            filas.append({
                "capa": "Base granular: Índice de Plasticidad (agregado fino)",
                "cumple": cumple_ip_base,
                "detalle": detalle_ip_base,
            })
    return filas


# Patron de restricciones "no verificadas": nunca se asume que cumplen cuando el dato no
# es una variable de entrada del modelo -- se marcan explicitamente como NO
# VERIFICADO (amarillo), nunca se ocultan ni se asumen aptas. Cada entrada
# tiene "capa_objetivo" ("subbase"/"base"/"afirmado") para filtrar segun lo
# que el usuario esta evaluando -- verificado  contra las tablas
# "Requerimientos de Calidad para Sub-Base/Base Granular" (NTP 400.019:2002,
# 339.145:1999, 339.146:2000, 339.152:2002, MTC E214-2000) compartidas por
# el responsable del proyecto.
RESTRICCIONES_NO_VERIFICADAS = [
    {"capa_objetivo": "afirmado", "capa": "Afirmado",
     "restriccion": "Desgaste Los Ángeles ≤ 50% (Cuadro 11.2, MTC E 207)",
     "detalle": "No evaluado: No es variable de entrada del modelo "
                "(requiere ensayo MTC E 207 en laboratorio; el modelo no predice "
                "resistencia a la abrasión del agregado a partir de granulometría, "
                "LL, IP, OCH o MDS)."},
    {"capa_objetivo": "subbase", "capa": "Sub-base granular",
     "restriccion": "Desgaste Los Ángeles ≤ 50% (NTP 400.019:2002)",
     "detalle": "No evaluado: Requiere ensayo de laboratorio; no es variable de entrada del modelo."},
    {"capa_objetivo": "subbase", "capa": "Sub-base granular",
     "restriccion": "Equivalente de Arena ≥ 25% (<3000msnm) / ≥ 35% (≥3000msnm) "
                    "(NTP 339.146:2000)",
     "detalle": "No evaluado: Requiere ensayo de laboratorio; no es variable de entrada del modelo."},
    {"capa_objetivo": "subbase", "capa": "Sub-base granular",
     "restriccion": "Sales Solubles Totales ≤ 1% (NTP 339.152:2002)",
     "detalle": "No evaluado: Requiere ensayo de laboratorio; no es variable de entrada del modelo."},
    {"capa_objetivo": "base", "capa": "Base granular",
     "restriccion": "Desgaste Los Ángeles ≤ 40% (EG-2013 Tabla 403-03)",
     "detalle": "No evaluado: No es variable de entrada del modelo "
                "(requiere ensayo MTC E 207 en laboratorio; umbral MÁS EXIGENTE que "
                "en afirmado/sub-base, no confundir)."},
    {"capa_objetivo": "base", "capa": "Base granular",
     "restriccion": "Equivalente de Arena ≥ 35% (<3000msnm) / ≥ 45% (≥3000msnm) "
                    "(NTP 339.146:2000)",
     "detalle": "No evaluado: Requiere ensayo de laboratorio; no es variable de entrada del modelo."},
    {"capa_objetivo": "base", "capa": "Base granular",
     "restriccion": "Sales Solubles Totales ≤ 0.5% (NTP 339.152:2002)",
     "detalle": "No evaluado: Requiere ensayo de laboratorio; no es variable de entrada del modelo."},
    {"capa_objetivo": "base", "capa": "Base granular",
     "restriccion": "Índice de Durabilidad ≥ 35% (MTC E214-2000)",
     "detalle": "No evaluado: Requiere ensayo de laboratorio; no es variable de entrada del modelo."},
]


# Numero de calicatas y profundidad -- tabla "Numero de Calicatas para
# Exploracion de Suelos" compartida por el proyecto  (fuente:
# "Elaboracion Propia, teniendo en cuenta el Tipo de Carretera
# establecido en la RD 037-2008-MTC/14 y el Manual de Ensayo de
# Materiales del MTC"). NOTA: una version anterior de la misma tabla que
# el proyecto compartio tenia otros valores para 3 y 4 carriles por sentido
# (3c=6, >=4c=8); esta version mas completa y mas reciente (trae
# profundidad + observacion en la misma tabla) se usa como definitiva --
# si hay una fuente primaria oficial que dirima la diferencia, avisar
# para corregir.
PROFUNDIDAD_CALICATA_MSNM = "1.50 m respecto al nivel de subrasante del proyecto."


def calicatas_requeridas(imda_veh_dia: float, carriles_por_sentido: int = 2,
                          longitud_tramo_km: float | None = None) -> dict:
    """Numero minimo de calicatas por km, segun IMDA (veh/dia) y carriles
    por sentido (solo aplica a IMDA > 4000, donde la via es dual/
    multicarril o autopista). Si se da longitud_tramo_km: tramos de 500 m
    a 1000 m usan la cantidad de 1 km tal cual; tramos < 500 m usan la
    MITAD (redondeado hacia arriba, nunca menos de 1) -- regla explicita
    de la fuente compartida por el proyecto."""
    # Los textos de "tipo" deben calzar EXACTO con las etiquetas de fila de
    # la tabla "Numero de Calicatas para Exploracion de Suelos" en
    # reporte_pyqt5.py (se usan para resaltar la fila aplicable al
    # proyecto) -- si se edita un lado, editar el otro.
    if imda_veh_dia > 4000:
        tabla_carriles = {2: 4, 3: 4}
        por_km = tabla_carriles.get(carriles_por_sentido, 6)  # >=4 carriles: 6
        tipo = ("Autopistas (IMDA > 6000 veh/día)" if imda_veh_dia > 6000
                else "Carreteras duales/multicarril (IMDA 4001-6000 veh/día)")
    elif imda_veh_dia > 2000:
        por_km, tipo = 4, "Primera clase (IMDA 2001-4000 veh/día)"
    elif imda_veh_dia > 400:
        por_km, tipo = 3, "Segunda clase (IMDA 401-2000 veh/día)"
    elif imda_veh_dia > 200:
        por_km, tipo = 2, "Tercera clase (IMDA 201-400 veh/día)"
    else:
        por_km, tipo = 1, "Bajo volumen de tránsito (IMDA ≤ 200 veh/día)"

    resultado = {"tipo_carretera": tipo, "calicatas_por_km": por_km,
                 "profundidad": PROFUNDIDAD_CALICATA_MSNM}
    if longitud_tramo_km is not None:
        if longitud_tramo_km < 0.5:
            import math
            total = max(1, math.ceil(por_km / 2))
            regla = "tramo < 500 m: MITAD de las calicatas por km (redondeado hacia arriba)."
        else:
            import math
            total = math.ceil(por_km * longitud_tramo_km)
            regla = "tramo ≥ 500 m: cantidad proporcional a la longitud real."
        resultado["calicatas_totales_estimadas"] = total
        resultado["regla_longitud"] = regla
    return resultado


# Frecuencia de ENSAYOS DE CBR (no de calicatas de exploracion -- son dos
# cosas distintas, confirmado ): Cuadro 4.2 "Numero de Ensayos
# Mr y CBR" del Manual de Carreteras "Suelos, Geologia, Geotecnia y
# Pavimentos", version vigente (RD N 10-2014-MTC/14), pag. 28 -- FUENTE PRIMARIA oficial
# MTC, tabla COMPLETA compartida por el proyecto  (capturada
# directamente del documento, confirma ademas los 3 valores ya
# verificados por busqueda independiente en el PDF local). Para
# Autopistas y Carreteras Duales/Multicarril el CBR es 1 km CONSTANTE
# sin importar el numero de carriles -- lo que SI cambia con los
# carriles es la frecuencia del ensayo Mr (modulo resiliente, no CBR):
# 2 carriles=cada 3km, 3 carriles=cada 2km, 4 carriles=cada 1km (Mr no
# se usa en este software, solo se documenta para no perder el dato).
FRECUENCIA_CBR_KM = {
    "Bajo volumen de tránsito (IMDA ≤ 200 veh/día)": 3.0,
    "Tercera clase (IMDA 201-400 veh/día)": 2.0,
    "Segunda clase (IMDA 401-2000 veh/día)": 1.5,
    "Primera clase (IMDA 2001-4000 veh/día)": 1.0,
    "Carreteras duales/multicarril (IMDA 4001-6000 veh/día)": 1.0,
    "Autopistas (IMDA > 6000 veh/día)": 1.0,
}


def ensayos_cbr_requeridos(imda_veh_dia: float, longitud_tramo_km: float | None = None) -> dict:
    """Numero de ensayos de CBR (no calicatas de exploracion) segun el
    Cuadro 4.2 del Manual de Carreteras (ver FRECUENCIA_CBR_KM). Si la
    categoria aun no tiene frecuencia verificada, devuelve
    'frecuencia_km'=None y 'verificado'=False -- nunca asume un numero."""
    datos = calicatas_requeridas(imda_veh_dia)  # reutiliza el mismo tipo_carretera
    tipo = datos["tipo_carretera"]
    frecuencia_km = FRECUENCIA_CBR_KM.get(tipo)
    resultado = {"tipo_carretera": tipo, "frecuencia_km": frecuencia_km,
                 "verificado": frecuencia_km is not None}
    if frecuencia_km is not None and longitud_tramo_km is not None:
        import math
        resultado["ensayos_cbr_estimados"] = max(
            1, math.ceil(longitud_tramo_km / frecuencia_km))
    return resultado


TEXTO_CANTERA_VS_SUBRASANTE = (
    "La muestra de subrasante evaluada en este informe corresponde al suelo "
    "natural del eje de la vía. La cantera que proveerá el material granular "
    "de sub-base, base o afirmado es, en la práctica usual de obra, una fuente "
    "distinta (un banco de material aparte) y debe muestrearse y ensayarse por "
    "separado contra los requisitos de calidad de la Sección 5. Si una cantera "
    "candidata cumple todos los requisitos salvo uno (por ejemplo, el límite de "
    "plasticidad), la alternativa práctica habitual es combinarla con otro "
    "material (mezcla de canteras o adición de un corrector granular/plástico) "
    "hasta satisfacer la franja exigida. Para ese caso, la Etapa 7 (Dosificación) "
    "del software calcula la proporción de dos o tres materiales por combinación "
    "lineal de granulometrías con búsqueda exhaustiva de proporciones (pasos de 1% "
    "con dos materiales y de 5% con tres), a partir de las granulometrías y límites "
    "que ingrese el usuario, y contrasta la mezcla calculada con el huso y con los "
    "límites de plasticidad (LL e IP estimados por promedio ponderado). El software "
    "no elige las canteras ni reemplaza los ensayos de laboratorio sobre la mezcla "
    "real; la decisión final queda a criterio del ingeniero responsable."
)

# Referencias en formato APA 7a edicion, de todas las fuentes citadas en el
# reporte -- se listan una sola vez al final del PDF (Seccion de
# Referencias) en vez de repetir la cita completa cada vez que se usa una
# fuente en el cuerpo del informe.
REFERENCIAS_APA7 = [
    "Ministerio de Transportes y Comunicaciones. (2014). Manual de carreteras: "
    "Suelos, geología, geotecnia y pavimentos (RD N.° 10-2014-MTC/14). MTC.",
    "Ministerio de Transportes y Comunicaciones. (2013). Manual de carreteras: "
    "Especificaciones técnicas generales para construcción (EG-2013). MTC.",
    "Ministerio de Transportes y Comunicaciones. (2015). Soluciones básicas en "
    "carreteras no pavimentadas (RD N.° 003-2015-MTC/14). MTC.",
    "Servicio Nacional de Normalización, Capacitación e Investigación para la "
    "Industria de la Construcción. (2010). Norma CE.010 pavimentos urbanos. "
    "Reglamento Nacional de Edificaciones. SENCICO.",
    "Instituto Nacional de Calidad. (varias fechas). Normas Técnicas Peruanas "
    "NTP 400.019, NTP 339.129, NTP 339.145, NTP 339.146 y NTP 339.152 "
    "(ensayos de agregados y suelos). INACAL.",
]

TEXTO_ATENCION_CALICATAS = (
    "Atención ingeniero: antes de ejecutar los ensayos de laboratorio, defina con cuidado "
    "la profundidad y el número de calicatas, ambos determinan cuántos ensayos de CBR "
    "deberá realizar. Ver el detalle exacto en la Sección 3 (Exploración de suelos)."
)


def texto_recomendacion_exploracion(imda_veh_dia: float, carriles_por_sentido: int,
                                     longitud_tramo_km: float, calicatas_calc: dict,
                                     ensayos_cbr_calc: dict) -> str:
    """Redacta en prosa, como una recomendacion tecnica, la secuencia
    completa: IMDA -> tipo de carretera -> numero de calicatas -> numero
    de ensayos de CBR -> profundidad -- en vez de dejar la informacion
    repartida en tablas sueltas sin conectar. Usa SOLO los numeros ya
    calculados por calicatas_requeridas()/ensayos_cbr_requeridos(), no
    inventa nada nuevo."""
    tipo = calicatas_calc["tipo_carretera"]
    total_calicatas = calicatas_calc.get("calicatas_totales_estimadas")
    frase_calicatas = (f"corresponde un mínimo de <b>{total_calicatas} calicatas</b> "
                        f"de exploración" if total_calicatas is not None else
                        f"corresponde {calicatas_calc['calicatas_por_km']} calicata(s) "
                        "de exploración por cada kilómetro")

    if ensayos_cbr_calc.get("verificado") and "ensayos_cbr_estimados" in ensayos_cbr_calc:
        frase_cbr = (f", de las cuales <b>{ensayos_cbr_calc['ensayos_cbr_estimados']} deben "
                      f"llevar el ensayo completo de CBR</b> de laboratorio (a razón de 1 CBR "
                      f"cada {ensayos_cbr_calc['frecuencia_km']:g} km), no todas las "
                      "calicatas de exploración requieren CBR completo, pero sí deben "
                      "registrarse y clasificarse todas")
    else:
        frase_cbr = (", la frecuencia exacta de ensayos de CBR para este tipo de carretera "
                     "aún no está verificada contra la fuente primaria")

    return (
        f"Con un IMDA de <b>{imda_veh_dia:g} veh/día</b> ({tipo}) y un tramo de "
        f"<b>{longitud_tramo_km:g} km</b>, {frase_calicatas}{frase_cbr}. Cada calicata debe "
        f"alcanzar una profundidad mínima de <b>{calicatas_calc['profundidad']}</b>, "
        "ubicándose de forma longitudinal y alternada a lo largo del tramo (Cuadro 4.1/4.2, "
        "Manual de Carreteras MTC). Si el tramo es menor a 500 m, el número de calicatas se "
        "reduce a la mitad del valor indicado por kilómetro."
    )


def texto_recomendacion_gradacion(proposito: str, tipo_proyecto: str, cbr: float,
                                   altitud_msnm: float | None, huso_letra: str) -> str:
    """Redacta en prosa la recomendacion de gradacion granulometrica a
    partir del CBR ya predicho y la altitud del proyecto -- conecta el
    resultado de la prediccion con el siguiente paso practico (que huso
    usar), en vez de mostrarlo como un dato suelto sin contexto."""
    zona_alta = altitud_msnm is not None and altitud_msnm >= 3000
    frase_altitud = (f"a {altitud_msnm:g} msnm (≥3000 msnm)" if zona_alta
                      else f"a {altitud_msnm:g} msnm (<3000 msnm)" if altitud_msnm is not None
                      else "sin altitud registrada")
    if proposito.startswith("Material de cantera"):
        frase_proposito = (
            f"Dado que el propósito es evaluar material de CANTERA (CBR al 100% de la MDS = "
            f"{cbr:.1f}%) para un proyecto de tipo \"{tipo_proyecto}\", ")
    else:
        frase_proposito = (
            f"Dado que el propósito es el diseño directo de SUBRASANTE (CBR al 95% de la MDS "
            f"= {cbr:.1f}%), ")
    frase_criterio_altitud = (
        "En zonas de altitud elevada, un material con más finos resulta perjudicial porque "
        "retiene más humedad y queda más expuesto al daño por heladas (ciclos de hielo-"
        "deshielo que fisuran la capa); por eso la Gradación 'A' exige una curva más gruesa, "
        "con mayor proporción de grava, la grava aporta más resistencia y drena mejor, "
        "reduciendo ese riesgo. En altitudes menores a 3000 msnm ese riesgo de helada no "
        "aplica, por lo que se admite una curva más fina (Gradación 'B')."
        if zona_alta else
        "El criterio detrás de esta elección es que, en zonas de altitud elevada (≥3000 "
        "msnm), un material con más finos retiene más humedad y queda más expuesto al daño "
        "por heladas, por lo que ahí se exige una curva más gruesa (Gradación 'A', con más "
        "grava). Como este proyecto está por debajo de esa altitud, ese riesgo no aplica y "
        "se admite la curva más fina de la Gradación 'B'."
    )
    return (
        f"{frase_proposito}una vez verificada la aptitud de la capa (Sección 5, cuadro de "
        f"aptitud), la gradación granulométrica a emplear en caso se confirme sub-base o "
        f"base es la Gradación <b>\"{huso_letra}\"</b>, correspondiente al proyecto ubicado "
        f"{frase_altitud} (Tabla 402-01/403-01 del EG-2013, nota 1, que vincula la Gradación "
        f"'A' a proyectos de 3000 msnm a más). {frase_criterio_altitud} "
        "Verifique la curva granulométrica real del material candidato contra ese huso en la "
        "Etapa 7 (Dosificación) del software antes de aprobar la cantera."
    )

# Tablas de requisitos de calidad -- Sub-base / Base / Afirmado granular,
# transcritas de las capturas compartidas por el proyecto:
# "Requerimientos de Calidad para Sub-Base Granular" (NTP 400.019:2002,
# 339.145:1999, 339.129:1999, 339.146:2000, 339.152:2002), la tabla
# equivalente de Base (mismas normas NTP + MTC E214-2000 para indice de
# durabilidad), el Cuadro 10.2 "Valor Relativo de Soporte, CBR en Base
# Granular" (MTC E132/NTP 339.145:1999, fuente "Elaboracion Propia en
# base a la Seccion 403 de las EG-Vigente del MTC y al Tipo de Carretera
# de la RD 037-2008-MTC/14"), y la tabla de "Requisitos Granulometricos y
# de Calidad para Afirmados" (Manual de Carreteras Cuadro 11.2: MTC E207/
# E110/E111/E132). Cada fila: (ensayo, norma, req_menor_3000msnm,
# req_mayor_o_igual_3000msnm) -- cuando el requisito no depende de
# altitud, ambas columnas son iguales.
REQUISITOS_CALIDAD_SUBBASE = {
    "titulo": "Sub-base granular",
    "fuente": "Norma CE.010 Pavimentos Urbanos (Reglamento Nacional de "
              "Edificaciones), numeral 3.4.2, Tabla 5 \"Requerimientos de calidad "
              "para sub-base granular\" (NTP 400.019:2002, NTP 339.145:1999, "
              "NTP 339.129:1998, NTP 339.146:2000 y NTP 339.152:2002).",
    "filas": [
        ("Abrasión Los Ángeles", "NTP 400.019:2002", "50% máx.", "50% máx."),
        ("CBR de laboratorio", "NTP 339.145:1999", "30-40% mín.*", "30-40% mín.*"),
        ("Límite Líquido", "NTP 339.129:1998", "25% máx.", "25% máx."),
        ("Índice de Plasticidad", "NTP 339.129:1998", "6% máx.", "4% máx."),
        ("Equivalente de Arena", "NTP 339.146:2000", "25% mín.", "35% mín."),
        ("Sales Solubles Totales", "NTP 339.152:2002", "1% máx.", "1% máx."),
    ],
    "nota": "*30% para pavimentos rígidos y de adoquines. 40% para pavimentos "
            "flexibles.",
}

REQUISITOS_CALIDAD_BASE = {
    "titulo": "Base granular",
    "fuente": "EG-2013 (MTC), Sección 403: Tabla 403-02 (CBR), Tabla 403-03 "
              "(abrasión Los Ángeles) y Tabla 403-04 (índice plástico, equivalente "
              "de arena y sales solubles); índice de durabilidad según MTC E 214.",
    "filas": [
        ("Abrasión Los Ángeles", "EG-2013 Tabla 403-03", "40% máx.", "40% máx."),
        ("CBR (segunda/tercera clase, bajo tránsito, <10⁶ EE)", "MTC E132 / Cuadro 10.2", "80% mín.", "80% mín."),
        ("CBR (primera clase, duales/multicarril, autopistas, ≥10⁶ EE)", "MTC E132 / Cuadro 10.2", "100% mín.", "100% mín."),
        ("Índice de Plasticidad", "NTP 339.129:1999", "4% máx.", "2% máx."),
        ("Equivalente de Arena", "NTP 339.146:2000", "35% mín.", "45% mín."),
        ("Sales Solubles Totales", "NTP 339.152:2002", "0.5% máx.", "0.5% máx."),
        ("Índice de Durabilidad", "MTC E214-2000", "35% mín.", "35% mín."),
    ],
    "nota": "CBR referido al 100% de la Máxima Densidad Seca y penetración de "
            "carga de 0.1\" (2.5mm).",
}

REQUISITOS_CALIDAD_AFIRMADO = {
    "titulo": "Afirmado granular",
    "fuente": "Manual de Carreteras: Suelos, Geología, Geotecnia y Pavimentos "
              "(MTC), Cuadro 11.2 \"Gradación del material de afirmado\" "
              "(MTC E 207, E 110, E 111 y E 132).",
    "filas": [
        ("Desgaste Los Ángeles", "MTC E 207", "50% máx.", "50% máx."),
        ("Límite Líquido", "MTC E 110", "35% máx.", "35% máx."),
        ("Índice de Plasticidad", "MTC E 111", "4% - 9%", "4% - 9%"),
        ("CBR", "MTC E 132", "40% mín.", "40% mín."),
    ],
    "nota": "CBR referido al 100% de la Máxima Densidad Seca y penetración de "
            "carga de 0.1\" (2.5mm).",
}


def categoria_mtc(cbr: float) -> str:
    """Categorias de Subrasante, Cuadro 4.11 (p.35) del Manual de Carreteras
    "Suelos, Geologia, Geotecnia y Pavimentos", version vigente aprobada por
    RD N 10-2014-MTC/14 -- umbrales y nombres oficiales actualizados
     contra el PDF oficial de esa version."""
    if cbr < 3:
        return "S0 (< 3%): Subrasante Inadecuada"
    if cbr < 6:
        return "S1 (3% a 6%): Subrasante Insuficiente"
    if cbr < 10:
        return "S2 (6% a 10%): Subrasante Regular"
    if cbr < 20:
        return "S3 (10% a 20%): Subrasante Buena"
    if cbr < 30:
        return "S4 (20% a 30%): Subrasante Muy Buena"
    return "S5 (≥ 30%): Subrasante Excelente"


def es_s0_o_s1(categoria: str) -> str | None:
    """Devuelve 'S0', 'S1' o None segun el texto de categoria_mtc()."""
    if categoria.startswith("S0"):
        return "S0"
    if categoria.startswith("S1"):
        return "S1"
    return None


def chequear_extrapolacion(valores: dict, rangos: dict) -> list[str]:
    avisos = []
    for c in BASE_FEATURES:
        r = rangos[c]
        v = valores[c]
        if v < r["p05"] or v > r["p95"]:
            avisos.append(
                f"{ETIQUETAS[c]} = {v:g} está fuera del rango típico de datos con los "
                f"que se entrenó el modelo (p05 a p95: {r['p05']:.2f} a {r['p95']:.2f}). "
                f"La predicción en esta zona es menos confiable (extrapolación)."
            )
    return avisos
