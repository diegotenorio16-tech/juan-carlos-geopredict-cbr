# -*- coding: utf-8 -*-
"""Baseline de regresion lineal multiple (MLR) sobre el dataset, bajo el
mismo esquema LOGO-CV y las mismas variables que el modelo oficial (GB+PSO),
para responder honestamente "contra que compararon, ademas de contra si
mismos".

Usa exactamente cargar()/logo()/metricas() de common.py: mismas 6
variables base + GI + dummies SUCS/Region, mismo LOGO-CV por GrupoLOGO, sin
fuga. Se corre ademas una variante "solo 6 variables base" (sin GI/SUCS/
Region) para ver si el salto del modelo ML viene de la no-linealidad o de las
variables categoricas adicionales.
"""
import json
import numpy as np
from sklearn.linear_model import LinearRegression

from common import cargar, logo, metricas, bootstrap_r2, BASE, TARGET

df, feats, gi_med = cargar()
print(f"n={len(df)}  grupos={df['GrupoLOGO'].nunique()}  features={len(feats)}")

# 1) MLR con las mismas features que el modelo oficial (BASE+GI+SUCS+Region)
pred_full = logo(df, feats, lambda: LinearRegression())
m_full = metricas(df[TARGET].values, pred_full)
ic_full = bootstrap_r2(df, pred_full, n=1000, seed=0)
print("MLR (todas las features del modelo oficial):", m_full, "IC95:", ic_full)

# 2) MLR solo con las 6 variables de laboratorio (sin GI/SUCS/Region)
pred_base = logo(df, BASE, lambda: LinearRegression())
m_base = metricas(df[TARGET].values, pred_base)
ic_base = bootstrap_r2(df, pred_base, n=1000, seed=0)
print("MLR (solo 6 variables base):", m_base, "IC95:", ic_base)

# 3) Coeficientes de la MLR (solo 6 variables base) ajustada con TODOS los
#    datos, para poder reportar la ecuacion igual que hacen los papers
#    regionales (Etiopia/Nepal/India) citados en la comparacion secundaria.
reg_full_data = LinearRegression().fit(df[BASE].values, df[TARGET].values)
coefs = dict(zip(BASE, reg_full_data.coef_.tolist()))
intercepto = float(reg_full_data.intercept_)

salida = {
    "n": int(len(df)),
    "grupos": int(df["GrupoLOGO"].nunique()),
    "oficial_GB_PSO_LOGO": {"R2": None, "MAE": None, "RMSE": None, "nota": "requiere base completa"},
    "mlr_todas_features_LOGO": {**m_full, "IC95_R2": ic_full, "n_features": len(feats)},
    "mlr_solo_6_base_LOGO": {**m_base, "IC95_R2": ic_base, "n_features": len(BASE)},
    "ecuacion_mlr_6_base_ajustada_con_todos_los_datos": {
        "intercepto": intercepto,
        "coeficientes": coefs,
        "nota": "Ajustada con el 100% de los datos (no LOGO) solo para reportar la ecuacion; "
                "el R2/MAE comparativo valido es el de mlr_solo_6_base_LOGO, no este ajuste.",
    },
}
with open("resultados/12_regresion_lineal_baseline.json", "w", encoding="utf-8") as f:
    json.dump(salida, f, indent=1, ensure_ascii=False)
print("\nGuardado: resultados/12_regresion_lineal_baseline.json")
