# -*- coding: utf-8 -*-
"""Ejemplo de entrada y salida SIN interfaz grafica (no necesita PyQt5).

Llama al mismo nucleo de calculo que la interfaz (app/cbr_core.py) con un suelo de ejemplo
tomado del CSV SINTETICO del repositorio. Requiere haber entrenado antes los modelos de
demostracion (ver README.md, paso 3); sin la carpeta modelos/ no corre.

Uso (desde la raiz del repositorio):
    py -3.11 -P code/geopredict_cbr/ejemplo_entrada_salida.py

Las predicciones salen de modelos entrenados con datos sinteticos: no tienen validez de ingenieria.
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "app"))
import cbr_core  # noqa: E402

if not (cbr_core.MODELOS_DIR / "metadata_modelos.json").exists():
    sys.exit("Falta la carpeta modelos/. Entrene los modelos de demostracion (README.md, paso 3).")

rec = cbr_core.cargar_recursos_nacionales()
meta = rec["metadata"]

# --- Entrada: fila SIN0002 del CSV sintetico (data/ejemplo_sintetico_cbr.csv) ---
valores = {"Grava_pct": 24.0, "Finos_pct": 51.3, "LL": 40.6, "IP": 7.6,
           "OCH_pct": 16.42, "MDS_gr_cm3": 1.749}
aashto, sucs, departamento, altitud, tipo = "A-4(3)", "CL", "Ayacucho", 2750.0, "Pavimento Flexible"

print("=== ENTRADA ===")
for k, v in valores.items():
    print(f"{cbr_core.ETIQUETAS[k]:<42} {v:g}")
print(f"AASHTO {aashto} | SUCS {sucs} | Departamento {departamento} | {altitud:g} msnm | {tipo}")

gi = cbr_core.extraer_gi(aashto)
region = cbr_core.region_desde_departamento(departamento, meta["region_categorias"])
X = cbr_core.construir_vector_nacional(valores, sucs, region, gi, meta)
cbr95 = float(rec["gb_oficial"].predict(X)[0])
cbr_mlp = float(rec["mlp"].predict(X)[0])

print("\n=== SALIDA ===")
print(f"Region usada por el modelo: {region} | GI = {gi:g}")
print(f"CBR al 95 % de la MDS (modelo principal): {cbr95:.2f} %")
print(f"Categoria MTC: {cbr_core.categoria_mtc(cbr95)}")
print(f"Verificacion cruzada (MLP): {cbr_mlp:.2f} %")
if rec["gb_cbr100"] is not None:
    X100 = cbr_core.construir_vector_nacional(valores, sucs, region, gi, rec["metadata_cbr100"])
    print(f"CBR al 100 % de la MDS (segundo modelo): {float(rec['gb_cbr100'].predict(X100)[0]):.2f} %")
avisos = cbr_core.chequear_extrapolacion(valores, meta["rangos_confianza"])
print("Avisos de extrapolacion:", avisos if avisos else "ninguno")
print("\nTexto de accion segun categoria:\n" + cbr_core.texto_accion_categoria(cbr95, tipo_proyecto=tipo))
print("\nTexto obligatorio de limitacion:\n" + cbr_core.TEXTO_LIMITACION_OBLIGATORIO)

# --- Aptitud de sub-base por requisitos (reglas de la norma; no usa el modelo) ---
print("\n=== APTITUD DE SUB-BASE (CBR al 100 % ingresado a mano, no predicho) ===")
casos = {
    "Material inventado A (cumple LL, IP y CBR)": dict(cbr=45.0, ip=3.5, ll=21.0),
    "Material inventado B (no cumple solo por IP)": dict(cbr=80.0, ip=9.0, ll=21.0),
}
for nombre, c in casos.items():
    print(f"\n{nombre}: CBR100 = {c['cbr']:g} %, LL = {c['ll']:g} %, IP = {c['ip']:g} %, 3500 msnm, flexible")
    for f in cbr_core.aptitud_capas_por_cbr(c["cbr"], "Pavimento Flexible", c["ip"], c["ll"], 3500.0,
                                            capa_objetivo="subbase"):
        marca = {True: "CUMPLE", False: "NO CUMPLE", None: "n.a."}[f["cumple"]]
        print(f"  [{marca}] {f['capa']}: {f['detalle']}")
