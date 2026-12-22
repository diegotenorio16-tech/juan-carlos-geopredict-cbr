# -*- coding: utf-8 -*-
"""
reporte_pyqt5.py -- Generacion del reporte PDF (via reportlab) para el
GeoPredict CBR (PyQt5).

Orden del reporte (reescrito  a criterio de diseno, siguiendo la
secuencia real de trabajo de un ingeniero de suelos): primero los datos de
diseño que se le dan al modelo (IMDA, tipo de vía, tipo de proyecto),
despues cuantas calicatas y cuantos ensayos de CBR corresponden ANTES de
ver el resultado (porque ese numero no depende del CBR, depende del IMDA),
luego el resultado de CBR ya conectado con esos ensayos, despues la
aptitud de capas y gradacion (que si dependen del CBR), los criterios
normativos complementarios, las limitaciones y, al final, las referencias
en formato APA 7a edicion. Sin fondos de color (tablas con encabezado
solido como unico acento, igual que un informe tecnico impreso) y con
texto justificado -- a criterio de diseno, que un PDF con cajas de
colores "se nota que lo escribio una IA".
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# Empaquetado con PyInstaller: ver nota equivalente en main.py.
_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
ASSETS_DIR = _DIR / "assets"

# La fuente por defecto de reportlab (Helvetica) NO tiene glifos para
# emojis ni para super/subindices Unicode fuera del basico -- se
# dibujan como cuadros negros pegados al texto vecino, que a simple
# vista parecen texto superpuesto (bug reportado por el proyecto 
# confirmado leyendo el PDF renderizado pagina por pagina). Los textos
# en cbr_core.py SI necesitan esos caracteres para la UI de Qt (que
# si los renderiza bien), asi que la limpieza se hace solo aqui, al
# construir el PDF, sin tocar las cadenas de origen compartidas.
_REEMPLAZOS_PDF = {
    "⚠️ ": "",
    "⚠️": "",
    "⁶": "6",
    "₉₅": "95",
    "✅ ": "",
    "🪨 ": "",
    "📏 ": "",
    "💧 ": "",
    "ℹ️ ": "",
    "👉 ": "",
}



def _nombre_modelo():
    """Nombre del modelo principal cargado (Random Forest por defecto); main.py ya puso app/ en sys.path."""
    try:
        import cbr_core as _c
        return _c.nombre_modelo_principal()
    except Exception:
        return "modelo principal"


def _nd(valor, spec):
    """Formato de metrica; 'n.d.' si el modelo cargado no trae metricas de validacion."""
    return "n.d." if valor is None else format(valor, spec)


def _es_demostracion():
    """True si el modelo cargado es el entrenado con el ejemplo sintetico (metricas solo de demostracion)."""
    try:
        import cbr_core as _c
        return bool(_c.ES_DEMOSTRACION)
    except Exception:
        return False


def _nota_metricas():
    """Texto que rotula el origen de las metricas de la Seccion 4."""
    try:
        import cbr_core as _c
    except Exception:
        return None
    if _c.ES_DEMOSTRACION:
        return ("<b>DEMOSTRACIÓN:</b> las métricas de esta tabla (MAE y R²) corresponden a un modelo "
                "entrenado con el ejemplo sintético del repositorio. No representan el desempeño "
                "del modelo del artículo ni sirven para decidir en un proyecto real.")
    if _c.N_NACIONAL_GB is not None:
        return (f"Métricas de validación por expediente (LOGO-CV) del modelo cargado "
                f"({_c.nombre_modelo_principal()}, N = {_c.N_NACIONAL_GB} ensayos): "
                f"R² = {_c.fmt(_c.R2_NACIONAL_GB)}, MAE = {_c.fmt(_c.MAE_NACIONAL_GB, '.2f')} puntos.")
    return None


def _limpiar_para_pdf(texto: str) -> str:
    for viejo, nuevo in _REEMPLAZOS_PDF.items():
        texto = texto.replace(viejo, nuevo)
    return texto


# Paleta: azul marino como unico acento (encabezados de tabla y titulos).
# Ya NO se usan fondos de color para resaltar filas/celdas (amarillo,
# verde, rojo) -- esas cajas de color eran precisamente lo que delataba
# un documento "hecho por IA" en vez de un informe tecnico tradicional.
MARINO = colors.HexColor("#15223d")
GRIS = colors.HexColor("#5b6472")
NEGRO = colors.HexColor("#111111")
GRIS_LINEA = colors.HexColor("#b9bfc9")


def _estilos():
    base = getSampleStyleSheet()
    estilos = {
        "titulo": ParagraphStyle("titulo", parent=base["Title"], textColor=MARINO,
                                  fontSize=18, spaceAfter=4),
        "subtitulo": ParagraphStyle("subtitulo", parent=base["Normal"], textColor=GRIS,
                                     fontSize=9, spaceAfter=10),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], textColor=MARINO,
                              fontSize=12, spaceBefore=12, spaceAfter=6),
        "normal": ParagraphStyle("normal", parent=base["Normal"], fontSize=9.5,
                                  leading=13.5, alignment=TA_JUSTIFY),
        "normal_b": ParagraphStyle("normal_b", parent=base["Normal"], fontSize=9.5,
                                    leading=13.5, alignment=TA_JUSTIFY,
                                    fontName="Helvetica-Bold"),
        "tabla": ParagraphStyle("tabla", parent=base["Normal"], fontSize=9.2,
                                 leading=12.5, textColor=NEGRO),
        "tabla_header": ParagraphStyle("tabla_header", parent=base["Normal"], fontSize=9.2,
                                        leading=12.5, textColor=colors.white,
                                        fontName="Helvetica-Bold"),
        "aviso": ParagraphStyle("aviso", parent=base["Normal"], fontSize=8.8,
                                 leading=12.5, alignment=TA_JUSTIFY, spaceAfter=4),
        "footer": ParagraphStyle("footer", parent=base["Normal"], fontSize=7.5,
                                  textColor=GRIS, alignment=TA_JUSTIFY),
        "ref": ParagraphStyle("ref", parent=base["Normal"], fontSize=8.5,
                               leading=12, leftIndent=0.9 * cm,
                               firstLineIndent=-0.9 * cm, spaceAfter=6),
    }
    return estilos


def _encabezado_pie_pagina(canvas, doc):
    """Encabezado (titulo abreviado + numero de pagina) y pie de pagina
    minimo -- da trazabilidad a impresiones sueltas en campo."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(GRIS)
    y_header = A4[1] - 1.1 * cm
    canvas.drawString(1.8 * cm, y_header, "GEOPREDICT CBR. FICHA TÉCNICA")
    canvas.drawRightString(A4[0] - 1.8 * cm, y_header, str(doc.page))
    canvas.setFont("Helvetica-Oblique", 7.5)
    canvas.drawCentredString(A4[0] / 2, 1.0 * cm,
                              "GeoPredict CBR. Software de los autores (GECOTRAN, licencia MIT)")
    canvas.restoreState()


