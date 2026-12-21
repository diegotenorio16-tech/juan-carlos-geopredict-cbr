# -*- coding: utf-8 -*-
"""
mapa_leaflet.py -- Mapa de ubicacion tipo web (Leaflet.js + OpenStreetMap/
CartoDB dark tiles), paleta e icono propios.

REQUIERE INTERNET: a diferencia de mapa_distrital.py (shapefile INEI,
100% offline), este mapa descarga los mosaicos (tiles) en vivo. Decision
confirmada por el proyecto  usar Leaflet aunque
dependa de conexion, en vez del mapa estatico anterior.

Las coordenadas (lat/lon) NO se inventan: se calculan como el centroide
del poligono real del distrito (mapa_distrital.buscar_distrito, shapefile
INEI 2023 ya verificado), nunca una ubicacion aproximada a mano.
"""
from __future__ import annotations

MARINO = "#080b14"
PANEL = "#111726"
BORDE = "#28324a"
DORADO = "#e0b355"

_TEMPLATE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
  html, body, #mapa {{ height:100%; margin:0; padding:0; background:{marino}; }}
  .leaflet-control-attribution {{ background:{panel} !important; color:#8b96ab !important; font-size:9px; }}
  .leaflet-control-attribution a {{ color:{dorado} !important; }}
  .leaflet-popup-content-wrapper {{ background:{panel}; color:#eef2f8; border:1px solid {dorado}; }}
  .leaflet-popup-tip {{ background:{panel}; }}
  .leaflet-control-zoom a {{ background:{panel} !important; color:{dorado} !important; border-color:{borde} !important; }}
  /* OpenStreetMap no tiene mosaicos oscuros gratuitos sin llave (CartoDB
     dark_all ahora exige API key) -- se invierte el tile estandar con CSS
     para lograr un aspecto oscuro, sin depender de ningun servicio de pago. */
  .leaflet-tile-pane {{ filter: invert(1) hue-rotate(180deg) brightness(0.92) contrast(0.88) saturate(0.7); }}
</style>
</head>
<body>
<div id="mapa"></div>
<script>
  var mapa = L.map('mapa', {{ zoomControl:true }}).setView([{lat}, {lon}], {zoom});
  L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19
  }}).addTo(mapa);

  var iconoDorado = L.divIcon({{
    className: '',
    html: '<div style="width:16px;height:16px;border-radius:50%;background:{dorado};border:2px solid #241a06;box-shadow:0 0 0 4px rgba(224,179,85,.25);"></div>',
    iconSize: [16,16], iconAnchor: [8,8]
  }});
  L.marker([{lat}, {lon}], {{icon: iconoDorado}}).addTo(mapa)
    .bindPopup("<b>{etiqueta}</b>").openPopup();
</script>
</body>
</html>
"""


def generar_html_mapa(lat: float, lon: float, etiqueta: str, zoom: int = 13) -> str:
    etiqueta_segura = etiqueta.replace('"', "'")
    return _TEMPLATE.format(
        lat=lat, lon=lon, zoom=zoom, etiqueta=etiqueta_segura,
        marino=MARINO, panel=PANEL, borde=BORDE, dorado=DORADO,
    )


def html_sin_internet_o_error(mensaje: str) -> str:
    return f"""<!doctype html><html><body style="background:{MARINO};
    color:#8b96ab; font-family:sans-serif; display:flex; align-items:center;
    justify-content:center; height:100%; margin:0; text-align:center; padding:20px;">
    <div>⚠️ {mensaje}</div></body></html>"""
