# -*- coding: utf-8 -*-
"""Prueba de honestidad (validacion anidada): para cada quinto de expedientes, PSO busca los hiperparametros SOLO
con los otros cuatro quintos y se mide en el quinto que nunca vio. Uso: python 08_validacion_anidada.py <pliegue 0-4>
Sin argumentos: junta los 5 pliegues y reporta el R2 anidado."""
import glob
import json
import sys
import numpy as np
from sklearn.metrics import r2_score
from common import cargar, gb, metricas, grupos_kfold, TARGET, GRUPO
import importlib
opt = importlib.import_module("03_optimizadores")

df, feats, _ = cargar()
X, y = df[feats].values, df[TARGET].values
externos = grupos_kfold(df, 5, seed=7)          # particion externa distinta de la usada para optimizar

if len(sys.argv) > 1:
    k = int(sys.argv[1])
    tr, te = externos[k]
    sub = df.iloc[tr].reset_index(drop=True)
    Xs, ys = sub[feats].values, sub[TARGET].values
    internos = grupos_kfold(sub, 5, seed=1)

    def fit(v):
        p = opt.a_params("GB", v)
        pred = np.zeros(len(ys))
        for a, b in internos:
            m = gb(p); m.fit(Xs[a], ys[a]); pred[b] = m.predict(Xs[b])
        return r2_score(ys, pred)
    B = np.array([[lo, hi] for _, lo, hi, _ in opt.ESPACIO["GB"]], float)
    vec, apt = opt.pso(fit, np.random.RandomState(3), B)
    p = opt.a_params("GB", vec)
    m = gb(p); m.fit(X[tr], y[tr])
    json.dump(dict(pliegue=k, aptitud_interna=float(apt), hiperparametros=p, idx_prueba=te.tolist(),
                   pred=m.predict(X[te]).tolist()), open(f"resultados/anidada_{k}.json", "w"))
    print("pliegue", k, "listo")
else:
    pred = np.full(len(y), np.nan)
    for f in sorted(glob.glob("resultados/anidada_*.json")):
        r = json.load(open(f)); pred[r["idx_prueba"]] = r["pred"]
    ok = ~np.isnan(pred)
    res = dict(pliegues=len(glob.glob("resultados/anidada_*.json")), n=int(ok.sum()), **metricas(y[ok], pred[ok]))
    json.dump(res, open("resultados/09_validacion_anidada.json", "w"), indent=1)
    print(res)
