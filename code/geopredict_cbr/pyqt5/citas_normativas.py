# -*- coding: utf-8 -*-
"""
citas_normativas.py -- Citas MTC / ASTM / AASHTO de los 4 ensayos del
Predictor CBR (GeoPredict CBR).

Cada cita fue verificada  contra el PDF real del ensayo en
MANUALES GUIAS/*.pdf. Donde el
documento NO menciona una equivalencia ASTM/AASHTO, el campo queda en
None y la interfaz lo muestra como "no citado en el documento MTC" en vez
de inventar la equivalencia (aunque sea de conocimiento general en
geotecnia, p.ej. NTP 339.129 = ASTM D4318 para limite liquido, el PDF
oficial revisado no lo dice explicitamente).
"""
from __future__ import annotations

import sys
from pathlib import Path

# Empaquetado con PyInstaller: ver nota equivalente en main.py.
_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
_MANUALES_DIR = _DIR.parent / "data_manuales"

CITAS = {
    "granulometria": {
        "titulo": "Análisis Granulométrico de Suelos por Tamizado",
        "mtc": "MTC E 107 - 2000",
        "astm": "ASTM D 422",
        "aashto": "AASHTO T 88",
        "fuente": "MANUALES GUIAS/ANALISIS GRANULOMETRICO.pdf, pág. 1: "
                  "\"Este Modo Operativo está basado en las Normas ASTM D 422 "
                  "y AASHTO T 88\".",
        "pdf": _MANUALES_DIR / "ANALISIS GRANULOMETRICO.pdf",
    },
    "atterberg": {
        "titulo": "Determinación del Límite Líquido / Índice de Plasticidad de los Suelos",
        "mtc": "MTC E 110 / E 111",
        "astm": "ASTM D 4318",
        "aashto": "AASHTO T 89 (LL) / T 90 (IP)",
        "fuente": "El documento individual MTC E 110 (LIMITE LIQUIDO.pdf) solo cita "
                  "\"NTP 339.129\", sin ASTM/AASHTO. La equivalencia ASTM D 4318 / "
                  "AASHTO T 89-T 90 se verificó en una fuente oficial DISTINTA: "
                  "EG-2013, Tabla 402-02 \"Subbase Granular, Requerimientos de "
                  "Ensayos Especiales\" (pág. 368), que lista Límite Líquido = MTC "
                  "E 110/ASTM D 4318/AASHTO T 89, e Índice de Plasticidad = MTC "
                  "E 111/ASTM D 4318/AASHTO T 90.",
        "pdf": _MANUALES_DIR / "LIMITE LIQUIDO.pdf",
    },
    "proctor": {
        "titulo": "Compactación de Suelos en Laboratorio con Energía "
                  "Modificada (Proctor Modificado)",
        "mtc": "MTC E 115",
        "astm": "ASTM D 1557",
        "aashto": "AASHTO T 180",
        "fuente": "ASTM D 1557 verificado en MANUALES GUIAS/COMPACTACION "
                  "PROCTOR.pdf, pág. 3, §3.0. La equivalencia AASHTO T 180 se "
                  "verificó en una fuente oficial DISTINTA: EG-2013, Tabla "
                  "403-05 \"Ensayos y Frecuencias\" (pág. 373), fila "
                  "\"Densidad y Humedad: MTC E 115 / ASTM D 1557 / AASHTO T 180\".",
        "pdf": _MANUALES_DIR / "COMPACTACION PROCTOR.pdf",
    },
    "cbr": {
        "titulo": "CBR de Suelos (Laboratorio)",
        "mtc": "MTC E 132",
        "astm": "ASTM D 1883",
        "aashto": "AASHTO T 193",
        "fuente": "ASTM D 1883 verificado en MANUAL DE ENSAYO DE MATERIALES.pdf, "
                  "pág. 248, §3.1. La equivalencia AASHTO T 193 se verificó en una "
                  "fuente oficial DISTINTA: EG-2013, Tabla 402-02 (pág. 368), fila "
                  "\"CBR (1): MTC E 132 / ASTM D 1883 / AASHTO T 193\".",
        "pdf": _MANUALES_DIR / "ENSAYO DE CBR DE LABORATORIO.pdf",
    },
}


def texto_cita_corta(clave: str) -> str:
    c = CITAS[clave]
    partes = [c["mtc"]]
    if c["astm"]:
        partes.append(c["astm"])
    if c["aashto"]:
        partes.append(c["aashto"])
    return " / ".join(partes)


def ruta_pdf(clave: str) -> Path | None:
    ruta = CITAS[clave]["pdf"]
    return ruta if ruta.exists() else None


def texto_cita_html(clave: str) -> str:
    c = CITAS[clave]
    astm = c["astm"] or "no citado en el documento MTC revisado"
    aashto = c["aashto"] or "no citado en el documento MTC revisado"
    return f"""
<h3 style="color:#e0b355;">{c['titulo']}</h3>
<p style="color:#eef2f8;"><b>{c['mtc']} &nbsp;/&nbsp; ASTM: {astm} &nbsp;/&nbsp; AASHTO: {aashto}</b></p>
<p style="font-size:9pt; color:#8b96ab;">{c['fuente']}</p>
"""
