# -*- coding: utf-8 -*-
"""
litologia.py -- Consulta de litologia por coordenada, a partir de la
fusion de cuadrangulos geologicos 1:50,000 de INGEMMET (456 hojas,
descargadas por el proyecto el  y fusionadas con
scripts/fusionar_geologia_ingemmet.py).

IMPORTANTE: esto es PURAMENTE INFORMATIVO.
El modelo de prediccion de CBR NUNCA fue entrenado con litologia -- solo
usa los 6 parametros de laboratorio + SUCS/Region/AASHTO. Mostrar la
litologia del punto ayuda al ingeniero a interpretar el resultado con
criterio de campo, pero no cambia ni un decimal de la prediccion.

En zonas de casco urbano denso, el propio mapa geologico de INGEMMET no
mapea el tipo de roca/suelo bajo la ciudad -- marca UNIDAD="Pueblo"
(DESCRIP="Ciudad / Pueblo"), porque esta cubierto por construccion. Eso
NO es litologia real, se filtra y se avisa explicitamente en vez de
mostrarlo como si fuera un dato geologico valido.
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd

# Empaquetado con PyInstaller: ver nota equivalente en main.py.
_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
RUTA_GEOLOGIA = (_DIR.parent / "data_gis" / "geologia_ingemmet_1_50000" /
                  "geologia_ingemmet_fusion.shp")

_gdf_geol_cache = None

# Color de referencia por ERA/PERIODO geologico, segun la Carta
# Cronoestratigrafica Internacional (ICS -- International Commission on
# Stratigraphy, estandar publico usado mundialmente, incluido por
# INGEMMET). Se infiere el periodo a partir del PREFIJO del simbolo
# (columna NAME del shapefile, ej. "Q-re" -> prefijo "Q" -> Cuaternario).
# ADVERTENCIA: esto da el color ESTANDAR INTERNACIONAL del periodo, NO
# necesariamente el color exacto que usa el mapa impreso de INGEMMET
# para esa hoja especifica (que puede variar por formacion dentro del
# mismo periodo, como se ve en la leyenda que compartio el proyecto) -- se
# avisa explicitamente en la UI, nunca se presenta como el color oficial
# exacto de INGEMMET sin esa aclaracion.
_COLOR_POR_PREFIJO = [
    # (prefijos que EMPIEZAN asi, color ICS, nombre del periodo/era)
    (("NQ", "QN"), "#FFF2B3", "Cuaternario/Neógeno (transición)"),
    (("Q",), "#F9F97F", "Cuaternario"),
    (("Nmp", "Nm", "Np", "NP", "N"), "#FFE619", "Neógeno"),
    (("PN", "PET", "PEc", "Pe", "Pp", "Po", "P"), "#FD9A52", "Paleógeno"),
    (("KsP", "KP", "Ks", "Kis", "Ki", "K"), "#8CCD57", "Cretácico"),
    (("JsKi", "TsJi", "Js", "Ji", "Jm", "J"), "#34B2C9", "Jurásico"),
    (("Ts", "T"), "#812B92", "Triásico"),
    (("Pp",), "#F04028", "Pérmico"),
    (("Cm", "Cp", "C"), "#67A599", "Carbonífero"),
    (("SD", "S"), "#B3E1B6", "Silúrico"),
    (("D",), "#CB8C37", "Devónico"),
]


# Correcciones MANUALES por simbolo exacto, digitalizadas a mano desde
# capturas de la leyenda OFICIAL impresa que el proyecto comparte (NO existe
# color/texto de leyenda en ninguna capa del shapefile de INGEMMET --
# solo vive en el .mxd de ArcMap, formato propietario no legible aqui).
# Se va completando incrementalmente a medida que el proyecto comparte mas
# capturas de leyenda -- los simbolos que no esten aqui usan el color
# generico por periodo (ICS) y la descripcion del shapefile, con el
# aviso correspondiente en la UI.
_OVERRIDE_MANUAL = {
    # Q-re: color gris (leyenda oficial compartida por el proyecto 
    # columna "UNIDADES LITOESTRATIGRAFICAS", fila "Deposito residual").
    # Texto oficial DISTINTO al DESCRIP del shapefile ("Materiales de pie
    # de monte.") -- se usa el texto oficial de la leyenda impresa aqui.
    "Q-re": {
        "color": "#BEBEBE",
        "descripcion_oficial": "Material detrítico por meteorización in-situ",
    },
}


def color_por_simbolo(simbolo: str | None) -> tuple[str, str]:
    """Devuelve (color_hex, nombre_periodo) segun el prefijo del simbolo
    litologico (ej. "Q-re" -> ("#F9F97F", "Cuaternario")). Si no coincide
    con ningun prefijo conocido, devuelve un gris neutro y "Periodo no
    identificado" -- nunca inventa un periodo al azar."""
    if not simbolo:
        return "#8b96ab", "Periodo no identificado"
    for prefijos, color, nombre in _COLOR_POR_PREFIJO:
        for pre in prefijos:
            if simbolo.startswith(pre):
                return color, nombre
    return "#8b96ab", "Periodo no identificado"


