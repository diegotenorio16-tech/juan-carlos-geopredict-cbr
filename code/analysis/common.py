# -*- coding: utf-8 -*-
"""Preparacion comun de datos y modelos.
6 variables de laboratorio + indice de grupo AASHTO + SUCS agrupado + region.
Por defecto lee data/ejemplo_sintetico_cbr.csv (EJEMPLO SINTETICO, no corresponde a ningun expediente).
Con una base propia (con el mismo esquema) se apunta con la variable GEOPREDICT_BASE_CSV;
el esquema de columnas es el del ejemplo: id_ensayo;Fuente;GrupoLOGO;Region;Grava_pct;Arena_pct;Finos_pct;
LL;LP;IP;AASHTO;SUCS;OCH_pct;MDS_gr_cm3;CBR_95pct;CBR_100pct (CSV con ';', UTF-8)."""
import re
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from sklearn.model_selection import GroupKFold
from xgboost import XGBRegressor

import os
from pathlib import Path as _P
os.makedirs("resultados", exist_ok=True)   # carpeta de salida de los scripts (relativa al directorio de trabajo)
R = os.environ.get("GEOPREDICT_DATA_DIR", str(_P(__file__).resolve().parents[2] / "data"))
RUTA_BASE = os.environ.get("GEOPREDICT_BASE_CSV", os.path.join(R, "ejemplo_sintetico_cbr.csv"))
BASE = ["Grava_pct", "Finos_pct", "LL", "IP", "OCH_pct", "MDS_gr_cm3"]
TARGET = "CBR_95pct"
GRUPO = "GrupoLOGO"
PARAMS_OFICIALES = {"subsample": 0.8, "n_estimators": 300, "min_samples_leaf": 1,
                    "max_features": 0.9, "max_depth": 3, "learning_rate": 0.01}
# Random Forest, modelo titular del software (cambio de Gradient Boosting a RF, 22-dic-2026).
# Valores agregados de las 50 corridas del protocolo igual (10 semillas x 5 pliegues):
# n_estimators, max_depth y min_samples_leaf = mediana; max_features = moda (0,30, piso del espacio de busqueda).
# La combinacion agregada NO se evaluo junta como tal. Cifras de desempeno medidas el 25-dic-2026 con la base limpia del articulo (2319/246): ver
# README.md y validacion/validacion_RF.json; la validacion no es anidada.
PARAMS_RF = {"n_estimators": 241, "max_depth": 16, "min_samples_leaf": 5, "max_features": 0.3}


def region_de(f):
    """La tabla publicada trae la columna Region; la inferencia por nombre de fuente
    ya no existe (las fuentes publicadas son codigos anonimos S###)."""
    raise ValueError("La tabla debe traer la columna 'Region' (Ayacucho, Junin, Apurimac, Otro, ...).")


def extraer_gi(a):
    if pd.isna(a):
        return np.nan
    m = re.search(r"\((\d+(?:\.\d+)?)\)", str(a))
    return float(m.group(1)) if m else np.nan


def cargar(ruta=RUTA_BASE, excluir=()):   # excluir: lista de codigos de fuente a dejar fuera (lo pasa el script de entrenamiento)
    df = pd.read_csv(ruta, sep=";", encoding="utf-8")
    for c in BASE + [TARGET]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=BASE + [TARGET])
    df = df[~df.Fuente.isin(excluir)].reset_index(drop=True)
    if GRUPO not in df or df[GRUPO].isna().any():
        df[GRUPO] = df.get(GRUPO, df.Fuente).fillna(df.Fuente)
    if "Region" not in df:
        df["Region"] = df.Fuente.map(region_de)  # falla con mensaje claro si falta la columna
    df["GI"] = df.AASHTO.map(extraer_gi)
    gi_med = df.GI.median()
    df["GI"] = df.GI.fillna(gi_med)
    s = df.SUCS.astype(str).str.strip().str.upper().replace({"NAN": "Desconocido", "": "Desconocido"})
    frec = s.value_counts()
    df["SUCS_agrupado"] = s.where(s.isin(frec[frec >= 15].index), "Otro_SUCS")
    d = pd.concat([df, pd.get_dummies(df.SUCS_agrupado, prefix="sucs"), pd.get_dummies(df.Region, prefix="region")],
                  axis=1)
    feats = BASE + ["GI"] + sorted(c for c in d if c.startswith("sucs_")) + sorted(c for c in d if c.startswith("region_"))
    d[feats] = d[feats].astype(float)
    return d, feats, gi_med


def gb(p=None, seed=42):
    p = dict(PARAMS_OFICIALES if p is None else p)
    return GradientBoostingRegressor(random_state=seed, **p)


def rf(p=None, seed=42):
    """Random Forest del software. n_jobs=1 queda guardado en el .pkl: cada predict() de la interfaz
    se hace por registro y un pool de hilos por llamada seria mas lento; el paralelismo se hace por pliegue (logo_par)."""
    p = dict(PARAMS_RF if p is None else p)
    return RandomForestRegressor(random_state=seed, n_jobs=1, **p)


def xgb(p, seed=42):
    return XGBRegressor(random_state=seed, n_jobs=1, tree_method="hist", **p)


def logo(df, feats, maker):
    y = df[TARGET].values
    pred = np.zeros(len(df))
    for g in df[GRUPO].unique():
        te = (df[GRUPO] == g).values
        m = maker()
        m.fit(df.loc[~te, feats].values, y[~te])
        pred[te] = m.predict(df.loc[te, feats].values)
    return pred


def metricas(y, p):
    return {"R2": float(r2_score(y, p)), "RMSE": float(np.sqrt(mean_squared_error(y, p))),
            "MAE": float(mean_absolute_error(y, p))}


def bootstrap_r2(df, pred, n=1000, seed=0):
    """IC95 del R2 remuestreando grupos completos (expedientes)."""
    rng = np.random.RandomState(seed)
    gs = df[GRUPO].values
    uniq = np.unique(gs)
    idx_por_g = {g: np.where(gs == g)[0] for g in uniq}
    y = df[TARGET].values
    vals = []
    for _ in range(n):
        idx = np.concatenate([idx_por_g[g] for g in rng.choice(uniq, len(uniq), replace=True)])
        vals.append(r2_score(y[idx], pred[idx]))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def grupos_kfold(df, k=5, seed=1):
    """GroupKFold con asignacion de grupos barajada (reproducible)."""
    rng = np.random.RandomState(seed)
    uniq = df[GRUPO].unique().copy()
    rng.shuffle(uniq)
    mapa = {g: i % k for i, g in enumerate(uniq)}
    f = df[GRUPO].map(mapa).values
    return [(np.where(f != i)[0], np.where(f == i)[0]) for i in range(k)]
