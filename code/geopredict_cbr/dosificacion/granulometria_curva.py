# -*- coding: utf-8 -*-
"""
granulometria_curva.py -- Curva granulometrica real (no representativa: se
construye directamente de los % que pasa por tamiz que el usuario ingresa
en cada _TablaCurva de la Etapa 8, que SI tiene todos los tamices).

D10/D15/D30/D50/D60/D85 y Cu/Cc replican EXACTAMENTE la metodologia de la
hoja de calculo de granulometria usada por el proyecto,
hoja "GRA", formulas de las columnas Y-AE
(interpolacion LINEAL entre el diametro de tamiz (mm) de dos tamices
consecutivos, usando el % que pasa de cada uno como variable de
interpolacion) -- NO es interpolacion log-lineal (que es mas comun en
libros de texto, pero no es lo que el proyecto programo y verifico en su hoja).

Cu = D60/D10, Cc = D30^2/(D10*D60) -- formulas estandar, verificadas
iguales a las celdas P16/S16 de su hoja ('=+T14/P14' y '=+R14*R14/(P14*T14)').
"""
from __future__ import annotations

import numpy as np

# Diametro de tamiz en mm, igual a los encabezados de las Tablas 402-01/
# 403-01 del EG-2013 (verificadas) para los tamices que coinciden; 1 1/2" y
# 3/4" no estan en esas tablas, se usan los valores metricos estandar
# redondeados de la norma ASTM E11 / AASHTO M92.
TAMIZ_MM = {
    "2\"": 50.0, "1 1/2\"": 37.5, "1\"": 25.0, "3/4\"": 19.0, "3/8\"": 9.5,
    "N4": 4.75, "N10": 2.0, "N40": 0.425, "N200": 0.075,
}

# Orden grueso -> fino, igual al de dosif.TAMICES (filas 14-34 de la hoja,
# de "3/4" hacia abajo en tamano, % que pasa creciente).
ORDEN_TAMICES = ["2\"", "1 1/2\"", "1\"", "3/4\"", "3/8\"", "N4", "N10", "N40", "N200"]


def _interpolar_diametro(pares_mm_pasa: list[tuple[float, float]], objetivo: float):
    """Replica la formula de la hoja: entre cada par consecutivo
    (mm_i, pasa_i) -> (mm_{i+1}, pasa_{i+1}), si pasa_i <= objetivo <=
    pasa_{i+1}, interpola linealmente el diametro. Devuelve None si el
    objetivo esta fuera del rango de la curva (igual que "no" en la hoja)."""
    for (mm0, p0), (mm1, p1) in zip(pares_mm_pasa, pares_mm_pasa[1:]):
        if p0 <= objetivo <= p1 and p1 != p0:
            return mm0 + (mm1 - mm0) * (objetivo - p0) / (p1 - p0)
    return None


def cu_cc_de_curva(pasa: dict) -> dict:
    """pasa: {tamiz: %que_pasa}, mismas claves que dosif.TAMICES.
    Devuelve D10/D15/D30/D50/D60/D85 (mm, o None si no interpolable) y
    Cu/Cc (None si D10 o algun dato necesario falta)."""
    pares = [(TAMIZ_MM[t], pasa[t]) for t in ORDEN_TAMICES if t in pasa]
    pares.sort(key=lambda par: -par[0])  # grueso -> fino (mm descendente)

    d = {}
    for nombre, objetivo in [("D10", 10), ("D15", 15), ("D30", 30),
                              ("D50", 50), ("D60", 60), ("D85", 85)]:
        d[nombre] = _interpolar_diametro(pares, objetivo)

    cu = d["D60"] / d["D10"] if d["D10"] and d["D60"] else None
    cc = (d["D30"] ** 2) / (d["D10"] * d["D60"]) if d["D10"] and d["D30"] and d["D60"] else None
    d["Cu"] = cu
    d["Cc"] = cc
    return d


# Mapeo fila (hoja "GRA") -> tamiz, verificado  contra la
# plantilla de Excel del proyecto (no incluida): MODELO_
# PREDICCION_CBR\1.ENSAYO  DE (GRANULOMETRIA) Y LIMITES DE CONSISTENCIA.xlsx
# (hojas "GRA" y "LIMITES"). Es un importador de ESA plantilla especifica,
# no un parser generico de cualquier Excel.
_FILA_TAMIZ_PLANTILLA = {
    "2\"": 16, "1 1/2\"": 17, "1\"": 18, "3/4\"": 19,
    "3/8\"": 21, "N4": 23, "N10": 25, "N40": 29, "N200": 34,
}