def _cargar():
    global _gdf_geol_cache
    if _gdf_geol_cache is None:
        _gdf_geol_cache = gpd.read_file(RUTA_GEOLOGIA)
    return _gdf_geol_cache


def litologia_en_punto(lat: float, lon: float) -> dict | None:
    """Devuelve {'simbolo': NAME, 'unidad': UNIDAD, 'descripcion':
    DESCRIP, 'hoja': HOJA_ORIGEN, 'color': hex, 'periodo': nombre,
    'es_area_urbana': bool} para el poligono geologico INGEMMET que
    contiene (lat, lon), o None si no hay cobertura en ese punto (fuera
    de las hojas descargadas).

    Cuando el punto cae en area urbana (UNIDAD='Pueblo' en la carta de
    INGEMMET), NO se descarta como "sin dato" -- se devuelve igual, con
    'es_area_urbana'=True, porque la litologia real SI existe debajo de
    la ciudad (la roca/suelo no desaparece), solo que INGEMMET no la
    mapeo ahi por convencion cartografica (simplifican el area urbana
    como 'Ciudad/Pueblo' en vez de dibujar el detalle geologico debajo).
    Se avisa esto explicitamente en vez de ocultarlo como un simple
    'sin dato', a criterio de diseno."""
    from shapely.geometry import Point
    gdf = _cargar()
    pt = Point(lon, lat)
    m = gdf[gdf.contains(pt)]
    if len(m) == 0:
        return None
    fila = m.iloc[0]
    unidad = fila.get("UNIDAD")
    es_area_urbana = unidad == "Pueblo"
    simbolo = fila.get("NAME")
    if es_area_urbana:
        return {
            "simbolo": "-", "unidad": "Ciudad / Pueblo",
            "descripcion": "Área urbana -- INGEMMET no mapea el detalle geológico bajo la "
                            "ciudad (convención cartográfica), no porque no exista litología "
                            "real debajo. Para el dato real, consulte un punto cercano fuera "
                            "del casco urbano denso.",
            "hoja": fila.get("HOJA_ORIGE"), "color": "#5b6472",
            "color_verificado": False, "periodo": "No aplica (área urbana)",
            "es_area_urbana": True,
        }
    color, periodo = color_por_simbolo(simbolo)
    descripcion = fila.get("DESCRIP") or "-"
    color_verificado = False
    override = _OVERRIDE_MANUAL.get(simbolo)
    if override:
        color = override["color"]
        descripcion = override["descripcion_oficial"]
        color_verificado = True
    return {
        "simbolo": simbolo or "(sin símbolo)",
        "unidad": unidad or "(sin nombre de unidad)",
        "descripcion": descripcion,
        "hoja": fila.get("HOJA_ORIGE"),
        "color": color,
        "color_verificado": color_verificado,
        "periodo": periodo,
        "es_area_urbana": False,
    }
