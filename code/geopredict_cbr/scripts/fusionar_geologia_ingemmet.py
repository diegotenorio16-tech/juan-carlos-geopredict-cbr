# -*- coding: utf-8 -*-
"""
fusionar_geologia_ingemmet.py -- Fusiona los cuadrangulos geologicos
1:50,000 de INGEMMET (descargados por el proyecto como zips sueltos en una carpeta local,
uno por hoja -- ej. "05k.zip", "07s.zip") en UNA sola capa de litologia
para todo el area cubierta, lista para usar por coordenada (lat/lon).

Cada zip de INGEMMET trae varias capas (fallas, drenaje, vias, etc.);
SOLO se usa SHP/geolXXx_p.shp (poligonos de litologia, columnas reales
verificadas: CODI, NAME, UNIDAD, DESCRIP, HOJA). CRS de origen: EPSG:32718
(UTM 18S) -- se reproyecta a EPSG:4326 para que coincida con el resto
del software (shapefile distrital, centros poblados).

Reejecutable: re-procesa TODOS los zips que haya en esa carpeta cada vez que se
corre (barato, son pocos MB por hoja) -- asi el proyecto solo tiene que avisar
"ya termine de descargar" y se vuelve a correr una vez mas, sin tener
que llevar registro manual de que hojas ya se fusionaron.
"""
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import geopandas as gpd
import pandas as pd

import os
RAIZ_DESCARGAS = Path(os.environ.get("INGEMMET_ZIPS_DIR", "."))
# Dos formatos de nombre vistos en las descargas del proyecto: "05k.zip" (sin
# separador, hojas 01-33) y "34-t.zip" (CON guion, hojas 34-37 -- sur del
# Peru). El guion NO aparece en los nombres internos de archivo dentro
# del zip (siguen siendo "geol34t_p.shp"), solo en el nombre del zip.
PATRON_HOJA = re.compile(r"^\d{2}-?[a-zñ]$", re.IGNORECASE)
OUT_DIR = Path(__file__).resolve().parent.parent / "data_gis" / "geologia_ingemmet_1_50000"
UNRAR_EXE = Path(os.environ.get("UNRAR_EXE", "UnRAR.exe"))


def _es_rar(ruta: Path) -> bool:
    """Algunas hojas de INGEMMET vienen como RAR con extension .zip
    (confirmado: cabecera real 'Rar!', no es corrupcion de descarga)."""
    with open(ruta, "rb") as f:
        return f.read(4) == b"Rar!"


def _extraer_geol(zp: Path, hoja: str, destino: Path) -> bool:
    """Extrae SOLO los miembros geol*_p.* (shp/dbf/shx/prj/cpg) del
    archivo (zip o rar) a `destino`. Devuelve False si el archivo
    parece corrupto/incompleto (nunca si solo no tiene la capa)."""
    if _es_rar(zp):
        if not UNRAR_EXE.exists():
            return False
        r = subprocess.run([str(UNRAR_EXE), "x", "-y", str(zp), str(destino) + "\\"],
                            capture_output=True, text=True)
        return r.returncode == 0
    hoja_interna = hoja.replace("-", "")  # "34-t" -> "34t", como esta dentro del zip
    try:
        with zipfile.ZipFile(zp) as z:
            miembros = [n for n in z.namelist()
                        if Path(n).stem.lower() == f"geol{hoja_interna}_p".lower()]
            if not miembros:
                miembros = [n for n in z.namelist()
                            if Path(n).stem.lower().startswith("geol")
                            and Path(n).stem.lower().endswith("_p")]
            if miembros:
                z.extractall(destino, members=miembros)
            return True
    except zipfile.BadZipFile:
        return False


def main():
    zips_hoja = [p for p in RAIZ_DESCARGAS.glob("*.zip") if PATRON_HOJA.match(p.stem)]
    if not zips_hoja:
        print("No se encontraron zips de hojas geologicas (patron 2digitos+letra) en la carpeta indicada (INGEMMET_ZIPS_DIR)")
        return

    print(f"Encontrados {len(zips_hoja)} zips de hojas: "
          f"{', '.join(sorted(p.stem for p in zips_hoja))}")

    partes = []
    hojas_sin_geol = []
    zips_corruptos = []
    # Se procesa UN zip a la vez y se borra su extraccion temporal antes
    # de pasar al siguiente -- cada zip de INGEMMET trae capas que no
    # usamos (fallas, drenaje, vias, MDB/MXD) y con 500+ hojas extraerlas
    # todas a la vez satura el disco (ya paso una vez). Solo se extraen
    # del zip los miembros de la capa geol*_p (shp/dbf/shx/prj/cpg), no
    # el zip completo.
    for zp in zips_hoja:
        hoja = zp.stem
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ok = _extraer_geol(zp, hoja, tmp_path)
            if not ok:
                # Descarga todavia en curso/incompleta, o es RAR y no se
                # encontro UnRAR.exe -- se omite en esta pasada, no es
                # fatal (se reintenta la proxima vez que se corra).
                zips_corruptos.append(hoja)
                continue

            candidatos = list(tmp_path.rglob("geol*_p.shp"))
            if not candidatos:
                hojas_sin_geol.append(hoja)
                continue
            gdf = gpd.read_file(candidatos[0])
            gdf["HOJA_ORIGEN"] = hoja
            # Cada hoja puede venir en una zona UTM distinta (17S/18S/19S
            # segun su longitud) -- se reproyecta ANTES de concatenar,
            # porque geopandas no permite mezclar geometrias de distinto
            # CRS en un mismo GeoDataFrame.
            gdf = gdf.to_crs("EPSG:4326")
            partes.append(gdf)
        # el "with tempfile.TemporaryDirectory()" ya borro la extraccion
        # de esta hoja al salir del bloque -- nunca se acumulan mas de
        # una hoja extraida en disco a la vez.

    if not partes:
        print("Ninguno de los zips tenia geolXXx_p.shp -- revisar estructura.")
        return

    fusion = pd.concat(partes, ignore_index=True)
    fusion = gpd.GeoDataFrame(fusion, geometry="geometry", crs="EPSG:4326")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ruta_out = OUT_DIR / "geologia_ingemmet_fusion.shp"
    fusion.to_file(ruta_out)

    print(f"\nFusion guardada: {ruta_out}")
    print(f"Total poligonos: {len(fusion)}  |  Hojas incluidas: {len(partes)}")
    if hojas_sin_geol:
        print(f"Hojas SIN capa geol*_p.shp (ignoradas): {', '.join(hojas_sin_geol)}")
    if zips_corruptos:
        print(f"Zips corruptos/incompletos (reintentar luego): {', '.join(zips_corruptos)}")
    print("\nUnidades litologicas distintas encontradas:", fusion["UNIDAD"].nunique())


if __name__ == "__main__":
    main()