def importar_plantilla_excel(ruta) -> dict:
    """Lee un .xlsx con el mismo formato que la plantilla del proyecto
    (hojas 'GRA' columna G = % que pasa, 'LIMITES' celdas J13/J15 = LL/LP)
    y devuelve {"pasa": {tamiz: %}, "LL": float, "LP": float}. Lanza
    ValueError con un mensaje claro si el archivo no tiene esas hojas/
    celdas -- nunca inventa un valor faltante."""
    import openpyxl
    try:
        wb = openpyxl.load_workbook(ruta, data_only=True)
    except Exception as exc:
        raise ValueError(f"No se pudo abrir el Excel: {exc}")

    if "GRA" not in wb.sheetnames:
        raise ValueError(
            "El archivo no tiene una hoja 'GRA' -- se espera el mismo formato "
            "que la plantilla '1.ENSAYO DE (GRANULOMETRIA) Y LIMITES DE "
            "CONSISTENCIA.xlsx'.")
    ws_gra = wb["GRA"]
    pasa = {}
    for tamiz, fila in _FILA_TAMIZ_PLANTILLA.items():
        v = ws_gra.cell(row=fila, column=7).value  # columna G
        if v is None:
            raise ValueError(f"Falta el % que pasa del tamiz {tamiz} (celda G{fila}).")
        pasa[tamiz] = float(v)

    ll, lp = None, None
    if "LIMITES" in wb.sheetnames:
        ws_lim = wb["LIMITES"]
        v_ll, v_lp = ws_lim["J13"].value, ws_lim["J15"].value
        ll = float(v_ll) if v_ll is not None else None
        lp = float(v_lp) if v_lp is not None else None

    return {"pasa": pasa, "LL": ll, "LP": lp}


def generar_figura_curva(series: list[dict], huso: dict | None = None,
                          titulo_huso: str = ""):
    """series: lista de {"pasa": {tamiz:%}, "etiqueta": str, "color": str}.
    huso: dict tamiz -> (min,max) o None (igual formato que
    dosif.HUSO_SUBBASE_402_01["A"], etc.), ya verificado contra el EG-2013.
    Curva semi-log."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure

    fig = Figure(figsize=(7.5, 5.0), dpi=150)
    ax = fig.add_subplot(111)
    ax.set_xscale("log")

    if huso:
        xs_h, lo_h, hi_h = [], [], []
        for t in ORDEN_TAMICES:
            rango = huso.get(t)
            if rango is None:
                continue
            xs_h.append(TAMIZ_MM[t])
            lo_h.append(rango[0])
            hi_h.append(rango[1])
        if xs_h:
            orden = np.argsort(xs_h)
            xs_h = np.array(xs_h)[orden]
            lo_h = np.array(lo_h)[orden]
            hi_h = np.array(hi_h)[orden]
            ax.fill_between(xs_h, lo_h, hi_h, color="#e0b355", alpha=0.18,
                             label=f"Huso {titulo_huso}" if titulo_huso else "Huso")
            ax.plot(xs_h, lo_h, color="#e0b355", linewidth=1.0, linestyle="--")
            ax.plot(xs_h, hi_h, color="#e0b355", linewidth=1.0, linestyle="--")

    colores_defecto = ["#5b9dff", "#f85149", "#3fb950", "#e3b341"]
    for i, s in enumerate(series):
        xs = [TAMIZ_MM[t] for t in ORDEN_TAMICES if t in s["pasa"]]
        ys = [s["pasa"][t] for t in ORDEN_TAMICES if t in s["pasa"]]
        orden = np.argsort(xs)
        xs = np.array(xs)[orden]
        ys = np.array(ys)[orden]
        color = s.get("color", colores_defecto[i % len(colores_defecto)])
        ax.plot(xs, ys, marker="o", markersize=4, linewidth=1.8, color=color,
                 label=s.get("etiqueta", f"Material {i+1}"))

    ax.invert_xaxis()
    ax.set_xlabel("Abertura de malla (mm, escala log)", fontsize=9)
    ax.set_ylabel("Porcentaje que pasa (%)", fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_title("Curva Granulométrica", fontsize=10, fontweight="bold")
    ax.grid(True, which="both", linewidth=0.3, alpha=0.4)
    ax.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    return fig
