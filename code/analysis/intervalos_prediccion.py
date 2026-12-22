# -*- coding: utf-8 -*-
"""Intervalos de prediccion por registro (no solo IC95% del R2 agregado),
via regresion cuantilica con Gradient Boosting (loss='quantile'; hiperparametros
PARAMS_OFICIALES de common.py, que NO son los del modelo puntual del software), bajo
el mismo esquema LOGO-CV sin fuga. La aplicacion de escritorio no muestra intervalos.

Brecha identificada en el gap-analysis contra la literatura (Diaz & Spagnoli
2024, Buildings, NGBoost para CBR sumergido, y 4 papers mas): reportar una
banda de confianza por CADA prediccion individual, no solo el IC95% del R2
global. No requiere datos nuevos ni libreria nueva (sklearn ya soporta
loss='quantile').

Se entrenan 3 modelos cuantilicos (q=0.025, 0.5, 0.975) con los MISMOS
hiperparametros PARAMS_OFICIALES de common.py, cambiando solo la loss.
Se evalua bajo LOGO-CV (cada expediente predicho por un modelo que nunca lo
vio) y se mide la COBERTURA EMPIRICA: que fraccion del CBR real cae dentro
del intervalo [q2.5, q97.5] predicho para esa fila. Una cobertura cercana a
95% confirma que el intervalo esta bien calibrado, no solo que existe.
"""
import json
import sys
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor

sys.path.insert(0, ".")
from common import cargar, PARAMS_OFICIALES, TARGET, GRUPO, metricas

df, feats, gi_med = cargar()
y = df[TARGET].values

def maker_q(q):
    p = dict(PARAMS_OFICIALES)
    return GradientBoostingRegressor(random_state=42, loss="quantile", alpha=q, **p)

def logo_q(q):
    pred = np.zeros(len(df))
    for g in df[GRUPO].unique():
        te = (df[GRUPO] == g).values
        m = maker_q(q)
        m.fit(df.loc[~te, feats].values, y[~te])
        pred[te] = m.predict(df.loc[te, feats].values)
    return pred

print("Entrenando q=0.025 (LOGO-CV)...")
pred_lo = logo_q(0.025)
print("Entrenando q=0.5 (mediana, LOGO-CV)...")
pred_med = logo_q(0.5)
print("Entrenando q=0.975 (LOGO-CV)...")
pred_hi = logo_q(0.975)

# correccion de cruces (quantile crossing): si q2.5 > q97.5 en alguna fila
# (raro pero posible con GB cuantilico), se ordenan
lo = np.minimum(pred_lo, pred_hi)
hi = np.maximum(pred_lo, pred_hi)

cobertura = np.mean((y >= lo) & (y <= hi))
ancho_medio = np.mean(hi - lo)
ancho_mediana = np.median(hi - lo)

m_mediana = metricas(y, pred_med)

print(f"\nCobertura empirica del intervalo [q2.5, q97.5]: {cobertura*100:.1f}%  (objetivo: 95%)")
print(f"Ancho medio del intervalo: {ancho_medio:.2f}  (mediana: {ancho_mediana:.2f})")
print(f"Metrica de la mediana (q=0.5) como punto central: {m_mediana}")

# cobertura por categoria MTC, para ver si el intervalo esta bien calibrado
# tambien en las categorias criticas (S0/S1), no solo en el agregado
bins = [0, 3, 6, 10, 20, 30, 1e9]
etiquetas = ["S0", "S1", "S2", "S3", "S4", "S5"]
cat = np.digitize(y, bins[1:-1])
cobertura_por_cat = {}
for i, et in enumerate(etiquetas):
    mask = cat == i
    n = mask.sum()
    if n > 0:
        cobertura_por_cat[et] = {"n": int(n), "cobertura": float(np.mean((y[mask] >= lo[mask]) & (y[mask] <= hi[mask])))}
print("\nCobertura por categoria MTC:")
for et, d in cobertura_por_cat.items():
    print(f"  {et}: n={d['n']:4d}  cobertura={d['cobertura']*100:.1f}%")

salida = {
    "n": int(len(df)),
    "cobertura_global_95": float(cobertura),
    "ancho_medio_intervalo": float(ancho_medio),
    "ancho_mediana_intervalo": float(ancho_mediana),
    "metricas_prediccion_puntual_mediana": m_mediana,
    "cobertura_por_categoria_mtc": cobertura_por_cat,
    "comparacion_oficial_GB_PSO": {"R2": None, "MAE": None, "nota": "requiere base completa"},
}
with open("resultados/15_intervalos_prediccion.json", "w", encoding="utf-8") as f:
    json.dump(salida, f, indent=1, ensure_ascii=False)

# guardar algunas filas de ejemplo (primeras 10) para mostrar en la tesis
ejemplo = df[["Fuente", "Calicata"]].copy() if "Calicata" in df.columns else df[["Fuente"]].copy()
ejemplo["CBR_real"] = y
ejemplo["pred_mediana"] = pred_med
ejemplo["intervalo_q2.5"] = lo
ejemplo["intervalo_q97.5"] = hi
ejemplo.to_csv("resultados/15_intervalos_ejemplo_filas.csv", index=False, encoding="utf-8-sig")
print("\nGuardado: resultados/15_intervalos_prediccion.json y 15_intervalos_ejemplo_filas.csv")
