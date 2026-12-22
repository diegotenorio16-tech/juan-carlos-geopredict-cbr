# -*- coding: utf-8 -*-
"""Optimizacion de hiperparametros con PSO, GA, GWO y GridSearch (mismas implementaciones que en el proyecto
de socavacion), para Random Forest (RF, modelo titular del software), Gradient Boosting (GB) y XGBoost (XGB) sobre la base indicada.

Aptitud: R2 de GroupKFold(5) por EXPEDIENTE (nunca KFold aleatorio: evita que el optimizador aproveche
ensayos del mismo proyecto). Reporte: LOGO por expediente con los mejores hiperparametros + IC95 bootstrap.
Uso: python optimizadores_pso_ga_gwo.py <RF|GB|XGB> <PSO|GA|GWO|GridSearch> <semilla>"""
import itertools
import json
import os
import sys
import time
import numpy as np
from sklearn.metrics import r2_score
from common import cargar, gb, rf, xgb, logo, metricas, bootstrap_r2, grupos_kfold, TARGET

ESPACIO = {
    # Espacio del protocolo igual (22-dic-2026). max_features pegado al piso 0,3 en 31 de 50 corridas: el optimo puede estar por debajo.
    "RF": [("n_estimators", 100, 500, int), ("max_depth", 4, 30, int), ("min_samples_leaf", 1, 20, int),
           ("max_features", 0.3, 1.0, float)],
    "GB": [("n_estimators", 100, 800, int), ("max_depth", 2, 6, int), ("learning_rate", 0.005, 0.1, float),
           ("subsample", 0.5, 1.0, float), ("min_samples_leaf", 1, 30, int), ("max_features", 0.4, 1.0, float)],
    "XGB": [("n_estimators", 100, 800, int), ("max_depth", 2, 8, int), ("learning_rate", 0.005, 0.2, float),
            ("subsample", 0.5, 1.0, float), ("colsample_bytree", 0.4, 1.0, float), ("min_child_weight", 1, 30, int)],
}
GRID = {
    "RF": {"n_estimators": [150, 300], "max_depth": [8, 16, 30], "min_samples_leaf": [1, 5, 10], "max_features": [0.3, 0.6, 1.0]},
    "GB": {"n_estimators": [300, 600], "max_depth": [2, 3, 4, 5], "learning_rate": [0.01, 0.03, 0.05],
           "subsample": [0.7, 0.9], "min_samples_leaf": [1, 10], "max_features": [0.6, 0.9]},
    "XGB": {"n_estimators": [300, 600], "max_depth": [2, 3, 4, 6], "learning_rate": [0.01, 0.03, 0.05],
            "subsample": [0.7, 0.9], "colsample_bytree": [0.6, 0.9], "min_child_weight": [1, 10]},
}
N_PART, N_ITER = 15, 20


def a_params(modelo, v):
    return {n: (int(round(x)) if t is int else float(x)) for (n, lo, hi, t), x in zip(ESPACIO[modelo], v)}


def pso(fit, rng, B, n=N_PART, it=N_ITER):
    D = len(B); pos = rng.uniform(B[:, 0], B[:, 1], (n, D)); vel = np.zeros_like(pos)
    pb, pbv = pos.copy(), np.array([fit(p) for p in pos]); g, gv = pb[pbv.argmax()].copy(), pbv.max()
    for _ in range(it):
        r1, r2 = rng.rand(n, D), rng.rand(n, D)
        vel = 0.6 * vel + 1.5 * r1 * (pb - pos) + 1.5 * r2 * (g - pos)
        pos = np.clip(pos + vel, B[:, 0], B[:, 1])
        v = np.array([fit(p) for p in pos]); m = v > pbv; pb[m], pbv[m] = pos[m], v[m]
        if pbv.max() > gv:
            gv, g = pbv.max(), pb[pbv.argmax()].copy()
    return g, gv


