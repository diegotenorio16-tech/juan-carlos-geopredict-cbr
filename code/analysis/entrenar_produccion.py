# -*- coding: utf-8 -*-
"""Entrena los 7 modelos de produccion de GeoPredict CBR sobre la tabla indicada en GEOPREDICT_BASE_CSV (por defecto el ejemplo sintetico) con los hiperparametros
ganadores (resultados/ganador.json), calcula su validacion LOGO por expediente y escribe los metadatos con
los MISMOS nombres de campo que lee el software, mas un bloque 'metricas_validacion'.

GEOPREDICT_EXCLUIR_FUENTES (opcional): codigos de fuente a dejar fuera de la base, separados por coma.
Salida: <GEOPREDICT_SOFTWARE_DIR>/modelos/ (los modelos anteriores se respaldan antes en modelos_respaldo/)."""
import json
import shutil
import sys
import warnings
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from joblib import Parallel, delayed
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import KFold
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from common import cargar, gb, rf, xgb, metricas, bootstrap_r2, RUTA_BASE, BASE, TARGET, GRUPO, PARAMS_OFICIALES, PARAMS_RF

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

warnings.filterwarnings("ignore", category=ConvergenceWarning)
import os
SW = Path(os.environ.get("GEOPREDICT_SOFTWARE_DIR", "."))  # carpeta que recibira modelos/
MOD = SW / "modelos"
OUT = Path("resultados/produccion")
OUT.mkdir(parents=True, exist_ok=True)
PESO_S0S1 = 8.0
NJ = int(sys.argv[1]) if len(sys.argv) > 1 else 24

# Si no existe resultados/ganador.json (salida de optimizadores_pso_ga_gwo.py) se usa el Random Forest
# con los hiperparametros agregados de common.py (PARAMS_RF), suficientes para la prueba con el ejemplo sintetico.
_gj = Path("resultados/ganador.json")
gan = json.load(open(_gj, encoding="utf-8")) if _gj.exists() else {"modelo": "RF", "hiperparametros": PARAMS_RF}
TIPO, PARAMS = gan["modelo"], gan["hiperparametros"]
print("Ganador:", TIPO, PARAMS)


def maker(p=PARAMS):
    """Fabrica del modelo principal segun el tipo; un tipo desconocido falla, no cae en XGBoost."""
    if TIPO == "RF":
        return rf(p)
    if TIPO == "GB":
        return gb(p)
    if TIPO == "XGB":
        return xgb(p)
    raise ValueError(f"Tipo de modelo no reconocido en ganador.json: {TIPO!r} (se admite RF, GB o XGB)")


def mlp():
    return Pipeline([("scaler", StandardScaler()), ("mlp", MLPRegressor(
        hidden_layer_sizes=(64, 32), activation="relu", solver="adam", alpha=1e-3, learning_rate_init=1e-3,
        max_iter=2000, early_stopping=True, n_iter_no_change=20, validation_fraction=0.1, random_state=42))])


def logo_par(df, feats, fabrica, target=TARGET, peso=None):
    """LOGO por expediente, pliegues en paralelo (cada modelo con un solo nucleo y semilla fija)."""
    X, y = df[feats].values, df[target].values
    w = None if peso is None else peso(df)
    grupos = df[GRUPO].unique()

    def uno(g):
        te = (df[GRUPO] == g).values
        m = fabrica()
        if w is None:
            m.fit(X[~te], y[~te])
        else:
            m.fit(X[~te], y[~te], sample_weight=w[~te])
        return te, m.predict(X[te])
    pred = np.zeros(len(df))
    for te, p in Parallel(n_jobs=NJ)(delayed(uno)(g) for g in grupos):
        pred[te] = p
    return pred


def cat(v):
    return np.select([v < 3, v < 6, v < 10, v < 20, v < 30], ["S0", "S1", "S2", "S3", "S4"], "S5")


def rec_prec(y, p, clase):
    yt, yp = cat(np.asarray(y)), cat(np.asarray(p))
    tp = int(((yt == clase) & (yp == clase)).sum())
    return dict(recall=tp / max(1, (yt == clase).sum()), precision=tp / max(1, (yp == clase).sum()),
                n_real=int((yt == clase).sum()), n_predichos=int((yp == clase).sum()))


def rangos(d):
    return {c: {"min": float(d[c].min()), "max": float(d[c].max()), "p05": float(d[c].quantile(.05)),
                "p95": float(d[c].quantile(.95)), "media": float(d[c].mean()), "desv_std": float(d[c].std())}
            for c in BASE}


