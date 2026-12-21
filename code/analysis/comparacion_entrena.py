# -*- coding: utf-8 -*-
"""RF, Extra Trees, SVR, kNN bajo LOGO por expediente sobre la base indicada. Solo CPU.
Uso: py -3.11 -P entrena.py <modelo> <variante> <semilla>
variante: infold (mediana de GI de los datos de entrenamiento de cada pliegue) | global (mediana global, como el original)
Hiperparametros: bloques de expedientes (5, semilla 7). Para cada bloque se busca con GroupKFold(5) SOLO en los expedientes
fuera del bloque (30 configuraciones aleatorias, semilla 2026, las mismas para todo) y se aplican a los LOGO de los expedientes
del bloque. Ningun expediente de prueba influye en su seleccion."""
import sys, json, time
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comparacion_comun as c
import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.svm import SVR
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from sklearn.metrics import r2_score

modelo, variante, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
NJ = 16
NCONF = 30
df, feats, ix, X, Xraw, y, g, gi_med = c.datos()

def configs(modelo):
    r = np.random.RandomState(2026); out = []
    for _ in range(NCONF):
        if modelo in ("RF", "ET"):
            out.append(dict(n_estimators=int(r.randint(100, 501)), max_depth=[None, 4, 6, 8, 12, 20][r.randint(6)],
                            min_samples_leaf=int(r.randint(1, 21)), max_features=float(r.uniform(0.3, 1.0))))
        elif modelo == "SVR":
            out.append(dict(C=float(10 ** r.uniform(-1, 3)), epsilon=float(10 ** r.uniform(-1, 0.7)), gamma=float(10 ** r.uniform(-4, 0))))
        else:
            out.append(dict(n_neighbors=int(r.randint(3, 61)), weights=["uniform", "distance"][r.randint(2)], p=int(r.randint(1, 3))))
    return out

def hacer(modelo, p, s):
    if modelo == "RF": return RandomForestRegressor(random_state=s, n_jobs=1, **p)
    if modelo == "ET": return ExtraTreesRegressor(random_state=s, n_jobs=1, **p)
    if modelo == "SVR": return make_pipeline(StandardScaler(), SVR(kernel="rbf", **p))
    return make_pipeline(StandardScaler(), KNeighborsRegressor(**p))

def imputar(Xtr_raw, Xte_raw):
    Xtr, Xte = Xtr_raw.copy(), Xte_raw.copy()
    med = np.nanmedian(Xtr_raw[:, ix]) if variante == "infold" else gi_med
    Xtr[np.isnan(Xtr[:, ix]), ix] = med; Xte[np.isnan(Xte[:, ix]), ix] = med
    return Xtr, Xte

def evalua(cfg, tr):
    """R2 con GroupKFold(5) dentro de los indices tr."""
    pred = np.zeros(len(tr))
    for a, b in GroupKFold(5).split(tr, groups=g[tr]):
        A, B = imputar(Xraw[tr[a]], Xraw[tr[b]])
        m = hacer(modelo, cfg, seed); m.fit(A, y[tr[a]]); pred[b] = m.predict(B)
    return r2_score(y[tr], pred)

def un_logo(gr, cfg):
    te = np.where(g == gr)[0]; tr = np.where(g != gr)[0]
    A, B = imputar(Xraw[tr], Xraw[te])
    m = hacer(modelo, cfg, seed); m.fit(A, y[tr])
    return te, m.predict(B)

nombre = f"{modelo}_{variante}_s{seed}"
if (c.PREDS / (nombre + ".npy")).exists():
    print("ya existe", nombre); sys.exit()
t0 = time.time()
ug = np.unique(g); bl = c.bloques_externos(ug)
CF = configs(modelo)
blk = np.array([bl[x] for x in g])
# etapa 1: busqueda por bloque
jobs = [(b, i) for b in range(5) for i in range(NCONF)]
res = Parallel(n_jobs=NJ)(delayed(evalua)(CF[i], np.where(blk != b)[0]) for b, i in jobs)
res = np.array(res).reshape(5, NCONF)
mejor = {b: CF[int(np.argmax(res[b]))] for b in range(5)}
apt = {b: float(res[b].max()) for b in range(5)}
# etapa 2: LOGO
out = Parallel(n_jobs=NJ)(delayed(un_logo)(gr, mejor[bl[gr]]) for gr in ug)
pred = np.zeros(len(y))
for te, p in out: pred[te] = p
np.save(c.PREDS / (nombre + ".npy"), pred)
json.dump(dict(modelo=modelo, variante=variante, semilla=seed, R2_LOGO=float(r2_score(y, pred)),
               hiperparametros_por_bloque=mejor, aptitud_interna_por_bloque=apt, segundos=time.time() - t0),
          open(c.PREDS / (nombre + ".json"), "w"), indent=1)
print(nombre, "R2", round(r2_score(y, pred), 4), "seg", round(time.time() - t0))
