# -*- coding: utf-8 -*-
"""
curva_proctor.py -- Curva de compactacion Proctor REPRESENTATIVA.

IMPORTANTE (honestidad metodologica, confirmada por el proyecto
): el dataset de entrenamiento
solo registra el PUNTO OPTIMO de cada ensayo Proctor (OCH_pct, MDS_gr_cm3),
no la serie completa de pares (humedad, densidad seca) de los 3-5 puntos
que realmente se ensayan en laboratorio (ver MANUAL DE ENSAYO DE
MATERIALES.pdf, procedimiento 6.3: "se compacta un numero suficiente de
especimenes con variacion en su contenido de agua"). Por lo tanto esta
curva NO es la curva medida en laboratorio de la muestra: es una
parabola de forma tipica, ANCLADA en el punto real (OCH, MDS) de la
muestra, cuyo ancho se aproxima segun el contenido de finos (los suelos
finos/plasticos tienen curvas Proctor mas angostas/picudas; los suelos
granulares, curvas mas anchas/planas -- comportamiento documentado en la
literatura geotecnica, no inventado para esta muestra especifica). Se
etiqueta siempre como "representativa" en la interfaz, nunca como dato
medido.
"""
from __future__ import annotations

import numpy as np

try:
    from matplotlib.figure import Figure
except ImportError:  # pragma: no cover
    Figure = None

MARINO = "#15223d"
COBRE = "#9c5a2e"
GRIS = "#5b6472"


def _semiancho_representativo(finos_pct: float | None) -> float:
    """Semiancho (en % de humedad) al cual la curva cae a ~95% de la MDS.
    Interpolacion lineal simple entre un suelo granular limpio (6.0%) y uno
    fino muy plastico (3.0%), acotada por los extremos reales 0-100% finos.
    Es una aproximacion cualitativa de literatura, no un ajuste estadistico
    sobre datos de esta muestra."""
    if finos_pct is None:
        return 4.5
    f = max(0.0, min(100.0, float(finos_pct)))
    return 6.0 - (6.0 - 3.0) * (f / 100.0)


def generar_figura_proctor(och_pct: float, mds_gr_cm3: float,
                            finos_pct: float | None = None):
    """Devuelve una matplotlib.figure.Figure con la curva de compactacion
    Proctor representativa anclada en (och_pct, mds_gr_cm3)."""
    if Figure is None:
        raise ImportError("matplotlib no esta instalado en este entorno.")

    semiancho = _semiancho_representativo(finos_pct)
    k = (0.05 * mds_gr_cm3) / (semiancho ** 2)  # cae ~5% de MDS en +-semiancho

    w = np.linspace(max(0.5, och_pct - 1.8 * semiancho),
                     och_pct + 1.8 * semiancho, 200)
    gamma_d = mds_gr_cm3 - k * (w - och_pct) ** 2
    gamma_d = np.clip(gamma_d, 0, None)

    fig = Figure(figsize=(5.0, 3.4), dpi=150)
    ax = fig.add_subplot(111)
    ax.plot(w, gamma_d, color=MARINO, linewidth=2.2,
            label="Curva representativa (forma típica, no medida punto a punto)")
    ax.plot([och_pct], [mds_gr_cm3], marker="o", markersize=7,
            markerfacecolor=COBRE, markeredgecolor=COBRE, linestyle="none",
            label=f"Óptimo real de la muestra: OCH={och_pct:.1f}% · MDS={mds_gr_cm3:.3f} g/cm³")
    ax.axvline(och_pct, color=COBRE, linewidth=0.8, linestyle="--", alpha=0.6)
    ax.axhline(mds_gr_cm3, color=COBRE, linewidth=0.8, linestyle="--", alpha=0.6)

    ax.set_xlabel("Contenido de humedad, w (%)", fontsize=8.5)
    ax.set_ylabel("Densidad seca, γd (g/cm³)", fontsize=8.5)
    ax.set_title("Curva de compactación Proctor — REPRESENTATIVA\n"
                  "(anclada en el óptimo medido; forma ilustrativa, no datos de laboratorio)",
                  fontsize=8.0, color=GRIS, fontstyle="italic")
    ax.tick_params(labelsize=7.5)
    ax.grid(True, linewidth=0.4, alpha=0.4)
    ax.legend(fontsize=6.6, loc="lower center", frameon=False)
    fig.tight_layout()
    return fig