# ------------------------------------------------------------------ datos
# Fuentes que se dejan fuera de la base, por su codigo, separadas por coma. Vacio = se usan todas las filas.
EXCLUIR = tuple(c.strip() for c in os.environ.get("GEOPREDICT_EXCLUIR_FUENTES", "").split(",") if c.strip())
df, feats, gi_med = cargar(RUTA_BASE, excluir=EXCLUIR)
y = df[TARGET].values
n_s0, n_s1 = int((y < 3).sum()), int(((y >= 3) & (y < 6)).sum())
print(f"Base: {len(df)} filas, {df[GRUPO].nunique()} grupos, S0={n_s0}, S1={n_s1}")

# ------------------------------------------------------------------ respaldo de los modelos anteriores
(MOD / "regionales").mkdir(parents=True, exist_ok=True)
(SW / "pyqt5" / "assets").mkdir(parents=True, exist_ok=True)
resp = SW / "modelos_respaldo"
if not resp.exists() and any(MOD.glob("*.pkl")):
    shutil.copytree(MOD, resp)
    print("Respaldo de los modelos anteriores en", resp)

M = {}
# 1) modelo principal
pred_gb = logo_par(df, feats, maker)
M["principal"] = dict(**metricas(y, pred_gb), IC95_R2=bootstrap_r2(df, pred_gb), n=len(df),
                      grupos=int(df[GRUPO].nunique()), S0=rec_prec(y, pred_gb, "S0"), S1=rec_prec(y, pred_gb, "S1"))
print("Principal LOGO:", {k: M["principal"][k] for k in ("R2", "RMSE", "MAE", "IC95_R2")})
np.save(OUT / "pred_logo_principal.npy", pred_gb)
final = maker(); final.fit(df[feats].values, y)
joblib.dump(final, MOD / "modelo_oficial_gb.pkl")

# referencias que inflan el R2 (solo para mostrar en pantalla)
kf = np.zeros(len(df))
for tr, te in KFold(5, shuffle=True, random_state=42).split(df):
    m = maker(); m.fit(df[feats].values[tr], y[tr]); kf[te] = m.predict(df[feats].values[te])
M["kfold_aleatorio_R2"] = float(metricas(y, kf)["R2"])
det = pd.DataFrame({"g": df[GRUPO], "y": y, "p": pred_gb}).groupby("g").apply(
    lambda s: np.sqrt(((s.y - s.p) ** 2).mean()) / max(s.y.mean(), 1e-6)).sort_values()
curva = []
for pct in (20, 30, 40, 50, 60):
    sel = set(det.index[:max(3, round(len(det) * pct / 100))])
    sub = df[df[GRUPO].isin(sel)].reset_index(drop=True)
    curva.append(dict(pct=pct, grupos=len(sel), filas=len(sub),
                      R2=float(metricas(sub[TARGET], logo_par(sub, feats, maker))["R2"])))
M["seleccion_circular"] = max(curva, key=lambda c: c["R2"]) | {"curva": curva}
print("K-Fold aleatorio:", M["kfold_aleatorio_R2"], "| circular:", M["seleccion_circular"]["R2"])

# 2) costo-sensible (alerta S1)
peso = lambda d: np.where(d[TARGET] < 6, PESO_S0S1, 1.0)  # noqa: E731
pred_cs = logo_par(df, feats, maker, peso=peso)
M["costosensible"] = dict(**metricas(y, pred_cs), S1=rec_prec(y, pred_cs, "S1"), S0=rec_prec(y, pred_cs, "S0"))
cs = maker(); cs.fit(df[feats].values, y, sample_weight=peso(df))
joblib.dump(cs, MOD / "modelo_costosensible_gb.pkl")

# 3) MLP (verificacion cruzada)
pred_mlp = logo_par(df, feats, mlp)
M["mlp"] = dict(**metricas(y, pred_mlp), S0=rec_prec(y, pred_mlp, "S0"), S1=rec_prec(y, pred_mlp, "S1"))
mm = mlp(); mm.fit(df[feats].values, y)
joblib.dump(mm, MOD / "modelo_mlp.pkl")
print("MLP LOGO:", {k: M["mlp"][k] for k in ("R2", "MAE")})

# 4) HBM (alerta S0): efectos fijos en z-score, pendiente aleatoria en finos por expediente
mu, sd = df[BASE].mean(), df[BASE].std()
dz = df.copy()
for c in BASE:
    dz[f"{c}_z"] = (dz[c] - mu[c]) / sd[c]
FZ = [f"{c}_z" for c in BASE]
FORM = f"{TARGET} ~ " + " + ".join(FZ)


