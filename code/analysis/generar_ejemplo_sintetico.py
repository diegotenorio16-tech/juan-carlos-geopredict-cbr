# -*- coding: utf-8 -*-
"""Genera data/ejemplo_sintetico_cbr.csv.

EJEMPLO SINTETICO, NO CORRESPONDE A NINGUN EXPEDIENTE NI ENSAYO REAL.
Los valores se simulan con relaciones empiricas sencillas mas ruido aleatorio
(semilla fija) solo para que el software arranque y pueda probarse.
No sirve para investigar ni para disenar: no reproduce ninguna cifra del articulo.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEMILLA = 2026
N_GRUPOS = 24
SALIDA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "data" / "ejemplo_sintetico_cbr.csv"


def sucs_y_aashto(grava, finos, ll, ip):
    if finos < 12:
        return ("GW" if ip < 4 else "GP"), "A-1-a(0)"
    if finos < 50:
        base = "GC" if grava > (100 - finos) / 2 else "SC"
        if ip < 7:
            base = base[0] + "M"
        gi = max(0, int(round((finos - 15) * 0.2 + (ll - 40) * 0.01 * (finos - 15))))
        return base, ("A-2-4(0)" if ll < 40 and ip < 10 else "A-2-6(%d)" % min(gi, 4))
    gi = int(round(0.2 * (finos - 35) + 0.005 * (finos - 15) * (ll - 40) + 0.01 * (finos - 15) * (ip - 10)))
    gi = max(gi, 0)
    if ll < 50:
        return ("CL" if ip >= 7 else "ML"), ("A-6(%d)" % gi if ip >= 11 else "A-4(%d)" % gi)
    return ("CH" if ip >= 20 else "MH"), ("A-7-6(%d)" % gi if ip >= 20 else "A-7-5(%d)" % gi)


def main():
    rng = np.random.default_rng(SEMILLA)
    regiones = ["Ayacucho", "Junin", "Apurimac", "Otro"]
    filas, k = [], 0
    for g in range(1, N_GRUPOS + 1):
        reg = regiones[(g - 1) % 4]
        sesgo_g = rng.normal(0, 3.0)            # efecto de "proyecto" simulado
        n_g = int(rng.integers(8, 15))
        for _ in range(n_g):
            k += 1
            finos = float(np.clip(rng.normal(40, 22), 3, 95))
            grava = float(np.clip(rng.normal(25, 15), 0, 95 - 0.0))
            grava = min(grava, 100 - finos)
            ll = float(np.clip(18 + 0.45 * finos + rng.normal(0, 6), 15, 80))
            ip = float(np.clip(0.28 * (ll - 15) + rng.normal(0, 3), 0, 45))
            if finos < 12:
                ll, ip = 0.0, 0.0
            mds = float(np.clip(2.25 - 0.006 * finos - 0.004 * ll + rng.normal(0, 0.05), 1.35, 2.30))
            och = float(np.clip(6 + 0.12 * finos + 0.12 * ll + rng.normal(0, 1.5), 5, 40))
            cbr95 = 38 - 0.28 * finos - 0.35 * ip - 0.12 * ll + 22 * (mds - 1.8) + 0.08 * grava + sesgo_g + rng.normal(0, 3.0)
            cbr95 = float(np.clip(cbr95, 1.0, 80.0))
            cbr100 = float(np.clip(cbr95 * rng.uniform(1.25, 1.6), cbr95, 110.0))
            sucs, aashto = sucs_y_aashto(grava, finos, ll, ip)
            if rng.random() < 0.15:
                sucs, aashto = "", ""           # faltantes simulados
            filas.append(dict(id_ensayo="SIN%04d" % k, Fuente="SINTETICO", GrupoLOGO="SIM%02d" % g, Region=reg,
                              Grava_pct=round(grava, 1), Arena_pct=round(max(0.0, 100 - grava - finos), 1),
                              Finos_pct=round(finos, 1), LL=round(ll, 1), LP=round(ll - ip, 1), IP=round(ip, 1),
                              AASHTO=aashto, SUCS=sucs, OCH_pct=round(och, 2), MDS_gr_cm3=round(mds, 3),
                              CBR_95pct=round(cbr95, 1), CBR_100pct=round(cbr100, 1)))
    df = pd.DataFrame(filas)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA, sep=";", index=False, encoding="utf-8")
    print(f"Ejemplo sintetico: {len(df)} filas, {df.GrupoLOGO.nunique()} grupos -> {SALIDA}")


if __name__ == "__main__":
    main()
