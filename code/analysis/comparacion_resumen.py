# -*- coding: utf-8 -*-
import sys, json, glob
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comparacion_comun as c
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
df, feats, ix, X, Xraw, y, g, gi_med = c.datos()
pref = np.load(os.environ.get("GEOPREDICT_REF_PRED", "resultados/produccion/pred_logo_principal.npy"))
ug, pos = np.unique(g, return_inverse=True); G = len(ug)
n_g = np.bincount(pos); sy = np.bincount(pos, weights=y); syy = np.bincount(pos, weights=y*y)
B = 2000; rng = np.random.RandomState(2026)
W = np.stack([np.bincount(rng.randint(0, G, G), minlength=G) for _ in range(B)])
N = W @ n_g; SST = W @ syy - (W @ sy) ** 2 / N
ape = np.abs(pref - y) / y  # placeholder
def agg(p):
    e = p - y; ae = np.abs(e); a = ae / y
    return dict(se=np.bincount(pos, weights=e*e), ae=np.bincount(pos, weights=ae), ape=np.bincount(pos, weights=a))
def pt(p):
    e = p - y; ape = np.abs(e) / y * 100
    return dict(R2=1 - (e*e).sum() / ((y - y.mean())**2).sum(), RMSE=np.sqrt((e*e).mean()), MAE=np.abs(e).mean(), MAPE=ape.mean(), MdAPE=np.median(ape))
def boot(p):
    a = agg(p); se, ae, pe = W @ a["se"], W @ a["ae"], W @ a["ape"]
    r2 = 1 - se / SST
    d = dict(R2=r2, RMSE=np.sqrt(se / N), MAE=ae / N, MAPE=100 * pe / N)
    # MdAPE: bootstrap con remuestreo de expedientes (indices)
    ap = np.abs(p - y) / y * 100; idx_g = [np.where(pos == k)[0] for k in range(G)]
    r = np.random.RandomState(2026); md = []
    for i in range(B):
        md.append(np.median(ap[np.concatenate([idx_g[k] for k in r.randint(0, G, G)])]))
    d["MdAPE"] = np.array(md)
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in d.items()}
def mae_g(p): return np.bincount(pos, weights=np.abs(p - y)) / n_g
mo = mae_g(pref)
filas, pares = [], []
def agrega(etq, modelo, variante, p, nota=""):
    m = pt(p); ci = boot(p)
    fila = dict(modelo=modelo, variante=variante, etiqueta=etq, nota=nota)
    for k in m: fila[k] = m[k]; fila[k + "_IC_inf"], fila[k + "_IC_sup"] = ci[k]
    filas.append(fila)
    d = mae_g(p) - mo; nz = d[d != 0]
    rk = stats.rankdata(np.abs(nz)); Wp = rk[nz > 0].sum(); Wm = rk[nz < 0].sum()
    w = stats.wilcoxon(mae_g(p), mo)
    pares.append(dict(etiqueta=etq, mediana_dMAE_exp=float(np.median(d)), media_dMAE_exp=float(d.mean()),
                      Wilcoxon_p=float(w.pvalue), rango_biserial=float((Wp - Wm) / (Wp + Wm)),
                      exped_donde_GBPSO_mejor=int((d > 0).sum()), exped_donde_otro_mejor=int((d < 0).sum()),
                      dR2=float(m["R2"] - pt(pref)["R2"])))
agrega("GB+PSO (referencia)", "GB+PSO", "global (original)", pref, "semilla 3, hiperparametros elegidos con todos los datos")
for mod in ["RF", "ET", "SVR", "kNN"]:
    for var in ["infold", "global"]:
        fs = sorted(glob.glob(str(c.PREDS / f"{mod}_{var}_s*.npy")))
        if not fs: continue
        P = [np.load(f) for f in fs]; r2 = [pt(p)["R2"] for p in P]
        k = int(np.argmax(r2))
        # modelo representativo: semilla de mejor R2 para RF/ET se reporta aparte; el principal es el promedio de predicciones? No: se usa la semilla mediana
        med = int(np.argsort(r2)[len(r2) // 2])
        agrega(f"{mod} ({var})", mod, var, P[med], f"semilla representativa (mediana de R2) de {len(P)}; R2 por semilla: " + ", ".join(f"{x:.4f}" for x in r2) + f"; media {np.mean(r2):.4f} DE {np.std(r2, ddof=1) if len(r2)>1 else 0:.4f} mejor {max(r2):.4f}")
T = pd.DataFrame(filas); Pp = pd.DataFrame(pares)
T.to_csv(c.AQUI / "tabla_metricas_IC.csv", index=False, encoding="utf-8-sig")
Pp.to_csv(c.AQUI / "tabla_pareada_vs_GBPSO.csv", index=False, encoding="utf-8-sig")
# semillas
sem = []
for f in sorted(glob.glob(str(c.PREDS / "*.json"))):
    j = json.load(open(f)); sem.append(dict(modelo=j["modelo"], variante=j["variante"], semilla=j["semilla"], R2_LOGO=j["R2_LOGO"], segundos=j["segundos"]))
S = pd.DataFrame(sem); S.to_csv(c.AQUI / "tabla_semillas.csv", index=False, encoding="utf-8-sig")
res = S.groupby(["modelo", "variante"]).R2_LOGO.agg(["count", "mean", "std", "max"]).reset_index(); res.to_csv(c.AQUI / "tabla_semillas_resumen.csv", index=False, encoding="utf-8-sig")
# predicciones por ensayo
out = df[[c.GRUPO, c.TARGET]].copy(); out["GB_PSO"] = pref
for f in sorted(glob.glob(str(c.PREDS / "*.npy"))): out[f.split("\\")[-1][:-4]] = np.load(f)
out.to_csv(c.AQUI / "predicciones_por_ensayo.csv", index=False, encoding="utf-8-sig")
# figura
col = {"GB+PSO": "#E07B00", "RF": "#1F5FA8", "ET": "#2E8B57", "SVR": "#7F7F7F", "kNN": "#6FA8DC"}
fig, ax = plt.subplots(figsize=(9, 4.8))
t = T.reset_index(drop=True)
for i, r in t.iterrows():
    cc = col.get(r.modelo, "gray"); hat = "//" if r.variante == "global" and r.modelo != "GB+PSO" else None
    ax.bar(i, r.R2, color=cc, hatch=hat, edgecolor="white", yerr=[[r.R2 - r.R2_IC_inf], [r.R2_IC_sup - r.R2]], capsize=4)
ax.set_xticks(range(len(t))); ax.set_xticklabels([e.replace(" (", "\n(") for e in t.etiqueta], fontsize=8, rotation=0)
ax.set_ylabel("R² LOGO por expediente (IC 95 % bootstrap, 2 000)"); ax.axhline(0, color="k", lw=.6)
ax.set_title("Comparación con otros algoritmos, base completa (sombreado = imputación global de GI)", fontsize=10)
fig.tight_layout(); fig.savefig(c.AQUI / "fig_comparacion_algoritmos.png", dpi=200)
print(T[["etiqueta", "R2", "R2_IC_inf", "R2_IC_sup", "RMSE", "MAE", "MAPE", "MdAPE"]].round(3).to_string()); print(res.round(4).to_string()); print(Pp.round(4).to_string())