def hbm_fold(g):
    te = (dz[GRUPO] == g).values
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = smf.mixedlm(FORM, dz[~te], groups=dz.loc[~te, GRUPO], re_formula="~Finos_pct_z").fit(method="lbfgs", reml=True)
    return te, r.predict(dz[te]).values   # prediccion poblacional (grupo nuevo)


pred_h = np.zeros(len(df))
for te, p in Parallel(n_jobs=NJ)(delayed(hbm_fold)(g) for g in dz[GRUPO].unique()):
    pred_h[te] = p
M["hbm"] = dict(**metricas(y, pred_h), S0=rec_prec(y, pred_h, "S0"), S1=rec_prec(y, pred_h, "S1"))
with warnings.catch_warnings(record=True) as wl:
    warnings.simplefilter("always")
    hbm = smf.mixedlm(FORM, dz, groups=dz[GRUPO], re_formula="~Finos_pct_z").fit(method="lbfgs", reml=True)
    adv = any("converg" in str(w.message).lower() or "singular" in str(w.message).lower() for w in wl)
joblib.dump(hbm, MOD / "modelo_hbm.pkl")

# 5) CBR al 100 %
d100 = pd.read_csv(RUTA_BASE, sep=";")
d100["CBR_95pct"] = pd.to_numeric(d100["CBR_100pct"], errors="coerce")   # cargar() usa CBR_95pct como objetivo
tmp = Path("resultados/produccion/_cbr100.csv"); d100.to_csv(tmp, sep=";", index=False)
df1, feats1, gi1 = cargar(tmp, excluir=EXCLUIR)
pred_100 = logo_par(df1, feats1, maker)
M["cbr100"] = dict(**metricas(df1[TARGET], pred_100), IC95_R2=bootstrap_r2(df1, pred_100), n=len(df1),
                   grupos=int(df1[GRUPO].nunique()))