def _filas_tabla(filas_raw, est, encabezados=1):
    """Envuelve cada celda en un Paragraph para que el texto haga
    word-wrap, usando SIEMPRE estilo blanco en negrita para las filas de
    encabezado y estilo normal (negro) para el resto -- si se usara el
    mismo estilo para todo, el TableStyle con TEXTCOLOR blanco del
    encabezado quedaria anulado por el color del Paragraph (bug real:
    encabezado negro sobre fondo azul marino, ilegible, reportado por
    el proyecto )."""
    filas = []
    for i, fila in enumerate(filas_raw):
        estilo_fila = est["tabla_header"] if i < encabezados else est["tabla"]
        filas.append([Paragraph(str(c), estilo_fila) for c in fila])
    return filas


def _estilo_tabla_base(encabezados=1, fontsize=8.3):
    return [
        ("FONTSIZE", (0, 0), (-1, -1), fontsize),
        ("BACKGROUND", (0, 0), (-1, encabezados - 1), MARINO),
        ("TEXTCOLOR", (0, 0), (-1, encabezados - 1), colors.white),
        ("FONTNAME", (0, 0), (-1, encabezados - 1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.4, GRIS_LINEA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]


def generar_pdf(ruta: str, contexto: dict, logo_path: str | None = None) -> None:
    """contexto: dict con claves proyecto, suelo, sucs, aashto, alcance,
    prediccion (dict con mlp/gb/costosensible/hbm/categoria/restriccion),
    avisos_extrapolacion (list[str]), limitacion_texto (str)."""
    est = _estilos()
    doc = SimpleDocTemplate(ruta, pagesize=A4,
                             leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                             topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    flow = []

    if logo_path and Path(logo_path).exists():
        flow.append(Image(logo_path, width=2.2 * cm, height=2.2 * cm))
    flow.append(Paragraph("GeoPredict CBR", est["titulo"]))
    proposito = contexto.get("proposito", "Subrasante (diseño directo del pavimento)")
    tipo_proyecto = contexto.get("tipo_proyecto", "Pavimento Flexible")
    if proposito.startswith("Material de cantera"):
        subtitulo_proposito = (
            f"Evaluación de material de CANTERA (para sub-base, base o afirmado), "
            f"tipo de proyecto: {tipo_proyecto}.")
    else:
        subtitulo_proposito = f"Diseño directo de SUBRASANTE (tipo de proyecto: {tipo_proyecto})."
    flow.append(Paragraph(
        "Estimación referencial del CBR al 95% y al 100% de la MDS, mediante modelos de "
        f"aprendizaje automático ({_nombre_modelo()} / MLP). "
        f"GECOTRAN.<br/>{subtitulo_proposito}", est["subtitulo"]))

    # ------------------------------------------------------------------
    # 1. Datos del proyecto y del diseño (lo que se le entrega al modelo)
    # ------------------------------------------------------------------
    p = contexto.get("proyecto", {})
    flow.append(Paragraph("1. Datos del proyecto y del diseño", est["h2"]))
    imda = contexto.get("imda_veh_dia")
    carriles = contexto.get("carriles_por_sentido")
    longitud = contexto.get("longitud_tramo_km")
    datos_proy = [
        ["Nombre del proyecto", p.get("nombre", "-")],
        ["Departamento / Provincia / Distrito",
         " / ".join(str(x).strip() for x in (p.get('departamento'), p.get('provincia'), p.get('distrito'))
                    if x and str(x).strip()) or "-"],
        ["Altitud (m.s.n.m.)", str(p.get("altitud", "-"))],
        ["Tipo de proyecto", tipo_proyecto],
        ["Propósito del cálculo", proposito],
        ["IMDA (veh/día)", f"{imda:g}" if imda else "No ingresado"],
        ["Carriles por sentido", str(carriles) if carriles else "No ingresado"],
        ["Longitud del tramo (km)", f"{longitud:g}" if longitud else "No ingresado"],
        ["Fecha", datetime.now().strftime("%d/%m/%Y %H:%M")],
    ]
    t = Table(datos_proy, colWidths=[6.5 * cm, 10.2 * cm])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), MARINO),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.4, GRIS_LINEA),
    ]))
    flow.append(t)
    flow.append(Spacer(1, 4))
    flow.append(Paragraph(
        "Estos datos de diseño (IMDA, tipo de vía y longitud de tramo) son los que "
        "determinan, antes de conocer cualquier resultado de CBR, cuántas calicatas y "
        "cuántos ensayos de laboratorio corresponde ejecutar (Sección 3).", est["footer"]))

    s = contexto.get("suelo", {})
    flow.append(Paragraph("2. Parámetros del suelo (laboratorio)", est["h2"]))
    datos_suelo = [["Parámetro", "Valor"]] + [
        ["Grava (%, retenido N°4)", f"{s.get('Grava_pct','-')}"],
        ["Finos (%, pasante N°200)", f"{s.get('Finos_pct','-')}"],
        ["Límite Líquido LL (%)", f"{s.get('LL','-')}"],
        ["Índice Plástico IP (%)", f"{s.get('IP','-')}"],
        ["OCH (%)", f"{s.get('OCH_pct','-')}"],
        ["MDS (gr/cm³)", f"{s.get('MDS_gr_cm3','-')}"],
        ["SUCS", contexto.get("sucs", "No especificado")],
        ["AASHTO", contexto.get("aashto", "No especificado")],
    ]
    t2 = Table(datos_suelo, colWidths=[6.5 * cm, 10.2 * cm])
    t2.setStyle(TableStyle(_estilo_tabla_base(fontsize=9)))
    flow.append(t2)

    # ------------------------------------------------------------------
    # 3. Exploración de suelos: calicatas y ensayos de CBR requeridos
    #    (no depende del resultado de CBR, solo del IMDA/longitud/vía)
    # ------------------------------------------------------------------
    expl = contexto.get("exploracion") or {}
    altitud = expl.get("altitud")
    calicatas_calc = contexto.get("calicatas_calculadas")
    ensayos_cbr_calc = contexto.get("ensayos_cbr_calculados")
    if calicatas_calc or ensayos_cbr_calc:
        flow.append(Paragraph("3. Exploración de suelos: calicatas y ensayos de CBR", est["h2"]))

        texto_explor = contexto.get("texto_recomendacion_exploracion")
        if texto_explor:
            flow.append(Paragraph(_limpiar_para_pdf(texto_explor), est["normal"]))
            flow.append(Spacer(1, 8))

        flow.append(Paragraph(
            "<b>Número de calicatas recomendado</b>, según el tipo de carretera que resulta "
            "del IMDA (elaboración propia con base en la clasificación de la RD 037-2008-"
            "MTC/14 y el Manual de Ensayo de Materiales del MTC):", est["normal"]))
        filas_cal_raw = [["Tipo de carretera", "Profundidad", "N° mínimo de calicatas"],
                         ["Autopistas (IMDA > 6000 veh/día)", "1.50 m bajo subrasante",
                          "2 carriles/sentido: 4 · 3 carriles/sentido: 4 · ≥4 carriles/sentido: 6 (x km x sentido)"],
                         ["Carreteras duales/multicarril (IMDA 4001-6000 veh/día)", "1.50 m bajo subrasante",
                          "2 carriles/sentido: 4 · 3 carriles/sentido: 4 · ≥4 carriles/sentido: 6 (x km x sentido)"],
                         ["Primera clase (IMDA 2001-4000 veh/día)", "1.50 m bajo subrasante", "4 calicatas x km"],
                         ["Segunda clase (IMDA 401-2000 veh/día)", "1.50 m bajo subrasante", "3 calicatas x km"],
                         ["Tercera clase (IMDA 201-400 veh/día)", "1.50 m bajo subrasante", "2 calicatas x km"],
                         ["Bajo volumen de tránsito (IMDA ≤ 200 veh/día)", "1.50 m bajo subrasante", "1 calicata x km"]]
        filas_cal = _filas_tabla(filas_cal_raw, est)
        t_cal = Table(filas_cal, colWidths=[7.0 * cm, 3.3 * cm, 6.7 * cm])
        estilo_cal = _estilo_tabla_base(fontsize=9.2)
        if calicatas_calc:
            fila_calc = next((i for i, f in enumerate(filas_cal_raw)
                               if f[0] == calicatas_calc.get("tipo_carretera")), None)
            if fila_calc is not None:
                estilo_cal.append(("FONTNAME", (0, fila_calc), (-1, fila_calc), "Helvetica-Bold"))
                estilo_cal.append(("LINEABOVE", (0, fila_calc), (-1, fila_calc), 1.1, MARINO))
                estilo_cal.append(("LINEBELOW", (0, fila_calc), (-1, fila_calc), 1.1, MARINO))
        t_cal.setStyle(TableStyle(estilo_cal))
        flow.append(t_cal)
        flow.append(Paragraph(
            "Fila aplicable a este proyecto resaltada con línea gruesa. Las calicatas se "
            "ubicarán longitudinalmente y en forma alternada. En tramos de 500 m a 1000 m: "
            "la cantidad indicada por km, tal cual. En tramos menores a 500 m: la MITAD de "
            "la cantidad indicada por km.", est["footer"]))
        if calicatas_calc and "calicatas_totales_estimadas" in calicatas_calc:
            flow.append(Paragraph(
                f"<b>Cálculo para este proyecto</b> (IMDA = {imda if imda else '-'} veh/día, "
                f"{carriles if carriles else '-'} carril(es)/sentido): "
                f"{calicatas_calc['regla_longitud']} Total estimado: "
                f"<b>{calicatas_calc['calicatas_totales_estimadas']} calicatas</b>.",
                est["normal"]))
        flow.append(Spacer(1, 8))

        flow.append(Paragraph(
            "<b>Frecuencia de ensayos de CBR</b> (distinta de la frecuencia de calicatas de "
            "exploración arriba, no todas las calicatas llegan a tener ensayo completo de "
            "CBR de laboratorio). Fuente verificada: Manual de Carreteras \"Suelos, Geología, "
            "Geotecnia y Pavimentos\" (RD N° 10-2014-MTC/14), Cuadro 4.2 \"Número de Ensayos "
            "Mr y CBR\", pág. 28. Para Autopistas y Carreteras Duales/Multicarril, el CBR es "
            "1 km constante (el número de carriles solo afecta la frecuencia del ensayo Mr, "
            "no incluido en este software). Para estudios de factibilidad/prefactibilidad, "
            "multiplicar la longitud indicada x2; a nivel de perfil, x3:", est["normal"]))
        filas_cbr_raw = [["Tipo de carretera", "Frecuencia de 1 CBR"]]
        for tipo, frec in (contexto.get("frecuencia_cbr_km") or {}).items():
            filas_cbr_raw.append([tipo, f"Cada {frec:g} km" if frec is not None
                                   else "Pendiente de verificar contra fuente primaria"])
        filas_cbr = _filas_tabla(filas_cbr_raw, est)
        t_cbr = Table(filas_cbr, colWidths=[9.8 * cm, 6.9 * cm])
        estilo_cbr = _estilo_tabla_base(fontsize=9.2)
        if ensayos_cbr_calc:
            fila_calc = next((i for i, f in enumerate(filas_cbr_raw)
                               if f[0] == ensayos_cbr_calc.get("tipo_carretera")), None)
            if fila_calc is not None:
                estilo_cbr.append(("FONTNAME", (0, fila_calc), (-1, fila_calc), "Helvetica-Bold"))
                estilo_cbr.append(("LINEABOVE", (0, fila_calc), (-1, fila_calc), 1.1, MARINO))
                estilo_cbr.append(("LINEBELOW", (0, fila_calc), (-1, fila_calc), 1.1, MARINO))
        t_cbr.setStyle(TableStyle(estilo_cbr))
        flow.append(t_cbr)
        if ensayos_cbr_calc:
            if ensayos_cbr_calc["verificado"] and "ensayos_cbr_estimados" in ensayos_cbr_calc:
                flow.append(Paragraph(
                    f"<b>Cálculo para este proyecto</b>: fila aplicable resaltada arriba, "
                    f"total estimado: <b>{ensayos_cbr_calc['ensayos_cbr_estimados']} ensayos "
                    "de CBR</b> para la longitud de tramo ingresada. El valor de CBR reportado "
                    "en la Sección 4 debe verificarse en campo con este número de ensayos, no "
                    "con uno solo.", est["normal"]))
            elif not ensayos_cbr_calc["verificado"]:
                flow.append(Paragraph(
                    "La frecuencia de CBR para el tipo de carretera de este proyecto aún no "
                    "está verificada contra la fuente primaria, no se calcula un número "
                    "estimado para evitar mostrar un dato no confirmado.", est["aviso"]))
        flow.append(Spacer(1, 8))

        flow.append(Paragraph(
            "<b>Profundidad de exploración recomendada</b> (respecto al nivel de subrasante "
            "del proyecto; misma fuente/advertencia que la tabla anterior):", est["normal"]))
        filas_prof_raw = [["Condición", "Profundidad recomendada"],
                          ["Normales", "1.5 a 2.0 m"],
                          ["Secciones con terraplén elevado > 1.5 m", "> 2 m"],
                          ["Depósitos profundos de suelos blandos", "> 3 m"],
                          ["Posible presencia de lecho rocoso o agua subterránea", "> 4 m"],
                          ["Posible falla por licuación de suelos", "Hasta pasar el estrato susceptible"],
                          ["Suelos blandos, orgánicos o saturados", "Mínimo 1.5 m por debajo del estrato"],
                          ["Zonas con inestabilidad de taludes, cortes elevados", "Programa especial de exploración"]]
        filas_prof = _filas_tabla(filas_prof_raw, est)
        t_prof = Table(filas_prof, colWidths=[9.8 * cm, 6.9 * cm])
        t_prof.setStyle(TableStyle(_estilo_tabla_base(fontsize=9.2)))
        flow.append(t_prof)
        flow.append(Spacer(1, 10))

        flow.append(Paragraph(
            "<b>Espaciamiento recomendado entre calicatas</b> (Tabla 15, según tipo de "
            "proyecto y condición, misma fuente que las tablas anteriores):", est["normal"]))
        filas_esp_raw = [
            ["Tipo de proyecto", "Condición", "Espaciamiento", "Ubicación"],
            ["Rehabilitación", "Zonas con resultados de pruebas geofísicas", "150 - 500 m", "Alternado"],
            ["Rehabilitación", "Zonas con evidencia de fallas del pavimento", "< 150 m",
             "Por debajo de la ubicación de las cargas"],
            ["Rehabilitación", "Sectores donde la rehabilitación comprende toda la estructura",
             "100 - 150 m", "Alternado"],
            ["Tramo nuevo", "Zonas urbanas o que requieren conocimiento detallado del suelo",
             "50 m", "Eje de la vía"],
            ["Tramo nuevo", "Zonas rurales, suelo uniforme o carretera nueva", "100 m", "Eje de la vía"],
            ["Tramo nuevo", "Con resultados de pruebas geofísicas (ej. georradar)", "150 a 500 m",
             "Alternado en los lados y el eje"],
            ["Tramo nuevo", "Puntos más profundos de cortes, transición corte-relleno, "
             "terraplén alto, cambios de alineación vertical", "Exploraciones adicionales", "-"],
        ]
        filas_esp = _filas_tabla(filas_esp_raw, est)
        t_esp = Table(filas_esp, colWidths=[2.6 * cm, 7.5 * cm, 3.3 * cm, 3.6 * cm])
        t_esp.setStyle(TableStyle(_estilo_tabla_base(fontsize=8.6)))
        flow.append(t_esp)
        flow.append(Spacer(1, 10))

    # ------------------------------------------------------------------
    # 4. Resultados de la predicción de CBR
    # ------------------------------------------------------------------
    pr = contexto.get("prediccion", {})
    if not (calicatas_calc or ensayos_cbr_calc):
        flow.append(Paragraph("3. Exploración de suelos: calicatas y ensayos de CBR", est["h2"]))
        flow.append(Paragraph(
            "No se ingresó el IMDA del proyecto (Etapa 1), por lo que no se calculó el número de "
            "calicatas ni de ensayos de CBR requeridos.", est["normal"]))
        flow.append(Spacer(1, 8))
    flow.append(Paragraph("4. Resultados de la predicción de CBR", est["h2"]))
    _demo = _es_demostracion()
    filas_pred = [["Modelo", "CBR al 95% estimado",
                   "± MAE (DEMOSTRACIÓN)" if _demo else "± MAE (LOGO-CV)",
                   "R² (DEMOSTRACIÓN)" if _demo else "R² LOGO-CV"]]
    if pr.get("gb") is not None:
        filas_pred.append([
            f"{_nombre_modelo()} oficial / regional", f"{pr['gb']:.1f} %",
            f"± {_nd(pr.get('mae_gb'), '.2f')} pts", _nd(pr.get('r2_gb'), '.3f')])
    if pr.get("mlp") is not None:
        filas_pred.append([
            "MLP (64,32) nacional, verificación cruzada", f"{pr['mlp']:.1f} %",
            f"± {_nd(pr.get('mae_mlp'), '.2f')} pts", _nd(pr.get('r2_mlp'), '.3f')])
    t3 = Table(_filas_tabla(filas_pred, est), colWidths=[5.4 * cm, 3.0 * cm, 4.1 * cm, 4.2 * cm])
    t3.setStyle(TableStyle(_estilo_tabla_base(fontsize=9.0)))
    flow.append(t3)
    flow.append(Spacer(1, 6))
    _nm = _nota_metricas()
    if _nm:
        flow.append(Paragraph(_nm, est["aviso"]))
    flow.append(Paragraph(f"<b>Categoría MTC estimada:</b> {pr.get('categoria', '-')}", est["normal"]))

    if ensayos_cbr_calc and ensayos_cbr_calc.get("verificado") and "ensayos_cbr_estimados" in ensayos_cbr_calc:
        flow.append(Paragraph(
            f"Este resultado es el valor a confirmar en campo mediante los "
            f"<b>{ensayos_cbr_calc['ensayos_cbr_estimados']} ensayos de CBR</b> de laboratorio "
            "calculados en la Sección 3, la predicción del modelo orienta la decisión, pero "
            "el proyecto se sustenta en los ensayos físicos, no en un único valor.",
            est["normal"]))

    if pr.get("accion_categoria"):
        flow.append(Spacer(1, 4))
        flow.append(Paragraph(_limpiar_para_pdf(pr["accion_categoria"]), est["normal_b"]))

    if pr.get("restriccion"):
        flow.append(Spacer(1, 4))
        flow.append(Paragraph(_limpiar_para_pdf(pr["restriccion"]), est["aviso"]))

    if pr.get("alerta_s1_texto"):
        flow.append(Paragraph(_limpiar_para_pdf(pr["alerta_s1_texto"]), est["normal"]))
    if pr.get("alerta_s0_texto"):
        flow.append(Paragraph(_limpiar_para_pdf(pr["alerta_s0_texto"]), est["normal"]))
    flow.append(Spacer(1, 6))

    # ------------------------------------------------------------------
    # 5. Aptitud de capas, gradación y requisitos de calidad de cantera
    # ------------------------------------------------------------------
    n_sec = 5  # numeracion consecutiva: la seccion de aptitud solo existe si el proposito es cantera
    if expl.get("aptitud_capas"):
        flow.append(Paragraph(f"{n_sec}. Aptitud de capas, gradación y requisitos de cantera", est["h2"]))
        n_sec += 1

        altitud = expl.get("altitud")
        huso = expl.get("huso_letra", "B")
        texto_grad = contexto.get("texto_recomendacion_gradacion")
        if texto_grad:
            flow.append(Paragraph(_limpiar_para_pdf(texto_grad), est["normal"]))
        else:
            flow.append(Paragraph(
                f"<b>Gradación granulométrica a emplear:</b> Gradación \"{huso}\" "
                f"({'≥3000 msnm' if huso == 'A' else '<3000 msnm'}, altitud del proyecto: "
                f"{altitud if altitud is not None else '-'} msnm). Fuente: Tabla 402-01/403-01 "
                "del EG-2013, nota (1): \"La curva de Gradación 'A' deberá emplearse en zonas "
                "cuya altitud sea igual o superior a 3000 msnm\".", est["normal"]))
        flow.append(Spacer(1, 8))

        flow.append(Paragraph(_limpiar_para_pdf(contexto.get(
            "texto_cantera_vs_subrasante", "")), est["normal"]))
        flow.append(Spacer(1, 8))

        cbr_apt = expl.get("cbr_usado_aptitud")
        flow.append(Paragraph(
            f"<b>Aptitud como material de sub-base/base</b> (evaluada con CBR = "
            f"{cbr_apt:.1f}% y tipo de proyecto \"{expl.get('tipo_proyecto','-')}\"):",
            est["normal"]))
        filas_apt = [["Capa", "Cumple", "Detalle del criterio"]]
        for f in expl["aptitud_capas"]:
            texto_cumple = "Nota" if f["cumple"] is None else ("Sí" if f["cumple"] else "No")
            filas_apt.append([
                Paragraph(_limpiar_para_pdf(f["capa"]), est["normal"]),
                Paragraph(f"<b>{texto_cumple}</b>", est["normal"]),
                Paragraph(_limpiar_para_pdf(f["detalle"]), est["normal"])])
        t_apt = Table(filas_apt, colWidths=[4.2 * cm, 1.8 * cm, 10.7 * cm])
        t_apt.setStyle(TableStyle(_estilo_tabla_base(fontsize=9.0)))
        flow.append(t_apt)
        flow.append(Paragraph(
            "El CBR por sí solo es necesario pero no suficiente: cada capa exige además "
            "cumplir la franja granulométrica (huso), límites de Atterberg y desgaste Los "
            "Ángeles; ver la Etapa 7 (Dosificación) del software para la verificación completa "
            "con la curva granulométrica real del material.", est["footer"]))
        flow.append(Spacer(1, 10))

        ll_suelo, ip_suelo = contexto.get("ll_suelo"), contexto.get("ip_suelo")
        for info_req in (contexto.get("requisitos_calidad_tablas") or []):
            flow.append(Paragraph(f"<b>Requisitos de calidad ({info_req['titulo'].lower()})</b>",
                                   est["normal"]))
            filas_req = [["Ensayo", "Norma", "<3000 msnm", "≥3000 msnm", "Estado"]]
            for ensayo, norma, req_bajo, req_alto in info_req["filas"]:
                req_aplic = req_alto if (altitud or 0) >= 3000 else req_bajo
                estado = "No evaluado (requiere ensayo de laboratorio)"
                try:
                    if ensayo == "Límite Líquido" and ll_suelo is not None:
                        lim = float(req_aplic.replace("%", "").replace(" máx.", "").strip())
                        estado = f"LL={ll_suelo:g}% {'OK' if ll_suelo <= lim else 'NO'}"
                    elif ensayo == "Índice de Plasticidad" and ip_suelo is not None:
                        if "-" in req_aplic:
                            lo, hi = [float(x.replace("%", "").strip()) for x in req_aplic.split("-")]
                            ok = lo <= ip_suelo <= hi
                        else:
                            lim = float(req_aplic.replace("%", "").replace(" máx.", "").strip())
                            ok = ip_suelo <= lim
                        estado = f"IP={ip_suelo:g}% {'OK' if ok else 'NO'}"
                    elif ensayo.startswith("CBR") and cbr_apt is not None:
                        # CORRECCION 2026-12-22 (2): 30 % rigido/adoquin, 40 % flexible
                        import cbr_core as _cbr_core  # main.py ya puso app/ en sys.path
                        lim_cbr = _cbr_core.umbral_cbr_minimo_requisito(
                            req_aplic, contexto.get("tipo_proyecto"))
                        if lim_cbr is not None:
                            estado = f"CBR={cbr_apt:.1f}% {'OK' if cbr_apt >= lim_cbr else 'NO'}"
                except (ValueError, IndexError):
                    pass
                filas_req.append([
                    Paragraph(_limpiar_para_pdf(ensayo), est["normal"]),
                    Paragraph(_limpiar_para_pdf(norma), est["normal"]),
                    Paragraph(_limpiar_para_pdf(req_bajo), est["normal"]),
                    Paragraph(_limpiar_para_pdf(req_alto), est["normal"]),
                    Paragraph(f"<b>{estado}</b>", est["normal"])])
            t_req = Table(filas_req, colWidths=[4.5 * cm, 3.0 * cm, 2.9 * cm, 2.9 * cm, 3.4 * cm])
            t_req.setStyle(TableStyle(_estilo_tabla_base(fontsize=8.6)))
            flow.append(t_req)
            flow.append(Paragraph(_limpiar_para_pdf(info_req["fuente"]) +
                                   (f" {info_req.get('nota','')}" if info_req.get("nota") else ""),
                                   est["footer"]))
            flow.append(Spacer(1, 10))

    # ------------------------------------------------------------------
    # 6. Criterios normativos complementarios
    # ------------------------------------------------------------------
    criterios = contexto.get("criterios_complementarios") or []
    if criterios:
        flow.append(Paragraph(f"{n_sec}. Criterios normativos complementarios", est["h2"]))
        n_sec += 1
        for c in criterios:
            flow.append(Paragraph(_limpiar_para_pdf(c), est["normal"]))
            flow.append(Spacer(1, 4))

    # ------------------------------------------------------------------
    # 7. Limitaciones del modelo (incluye avisos de extrapolación, si hay)
    # ------------------------------------------------------------------
    flow.append(Paragraph(f"{n_sec}. Limitaciones del modelo", est["h2"]))
    n_sec += 1
    flow.append(Paragraph(_limpiar_para_pdf(contexto.get("limitacion_texto", "")), est["normal"]))
    avisos = contexto.get("avisos_extrapolacion") or []
    if avisos:
        flow.append(Spacer(1, 4))
        flow.append(Paragraph(
            "<b>Avisos de extrapolación</b>: Los siguientes parámetros ingresados caen "
            "fuera del rango p05-p95 observado en el entrenamiento, por lo que la predicción "
            "en este caso es menos confiable:", est["normal"]))
        for a in avisos:
            flow.append(Paragraph(_limpiar_para_pdf(a), est["aviso"]))

    # ------------------------------------------------------------------
    # 8. Referencias (APA 7a edición)
    # ------------------------------------------------------------------
    referencias = contexto.get("referencias_apa7") or []
    if referencias:
        flow.append(Paragraph(f"{n_sec}. Referencias", est["h2"]))
        for ref in sorted(referencias):
            flow.append(Paragraph(ref, est["ref"]))

    flow.append(Spacer(1, 14))
    flow.append(Paragraph(
        "Generado por GeoPredict CBR (versión de escritorio PyQt5). "
        "Herramienta de apoyo académico. No sustituye el ensayo físico de CBR.",
        est["footer"]))

    doc.build(flow, onFirstPage=_encabezado_pie_pagina, onLaterPages=_encabezado_pie_pagina)
