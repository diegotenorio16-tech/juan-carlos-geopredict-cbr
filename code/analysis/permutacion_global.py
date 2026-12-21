# -*- coding: utf-8 -*-
"""Importancia por permutacion global bajo LOGO-CV con el modelo oficial (mismo metodo de 29_eda_completo.py, seccion D)."""
import json, os, sys, time
import numpy as np, pandas as pd
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from joblib import Parallel, delayed
from common import cargar, gb, TARGET, GRUPO
from sklearn.metrics import r2_score, mean_absolute_error
G = json.load(open(os.path.join(AQUI, "resultados", "ganador.json"), encoding="utf-8"))
df, feats, _ = cargar(); X = df[feats].values; y = df[TARGET].values; gr = df[GRUPO].values
U = df[GRUPO].unique()
def fit(g):
    te = gr == g
    return gb(G["hiperparametros"]).fit(X[~te], y[~te])
t0 = time.time(); M = dict(zip(U, Parallel(n_jobs=8)(delayed(fit)(g) for g in U)))
idx = {g: np.where(gr == g)[0] for g in U}
def pred(Z):
    p = np.empty(len(y))
    for g in U: p[idx[g]] = M[g].predict(Z[idx[g]])
    return p
p0 = pred(X); r0, m0 = r2_score(y, p0), mean_absolute_error(y, p0)
print("n", len(y), "grupos", len(U), "R2", r0, "MAE", m0, "oficial", G["R2_LOGO"], f"{time.time()-t0:.0f}s", flush=True)
assert abs(r0 - G["R2_LOGO"]) < 1e-6
rng = np.random.default_rng(42); out = {}
for j, f in enumerate(feats):
    a, b = [], []
    for _ in range(15):
        Z = X.copy(); c = Z[:, j].copy(); rng.shuffle(c); Z[:, j] = c
        q = pred(Z); a.append(r0 - r2_score(y, q)); b.append(mean_absolute_error(y, q) - m0)
    out[f] = dict(dR2=float(np.mean(a)), sdR2=float(np.std(a)), dMAE=float(np.mean(b)), sdMAE=float(np.std(b)))
for f, v in sorted(out.items(), key=lambda k: -k[1]["dR2"])[:16]: print(f, {k: round(x, 4) for k, x in v.items()})
json.dump(dict(metodo="permutacion global de cada columna, 15 repeticiones, semilla 42, cada fila predicha con el modelo de su pliegue LOGO", R2_base=r0, MAE_base=m0, n=len(y), grupos=len(U), variables=out), open(os.path.join(AQUI, "resultados", "21_permutacion_global.json"), "w"), indent=1)
def reg(m, nom): print(nom, int(m.sum()), len(set(gr[m])), "R2", round(r2_score(y[m], p0[m]), 4), "MAE", round(mean_absolute_error(y[m], p0[m]), 3))
for R_ in sorted(set(df.Region)): reg((df.Region == R_).values, R_)
np.save(os.path.join(AQUI, "resultados", "21_pred_logo.npy"), p0)
c = pd.read_csv(os.path.join(AQUI, "resultados", "todas_las_corridas.csv"))
g = c.groupby(["modelo", "optimizador"]).R2.agg(["mean", "std", "min", "max"]); g["rango"] = g["max"] - g["min"]; print(g.round(4)); print("rango entre medias", round(g["mean"].max() - g["mean"].min(), 4))