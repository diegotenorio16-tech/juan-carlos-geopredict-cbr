# -*- coding: utf-8 -*-
"""
mapa_distrital.py -- Mapa de ubicacion del proyecto (distrito resaltado
dentro de su departamento), usando el shapefile distrital oficial INEI
2025 CPV:
  Límite Distrital INEI 2025 (CPV)
Copiado a data_gis/distrital_inei_2025/ dentro del propio proyecto para
no depender de la ruta de descarga. Actualizado desde la version 2023
(misma estructura, mismas 1891 filas -- no agrega distritos nuevos, pero
es la version oficial mas reciente).

Verificado con geopandas: 1891 filas (total real de distritos del Peru),
CRS EPSG:4326, columnas UBIGEO/DEPARTAMEN/PROVINCIA/DISTRITO en
mayusculas sin tildes y con espacios sueltos (se normalizan aqui).
"""
from __future__ import annotations

import sys
from pathlib import Path
import unicodedata

import geopandas as gpd

MARINO = "#15223d"
COBRE = "#9c5a2e"
GRIS_CLARO = "#dde2ea"

# Empaquetado con PyInstaller: ver nota equivalente en main.py.
_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
RUTA_SHP = (_DIR.parent / "data_gis" / "distrital_inei_2025" /
            "Limite Distrital INEI 2025 CPV.shp")

# Centros poblados INEI con columna CATEGORIA (CIUDAD/OTROS/CASERIO/etc.) --
# descargado por el proyecto el  (geogpsperu, fuente INEI CPV2017).
# Se usa UNICAMENTE para ubicar el punto urbano real del distrito (ej.
# Plaza de Armas de Ayacucho) en vez del representative_point() del
# poligono distrital completo, que puede caer en zona rural si el
# distrito es grande -- verificado: el punto CATEGORIA="CIUDAD" de
# Ayacucho cae a ~0.2 km de la Plaza de Armas real.
RUTA_CENTROS_POBLADOS = (_DIR.parent / "data_gis" / "centros_poblados_2025" /
                          "Centros_Poblados_Categoria_INEI_geogpsperu_SuyoPomalia.shp")
_gdf_cp_cache = None

# Zonas UTM (WGS84, hemisferio sur) relevantes al area de estudio del
# proyecto -- Ayacucho/Huanuco caen en zona 18S, Piura en zona 17S.
ZONAS_UTM_WGS84_SUR = {
    "17S (Piura)": "EPSG:32717",
    "18S (Ayacucho / Huánuco / Lima)": "EPSG:32718",
    "19S": "EPSG:32719",
}


def utm_a_latlon(este: float, norte: float, zona: str) -> tuple[float, float]:
    """Convierte coordenadas UTM (Este, Norte) WGS84 hemisferio sur a
    (lat, lon) EPSG:4326, via pyproj. `zona` es una clave de
    ZONAS_UTM_WGS84_SUR."""
    import pyproj
    epsg_utm = ZONAS_UTM_WGS84_SUR[zona]
    transformador = pyproj.Transformer.from_crs(epsg_utm, "EPSG:4326", always_xy=True)
    lon, lat = transformador.transform(este, norte)
    return float(lat), float(lon)

_gdf_cache = None


def _normalizar(txt) -> str:
    if txt is None:
        return ""
    txt = str(txt).strip().upper()
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode("ascii")
    return " ".join(txt.split())


def _cargar():
    global _gdf_cache
    if _gdf_cache is None:
        gdf = gpd.read_file(RUTA_SHP)
        for c in ("DEPARTAMEN", "PROVINCIA", "DISTRITO"):
            gdf[f"_{c}_norm"] = gdf[c].apply(_normalizar)
        _gdf_cache = gdf
    return _gdf_cache


def buscar_distrito(departamento: str, provincia: str, distrito: str):
    """Devuelve (fila_geodataframe, encontrado: bool). Si no hay match
    exacto de los 3 campos, intenta solo por distrito+departamento, y si
    tampoco, devuelve encontrado=False (para que la interfaz avise que el
    nombre escrito no coincide con el shapefile -- posible error de
    tipeo, en vez de fallar en silencio)."""
    gdf = _cargar()
    d, p, di = _normalizar(departamento), _normalizar(provincia), _normalizar(distrito)

    m = gdf[(gdf["_DEPARTAMEN_norm"] == d) & (gdf["_PROVINCIA_norm"] == p) &
            (gdf["_DISTRITO_norm"] == di)]
    if len(m) == 1:
        return m.iloc[0], True

    m2 = gdf[(gdf["_DEPARTAMEN_norm"] == d) & (gdf["_DISTRITO_norm"] == di)]
    if len(m2) == 1:
        return m2.iloc[0], True

    # Coincidencia parcial: nombres oficiales largos (ej. "ANDRES AVELINO
    # CACERES DORREGARAY") a veces se escriben truncados por el usuario.
    # Solo se acepta si hay un UNICO distrito cuyo nombre comience con lo
    # escrito, dentro del mismo departamento -- si hay mas de uno, se
    # devuelve no encontrado en vez de adivinar cual.
    m3 = gdf[(gdf["_DEPARTAMEN_norm"] == d) & (gdf["_DISTRITO_norm"].str.startswith(di))]
    if len(m3) == 1:
        return m3.iloc[0], True

    return None, False