m100 = maker(); m100.fit(df1[feats1].values, df1[TARGET].values)
joblib.dump({"modelo": m100, "features_orden_exacto": feats1}, MOD / "modelo_cbr100.pkl")
print("CBR100 LOGO:", {k: M["cbr100"][k] for k in ("R2", "MAE", "n", "grupos")})
json.dump({
    "target": "CBR_100pct", "dataset_entrenamiento": os.path.basename(RUTA_BASE), "n_filas_entrenamiento": len(df1),
    "n_grupos_logo_validacion": M["cbr100"]["grupos"], "r2_validacion_logocv": round(M["cbr100"]["R2"], 3),
    "r2_validacion_logocv_ic95": [round(v, 3) for v in M["cbr100"]["IC95_R2"]],
    "rmse_validacion_logocv": round(M["cbr100"]["RMSE"], 2), "mae_validacion_logocv": round(M["cbr100"]["MAE"], 2),
    "tipo_modelo": TIPO, "params_gb": PARAMS, "features_modelo_orden_exacto": feats1, "features_modelo_gb_orden_exacto": feats1, "gi_mediana_imputacion": gi1,
    "sucs_categorias_frecuentes_agrupadas": sorted(c[5:] for c in feats1 if c.startswith("sucs_")),
    "sucs_umbral_frecuencia_minima": 15, "region_categorias": sorted(c[7:] for c in feats1 if c.startswith("region_")),
    "advertencia": (f"Validacion menos robusta que el modelo oficial CBR_95pct ({M['cbr100']['grupos']} grupos LOGO "
                    f"frente a {M['principal']['grupos']}). Mostrar SIEMPRE junto a esta advertencia."),
    "fuente_analisis": "analysis/entrenar_produccion.py",
}, open(MOD / "metadata_cbr100.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 6) regionales (6 variables base, sin dummies, mismo tipo e hiperparametros)
# Solo se publica el alcance regional de Ayacucho; otros subconjuntos regionales se agregan aqui si se autoriza la base.
REG = {"ayacucho": ("Ayacucho", df.Region == "Ayacucho")}
M["regionales"] = {}
for clave, (nombre, mask) in REG.items():
    sub = df[mask].reset_index(drop=True)
    p = logo_par(sub, BASE, maker)
    met = dict(**metricas(sub[TARGET], p), IC95_R2=bootstrap_r2(sub, p), n=len(sub), grupos=int(sub[GRUPO].nunique()))
    M["regionales"][clave] = met
    mr = maker(); mr.fit(sub[BASE].values, sub[TARGET].values)
    joblib.dump(mr, MOD / "regionales" / f"modelo_{clave}.pkl")
    json.dump({"region": nombre, "metodologia": "Subconjunto regional, mismas 6 variables base y mismos "
               "hiperparametros del modelo nacional; LOGO por expediente + bootstrap por grupo.",
               "base_features": BASE, "dataset_origen": os.path.basename(RUTA_BASE), "advertencia": "Validacion con muestra regional menor que la nacional: usar con cautela adicional.", "n_filas": len(sub), "n_fuentes": int(sub.Fuente.nunique()), "n_grupos_logo": met["grupos"],
               "tipo_modelo": TIPO, "params_gb": PARAMS, "random_state": 42,
               "r2_validacion_logocv": met["R2"], "rmse_validacion_logocv": met["RMSE"],
               "mae_validacion_logocv": met["MAE"],
               "bootstrap_r2": {"p2.5": met["IC95_R2"][0], "p97.5": met["IC95_R2"][1]},
               "r2_nacional_referencia": round(M["principal"]["R2"], 3),
               "modelo_produccion_entrenado_sobre_100pct_de_la_region": True,
               "rangos_confianza_region": rangos(sub)},
              open(MOD / "regionales" / f"metadata_{clave}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"Regional {nombre}: R2={met['R2']:.3f} n={met['n']} grupos={met['grupos']}")

# ------------------------------------------------------------------ metadata nacional (mismas claves que lee el software)
meta = {
    "dataset_entrenamiento": os.path.basename(RUTA_BASE), "n_filas_entrenamiento": len(df), "n_fuentes": int(df.Fuente.nunique()),
    "n_grupos_logo": int(df[GRUPO].nunique()), "n_s0_entrenamiento": n_s0, "n_s1_entrenamiento": n_s1,
    "peso_s0s1_costo_sensible": PESO_S0S1, "random_state": 42, "tipo_modelo": TIPO, "params_gb_oficiales": PARAMS,
    "base_features": BASE, "features_modelo_gb_orden_exacto": feats, "gi_mediana_imputacion": float(gi_med),
    "sucs_categorias_frecuentes_agrupadas": sorted(c[5:] for c in feats if c.startswith("sucs_")),
    "sucs_umbral_frecuencia_minima": 15, "region_categorias": sorted(c[7:] for c in feats if c.startswith("region_")),
    "hbm_formula_efectos_fijos": FORM, "hbm_re_formula": "~Finos_pct_z", "hbm_group_col": GRUPO,
    "hbm_z_score_media": {c: float(mu[c]) for c in BASE}, "hbm_z_score_desv_std": {c: float(sd[c]) for c in BASE},
    "hbm_convergencia_con_advertencia": bool(adv),
    "rangos_confianza": rangos(df),   # nombre de campo conservado por compatibilidad: contiene los rangos de la base de entrenamiento
    "metricas_validacion": M,
    "es_demostracion_sintetica": "sintetico" in os.path.basename(RUTA_BASE).lower(),
    "optimizacion": gan,
}
json.dump(meta, open(MOD / "metadata_modelos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2,
          default=float)
json.dump(M, open(OUT / "metricas_produccion.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2,
          default=float)

# ------------------------------------------------------------------ grafico de paridad para la etapa 4
fig, ax = plt.subplots(figsize=(8, 8), dpi=150)
plt.rcParams["font.family"] = "Times New Roman"
ax.scatter(y, pred_gb, s=28, c="#6cb6c9", edgecolors="#1d3b45", linewidths=0.5, label="Predicción LOGO-CV")
lim = 100
ax.plot([0, lim], [0, lim], "k-", lw=1.6)
ax.plot([0, lim], [0, lim * 1.3], "k--", lw=0.8); ax.plot([0, lim], [0, lim * 0.7], "k--", lw=0.8)
ax.set_xlim(0, lim); ax.set_ylim(0, lim)
ax.set_xlabel("CBR, Medido (%)", fontsize=14, fontweight="bold"); ax.set_ylabel("CBR, Predicho (%)", fontsize=14, fontweight="bold")
nombre = {"RF": "Random Forest oficial (RandomForestRegressor)", "GB": "GB oficial (GradientBoostingRegressor)",
          "XGB": "XGBoost oficial (XGBRegressor)"}[TIPO]
ax.text(4, 96, f"{nombre}\nLOGO-CV, N = {len(df)}\nR² = {M['principal']['R2']:.4f}\nRMSE = {M['principal']['RMSE']:.4f} %\n"
        f"MAE = {M['principal']['MAE']:.4f} %", va="top", fontsize=12, fontweight="bold",
        bbox=dict(facecolor="white", edgecolor="black", lw=1.5))
ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.16), frameon=False, fontsize=12)
fig.tight_layout()
fig.savefig(SW / "pyqt5" / "assets" / "paridad_gb_oficial_logocv.png")
fig.savefig(OUT / "paridad_modelo.png")
print("Listo.")
