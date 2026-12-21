# -*- coding: utf-8 -*-
import os, sys, json
sys.dont_write_bytecode = True
os.environ["CUDA_VISIBLE_DEVICES"] = ""
from pathlib import Path
import numpy as np, pandas as pd
AQUI = Path(__file__).resolve().parent
PREDS = AQUI / "preds"
sys.path.insert(0, str(AQUI))
from common import cargar, extraer_gi, BASE, TARGET, GRUPO

def datos():
    df, feats, gi_med = cargar()
    gi_raw = df.AASHTO.map(extraer_gi).values.astype(float)
    ix = feats.index("GI")
    X = df[feats].values.astype(float)
    Xraw = X.copy(); Xraw[:, ix] = gi_raw
    return df, feats, ix, X, Xraw, df[TARGET].values, df[GRUPO].values, gi_med

def bloques_externos(grupos_unicos, k=5, seed=7):
    rng = np.random.RandomState(seed)
    u = np.array(grupos_unicos).copy(); rng.shuffle(u)
    return {g: i % k for i, g in enumerate(u)}