def ga(fit, rng, B, pop_n=N_PART, gen=N_ITER, pc=0.8, pm=0.25, elit=2):
    D = len(B); pop = rng.uniform(B[:, 0], B[:, 1], (pop_n, D)); f = np.array([fit(i) for i in pop])
    for g in range(1, gen + 1):
        o = np.argsort(-f); nueva = [pop[o[i]].copy() for i in range(elit)]
        while len(nueva) < pop_n:
            def torneo():
                idx = rng.choice(pop_n, 3, replace=False); return pop[idx[np.argmax(f[idx])]]
            p1, p2 = torneo(), torneo()
            a = rng.rand(D)
            hijo = a * p1 + (1 - a) * p2 if rng.rand() < pc else p1.copy()
            if rng.rand() < pm:
                hijo = hijo + rng.normal(0, (B[:, 1] - B[:, 0]) * 0.1 * (1 - g / gen))
            nueva.append(np.clip(hijo, B[:, 0], B[:, 1]))
        pop = np.array(nueva); f = np.array([fit(i) for i in pop])
    return pop[np.argmax(f)], f.max()


def gwo(fit, rng, B, n=N_PART, it=N_ITER):
    D = len(B); pos = rng.uniform(B[:, 0], B[:, 1], (n, D)); f = np.array([fit(w) for w in pos])
    mejor, mejor_v = pos[f.argmax()].copy(), f.max()
    for t in range(1, it + 1):
        o = np.argsort(-f); al, be, de = pos[o[0]].copy(), pos[o[1]].copy(), pos[o[2]].copy(); a = 2 - t * (2 / it)
        for i in range(n):
            nuevo = np.zeros(D)
            for lid in (al, be, de):
                r1, r2 = rng.rand(D), rng.rand(D); A = 2 * a * r1 - a; Dd = np.abs(2 * r2 * lid - pos[i]); nuevo += lid - A * Dd
            pos[i] = np.clip(nuevo / 3, B[:, 0], B[:, 1])
        f = np.array([fit(w) for w in pos])
        if f.max() > mejor_v:
            mejor, mejor_v = pos[f.argmax()].copy(), f.max()
    return mejor, mejor_v


if __name__ == "__main__":
    modelo, opt, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t0 = time.time()
    df, feats, _ = cargar()
    X, y = df[feats].values, df[TARGET].values
    folds = grupos_kfold(df, 5, seed=1)
    maker = {"RF": rf, "GB": gb, "XGB": xgb}[modelo]
    cache = {}

    def fit_params(p):
        clave = json.dumps(p, sort_keys=True)
        if clave not in cache:
            pred = np.zeros(len(y))
            for tr, te in folds:
                m = maker(p); m.fit(X[tr], y[tr]); pred[te] = m.predict(X[te])
            cache[clave] = r2_score(y, pred)
        return cache[clave]

    if opt == "GridSearch":
        g = GRID[modelo]; mejor, mejor_v = None, -9
        for combo in itertools.product(*g.values()):
            p = dict(zip(g.keys(), combo)); v = fit_params(p)
            if v > mejor_v:
                mejor, mejor_v = p, v
        best = mejor
    else:
        B = np.array([[lo, hi] for _, lo, hi, _ in ESPACIO[modelo]], float)
        vec, mejor_v = {"PSO": pso, "GA": ga, "GWO": gwo}[opt](lambda v: fit_params(a_params(modelo, v)),
                                                                np.random.RandomState(seed), B)
        best = a_params(modelo, vec)
    pred = logo(df, feats, lambda: maker(best))
    res = dict(modelo=modelo, optimizador=opt, semilla=seed, aptitud_GroupKFold5=float(mejor_v),
               evaluaciones=len(cache), hiperparametros=best, **metricas(y, pred), IC95_R2=bootstrap_r2(df, pred),
               minutos=round((time.time() - t0) / 60, 1))
    os.makedirs("resultados/optimizadores", exist_ok=True)
    json.dump(res, open(f"resultados/optimizadores/{modelo}_{opt}_s{seed}.json", "w"), indent=1)
    np.save(f"resultados/optimizadores/{modelo}_{opt}_s{seed}_pred.npy", pred)
    print(json.dumps(res))