def _cargar_centros_poblados():
    global _gdf_cp_cache
    if _gdf_cp_cache is None:
        gdf = gpd.read_file(RUTA_CENTROS_POBLADOS)
        for c in ("DEPARTAMEN", "PROVINCIA", "DISTRITO"):
            gdf[f"_{c}_norm"] = gdf[c].apply(_normalizar)
        _gdf_cp_cache = gdf
    return _gdf_cp_cache


def centro_urbano_distrito(departamento: str, provincia: str, distrito: str):
    """Devuelve (lat, lon, nombre, poblacion) del punto CATEGORIA='CIUDAD'
    de ese distrito (centro poblado capital/urbano real, INEI CPV2017),
    o None si el distrito no tiene un centro poblado categorizado como
    CIUDAD (varios distritos rurales no lo tienen -- en ese caso el
    llamador debe usar centroide_distrito() como respaldo, nunca
    inventar una coordenada)."""
    gdf = _cargar_centros_poblados()
    d, p, di = _normalizar(departamento), _normalizar(provincia), _normalizar(distrito)
    m = gdf[(gdf["_DEPARTAMEN_norm"] == d) & (gdf["_PROVINCIA_norm"] == p) &
            (gdf["_DISTRITO_norm"] == di) & (gdf["CATEGORIA"] == "CIUDAD")]
    if len(m) != 1:
        return None
    fila = m.iloc[0]
    return (float(fila["LATITUD"]), float(fila["LONGITUD"]),
            fila["DESCRIPCIO"], fila.get("POBLACION"))


def centroide_distrito(departamento: str, provincia: str, distrito: str):
    """Devuelve (lat, lon, nombre_distrito) de un punto REAL garantizado
    DENTRO del poligono del distrito (shapefile INEI 2025), o None si no
    se encontro -- nunca una coordenada inventada/aproximada a mano.

    Se usa representative_point() en vez de centroid(): el centroide
    geometrico de un poligono concavo/irregular (como el distrito de
    Ayacucho) puede caer FUERA del area poblada real -- incluso fuera
    del propio poligono en casos extremos -- mientras que
    representative_point() siempre devuelve un punto garantizado dentro
    de la figura."""
    fila, encontrado = buscar_distrito(departamento, provincia, distrito)
    if not encontrado:
        return None
    c = fila.geometry.representative_point()
    return float(c.y), float(c.x), fila["DISTRITO"].strip()


def generar_figura_mapa(departamento: str, provincia: str, distrito: str):
    """Devuelve (matplotlib.figure.Figure, encontrado: bool). Si no se
    encuentra el distrito en el shapefile, devuelve una figura con un
    aviso de texto en vez de fallar o de inventar una ubicacion."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure

    gdf = _cargar()
    fila, encontrado = buscar_distrito(departamento, provincia, distrito)

    fig = Figure(figsize=(5.0, 4.2), dpi=150)
    ax = fig.add_subplot(111)
    ax.set_axis_off()

    if not encontrado:
        ax.text(0.5, 0.5,
                 "No se encontró este distrito en el shapefile INEI 2023.\n"
                 "Verifique el nombre (departamento/provincia/distrito)\n"
                 "ingresado en la Etapa 1 -- puede haber un error de tipeo.",
                 ha="center", va="center", fontsize=9, color="#6b1f12",
                 transform=ax.transAxes, wrap=True)
        fig.tight_layout()
        return fig, False

    dep_norm = fila["_DEPARTAMEN_norm"]
    contexto = gdf[gdf["_DEPARTAMEN_norm"] == dep_norm]
    contexto.plot(ax=ax, facecolor=GRIS_CLARO, edgecolor="white", linewidth=0.4)

    destacado = gpd.GeoDataFrame([fila], crs=gdf.crs)
    destacado.plot(ax=ax, facecolor=COBRE, edgecolor=MARINO, linewidth=1.3)

    minx, miny, maxx, maxy = destacado.total_bounds
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    ax.annotate(fila["DISTRITO"].strip(), xy=(cx, cy), xytext=(0, 14),
                textcoords="offset points", ha="center", fontsize=8.5,
                fontweight="bold", color=MARINO)

    ax.set_title(f"{fila['DISTRITO'].strip()} — {fila['PROVINCIA'].strip()}, "
                  f"{fila['DEPARTAMEN'].strip()}\n(shapefile distrital INEI 2023)",
                  fontsize=9, color=MARINO, fontweight="bold")
    fig.tight_layout()
    return fig, True
