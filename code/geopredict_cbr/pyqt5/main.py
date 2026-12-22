# -*- coding: utf-8 -*-
"""
================================================================================
main.py -- GEOPREDICT CBR (aplicacion de escritorio PyQt5)
================================================================================
Interfaz tipo wizard de 6 etapas con timeline lateral, siguiendo el mismo
PATRON de diseno de interfaz tipo wizard (solo como
referencia de arquitectura, sin copiar codigo): EstadoApp
compartido entre etapas, SidebarTimeline numerado con items clicables,
BarraContexto superior con el resumen del proyecto/suelo, QStackedWidget
para las 6 paginas, y una barra de estado inferior con las metricas del
modelo. Estilo visual propio (paleta azul-petroleo/teal), nombre propio
("GeoPredict CBR"), sin reutilizar logo ni texto de otro software.

Logica de negocio (carga de los 7 modelos .pkl, construccion de features,
rangos fisicos, extrapolacion) se reutiliza SIN reescribir desde
app/cbr_core.py (extraido de app/predictor_cbr.py, la version Streamlit,
para no duplicar codigo entre las dos interfaces).

Estilo: paleta azul marino con acento cobre y tipografia 'Cambria'.

Resultado PRINCIPAL mostrado siempre: modelo nacional (Random Forest por defecto) o modelo regional
(el que indique metadata_modelos.json). Las metricas de validacion que se muestran son las del
modelo cargado; "n.d." si no hay metadatos.
  - Verificacion cruzada AUTOMATICA: en cada prediccion nacional se corre tambien el MLP(64,32)
    en segundo plano. Si el modelo principal predice CBR < 10% (zona S0/S1/S2, subrasante pobre
    o inadecuada), se MUESTRA un segundo bloque con el resultado del MLP y el aviso de
    restriccion S0/S1. Si CBR >= 10%, el MLP se calcula pero no se muestra.
  - Costo-sensible (alerta S1) y HBM (alerta S0): panel secundario colapsable, opcional.
  - El modo regional (cuando existe) no tiene MLP ni capas de alerta: solo el modelo regional,
    con su propia validacion (ver metadata_<region>.json).

Ejecutar en desarrollo:  py -3.11 main.py
"""
from __future__ import annotations

import sys
import html as _html
from pathlib import Path
from datetime import datetime

from PyQt5.QtCore import Qt, QLocale, pyqtSignal
from PyQt5.QtWebEngineWidgets import QWebEngineView  # noqa: E402 -- debe importarse ANTES de crear QApplication
from PyQt5.QtGui import QColor, QIcon, QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QStackedWidget, QVBoxLayout, QHBoxLayout,
    QFormLayout, QLabel, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox,
    QPushButton, QGroupBox, QMessageBox, QFileDialog, QScrollArea, QFrame,
    QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView, QCheckBox,
)

# Empaquetado con PyInstaller: cuando esta
# congelado, _DIR debe ser la carpeta del .exe (que reemplaza a
# la carpeta pyqt5/ en el arbol de desarrollo), no Path(__file__) (que
# apuntaria dentro del bundle interno de PyInstaller).
_DIR = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent)
_APP_DIR = _DIR.parent / "app"
_AFIRMADO_DIR = _DIR.parent / "afirmado"
_DOSIF_DIR = _DIR.parent / "dosificacion"
if not getattr(sys, "frozen", False):
    for p in (_DIR, _APP_DIR, _AFIRMADO_DIR, _DOSIF_DIR):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))

import cbr_core  # noqa: E402
from reporte_pyqt5 import generar_pdf  # noqa: E402
from calculadora_naasra import calcular_espesor_afirmado  # noqa: E402
import calculadora_dosificacion as dosif  # noqa: E402
from verificacion_cantera_sola import evaluar_zarandeo_cantera_sola  # noqa: E402
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg  # noqa: E402
import citas_normativas  # noqa: E402
import mapa_distrital  # noqa: E402
import mapa_leaflet  # noqa: E402
import litologia  # noqa: E402

APP_TITLE = "GeoPredict CBR"
# assets/ se agrego al build con --add-data, asi que PyInstaller lo deja
# dentro de _internal/ (modo --onedir moderno), NO al lado del .exe como
# app/afirmado/dosificacion/modelos/data_gis (esas son carpetas hermanas
# externas, agregadas aparte). sys._MEIPASS apunta siempre al lugar
# correcto del contenido empaquetado (sea _internal/ o el temp de
# --onefile); en modo desarrollo (no frozen) no existe, por eso el fallback
# a _DIR. Antes esto apuntaba a _DIR/assets, que no existe cuando esta
# congelado -- por eso las fotos de ensayos, el logo y el grafico de
# paridad no se mostraban en el .exe (fallaban en silencio por el
# "if ruta_img.exists()" de cada punto de uso).
ASSETS_DIR = Path(getattr(sys, "_MEIPASS", _DIR)) / "assets"
OUTPUT_DIR = _DIR / "output"
UMBRAL_CRUCE_MLP = 10.0   # CBR del modelo principal < este umbral -> se muestra verificacion MLP

# ============================================================================
# ESTILO -- paleta propia AZUL MARINO / COBRE (reemplaza a la grafito/ambar
# de la version anterior).
# Marino oscuro #15223d como color dominante (notablemente mas oscuro y
# menos saturado),
# acento calido en cobre #9c5a2e (no el naranja vivo), fondo
# gris-marfil frio #eef0f4 (no el crema calido anterior), tipografia unica 'Cambria' (serif, formal) en toda la interfaz
# -- distinta de 'Segoe UI' y de la pareja Calibri/Georgia usada
# antes aqui. Mantiene la intencion original: que un revisor no note
# similitud excesiva entre dos interfaces academicas.
# ============================================================================
# ============================================================================
# Paleta  (c): tema OSCURO dorado/azul. Tipografia
# 'Cambria' en vez de 'Segoe UI'.
# ============================================================================
MARINO = "#080b14"      # --bg
PANEL = "#111726"       # --panel
PANEL2 = "#161f33"      # --panel-2
BORDE = "#28324a"       # --border
TEXTO = "#eef2f8"       # --text
MUTED = "#8b96ab"       # --muted
DORADO = "#e0b355"      # --accent
AZUL = "#5b9dff"        # --accent-2
OK = "#3fb950"
WARN = "#e3b341"
BAD = "#f85149"

STYLE_SHEET = f"""
QWidget {{ font-family: 'Cambria'; font-size: 10.5pt; color: {TEXTO}; background: {MARINO}; }}
QMainWindow {{ background: {MARINO}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ border: none; background: {MARINO}; }}
QFrame {{ background: {MARINO}; }}
QGroupBox {{
    font-weight: 800; border: 1px solid {BORDE}; border-top: 3px solid {DORADO};
    border-radius: 12px; margin-top: 12px; padding-top: 12px; background: {PANEL};
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {DORADO};
    font-weight: 800; font-size: 11pt;
}}
QPushButton {{
    background: {DORADO}; color: #241a06; border: none; border-radius: 6px;
    padding: 8px 16px; font-weight: 700;
}}
QPushButton:hover {{ background: #c89a46; }}
QPushButton:pressed {{ background: #a87d35; }}
QPushButton:disabled {{ background: #4a4332; color: #8b8370; }}
QPushButton#secundario {{ background: {AZUL}; color: #061329; }}
QPushButton#secundario:hover {{ background: #4a84d6; }}
QPushButton#secundario:pressed {{ background: #3a6ab0; }}
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QTextEdit {{
    border: 1px solid {BORDE}; border-radius: 6px; padding: 4px 6px;
    background: {PANEL2}; color: {TEXTO};
}}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus {{
    border: 1px solid {DORADO};
}}
QDoubleSpinBox::up-button, QSpinBox::up-button {{
    subcontrol-origin: border; subcontrol-position: top right;
    width: 18px; border-left: 1px solid {BORDE}; border-top-right-radius: 6px;
    background: {PANEL};
}}
QDoubleSpinBox::down-button, QSpinBox::down-button {{
    subcontrol-origin: border; subcontrol-position: bottom right;
    width: 18px; border-left: 1px solid {BORDE}; border-bottom-right-radius: 6px;
    background: {PANEL};
}}
QDoubleSpinBox::up-button:hover, QSpinBox::up-button:hover,
QDoubleSpinBox::down-button:hover, QSpinBox::down-button:hover {{ background: {BORDE}; }}
QDoubleSpinBox::up-arrow, QSpinBox::up-arrow {{
    width: 9px; height: 9px; image: none;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-bottom: 6px solid {DORADO};
}}
QDoubleSpinBox::down-arrow, QSpinBox::down-arrow {{
    width: 9px; height: 9px; image: none;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 6px solid {DORADO};
}}
QTableWidget {{
    border: 1px solid {BORDE}; border-radius: 8px; gridline-color: {BORDE};
    background: {PANEL2}; color: {TEXTO}; alternate-background-color: {PANEL};
}}
QTableWidget::item:selected {{ background: {DORADO}; color: #241a06; }}
QHeaderView::section {{
    background: {PANEL}; color: {DORADO}; padding: 6px; border: none;
    border-bottom: 2px solid {DORADO}; font-weight: 600; text-transform: uppercase;
}}
QLabel {{ color: {TEXTO}; }}
QMessageBox {{ background: {PANEL}; }}
QComboBox QAbstractItemView {{ background: {PANEL2}; color: {TEXTO}; selection-background-color: {DORADO}; selection-color: #241a06; }}
QStatusBar {{ background: {PANEL}; border-top: 1px solid {BORDE}; color: {MUTED}; }}
QScrollBar:vertical {{ background: {MARINO}; width: 11px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDE}; border-radius: 5px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {DORADO}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {MARINO}; height: 11px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {BORDE}; border-radius: 5px; min-width: 24px; }}
QScrollBar::handle:horizontal:hover {{ background: {DORADO}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QToolTip {{ background: {PANEL2}; color: {TEXTO}; border: 1px solid {DORADO}; padding: 4px; }}
"""

C_VERDE = QColor(63, 185, 80, 70)
C_ROJO = QColor(248, 81, 73, 70)
C_AMARILLO = QColor(227, 179, 65, 70)

ETAPAS_INFO = [
    "1. PROYECTO",
    "2. SUELO",
    "3. PREDICCIÓN",
    "4. LIMITACIONES",
    "5. REPORTE",
    "6. AFIRMADO\n(NAASRA)",
    "7. DOSIFICACIÓN\n(sub-base/base)",
]


# ============================================================================
# ESTADO COMPARTIDO ENTRE ETAPAS
# ============================================================================
class EstadoApp:
    def __init__(self):
        self.proyecto = {}
        self.alcance_nombre = "Nacional"
        self.suelo = {}             # Grava_pct, Finos_pct, LL, IP, OCH_pct, MDS_gr_cm3
        self.sucs_elegido = "Desconocido"
        self.region_elegida = "Otro"
        self.aashto_texto = ""
        self.prediccion = None      # dict con resultados de la ultima prediccion
        self.avisos_extrapolacion = []
        self.tipo_proyecto = "Pavimento Flexible"  # ver cbr_core.TIPOS_PROYECTO_URBANO
        self.proposito = "Subrasante (diseño directo del pavimento)"
        self.imda_veh_dia = None
        self.carriles_por_sentido = 2
        self.longitud_tramo_km = 1.0


# ---------------------------------------------------------------- helpers
def _dspin(minv, maxv, val, step=0.1, decimals=2, suffix=""):
    w = QDoubleSpinBox()
    w.setLocale(QLocale(QLocale.C))
    w.setRange(minv, maxv)
    w.setDecimals(decimals)
    w.setSingleStep(step)
    w.setValue(val)
    if suffix:
        w.setSuffix(" " + suffix)
    return w


def _figura_seccion_afirmado(espesor_mm: float):
    """Seccion transversal esquematica (afirmado sobre subrasante), a
    escala real con el espesor calculado por NAASRA -- no es un detalle
    constructivo completo (bombeo, cunetas, etc.), solo visualiza la capa
    y su espesor de diseno para que el usuario lo interprete rapido."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle

    espesor_m = espesor_mm / 1000.0
    alto_subrasante_m = 0.55
    ancho = 7.0

    fig = Figure(figsize=(6.4, 3.1), dpi=130)
    ax = fig.add_subplot(111)

    ax.add_patch(Rectangle((0, 0), ancho, alto_subrasante_m,
                            facecolor="#c79a6b", edgecolor="#5b3a1e", hatch="...", linewidth=1.0))
    ax.text(ancho / 2, alto_subrasante_m / 2, "SUBRASANTE",
            ha="center", va="center", fontsize=9, fontweight="bold", color="#3a2512")

    ax.add_patch(Rectangle((0, alto_subrasante_m), ancho, espesor_m,
                            facecolor="#9aa3ad", edgecolor="#3a3f45", hatch="xx", linewidth=1.2))
    ax.text(ancho / 2, alto_subrasante_m + espesor_m / 2,
            "AFIRMADO", ha="center", va="center",
            fontsize=8.5, fontweight="bold", color="#1a1d20")

    # Cota de espesor al costado derecho
    y0, y1 = alto_subrasante_m, alto_subrasante_m + espesor_m
    x_cota = ancho + 0.35
    ax.annotate("", xy=(x_cota, y1), xytext=(x_cota, y0),
                arrowprops=dict(arrowstyle="<->", color="#15223d", lw=1.2))
    ax.text(x_cota + 0.15, (y0 + y1) / 2, f"{espesor_mm:.0f} mm",
            ha="left", va="center", fontsize=8.5, color="#15223d")

    ax.set_xlim(-0.3, ancho + 1.6)
    ax.set_ylim(-0.08, max(alto_subrasante_m + espesor_m + 0.25, 0.9))
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Sección transversal esquemática (NAASRA), a escala real",
                 fontsize=10, fontweight="bold", color="#15223d")
    fig.tight_layout()
    return fig


def _pixmap_redondeado(ruta, alto, radio=14):
    """Recorta la imagen a un rectangulo de esquinas redondeadas (estilo
    'bordes suaves' de PowerPoint), en vez de ponerle un marco/fondo
    blanco alrededor -- QLabel.border-radius NO recorta el pixmap en
    PyQt5, hay que dibujarlo con QPainter + QPainterPath."""
    from PyQt5.QtGui import QPixmap, QPainter, QPainterPath
    from PyQt5.QtCore import QRectF
    src = QPixmap(str(ruta)).scaledToHeight(alto, Qt.SmoothTransformation)
    resultado = QPixmap(src.size())
    resultado.fill(Qt.transparent)
    painter = QPainter(resultado)
    painter.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, src.width(), src.height()), radio, radio)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, src)
    painter.end()
    return resultado


def _abrir_pdf(ruta):
    from PyQt5.QtGui import QDesktopServices
    from PyQt5.QtCore import QUrl
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(ruta)))


def _insignia_pildora(texto: str, clave: str = "ok") -> QLabel:
    """Insignia compacta tipo 'VIGENTE HOY' de Traffic Vision: texto en
    color de estado sobre fondo muy tenue del mismo color, borde sutil,
    esquinas redondeadas."""
    colores = {
        "ok": ("#3fb950", "rgba(63,185,80,0.14)"),
        "bad": ("#f85149", "rgba(248,81,73,0.14)"),
        "warn": ("#e3b341", "rgba(227,179,65,0.14)"),
    }
    fg, bg = colores.get(clave, colores["ok"])
    lbl = QLabel(texto)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setStyleSheet(
        f"color:{fg}; background:{bg}; border:1px solid {fg}; border-radius:5px; "
        "padding:3px 10px; font-weight:800; font-size:7.8pt;")
    return lbl


def _ispin(minv, maxv, val, step=1):
    w = QSpinBox()
    w.setLocale(QLocale(QLocale.C))
    w.setRange(minv, maxv)
    w.setSingleStep(step)
    w.setValue(val)
    return w


def _pintar_caja(frame: QFrame, color_clave: str):
    paletas = {
        "verde": ("#f3c98a", "rgba(224,179,85,0.12)", "#e0b355"),
        "amarillo": ("#f0d896", "rgba(227,179,65,0.12)", "#e3b341"),
        "rojo": ("#f8a9a5", "rgba(248,81,73,0.12)", "#f85149"),
        "neutro": ("#eef2f8", "#161f33", "#28324a"),
    }
    fg, bg, borde = paletas.get(color_clave, paletas["neutro"])
    frame.setStyleSheet(
        f"QFrame {{ border: 2px solid {borde}; border-radius: 8px; "
        f"padding: 8px; background:{bg}; }} QLabel {{ color:{fg}; background:transparent; }}")


def _item(texto, color=None):
    it = QTableWidgetItem(str(texto))
    it.setTextAlignment(Qt.AlignCenter)
    if color == "verde":
        it.setBackground(C_VERDE)
    elif color == "rojo":
        it.setBackground(C_ROJO)
    elif color == "amarillo":
        it.setBackground(C_AMARILLO)
    return it


# ============================================================================
# BARRA DE CONTEXTO SUPERIOR (resumen persistente en las 6 etapas)
# ============================================================================
class BarraContexto(QFrame):
    def __init__(self, estado: EstadoApp):
        super().__init__()
        self.estado = estado
        self.setStyleSheet("background:#111726; border:1px solid #28324a; border-radius:4px;")
        lay = QHBoxLayout(self)
        self.valores = {}
        for clave, titulo in [("proyecto", "Proyecto"), ("ubicacion", "Ubicación"),
                               ("suelo", "Suelo (resumen)")]:
            col = QVBoxLayout()
            t = QLabel(titulo)
            t.setStyleSheet("color:#e0b355; font-weight:700; font-size:8.5pt;")
            v = QLabel("-")
            v.setWordWrap(True)
            v.setStyleSheet("font-size:8.5pt;")
            v.setTextFormat(Qt.RichText)
            col.addWidget(t)
            col.addWidget(v)
            lay.addLayout(col)
            self.valores[clave] = v

    def refrescar(self):
        e = self.estado
        p = e.proyecto or {}
        self.valores["proyecto"].setText(p.get("nombre") or "(sin nombre)")
        self.valores["ubicacion"].setText(
            f"{p.get('distrito','')} / {p.get('provincia','')} / {p.get('departamento','')}"
            f"<br>Altitud: {p.get('altitud','?')} msnm")
        if e.suelo:
            s = e.suelo
            self.valores["suelo"].setText(
                f"Grava {s.get('Grava_pct','-')}% · Finos {s.get('Finos_pct','-')}% · "
                f"LL {s.get('LL','-')} · IP {s.get('IP','-')}")
        else:
            self.valores["suelo"].setText("-")


# ============================================================================
# SIDEBAR -- TIMELINE DE 6 ETAPAS NUMERADAS
# ============================================================================
class ItemEtapa(QWidget):
    clicked = pyqtSignal(int)

    def __init__(self, indice, titulo):
        super().__init__()
        self.indice = indice
        self.completo = False
        self._activo = False
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)
        self.lbl_circulo = QLabel()
        self.lbl_circulo.setFixedSize(26, 26)
        self.lbl_circulo.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.lbl_circulo)
        self.lbl_titulo = QLabel(titulo)
        self.lbl_titulo.setWordWrap(True)
        lay.addWidget(self.lbl_titulo, 1)
        self._refrescar_estilo()

    def mousePressEvent(self, ev):
        self.clicked.emit(self.indice)

    def set_activo(self, activo):
        self._activo = activo
        self._refrescar_estilo()

    def set_completo(self, completo):
        self.completo = completo
        self._refrescar_estilo()

    def _refrescar_estilo(self):
        # Indicador en CUADRADO REDONDEADO (no circulo), radio pequeno (6px) sobre caja de 26px.
        numero = str(self.indice + 1)
        if self._activo:
            bg, fg, circ_bg, circ_fg, simbolo = "#e0b355", "#241a06", "#241a06", "#e0b355", numero
        elif self.completo:
            bg, fg, circ_bg, circ_fg, simbolo = "transparent", "#eef2f8", "#5b9dff", "#061329", "✓"
        else:
            bg, fg, circ_bg, circ_fg, simbolo = "transparent", "#8b96ab", "#161f33", "#8b96ab", numero
        self.setStyleSheet(f"ItemEtapa {{ background:{bg}; border-radius:5px; }}")
        self.lbl_titulo.setStyleSheet(f"font-weight:600; font-size:8.5pt; color:{fg}; background:transparent;")
        self.lbl_circulo.setText(simbolo)
        self.lbl_circulo.setStyleSheet(
            f"background:{circ_bg}; color:{circ_fg}; border-radius:6px; font-weight:700;")


class SidebarTimeline(QWidget):
    etapaSeleccionada = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setFixedWidth(190)
        lay = QVBoxLayout(self)
        lay.setSpacing(2)
        self.items = []
        for i, titulo in enumerate(ETAPAS_INFO):
            it = ItemEtapa(i, titulo)
            it.clicked.connect(self.etapaSeleccionada.emit)
            lay.addWidget(it)
            self.items.append(it)
        lay.addStretch()
        self.set_activo(0)

    def set_activo(self, indice):
        for i, it in enumerate(self.items):
            it.set_activo(i == indice)

    def set_completos(self, lista_bool):
        for it, c in zip(self.items, lista_bool):
            it.set_completo(c)


# ============================================================================
# ETAPA 1 -- PROYECTO (ubicación / región / altitud)
# ============================================================================
class Etapa1Proyecto(QWidget):
    actualizado = pyqtSignal()

    def __init__(self, estado: EstadoApp):
        super().__init__()
        self.estado = estado
        lay = QVBoxLayout(self)

        fila_superior = QHBoxLayout()
        img_cbr_grande = QLabel()
        ruta_cbr_grande = ASSETS_DIR / "ensayos" / "cbr_prensa.jpg"
        if ruta_cbr_grande.exists():
            img_cbr_grande.setPixmap(_pixmap_redondeado(ruta_cbr_grande, 420, radio=14))
        img_cbr_grande.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        fila_superior.addWidget(img_cbr_grande, 0)

        gb = QGroupBox("Ubicación y datos generales del proyecto")
        form = QFormLayout()
        self.nombre = QLineEdit("Proyecto vial")
        self.departamento = QLineEdit("Ayacucho")
        self.provincia = QLineEdit("Huamanga")
        self.distrito = QLineEdit("")
        self.altitud = _ispin(0, 6000, 2761, 50)
        form.addRow("Nombre del proyecto:", self.nombre)
        form.addRow("Departamento (región):", self.departamento)
        form.addRow("Provincia:", self.provincia)
        form.addRow("Distrito:", self.distrito)
        form.addRow("Altitud (m.s.n.m.):", self.altitud)

        self.este = QLineEdit()
        self.este.setPlaceholderText("ej. 584230 (opcional)")
        self.norte = QLineEdit()
        self.norte.setPlaceholderText("ej. 8542150 (opcional)")
        self.zona_utm = QComboBox()
        self.zona_utm.addItems(list(mapa_distrital.ZONAS_UTM_WGS84_SUR.keys()))
        self.zona_utm.setCurrentText("18S (Ayacucho / Huánuco / Lima)")
        form.addRow("Coordenada UTM Este (m):", self.este)
        form.addRow("Coordenada UTM Norte (m):", self.norte)
        form.addRow("Zona UTM:", self.zona_utm)
        lbl_utm_nota = QLabel(
            "Si ingresa Este/Norte, el mapa usa ese punto EXACTO del proyecto "
            "(ej. el punto de la calicata/CBR) en vez del centro del distrito "
            "y sirve para correlacionar la litología real por coordenada.")
        lbl_utm_nota.setWordWrap(True)
        lbl_utm_nota.setStyleSheet("color:#8b96ab; font-size:8pt;")
        form.addRow("", lbl_utm_nota)

        self.imda = _dspin(0, 100000, 0, 50, 0, "veh/día")
        self.carriles = _ispin(1, 8, 2)
        self.longitud_tramo = _dspin(0, 500, 1.0, 0.1, 2, "km")
        form.addRow("IMDA (vehículos/día, opcional):", self.imda)
        form.addRow("Carriles por sentido:", self.carriles)
        form.addRow("Longitud del tramo (km):", self.longitud_tramo)
        lbl_imda_nota = QLabel(
            "Con el IMDA, el software calcula el número de calicatas y de ensayos de CBR "
            "requeridos (ver Sección 3 del reporte, Etapa 5). Si se deja en 0, no se "
            "calcula (solo se muestra la tabla de referencia).")
        lbl_imda_nota.setWordWrap(True)
        lbl_imda_nota.setStyleSheet("color:#8b96ab; font-size:8pt;")
        form.addRow("", lbl_imda_nota)
        gb.setLayout(form)
        fila_superior.addWidget(gb, 1)
        lay.addLayout(fila_superior)

        gb_mapa = QGroupBox("Mapa de ubicación")
        v_mapa = QVBoxLayout()
        self.btn_mapa = QPushButton("🗺️ Mostrar distrito en el mapa")
        self.btn_mapa.clicked.connect(self._mostrar_mapa)
        v_mapa.addWidget(self.btn_mapa)
        self.este.textChanged.connect(self._actualizar_texto_boton_mapa)
        self.norte.textChanged.connect(self._actualizar_texto_boton_mapa)
        self.vista_mapa = QWebEngineView()
        self.vista_mapa.setFixedHeight(360)
        v_mapa.addWidget(self.vista_mapa)
        gb_mapa.setLayout(v_mapa)
        lay.addWidget(gb_mapa)

        gb_litologia = QGroupBox("Información litológica")
        v_lito = QVBoxLayout()
        self.lbl_hoja_litologia = QLabel("Cuadrante / carta geológica (INGEMMET 1:50,000): sin dato")
        self.lbl_hoja_litologia.setStyleSheet(
            "color:#e0b355; font-weight:700; font-size:9pt; padding-bottom:4px;")
        v_lito.addWidget(self.lbl_hoja_litologia)

        self.tabla_litologia = QTableWidget(1, 3)
        self.tabla_litologia.setHorizontalHeaderLabels(["Unidad", "Símbolo", "Descripción"])
        self.tabla_litologia.verticalHeader().setVisible(False)
        self.tabla_litologia.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla_litologia.setSelectionMode(QTableWidget.NoSelection)
        self.tabla_litologia.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabla_litologia.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tabla_litologia.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.tabla_litologia.setFixedHeight(80)
        self.tabla_litologia.setStyleSheet(
            "QTableWidget { background:#f4f1ea; color:#1a1d20; gridline-color:#b9b2a0; }"
            "QHeaderView::section { background:#d9d2bd; color:#1a1d20; padding:4px; "
            "font-weight:700; border:none; }")
        v_lito.addWidget(self.tabla_litologia)

        self.lbl_nota_litologia = QLabel()
        self.lbl_nota_litologia.setWordWrap(True)
        self.lbl_nota_litologia.setStyleSheet(
            "color:#8b96ab; font-size:7.8pt; padding-top:4px;")
        v_lito.addWidget(self.lbl_nota_litologia)
        gb_litologia.setLayout(v_lito)
        lay.addWidget(gb_litologia)

        lay.addStretch()

        for w in (self.nombre, self.departamento, self.provincia, self.distrito):
            w.textChanged.connect(self._actualizar)
        self.altitud.valueChanged.connect(self._actualizar)
        self.imda.valueChanged.connect(self._actualizar)
        self.carriles.valueChanged.connect(self._actualizar)
        self.longitud_tramo.valueChanged.connect(self._actualizar)
        self._actualizar()
        self._actualizar_texto_boton_mapa()

    def _actualizar_texto_boton_mapa(self):
        if self.este.text().strip() and self.norte.text().strip():
            self.btn_mapa.setText("🗺️ Mostrar PUNTO EXACTO del proyecto (UTM) en el mapa")
        else:
            self.btn_mapa.setText("🗺️ Mostrar distrito en el mapa")

    def _llenar_fila_litologia(self, col0, col1, col2, color_simbolo=None):
        self.tabla_litologia.setItem(0, 0, QTableWidgetItem(col0))
        it_simbolo = QTableWidgetItem(col1)
        if color_simbolo:
            it_simbolo.setBackground(QColor(color_simbolo))
            it_simbolo.setForeground(QColor("#1a1d20"))
            f = it_simbolo.font(); f.setBold(True); it_simbolo.setFont(f)
        it_simbolo.setTextAlignment(Qt.AlignCenter)
        self.tabla_litologia.setItem(0, 1, it_simbolo)
        self.tabla_litologia.setItem(0, 2, QTableWidgetItem(col2))
        for c in (0, 2):
            self.tabla_litologia.item(0, c).setForeground(QColor("#1a1d20"))

    def _mostrar_litologia(self, lat, lon):
        try:
            info = litologia.litologia_en_punto(lat, lon)
        except Exception as ex:
            self.lbl_hoja_litologia.setText("Cuadrante / carta geológica (INGEMMET 1:50,000): sin dato")
            self._llenar_fila_litologia("-", "-", f"No se pudo consultar litología: {ex}")
            self.lbl_nota_litologia.setText("")
            return
        if info is None:
            self.lbl_hoja_litologia.setText("Cuadrante / carta geológica (INGEMMET 1:50,000): sin dato")
            self._llenar_fila_litologia(
                "-", "-", "Sin dato en este punto exacto (fuera de cobertura descargada, "
                "o es casco urbano sin litología mapeada).")
            self.lbl_nota_litologia.setText(
                "Dato informativo, NO es un input del modelo de predicción de CBR.")
        else:
            descripcion = info["descripcion"].rstrip(". ")
            self.lbl_hoja_litologia.setText(
                f"Cuadrante / carta geológica (INGEMMET 1:50,000): hoja <b>{info['hoja']}</b> "
                f"(período {info['periodo']})")
            self._llenar_fila_litologia(info["unidad"], info["simbolo"], descripcion, info["color"])
            if info.get("color_verificado"):
                self.lbl_nota_litologia.setText(
                    "✅ Color y descripción verificados contra la leyenda oficial impresa "
                    "de INGEMMET para este símbolo. Dato informativo de contexto, NO es "
                    "un input del modelo de predicción de CBR.")
            else:
                self.lbl_nota_litologia.setText(
                    "⚠️ Color referencial por período geológico (escala internacional ICS), "
                    "AÚN NO verificado contra la leyenda oficial impresa de esta hoja para "
                    "este símbolo específico, el shapefile de INGEMMET no trae el color "
                    "de impresión. Dato informativo de contexto, NO es un input del "
                    "modelo de predicción de CBR.")

    def _mostrar_mapa(self):
        texto_este, texto_norte = self.este.text().strip(), self.norte.text().strip()
        if texto_este and texto_norte:
            try:
                este, norte = float(texto_este), float(texto_norte)
                lat, lon = mapa_distrital.utm_a_latlon(este, norte, self.zona_utm.currentText())
            except (ValueError, Exception) as ex:
                QMessageBox.warning(
                    self, "Coordenada UTM inválida",
                    f"No se pudo convertir Este/Norte a lat/lon: {ex}")
                return
            etiqueta = self.nombre.text() or "Punto del proyecto"
            html = mapa_leaflet.generar_html_mapa(lat, lon, etiqueta)
            self.vista_mapa.setHtml(html)
            self._mostrar_litologia(lat, lon)
            return
        try:
            # Prioridad 1: punto CATEGORIA=CIUDAD real del centro poblado
            # capital (INEI CPV2017) -- cae en el casco urbano real, no
            # en cualquier punto dentro del poligono distrital completo.
            cp = mapa_distrital.centro_urbano_distrito(
                self.departamento.text(), self.provincia.text(), self.distrito.text())
        except Exception as ex:
            self.vista_mapa.setHtml(mapa_leaflet.html_sin_internet_o_error(
                f"No se pudo calcular la ubicación: {ex}"))
            return
        if cp is not None:
            lat, lon, nombre_cp, poblacion = cp
            etiqueta = nombre_cp
            if poblacion is not None:
                etiqueta += f" ({poblacion:,.0f} hab.)"
            html = mapa_leaflet.generar_html_mapa(lat, lon, etiqueta)
            self.vista_mapa.setHtml(html)
            self._mostrar_litologia(lat, lon)
            return

        try:
            resultado = mapa_distrital.centroide_distrito(
                self.departamento.text(), self.provincia.text(), self.distrito.text())
        except Exception as ex:
            self.vista_mapa.setHtml(mapa_leaflet.html_sin_internet_o_error(
                f"No se pudo calcular la ubicación: {ex}"))
            return
        if resultado is None:
            QMessageBox.information(
                self, "Distrito no encontrado",
                "El nombre ingresado no coincide con ningún distrito del "
                "shapefile distrital oficial. Revise departamento/provincia/distrito "
                "por posibles errores de tipeo.")
            self.vista_mapa.setHtml(mapa_leaflet.html_sin_internet_o_error(
                "Distrito no encontrado en el shapefile distrital oficial."))
            return
        lat, lon, nombre_distrito = resultado
        html = mapa_leaflet.generar_html_mapa(lat, lon, nombre_distrito)
        self.vista_mapa.setHtml(html)
        self._mostrar_litologia(lat, lon)

    def _actualizar(self):
        self.estado.proyecto = {
            "nombre": self.nombre.text() or "Proyecto",
            "departamento": self.departamento.text(),
            "provincia": self.provincia.text(),
            "distrito": self.distrito.text(),
            "altitud": self.altitud.value(),
        }
        self.estado.imda_veh_dia = self.imda.value() or None
        self.estado.carriles_por_sentido = self.carriles.value()
        self.estado.longitud_tramo_km = self.longitud_tramo.value()
        self.actualizado.emit()


# ============================================================================
# ETAPA 2 -- SUELO (6 inputs de laboratorio + SUCS/AASHTO opcional)
# ============================================================================
class Etapa2Suelo(QWidget):
    actualizado = pyqtSignal()

    def __init__(self, estado: EstadoApp, meta_nacional: dict):
        super().__init__()
        self.estado = estado
        self.meta_nacional = meta_nacional
        lay = QVBoxLayout(self)

        gb = QGroupBox("Parámetros de laboratorio (6 inputs obligatorios)")
        v_gb = QVBoxLayout()
        self.spins = {}

        # Los 6 inputs fisicos vienen de 3 ensayos distintos; se agrupan en
        # 3 bloques, cada uno con su imagen de referencia al costado
        #.
        GRUPOS_ENSAYO = [
            (["Grava_pct", "Finos_pct"], "granulometria.jpg", "Análisis granulométrico", "granulometria"),
            (["LL", "IP"], "limite_liquido.png", "Límites de Atterberg", "atterberg"),
            (["OCH_pct", "MDS_gr_cm3"], "proctor.png", "Proctor Modificado", "proctor"),
        ]
        for campos, img_nombre, titulo_ensayo, clave_cita in GRUPOS_ENSAYO:
            fila = QHBoxLayout()
            form = QFormLayout()
            for campo in campos:
                lo, hi = cbr_core.RANGOS_FISICOS[campo]
                decimales = 3 if campo == "MDS_gr_cm3" else 1
                step = 0.01 if campo == "MDS_gr_cm3" else 0.1
                sp = _dspin(lo, hi, cbr_core.VALOR_DEFECTO[campo], step, decimales)
                sp.valueChanged.connect(self._actualizar)
                self.spins[campo] = sp
                form.addRow(f"{cbr_core.ETIQUETAS[campo]}  [{lo:g}-{hi:g}]:", sp)
            col_form = QVBoxLayout()
            lbl_titulo_ensayo = QLabel(titulo_ensayo)
            lbl_titulo_ensayo.setStyleSheet("font-weight:700; color:#e0b355;")
            col_form.addWidget(lbl_titulo_ensayo)
            col_form.addLayout(form)
            if clave_cita == "granulometria":
                # Arena no es un input directo (se deduce 100 - Grava -
                # Finos, igual que en el Excel del proyecto) -- se muestra
                # calculada, con alerta si la suma excede el 100%.
                self.lbl_arena = QLabel()
                self.lbl_arena.setWordWrap(True)
                self.lbl_arena.setStyleSheet("font-size:8.5pt; padding-top:4px;")
                col_form.addWidget(self.lbl_arena)
            if clave_cita == "atterberg":
                # LP (Limite Plastico) tampoco es un input directo: se
                # deduce de IP = LL - LP, igual patron que Arena arriba.
                self.lbl_lp = QLabel()
                self.lbl_lp.setWordWrap(True)
                self.lbl_lp.setStyleSheet("font-size:8.5pt; padding-top:4px; color:#8b96ab;")
                col_form.addWidget(self.lbl_lp)
            fila.addLayout(col_form, 2)

            col_img = QVBoxLayout()
            fila_imgs = QHBoxLayout()
            img_lbl = QLabel()
            ruta_img = ASSETS_DIR / "ensayos" / img_nombre
            if ruta_img.exists():
                img_lbl.setPixmap(_pixmap_redondeado(ruta_img, 190, radio=14))
            img_lbl.setAlignment(Qt.AlignCenter)
            fila_imgs.addWidget(img_lbl)
            if clave_cita == "atterberg":
                # Limite Liquido (copa de Casagrande) y Limite Plastico
                # (rollitos de 3mm) son dos ensayos fisicos distintos --
                # se muestran ambas fotos, no solo la de LL.
                ruta_lp = ASSETS_DIR / "ensayos" / "limite_plastico.png"
                if ruta_lp.exists():
                    img_lp = QLabel()
                    img_lp.setPixmap(_pixmap_redondeado(ruta_lp, 190, radio=14))
                    img_lp.setAlignment(Qt.AlignCenter)
                    fila_imgs.addWidget(img_lp)
            col_img.addLayout(fila_imgs)

            lbl_cita = QLabel(citas_normativas.texto_cita_corta(clave_cita))
            lbl_cita.setWordWrap(True)
            lbl_cita.setAlignment(Qt.AlignCenter)
            lbl_cita.setToolTip(citas_normativas.texto_cita_html(clave_cita))
            ruta_pdf = citas_normativas.ruta_pdf(clave_cita)
            if ruta_pdf:
                lbl_cita.setStyleSheet(
                    "color:#eef2f8; font-size:8.2pt; font-weight:700; "
                    "text-decoration:underline;")
                lbl_cita.setCursor(Qt.PointingHandCursor)
                lbl_cita.setToolTip(
                    citas_normativas.texto_cita_html(clave_cita) +
                    "<p><i>Clic para abrir el manual PDF usado como fuente.</i></p>")
                lbl_cita.mousePressEvent = (
                    lambda ev, r=ruta_pdf: _abrir_pdf(r))
            else:
                lbl_cita.setStyleSheet("color:#8b96ab; font-size:8.2pt; font-weight:700;")
            col_img.addWidget(lbl_cita)

            fila.addLayout(col_img, 1)
            v_gb.addLayout(fila)
        gb.setLayout(v_gb)
        lay.addWidget(gb)

        gb2 = QGroupBox("Clasificación del suelo (opcional)")
        form2 = QFormLayout()
        self.sucs_combo = QComboBox()
        # Catalogo SUCS completo (ASTM D2487), ordenado de mas gravoso a
        # mas fino -- no solo los 17 con columna dummy propia en el
        # modelo. Los simbolos sin columna propia (SW, SP, SW-SM, etc.)
        # se mapean internamente a "Otro_SUCS" al predecir (ver
        # cbr_core.construir_vector_nacional).
        categorias_entrenadas = set(meta_nacional["sucs_categorias_frecuentes_agrupadas"])
        self.sucs_combo.addItems(cbr_core.ORDEN_SUCS_COMPLETO)
        for i, codigo in enumerate(cbr_core.ORDEN_SUCS_COMPLETO):
            if codigo not in categorias_entrenadas:
                self.sucs_combo.setItemData(
                    i, "Sin categoría propia en el modelo (<15 muestras de "
                       "entrenamiento), se agrupa como \"Otro_SUCS\" al predecir.",
                    Qt.ToolTipRole)
        self.sucs_combo.setCurrentText("Desconocido")
        self.aashto_edit = QLineEdit()
        self.aashto_edit.setPlaceholderText("ej. A-2-4(0)  (vacío = se imputa con la mediana)")
        self.aashto_edit.setStyleSheet(
            "font-family:'Consolas'; font-weight:700; letter-spacing:1px; color:#e0b355;")
        form2.addRow("Clasificación SUCS:", self.sucs_combo)
        form2.addRow("Código AASHTO:", self.aashto_edit)
        fila_sugerencia = QHBoxLayout()
        self.lbl_aashto_sugerido = QLabel()
        self.lbl_aashto_sugerido.setWordWrap(True)
        self.lbl_aashto_sugerido.setStyleSheet("font-size:8.2pt; color:#8b96ab;")
        fila_sugerencia.addWidget(self.lbl_aashto_sugerido, 1)
        self.btn_usar_sugerencia = QPushButton("Usar")
        self.btn_usar_sugerencia.setObjectName("secundario")
        self.btn_usar_sugerencia.setFixedWidth(70)
        self.btn_usar_sugerencia.clicked.connect(self._usar_aashto_sugerido)
        fila_sugerencia.addWidget(self.btn_usar_sugerencia)
        form2.addRow("", fila_sugerencia)
        gb2.setLayout(form2)
        lay.addWidget(gb2)

        lay.addStretch()

        self.sucs_combo.currentTextChanged.connect(self._actualizar)
        self.aashto_edit.textChanged.connect(self._actualizar)
        self._actualizar()

    def _actualizar(self):
        self.estado.suelo = {c: self.spins[c].value() for c in cbr_core.BASE_FEATURES}
        grava = self.spins["Grava_pct"].value()
        finos = self.spins["Finos_pct"].value()
        arena = 100.0 - grava - finos
        if arena < 0:
            self.lbl_arena.setText(
                f"⚠️ Arena = 100% − Grava − Finos = <b>{arena:.1f}%</b> (negativa). "
                f"Grava ({grava:.1f}%) + Finos ({finos:.1f}%) = {grava + finos:.1f}%, "
                "suman más del 100%, revise los valores ingresados.")
            self.lbl_arena.setStyleSheet(
                "font-size:8.5pt; padding-top:4px; color:#f85149; font-weight:700;")
        else:
            self.lbl_arena.setText(
                f"Arena (deducida) = 100% − Grava − Finos = <b>{arena:.1f}%</b>")
            self.lbl_arena.setStyleSheet("font-size:8.5pt; padding-top:4px; color:#8b96ab;")

        ll = self.spins["LL"].value()
        ip = self.spins["IP"].value()
        lp = ll - ip
        if lp < 0:
            self.lbl_lp.setText(
                f"⚠️ LP = LL − IP = <b>{lp:.1f}%</b> (negativo). "
                f"IP ({ip:.1f}%) no puede ser mayor que LL ({ll:.1f}%), revise los valores.")
            self.lbl_lp.setStyleSheet(
                "font-size:8.5pt; padding-top:4px; color:#f85149; font-weight:700;")
        else:
            self.lbl_lp.setText(f"LP (deducido) = LL − IP = <b>{lp:.1f}%</b>")
            self.lbl_lp.setStyleSheet("font-size:8.5pt; padding-top:4px; color:#8b96ab;")

        self._aashto_sugerido = cbr_core.clasificar_aashto_automatico(finos, ll, ip)
        self.lbl_aashto_sugerido.setText(
            f"💡 Clasificación AASHTO sugerida (calculada de Finos/LL/IP): "
            f"<b>{self._aashto_sugerido}</b>")

        self.estado.sucs_elegido = self.sucs_combo.currentText()
        self.estado.region_elegida = cbr_core.region_desde_departamento(
            self.estado.proyecto.get("departamento", ""),
            self.meta_nacional["region_categorias"])
        self.estado.aashto_texto = self.aashto_edit.text()
        self.actualizado.emit()

    def _usar_aashto_sugerido(self):
        sugerido = getattr(self, "_aashto_sugerido", "")
        if sugerido.startswith("A-1 / A-2 / A-3"):
            QMessageBox.information(
                self, "Sugerencia no aplicable",
                "Para suelos granulares (Finos ≤ 35%) el software no puede calcular el "
                "subgrupo AASHTO exacto (requiere % pasante malla N°10 y N°40, que no son "
                "datos de entrada de este software), ingrese el código manualmente si lo "
                "conoce del ensayo de laboratorio.")
            return
        self.aashto_edit.setText(sugerido)


# ============================================================================
# ETAPA 4 -- PREDICCIÓN (modelo principal, RF por defecto, + verificación cruzada MLP automática
# + capas de alerta opcionales colapsables)
# ============================================================================
class CajaResultado(QFrame):
    def __init__(self, titulo: str):
        super().__init__()
        self.setFrameShape(QFrame.Box)
        v = QVBoxLayout(self)
        t = QLabel(titulo)
        t.setStyleSheet("font-weight:700; font-size:10.5pt;")
        v.addWidget(t)
        self.valor = QLabel("-")
        self.valor.setStyleSheet("font-family:'Consolas'; font-size:17pt; font-weight:700;")
        v.addWidget(self.valor)
        self.detalle = QLabel()
        self.detalle.setWordWrap(True)
        v.addWidget(self.detalle)
        _pintar_caja(self, "neutro")

    def actualizar(self, texto_valor, texto_detalle, color_clave):
        self.valor.setText(texto_valor)
        self.detalle.setText(texto_detalle)
        _pintar_caja(self, color_clave)


class PanelColapsable(QWidget):
    """Panel secundario colapsable para las capas de alerta opcionales
    (costo-sensible / HBM) -- nunca protagonista, el usuario decide si lo
    expande."""

    def __init__(self, titulo: str):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.btn = QPushButton(f"▸ {titulo}")
        self.btn.setObjectName("secundario")
        self.btn.setCheckable(True)
        self.btn.clicked.connect(self._toggle)
        lay.addWidget(self.btn)
        self.contenido = QWidget()
        self.contenido.setVisible(False)
        lay.addWidget(self.contenido)
        self._titulo = titulo

    def _toggle(self, checked):
        self.contenido.setVisible(checked)
        flecha = "▾" if checked else "▸"
        self.btn.setText(f"{flecha} {self._titulo}")


def construir_tabla_requisitos(info: dict, cbr_eval: float | None,
                                ll: float | None, ip: float | None,
                                altitud: float | None,
                                tipo_proyecto: str | None = None) -> QGroupBox:
    """Construye el cuadro de una tabla de requisitos (sub-base/base/
    afirmado): 5 columnas (Ensayo, Norma, Req. <3000msnm, Req.
    ≥3000msnm, Estado). Estado se calcula SOLO para Limite Liquido,
    Indice de Plasticidad y CBR (son los 3 datos que el modelo SI
    tiene como input/prediccion); el resto queda marcado "No
    verificado" en vez de asumir que cumple. La columna de altitud
    que SI aplica al proyecto se resalta -- la que no aplica queda
    atenuada. Funcion compartida por Etapa4Prediccion (CBR de la
    Etapa 3) y Etapa8Dosificacion (clase de la Etapa 7; CBR de la cantera/mezcla)."""
    zona_alta = altitud is not None and altitud >= 3000
    gb = QGroupBox(info["titulo"])
    v = QVBoxLayout()
    tabla = QTableWidget(len(info["filas"]), 5)
    tabla.setHorizontalHeaderLabels(
        ["Ensayo", "Norma", "<3000 msnm", "≥3000 msnm", "Estado"])
    tabla.verticalHeader().setVisible(False)
    tabla.setEditTriggers(QTableWidget.NoEditTriggers)
    tabla.setSelectionMode(QTableWidget.NoSelection)
    tabla.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
    tabla.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
    col_aplica = 3 if zona_alta else 2
    for fila, (ensayo, norma, req_bajo, req_alto) in enumerate(info["filas"]):
        req_aplicable = req_alto if zona_alta else req_bajo
        estado_txt, estado_color = "No evaluado", "#8b96ab"
        valor_real = None
        if ensayo == "Límite Líquido" and ll is not None:
            valor_real = ll
            lim = float(req_aplicable.replace("%", "").replace(" máx.", "").strip())
            ok = ll <= lim
            estado_txt = f"LL={ll:g}% {'✓' if ok else '✗'}"
            estado_color = "#8fe0a0" if ok else "#f8a9a5"
        elif ensayo == "Índice de Plasticidad" and ip is not None:
            valor_real = ip
            if "-" in req_aplicable:
                lo, hi = [float(x.replace("%", "").strip()) for x in req_aplicable.split("-")]
                ok = lo <= ip <= hi
            else:
                lim = float(req_aplicable.replace("%", "").replace(" máx.", "").strip())
                ok = ip <= lim
            estado_txt = f"IP={ip:g}% {'✓' if ok else '✗'}"
            estado_color = "#8fe0a0" if ok else "#f8a9a5"
        elif ensayo.startswith("CBR") and cbr_eval is not None:
            # CORRECCION 2026-12-22 (2): 30 % rigido/adoquin, 40 % flexible
            lim = cbr_core.umbral_cbr_minimo_requisito(req_aplicable, tipo_proyecto)
            if lim is not None:
                ok = cbr_eval >= lim
                estado_txt = f"CBR={cbr_eval:.1f}% {'✓' if ok else '✗'}"
                estado_color = "#8fe0a0" if ok else "#f8a9a5"
        for col, texto in enumerate([ensayo, norma, req_bajo, req_alto]):
            it = QTableWidgetItem(texto)
            if col in (2, 3):
                if col == col_aplica:
                    it.setForeground(QColor("#f3c98a"))
                    it.setBackground(QColor(224, 179, 85, 45))
                    f = it.font(); f.setBold(True); it.setFont(f)
                else:
                    it.setForeground(QColor("#5b6472"))
            else:
                it.setForeground(QColor("#eef2f8"))
            tabla.setItem(fila, col, it)
        it_estado = QTableWidgetItem(estado_txt)
        it_estado.setForeground(QColor(estado_color))
        f = it_estado.font(); f.setBold(True); it_estado.setFont(f)
        tabla.setItem(fila, 4, it_estado)
    tabla.setFixedHeight(28 * (len(info["filas"]) + 1))
    v.addWidget(tabla)
    if altitud is not None:
        lbl_alt = QLabel(
            f"Altitud del proyecto: {altitud:g} msnm, columna aplicable resaltada: "
            f"{'≥3000 msnm' if zona_alta else '<3000 msnm'}.")
        lbl_alt.setStyleSheet("color:#e0b355; font-size:7.8pt; font-weight:600;")
        v.addWidget(lbl_alt)
    lbl_fuente = QLabel(info["fuente"] + (f" {info.get('nota','')}" if info.get("nota") else ""))
    lbl_fuente.setWordWrap(True)
    lbl_fuente.setStyleSheet("color:#8b96ab; font-size:7.5pt; padding-top:2px;")
    v.addWidget(lbl_fuente)
    gb.setLayout(v)
    return gb


def _tablas_requisitos_por_tipo_proyecto(tipo_proyecto: str) -> list[dict]:
    """Misma regla de seleccion de tablas (sub-base/base/afirmado) usada
    en Etapa4 y Etapa8 -- centralizada aqui para que no se desincronicen."""
    if tipo_proyecto == "Afirmado (vía no pavimentada)":
        return [cbr_core.REQUISITOS_CALIDAD_AFIRMADO]
    if tipo_proyecto == "Pavimento Rígido":
        return [cbr_core.REQUISITOS_CALIDAD_SUBBASE]
    return [cbr_core.REQUISITOS_CALIDAD_SUBBASE, cbr_core.REQUISITOS_CALIDAD_BASE]


class Etapa4Prediccion(QWidget):
    irADosificacion = pyqtSignal()

    def __init__(self, estado: EstadoApp, recursos_nac: dict, recursos_reg: dict):
        super().__init__()
        self.estado = estado
        self.recursos_nac = recursos_nac
        self.recursos_reg = recursos_reg
        lay = QVBoxLayout(self)

        form_tipo = QFormLayout()
        self.combo_proposito = QComboBox()
        self.combo_proposito.addItems([
            "Subrasante (diseño directo del pavimento)",
            "Material de cantera (sub-base, base o afirmado)",
        ])
        def _al_cambiar_proposito(t):
            self.estado.proposito = t
            self._actualizar_requisitos_cantera()

        self.combo_proposito.currentTextChanged.connect(_al_cambiar_proposito)
        self.estado.proposito = self.combo_proposito.currentText()
        form_tipo.addRow("¿Qué estás evaluando?:", self.combo_proposito)
        self.combo_tipo_proyecto = QComboBox()
        self.combo_tipo_proyecto.addItems(cbr_core.TIPOS_PROYECTO_URBANO)

        def _al_cambiar_tipo_proyecto(t):
            self.estado.tipo_proyecto = t
            self._actualizar_requisitos_cantera()

        self.combo_tipo_proyecto.currentTextChanged.connect(_al_cambiar_tipo_proyecto)
        self.estado.tipo_proyecto = self.combo_tipo_proyecto.currentText()
        form_tipo.addRow("Tipo de proyecto (afecta el umbral de sub-base, CE.010):",
                          self.combo_tipo_proyecto)
        lay.addLayout(form_tipo)

        self.btn_predecir = QPushButton("📊 PREDECIR CBR")
        self.btn_predecir.clicked.connect(self._predecir)
        lay.addWidget(self.btn_predecir)

        cols = QHBoxLayout()
        self.caja_95 = CajaResultado("CBR @ 95% DE LA MDS")
        cols.addWidget(self.caja_95, 1)
        self.caja_100 = CajaResultado("CBR @ 100% DE LA MDS")
        self.caja_100.setVisible(False)
        cols.addWidget(self.caja_100, 1)
        lay.addLayout(cols)

        self.lbl_cual_es_principal = QLabel()
        self.lbl_cual_es_principal.setWordWrap(True)
        self.lbl_cual_es_principal.setStyleSheet(
            "color:#8b96ab; font-size:8pt; font-style:italic; padding:2px;")
        lay.addWidget(self.lbl_cual_es_principal)

        self.btn_ir_dosificacion = QPushButton(
            "✅ CBR@100% califica como cantera potencial. Ir a Etapa 7 (Dosificación)")
        self.btn_ir_dosificacion.setObjectName("secundario")
        self.btn_ir_dosificacion.setVisible(False)
        self.btn_ir_dosificacion.clicked.connect(self.irADosificacion.emit)
        lay.addWidget(self.btn_ir_dosificacion)

        cols2 = QHBoxLayout()
        self.caja_mlp = CajaResultado("VERIFICACIÓN CRUZADA AUTOMÁTICA: MLP (64,32)")
        self.caja_mlp.setVisible(False)
        cols2.addWidget(self.caja_mlp, 1)
        lay.addLayout(cols2)

        self.lbl_restriccion = QLabel()
        self.lbl_restriccion.setWordWrap(True)
        self.lbl_restriccion.setStyleSheet(
            "color:#f8a9a5; background:rgba(248,81,73,0.12); border-radius:4px; padding:8px; font-weight:600;")
        self.lbl_restriccion.setVisible(False)
        lay.addWidget(self.lbl_restriccion)

        gb_cuadro = QGroupBox("Cuadro 4.11: Categorías de Subrasante (MTC)")
        v_cuadro = QVBoxLayout()
        self.lbl_accion_categoria = QLabel()
        self.lbl_accion_categoria.setWordWrap(True)
        v_cuadro.addWidget(self.lbl_accion_categoria)
        self.tabla_categorias = QTableWidget(6, 2)
        self.tabla_categorias.setHorizontalHeaderLabels(["Categoría de Subrasante", "CBR"])
        self.tabla_categorias.verticalHeader().setVisible(False)
        self.tabla_categorias.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla_categorias.setSelectionMode(QTableWidget.NoSelection)
        self.tabla_categorias.setAlternatingRowColors(True)
        self.tabla_categorias.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabla_categorias.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for fila, (cat, rango) in enumerate(cbr_core.CUADRO_12_4_FILAS):
            it0, it1 = QTableWidgetItem(cat), QTableWidgetItem(rango)
            it0.setForeground(QColor("#eef2f8"))
            it1.setForeground(QColor("#eef2f8"))
            self.tabla_categorias.setItem(fila, 0, it0)
            self.tabla_categorias.setItem(fila, 1, it1)
        self.tabla_categorias.setFixedHeight(220)
        v_cuadro.addWidget(self.tabla_categorias)
        ruta_pdf_cuadro = citas_normativas._MANUALES_DIR / "MANUAL DE CARRETERAS SUELOS Y PAVIMENTOS RD 10-2014.pdf"
        lbl_fuente = QLabel(
            "Fuente: Manual de Carreteras \"Suelos, Geología, Geotecnia y Pavimentos\" "
            "(RD N° 10-2014-MTC/14, Sección: Suelos y Pavimentos), Cuadro 4.11, pág. 35.")
        lbl_fuente.setWordWrap(True)
        if ruta_pdf_cuadro.exists():
            lbl_fuente.setStyleSheet(
                "color:#eef2f8; font-size:7.8pt; font-weight:700; text-decoration:underline;")
            lbl_fuente.setCursor(Qt.PointingHandCursor)
            lbl_fuente.setToolTip("Clic para abrir el manual PDF usado como fuente (pág. 35).")
            lbl_fuente.mousePressEvent = (lambda ev, r=ruta_pdf_cuadro: _abrir_pdf(r))
        else:
            lbl_fuente.setStyleSheet("color:#8b96ab; font-size:7.8pt;")
        v_cuadro.addWidget(lbl_fuente)
        gb_cuadro.setLayout(v_cuadro)
        lay.addWidget(gb_cuadro)

        # self.lbl_gi: diagnostico interno del GI imputado/extraido -- se
        # sigue actualizando (lo usa _predecir) pero ya NO se agrega al
        # layout, a criterio de diseno (no aporta a esta pantalla).
        self.lbl_gi = QLabel()

        self.gb_requisitos_cantera = QGroupBox(
            "Requisitos de calidad: Sub-base / Base / Afirmado granular")
        self.gb_requisitos_cantera.setVisible(False)
        v_req = QVBoxLayout()
        self.v_tablas_requisitos = QVBoxLayout()
        v_req.addLayout(self.v_tablas_requisitos)
        self.gb_requisitos_cantera.setLayout(v_req)
        lay.addWidget(self.gb_requisitos_cantera)

        lay.addStretch()

    def _actualizar_requisitos_cantera(self):
        while self.v_tablas_requisitos.count():
            item = self.v_tablas_requisitos.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        proposito = self.combo_proposito.currentText()
        pred = self.estado.prediccion
        if not proposito.startswith("Material de cantera") or not pred or "cbr_100" not in pred:
            self.gb_requisitos_cantera.setVisible(False)
            return
        self.gb_requisitos_cantera.setVisible(True)

        cbr_100 = pred["cbr_100"]
        ll = self.estado.suelo.get("LL")
        ip = self.estado.suelo.get("IP")
        altitud = self.estado.proyecto.get("altitud")
        tipo_proyecto = self.estado.tipo_proyecto
        for info in _tablas_requisitos_por_tipo_proyecto(tipo_proyecto):
            self.v_tablas_requisitos.addWidget(
                construir_tabla_requisitos(info, cbr_100, ll, ip, altitud, tipo_proyecto))

    def _predecir(self):
        e = self.estado
        if not e.suelo:
            QMessageBox.warning(self, "Falta información", "Complete primero la Etapa 2 (Suelo).")
            return

        valores = e.suelo
        es_regional = cbr_core.ALCANCES[e.alcance_nombre] is not None
        resultado = {"es_regional": es_regional}

        if es_regional:
            clave = cbr_core.ALCANCES[e.alcance_nombre]
            rec = self.recursos_reg[clave]
            meta = rec["metadata"]
            X = cbr_core.construir_vector_regional(valores, meta)
            cbr_gb = float(rec["gb"].predict(X)[0])
            mae_gb = meta["mae_validacion_logocv"]
            r2_gb = meta["r2_validacion_logocv"]
            resultado.update(gb=cbr_gb, mae_gb=mae_gb, r2_gb=r2_gb, mlp=None)
            rangos_activos = meta["rangos_confianza_region"]
            self.lbl_gi.setText("Modo regional: no se usa GI/SUCS/Región ni verificación cruzada MLP.")
        else:
            meta = self.recursos_nac["metadata"]
            gi_valor = cbr_core.extraer_gi(e.aashto_texto)
            gi_imputado = gi_valor is None
            if gi_imputado:
                gi_valor = meta["gi_mediana_imputacion"]
            e.region_elegida = cbr_core.region_desde_departamento(
                e.proyecto.get("departamento", ""), meta["region_categorias"])
            X = cbr_core.construir_vector_nacional(
                valores, e.sucs_elegido, e.region_elegida, gi_valor, meta)

            cbr_gb = float(self.recursos_nac["gb_oficial"].predict(X)[0])
            mae_gb, r2_gb = cbr_core.MAE_NACIONAL_GB, cbr_core.R2_NACIONAL_GB

            # Verificacion cruzada: el MLP SIEMPRE se calcula en segundo plano.
            cbr_mlp = float(self.recursos_nac["mlp"].predict(X)[0])
            mostrar_mlp = cbr_gb < UMBRAL_CRUCE_MLP

            meta_100 = self.recursos_nac["metadata_cbr100"]
            if meta_100 is not None and self.recursos_nac["gb_cbr100"] is not None:
                X_100 = cbr_core.construir_vector_nacional(
                    valores, e.sucs_elegido, e.region_elegida, gi_valor, meta_100)
                cbr_100 = float(self.recursos_nac["gb_cbr100"].predict(X_100)[0])
                resultado["cbr_100"] = cbr_100
                resultado["meta_100"] = meta_100

            resultado.update(
                gb=cbr_gb, mae_gb=mae_gb, r2_gb=r2_gb,
                mlp=cbr_mlp if mostrar_mlp else None,
                mlp_calculado=cbr_mlp, mostrar_mlp=mostrar_mlp,
                mae_mlp=cbr_core.MAE_MLP, r2_mlp=cbr_core.R2_MLP,
                gi_imputado=gi_imputado, gi_valor=gi_valor)
            rangos_activos = meta["rangos_confianza"]

            if gi_imputado:
                self.lbl_gi.setText(
                    f"GI imputado con la mediana del entrenamiento (GI = {gi_valor:.1f}) "
                    "porque no se ingresó código AASHTO válido.")
            else:
                self.lbl_gi.setText(f"GI extraído del código AASHTO ingresado: {gi_valor:.1f}.")

        categoria = cbr_core.categoria_mtc(resultado["gb"])
        resultado["categoria"] = categoria
        color = "rojo" if resultado["gb"] < 6 else ("amarillo" if resultado["gb"] < 10 else "verde")
        self.caja_95.actualizar(
            f"{resultado['gb']:.1f} %",
            f"Categoría MTC: <b>{categoria}</b>",
            color)

        proposito = self.combo_proposito.currentText()
        if not es_regional and "cbr_100" in resultado:
            cbr_100 = resultado["cbr_100"]
            meta_100 = resultado["meta_100"]
            color_100 = "rojo" if cbr_100 < 6 else ("amarillo" if cbr_100 < 10 else "verde")
            self.caja_100.setVisible(True)
            self.caja_100.actualizar(
                f"{cbr_100:.1f} %",
                "Solo usar este valor cuando se evalúa material de cantera.",
                color_100)
            if proposito.startswith("Material de cantera"):
                self.lbl_cual_es_principal.setText(
                    "👉 Propósito seleccionado: material de cantera, el valor relevante para "
                    "verificar sub-base/base (umbrales 30/40/80/100%) es el de la derecha (CBR@100%), "
                    "no el de la izquierda.")
            else:
                self.lbl_cual_es_principal.setText(
                    "👉 Propósito seleccionado: subrasante, el valor relevante para el diseño "
                    "directo del pavimento es el de la izquierda (CBR@95%, Manual de Carreteras RD 10-2014, pág. 35).")
            self.btn_ir_dosificacion.setVisible(cbr_100 >= 30)
        else:
            self.caja_100.setVisible(False)
            self.btn_ir_dosificacion.setVisible(False)
            self.lbl_cual_es_principal.setText(
                "" if es_regional else "")

        idx_cat = cbr_core.indice_categoria_mtc(resultado["gb"])
        for fila in range(self.tabla_categorias.rowCount()):
            for col in range(2):
                item = self.tabla_categorias.item(fila, col)
                if fila == idx_cat:
                    item.setBackground(QColor(224, 179, 85, 60))
                    item.setForeground(QColor("#f3c98a"))
                    f = item.font(); f.setBold(True); item.setFont(f)
                else:
                    item.setBackground(QColor(0, 0, 0, 0))
                    item.setForeground(QColor("#eef2f8"))
                    f = item.font(); f.setBold(False); item.setFont(f)
        self.lbl_accion_categoria.setText(cbr_core.texto_accion_categoria(
            resultado["gb"], tipo_proyecto=getattr(self.estado, "tipo_proyecto", None)))

        if not es_regional and resultado.get("mostrar_mlp"):
            cat_mlp = cbr_core.categoria_mtc(resultado["mlp"])
            color_mlp = "rojo" if resultado["mlp"] < 6 else ("amarillo" if resultado["mlp"] < 10 else "verde")
            self.caja_mlp.setVisible(True)
            self.caja_mlp.actualizar(
                f"{resultado['mlp']:.1f} %  (± {cbr_core.fmt(cbr_core.MAE_MLP, '.2f')} pts)",
                f"Categoría MTC (MLP): <b>{cat_mlp}</b> · "
                f"R² LOGO-CV = {cbr_core.fmt(cbr_core.R2_MLP)}. Se muestra automáticamente porque "
                f"{cbr_core.nombre_modelo_principal()} predijo CBR menor a {UMBRAL_CRUCE_MLP:.0f}% (zona de riesgo).",
                color_mlp)
            tipo_s = cbr_core.es_s0_o_s1(cat_mlp)
            if tipo_s:
                self.lbl_restriccion.setVisible(True)
                self.lbl_restriccion.setText(cbr_core.TEXTO_RESTRICCION_S0_S1.format(categoria=cat_mlp))
            else:
                self.lbl_restriccion.setVisible(False)
        else:
            self.caja_mlp.setVisible(False)
            self.lbl_restriccion.setVisible(False)

        resultado["rangos_activos"] = rangos_activos
        self.estado.avisos_extrapolacion = cbr_core.chequear_extrapolacion(valores, rangos_activos)
        self.estado.prediccion = resultado
        self._actualizar_requisitos_cantera()


# ============================================================================
# ETAPA 5 -- LIMITACIONES (texto obligatorio + extrapolación)
# ============================================================================
class Etapa5Limitaciones(QWidget):
    def __init__(self, estado: EstadoApp):
        super().__init__()
        self.estado = estado
        lay = QVBoxLayout(self)

        gb = QGroupBox("Limitación obligatoria (se muestra siempre, en todo reporte)")
        v = QVBoxLayout()
        lbl = QLabel(cbr_core.TEXTO_LIMITACION_OBLIGATORIO)
        lbl.setWordWrap(True)
        v.addWidget(lbl)
        gb.setLayout(v)
        lay.addWidget(gb)

        gb3 = QGroupBox(f"Validación real del modelo oficial (LOGO-CV, N = {cbr_core.N_NACIONAL_GB})")
        v3 = QVBoxLayout()
        lbl_grafico = QLabel(
            "Gráfico de paridad (CBR medido vs. predicho) sobre todas las predicciones "
            "LOGO-CV. A la derecha, el cuadro de métricas oficial del modelo y dos "
            "comparaciones de referencia frente a formas de inflar artificialmente el "
            "R², ninguna de las dos reemplaza al modelo oficial.")
        lbl_grafico.setWordWrap(True)
        v3.addWidget(lbl_grafico)

        cols_graf = QHBoxLayout()
        col_g1 = QVBoxLayout()
        lbl_g1 = QLabel("Gráfico 1: Paridad medido vs. predicho")
        lbl_g1.setStyleSheet("color:#e0b355; font-weight:700;")
        col_g1.addWidget(lbl_g1)
        img_paridad = QLabel()
        ruta_png = ASSETS_DIR / "paridad_gb_oficial_logocv.png"
        if ruta_png.exists():
            from PyQt5.QtGui import QPixmap
            pix = QPixmap(str(ruta_png)).scaledToWidth(900, Qt.SmoothTransformation)
            img_paridad.setPixmap(pix)
        col_g1.addWidget(img_paridad)
        cols_graf.addLayout(col_g1)

        DORADO = "#e0b355"
        col_res = QVBoxLayout()
        lbl_res_titulo = QLabel("Resultados de los modelos:")
        lbl_res_titulo.setAlignment(Qt.AlignCenter)
        lbl_res_titulo.setStyleSheet(
            f"background:{DORADO}; color:#1a1a1a; font-weight:700; font-size:18px; "
            "padding:14px; border-radius:4px;")
        col_res.addWidget(lbl_res_titulo)

        lbl_metricas = QLabel(
            ("DEMOSTRACIÓN (datos sintéticos)\n" if cbr_core.ES_DEMOSTRACION else "") +
            f"{cbr_core.nombre_modelo_principal(con_clase=True)} oficial\n"
            f"LOGO-CV, N = {cbr_core.N_NACIONAL_GB}\n"
            f"R² = {cbr_core.fmt(cbr_core.R2_NACIONAL_GB)}\n"
            f"RMSE = {cbr_core.fmt(cbr_core.RMSE_NACIONAL_GB, '.2f')} %\n"
            f"MAE = {cbr_core.fmt(cbr_core.MAE_NACIONAL_GB, '.2f')} %")
        lbl_metricas.setStyleSheet(
            "background:white; color:#111; font-family:'Consolas','Courier New',monospace; "
            "font-size:16px; padding:16px; border:1px solid #888;")
        col_res.addWidget(lbl_metricas)
        col_res.addSpacing(14)

        lbl_r2_circular = QLabel(f"R² selección circular de grupos = {cbr_core.fmt(cbr_core.R2_SELECCION_CIRCULAR)}")
        lbl_r2_circular.setWordWrap(True)
        lbl_r2_circular.setAlignment(Qt.AlignCenter)
        lbl_r2_circular.setStyleSheet(
            f"background:{DORADO}; color:#1a1a1a; font-weight:700; font-size:17px; "
            "padding:18px; border-radius:4px;")
        col_res.addWidget(lbl_r2_circular)
        col_res.addSpacing(10)

        lbl_r2_sinlogo = QLabel(f"R² K-Fold aleatorio = {cbr_core.fmt(cbr_core.R2_KFOLD_ALEATORIO)}")
        lbl_r2_sinlogo.setWordWrap(True)
        lbl_r2_sinlogo.setAlignment(Qt.AlignCenter)
        lbl_r2_sinlogo.setStyleSheet(
            f"background:{DORADO}; color:#1a1a1a; font-weight:700; font-size:17px; "
            "padding:18px; border-radius:4px;")
        col_res.addWidget(lbl_r2_sinlogo)
        col_res.addStretch()
        cols_graf.addLayout(col_res)

        v3.addLayout(cols_graf)
        gb3.setLayout(v3)
        lay.addWidget(gb3)

        lay.addStretch()

    def refrescar(self):
        pass


# ============================================================================
# ETAPA 6 -- REPORTE (PDF via reportlab)
# ============================================================================
class Etapa6Reporte(QWidget):
    def __init__(self, estado: EstadoApp):
        super().__init__()
        self.estado = estado
        lay = QVBoxLayout(self)

        gb_exp = QGroupBox("Exportar ficha técnica del caso")
        v_exp = QVBoxLayout()
        info = QLabel(
            "Compila en un documento PDF el proyecto, los 6 parámetros de "
            "laboratorio ingresados, el resultado del modelo, el Cuadro 4.11 "
            "con la categoría obtenida, los avisos de extrapolación respecto "
            "al rango de entrenamiento y la limitación metodológica que debe "
            "acompañar siempre a una predicción por aprendizaje automático.")
        info.setWordWrap(True)
        v_exp.addWidget(info)

        self.btn_pdf = QPushButton("📑 Exportar ficha técnica (PDF)")
        self.btn_pdf.clicked.connect(self._generar)
        v_exp.addWidget(self.btn_pdf)
        gb_exp.setLayout(v_exp)
        lay.addWidget(gb_exp)

        gb_prev = QGroupBox("Vista previa del contenido generado")
        v_prev = QVBoxLayout()
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        v_prev.addWidget(self.preview)
        gb_prev.setLayout(v_prev)
        lay.addWidget(gb_prev)
        lay.addStretch()

    def _generar(self):
        e = self.estado
        if not e.prediccion:
            QMessageBox.warning(self, "Falta información",
                                 "Primero prediga en la Etapa 3 (Predicción).")
            return
        pr = e.prediccion
        contexto = {
            "proyecto": e.proyecto,
            "suelo": e.suelo,
            "sucs": e.sucs_elegido if not pr.get("es_regional") else "No aplica (modo regional)",
            "aashto": e.aashto_texto or "No especificado",
            "alcance": e.alcance_nombre,
            "es_regional": pr.get("es_regional", False),
            "prediccion": {
                "gb": pr.get("gb"), "mae_gb": pr.get("mae_gb"), "r2_gb": pr.get("r2_gb"),
                "mlp": pr.get("mlp"), "mae_mlp": pr.get("mae_mlp"), "r2_mlp": pr.get("r2_mlp"),
                "categoria": pr.get("categoria"),
                "accion_categoria": cbr_core.texto_accion_categoria(
                    pr.get("gb"), tipo_proyecto=e.tipo_proyecto) if pr.get("gb") is not None else None,
                "restriccion": (
                    cbr_core.TEXTO_RESTRICCION_S0_S1.format(
                        categoria=cbr_core.categoria_mtc(pr["mlp"]))
                    if pr.get("mlp") is not None and
                    cbr_core.es_s0_o_s1(cbr_core.categoria_mtc(pr["mlp"])) else None),
            },
            "avisos_extrapolacion": e.avisos_extrapolacion,
            "limitacion_texto": cbr_core.TEXTO_LIMITACION_OBLIGATORIO,
            "criterios_complementarios": [
                c for c in (
                    cbr_core.TEXTO_COMPACTACION_95,
                    cbr_core.texto_napa_freatica(pr["gb"]) if pr.get("gb") is not None else None,
                ) if c is not None],
            "proposito": e.proposito,
            "tipo_proyecto": e.tipo_proyecto,
            "texto_atencion_calicatas": cbr_core.TEXTO_ATENCION_CALICATAS,
            "imda_veh_dia": e.imda_veh_dia,
            "carriles_por_sentido": e.carriles_por_sentido,
            "longitud_tramo_km": e.longitud_tramo_km,
            "texto_cantera_vs_subrasante": cbr_core.TEXTO_CANTERA_VS_SUBRASANTE,
            "referencias_apa7": cbr_core.REFERENCIAS_APA7,
        }

        altitud = (e.proyecto or {}).get("altitud")
        cbr_para_aptitud = pr.get("cbr_100", pr.get("gb"))
        # Misma regla que Etapa 4 (UI): un pavimento RIGIDO solo muestra
        # Sub-base (no lleva base granular aparte); Afirmado solo muestra
        # su propia tabla; Flexible/Adoquinado muestran ambas.
        if e.tipo_proyecto == "Afirmado (vía no pavimentada)":
            capa_objetivo_pdf = "afirmado"
        elif e.tipo_proyecto == "Pavimento Rígido":
            capa_objetivo_pdf = "subbase"
        else:
            capa_objetivo_pdf = "ambas"
        # CORRECCION 2026-12-22 (6): igual que la pantalla (Etapa 3,
        # _actualizar_requisitos_cantera), la aptitud de capas y las tablas de
        # requisitos de cantera solo se imprimen si el proposito es "Material
        # de cantera" y hay CBR@100 % (modelo nacional). Con proposito
        # subrasante, no.
        _es_cantera_pdf = (e.proposito.startswith("Material de cantera")
                           and "cbr_100" in pr)
        contexto["exploracion"] = {
            "aptitud_capas": (cbr_core.aptitud_capas_por_cbr(
                cbr_para_aptitud, e.tipo_proyecto, e.suelo.get("IP"), e.suelo.get("LL"),
                altitud, capa_objetivo=capa_objetivo_pdf if capa_objetivo_pdf != "afirmado" else "subbase")
                if _es_cantera_pdf else []),
            "cbr_usado_aptitud": cbr_para_aptitud,
            "tipo_proyecto": e.tipo_proyecto,
            "huso_letra": "A" if (altitud or 0) >= 3000 else "B",
            "altitud": altitud,
        }
        if not _es_cantera_pdf:
            contexto["requisitos_calidad_tablas"] = []
        elif capa_objetivo_pdf == "afirmado":
            contexto["requisitos_calidad_tablas"] = [cbr_core.REQUISITOS_CALIDAD_AFIRMADO]
        elif capa_objetivo_pdf == "subbase":
            contexto["requisitos_calidad_tablas"] = [cbr_core.REQUISITOS_CALIDAD_SUBBASE]
        else:
            contexto["requisitos_calidad_tablas"] = [
                cbr_core.REQUISITOS_CALIDAD_SUBBASE, cbr_core.REQUISITOS_CALIDAD_BASE]
        contexto["ll_suelo"] = e.suelo.get("LL")
        contexto["ip_suelo"] = e.suelo.get("IP")

        contexto["frecuencia_cbr_km"] = cbr_core.FRECUENCIA_CBR_KM
        if e.imda_veh_dia:
            contexto["calicatas_calculadas"] = cbr_core.calicatas_requeridas(
                e.imda_veh_dia, e.carriles_por_sentido, e.longitud_tramo_km)
            contexto["ensayos_cbr_calculados"] = cbr_core.ensayos_cbr_requeridos(
                e.imda_veh_dia, e.longitud_tramo_km)
            contexto["texto_recomendacion_exploracion"] = cbr_core.texto_recomendacion_exploracion(
                e.imda_veh_dia, e.carriles_por_sentido, e.longitud_tramo_km,
                contexto["calicatas_calculadas"], contexto["ensayos_cbr_calculados"])
        contexto["texto_recomendacion_gradacion"] = cbr_core.texto_recomendacion_gradacion(
            e.proposito, e.tipo_proyecto,
            cbr_para_aptitud if e.proposito.startswith("Material de cantera") else pr.get("gb"), altitud,
            "A" if (altitud or 0) >= 3000 else "B")

        texto_preview = (
            f"GEOPREDICT CBR\n\nProyecto: {e.proyecto.get('nombre')}\n"
            f"Alcance: {e.alcance_nombre}\n\n"
            f"CBR principal ({cbr_core.nombre_modelo_principal()}): {pr.get('gb', 0):.1f} %, Categoría: {pr.get('categoria')}\n"
        )
        if pr.get("mlp") is not None:
            texto_preview += f"CBR verificación cruzada (MLP): {pr['mlp']:.1f} %\n"
        texto_preview += f"\n{cbr_core.TEXTO_LIMITACION_OBLIGATORIO}\n"
        self.preview.setPlainText(texto_preview)

        OUTPUT_DIR.mkdir(exist_ok=True)
        nombre_archivo = f"reporte_cbr_{(e.proyecto.get('nombre') or 'proyecto').replace(' ', '_')}.pdf"
        ruta, _ = QFileDialog.getSaveFileName(
            self, "Guardar Reporte (PDF)", str(OUTPUT_DIR / nombre_archivo), "Archivos PDF (*.pdf)")
        if not ruta:
            return
        logo_path = ASSETS_DIR / "logo.png"
        generar_pdf(ruta, contexto, logo_path=str(logo_path) if logo_path.exists() else None)
        resp = QMessageBox.information(
            self, "Reporte generado", f"Reporte guardado en:\n{ruta}\n\n¿Abrir la carpeta?",
            QMessageBox.Yes | QMessageBox.No)
        if resp == QMessageBox.Yes:
            try:
                import os
                os.startfile(str(Path(ruta).parent))
            except Exception:
                pass


# ============================================================================
# ETAPA 7 -- AFIRMADO (NAASRA): espesor de afirmado a partir del CBR de
# subrasante (tomado de la Etapa 4, o ingresado manualmente) y los Ejes
# Equivalentes (EE) de diseño. Formula verificada en
# afirmado/METODO_NAASRA.md (MTC, Manual de Carreteras: Suelos, Geología,
# Geotecnia y Pavimentos, Cap. 11 "Afirmado", seccion 11.2, pagina 138).
# Etapa ADICIONAL e independiente: no modifica el flujo de las etapas 1-6.
# ============================================================================
class Etapa7Afirmado(QWidget):
    def __init__(self, estado: EstadoApp):
        super().__init__()
        self.estado = estado
        lay = QVBoxLayout(self)

        info = QLabel(
            "Diseño de espesor de afirmado (pavimento no pavimentado) por el "
            "<b>método NAASRA</b> (National Association of Australian State Road "
            "Authorities, hoy AUSTROADS), adoptado por el Manual de Carreteras del "
            "MTC, Cap. 11 'Afirmado', sección 11.2. Válido para subrasantes con "
            "CBR mayor a 6% y tráfico de hasta 300,000 EE. La fórmula y su fuente se "
            "indican al pie de esta pantalla.")
        info.setWordWrap(True)
        info.setStyleSheet("color:#8b96ab; font-size:8.5pt; padding:4px;")
        lay.addWidget(info)

        gb = QGroupBox("Datos de entrada")
        form = QFormLayout()

        self.chk_usar_prediccion = QPushButton("⬇️ Usar CBR predicho en la Etapa 3")
        self.chk_usar_prediccion.setObjectName("secundario")
        self.chk_usar_prediccion.clicked.connect(self._usar_cbr_predicho)
        form.addRow("CBR de la Etapa 3:", self.chk_usar_prediccion)

        self.cbr_subrasante = _dspin(0.1, 100.0, 6.0, 0.5, 1, "%")
        form.addRow("CBR de subrasante (manual o copiado):", self.cbr_subrasante)

        self.ee_diseno = _dspin(1, 5_000_000, 50_000, 1000, 0, "EE")
        form.addRow("Ejes Equivalentes de diseño (EE):", self.ee_diseno)

        gb.setLayout(form)
        lay.addWidget(gb)

        self.btn_calcular = QPushButton("🛣️ CALCULAR ESPESOR DE AFIRMADO (MÉTODO NAASRA)")
        self.btn_calcular.clicked.connect(self._calcular)
        lay.addWidget(self.btn_calcular)

        self.caja_resultado = CajaResultado("ESPESOR DE AFIRMADO RECOMENDADO (NAASRA)")
        lay.addWidget(self.caja_resultado)

        self.lbl_advertencias = QLabel()
        self.lbl_advertencias.setWordWrap(True)
        self.lbl_advertencias.setStyleSheet(
            "color:#f0d896; background:rgba(227,179,65,0.12); border-radius:4px; padding:8px;")
        self.lbl_advertencias.setVisible(False)
        lay.addWidget(self.lbl_advertencias)

        self.canvas_seccion = None
        self.contenedor_seccion = QVBoxLayout()
        lay.addLayout(self.contenedor_seccion)

        self.lbl_formula = QLabel(
            "Fórmula: e = [219 − 211·log10(CBR) + 58·(log10(CBR))²] · log10(EE / 120), "
            "e en mm. Fuente: Manual de Carreteras MTC, Cap. 11 'Afirmado', sección 11.2 "
            "(página 119 del manual, RD 10-2014).")
        self.lbl_formula.setWordWrap(True)
        self.lbl_formula.setStyleSheet("color:#8b96ab; font-size:8pt; padding:4px;")
        lay.addWidget(self.lbl_formula)
        lay.addStretch()

    def _usar_cbr_predicho(self):
        pr = self.estado.prediccion
        if not pr or pr.get("gb") is None:
            QMessageBox.information(
                self, "Sin predicción disponible",
                "Aún no hay un CBR predicho en la Etapa 3. Complete esa etapa primero, "
                "o ingrese el CBR manualmente en este formulario.")
            return
        self.cbr_subrasante.setValue(round(float(pr["gb"]), 1))

    def _calcular(self):
        cbr = self.cbr_subrasante.value()
        ee = self.ee_diseno.value()
        try:
            resultado = calcular_espesor_afirmado(cbr, ee)
        except ValueError as exc:
            QMessageBox.warning(self, "Datos inválidos", str(exc))
            return

        color = "rojo" if resultado.advertencias and resultado.cbr < 6 else (
            "amarillo" if resultado.advertencias else "verde")
        self.caja_resultado.actualizar(
            f"{resultado.espesor_diseno_mm:.0f} mm" + (" (referencial)" if resultado.referencial else ""),
            f"CBR = {resultado.cbr:.1f}% · EE = {resultado.ee:,.0f} "
            f"· Espesor de fórmula sin acotar = {resultado.espesor_formula_mm:.1f} mm",
            color)

        if resultado.advertencias:
            self.lbl_advertencias.setVisible(True)
            self.lbl_advertencias.setText(
                "⚠️ " + "<br>⚠️ ".join(resultado.advertencias))
        else:
            self.lbl_advertencias.setVisible(False)

        if self.canvas_seccion is not None:
            self.contenedor_seccion.removeWidget(self.canvas_seccion)
            self.canvas_seccion.setParent(None)
        fig = _figura_seccion_afirmado(resultado.espesor_diseno_mm)
        self.canvas_seccion = FigureCanvasQTAgg(fig)
        self.canvas_seccion.setFixedHeight(320)
        self.contenedor_seccion.addWidget(self.canvas_seccion)


# ============================================================================
# ETAPA 8 -- DOSIFICACION DE SUB-BASE/BASE GRANULAR (flujo de 2 pasos)
# ============================================================================
class _TablaCurva(QWidget):
    """Formulario compacto: % que pasa por cada tamiz + LL/LP (opcional) de
    UN material, en un QFormLayout con QDoubleSpinBox."""

    def __init__(self, titulo_material: str, valores_defecto: dict | None = None):
        super().__init__()
        valores_defecto = valores_defecto or {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        gb = QGroupBox(titulo_material)
        v_gb = QVBoxLayout()

        self.btn_importar = QPushButton("📂 Importar desde Excel (plantilla GRA/LIMITES)")
        self.btn_importar.setObjectName("secundario")
        self.btn_importar.clicked.connect(self._importar_excel)
        v_gb.addWidget(self.btn_importar)

        form = QFormLayout()
        self.spins_tamiz = {}
        for t in dosif.TAMICES:
            sp = _dspin(0.0, 100.0, valores_defecto.get(t, 100.0), 0.5, 1, "%")
            form.addRow(f"Pasa {t}:", sp)
            self.spins_tamiz[t] = sp
        self.ll = _dspin(0.0, 100.0, valores_defecto.get("LL", 0.0), 0.5, 1, "%")
        self.lp = _dspin(0.0, 100.0, valores_defecto.get("LP", 0.0), 0.5, 1, "%")
        self.sin_plasticidad = QPushButton("Marcar como NO PLASTICO (IP=0)")
        self.sin_plasticidad.setObjectName("secundario")
        self.sin_plasticidad.setCheckable(True)
        form.addRow("Límite Líquido LL:", self.ll)
        form.addRow("Límite Plástico LP:", self.lp)
        form.addRow("", self.sin_plasticidad)
        self.och = _dspin(0.0, 50.0, valores_defecto.get("OCH_pct", 0.0), 0.1, 1, "%")
        self.mds = _dspin(0.0, 3.0, valores_defecto.get("MDS_gr_cm3", 0.0), 0.01, 2, "gr/cm³")
        form.addRow("OCH (Proctor):", self.och)
        form.addRow("MDS (Proctor):", self.mds)
        lbl_och_nota = QLabel(
            "OCH/MDS vienen con un valor TÍPICO de referencia precargado (según sea cantera "
            "granular o ligante arcilloso) para que la estimación de CBR de la mezcla "
            "funcione de inmediato, reemplácelos por el dato real de su ensayo Proctor en "
            "cuanto lo tenga, son solo un punto de partida aproximado, no un dato medido. "
            "Póngalos en 0 si prefiere que el software solo verifique granulometría y "
            "plasticidad, sin estimar CBR.")
        lbl_och_nota.setWordWrap(True)
        lbl_och_nota.setStyleSheet("color:#8b96ab; font-size:7.8pt;")
        form.addRow("", lbl_och_nota)
        v_gb.addLayout(form)
        gb.setLayout(v_gb)
        lay.addWidget(gb)

    def _importar_excel(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Importar granulometría y límites desde Excel", "",
            "Excel (*.xlsx)")
        if not ruta:
            return
        from granulometria_curva import importar_plantilla_excel
        try:
            datos = importar_plantilla_excel(ruta)
        except ValueError as exc:
            QMessageBox.warning(self, "No se pudo importar", str(exc))
            return
        for t, v in datos["pasa"].items():
            if t in self.spins_tamiz:
                self.spins_tamiz[t].setValue(v)
        if datos["LL"] is not None:
            self.ll.setValue(datos["LL"])
        if datos["LP"] is not None:
            self.lp.setValue(datos["LP"])
        self.sin_plasticidad.setChecked(False)
        QMessageBox.information(self, "Importado",
                                 "Granulometría y límites importados correctamente desde el Excel.")

    def a_material(self, nombre: str) -> "dosif.Material":
        pasa = {t: sp.value() for t, sp in self.spins_tamiz.items()}
        och = self.och.value() or None
        mds = self.mds.value() or None
        if self.sin_plasticidad.isChecked():
            return dosif.Material(nombre=nombre, pasa=pasa, LL=None, LP=None, IP=0.0,
                                   OCH_pct=och, MDS_gr_cm3=mds)
        return dosif.Material(nombre=nombre, pasa=pasa, LL=self.ll.value(), LP=self.lp.value(),
                               OCH_pct=och, MDS_gr_cm3=mds)


class Etapa8Dosificacion(QWidget):
    """Flujo de 2 pasos (ver dosificacion/HUSO_GRANULOMETRICO_MTC.md seccion
    5bis): Paso 1 ensaya la cantera SOLA y prueba cortes de zarandeo. Paso 2
    (combinar con 1 o 2 materiales adicionales, optimizador por busqueda en
    malla generalizado a N=2 o 3) esta disponible siempre, no solo cuando
    el Paso 1 falla -- a veces el ingeniero ya sabe que necesita corregir
    plasticidad combinando con un ligante, sin depender del resultado del
    Paso 1."""

    def __init__(self, estado: EstadoApp, recursos_nac: dict):
        super().__init__()
        self.estado = estado
        self.recursos_nac = recursos_nac
        lay = QVBoxLayout(self)

        titulo_metodologia = QLabel(
            "DOSIFICACIÓN POR COMBINACIÓN LINEAL DE GRANULOMETRÍAS CON BÚSQUEDA EXHAUSTIVA "
            "DE PROPORCIONES + PREDICCIÓN DEL CBR CON MACHINE LEARNING")
        titulo_metodologia.setWordWrap(True)
        titulo_metodologia.setAlignment(Qt.AlignCenter)
        titulo_metodologia.setStyleSheet(
            "background:#e0b355; color:#1a1a1a; font-weight:800; font-size:15px; "
            "padding:14px; border-radius:4px;")
        lay.addWidget(titulo_metodologia)

        info = QLabel(
            "<b>Paso 1:</b> ensaye la cantera candidata SOLA (sin mezclar), el software "
            "revisa granulometría Y plasticidad (LL/IP) juntas, probando si algún corte de "
            "zarandeo/cribado ya cumple el huso MTC. Si CUMPLE, esa cantera ya sirve tal cual "
            "y no necesita combinarla con nada más.<br>"
            "<b>Paso 2:</b> solo si el Paso 1 no cumple (o si ya sabe que necesita corregir la "
            "plasticidad), combínela con un ligante, el software calcula la proporción "
            "óptima automáticamente y estima el CBR resultante.")
        info.setWordWrap(True)
        info.setStyleSheet("color:#c9cfdb; font-size:9.5pt; padding:6px;")
        lay.addWidget(info)

        info_gradacion = QLabel(
            "💡 Guía de criterio del proyectista (NO es una regla normativa explícita, "
            "revisado en EG-2013 §402, no existe una tabla que vincule Gradación con tráfico): "
            "las Gradaciones A y B tienen tamaño máximo mayor (hasta 2\") y son más gruesas, lo "
            "que les da mayor capacidad de soporte; por eso en la práctica se prefieren para "
            "vías de mayor tránsito, mientras que C y D (más finas) suelen usarse en vías de "
            "menor tránsito. La norma deja esta elección a los \"documentos del Proyecto\", "
            "aprobados por el Supervisor, esto es orientación, no un requisito obligatorio.")
        info_gradacion.setWordWrap(True)
        info_gradacion.setStyleSheet(
            "color:#8b96ab; font-size:8pt; font-style:italic; padding:4px;")
        lay.addWidget(info_gradacion)

        gb_aptitud = QGroupBox("¿Esta cantera sirve como sub-base o base? (según su CBR)")
        v_gb_apt = QVBoxLayout()
        lbl_aptitud_nota = QLabel(
            "En palabras simples: el CBR mide qué tan resistente es el material. La norma "
            "exige un CBR mínimo distinto según si va a ser sub-base o base, y según el tipo "
            "de vía. Este botón toma el CBR YA calculado (de la Etapa 3, o el de la mezcla si "
            "marca la casilla de abajo) y le dice directamente \"CUMPLE\" o \"NO CUMPLE\" para "
            "cada capa, así sabe de inmediato si esa cantera sirve, antes de gastar en el "
            "ensayo de laboratorio.")
        lbl_aptitud_nota.setWordWrap(True)
        lbl_aptitud_nota.setStyleSheet("color:#8b96ab; font-size:8pt; padding-bottom:4px;")
        v_gb_apt.addWidget(lbl_aptitud_nota)
        self._cbr_mezcla_estimado = None
        self._ll_mezcla = None
        self._ip_mezcla = None
        self.chk_usar_mezcla = QCheckBox(
            "Usar el CBR estimado de la mezcla (Paso 2) en vez del CBR de la Etapa 3")
        self.chk_usar_mezcla.setEnabled(False)
        v_gb_apt.addWidget(self.chk_usar_mezcla)
        self.btn_aptitud = QPushButton("🔍 ¿CUMPLE o NO CUMPLE? Verificar con el CBR")
        self.btn_aptitud.clicked.connect(self._verificar_aptitud)
        v_gb_apt.addWidget(self.btn_aptitud)
        self.v_aptitud = QVBoxLayout()
        v_gb_apt.addLayout(self.v_aptitud)
        gb_aptitud.setLayout(v_gb_apt)
        lay.addWidget(gb_aptitud)

        gb_capa = QGroupBox("Capa y ubicación")
        form_capa = QFormLayout()
        self.capa = QComboBox()
        self.capa.addItems(["subbase", "base"])
        form_capa.addRow("Capa a dosificar:", self.capa)
        self.altitud = _ispin(0, 6000, 2761, 50)
        form_capa.addRow("Altitud (m.s.n.m.):", self.altitud)
        gb_capa.setLayout(form_capa)
        lay.addWidget(gb_capa)

        # --------------------------- PASO 1 ---------------------------
        lay.addWidget(QLabel('<b style="color:#e0b355;">PASO 1: Cantera sola (zarandeo)</b>'))
        self.tabla_cantera = _TablaCurva(
            "Material de cantera candidato (curva granulométrica + LL/LP)",
            {"2\"": 100.0, "1 1/2\"": 95.0, "1\"": 80.0, "3/4\"": 65.0,
             "3/8\"": 42.0, "N4": 28.0, "N10": 14.0, "N40": 6.0, "N200": 2.5,
             "LL": 20.0, "LP": 15.0, "OCH_pct": 7.0, "MDS_gr_cm3": 2.10})
        lay.addWidget(self.tabla_cantera)

        self.btn_paso1 = QPushButton("🔍 VERIFICAR PASO 1 (cantera sola, con cortes de zarandeo)")
        self.btn_paso1.clicked.connect(self._verificar_paso1)
        lay.addWidget(self.btn_paso1)

        self.caja_paso1 = CajaResultado("RESULTADO PASO 1")
        lay.addWidget(self.caja_paso1)
        self.v_tablas_requisitos_paso1 = QVBoxLayout()
        lay.addLayout(self.v_tablas_requisitos_paso1)

        # --------------------------- PASO 2 ---------------------------
        # Habilitado SIEMPRE (no solo cuando el Paso 1 falla): en la práctica
        # el ingeniero a veces ya sabe de antemano que necesita combinar la
        # cantera con un ligante (p.ej. para corregir IP), sin necesidad de
        # primero "demostrar" que la cantera sola no cumple -- a requisito de
        # el proyecto.
        self.gb_paso2 = QGroupBox("PASO 2: Dosificación (combinación lineal + búsqueda exhaustiva) + predicción del CBR")
        lay_p2 = QVBoxLayout()
        lbl_metodologia = QLabel(
            "Metodología: la curva granulométrica de la mezcla se calcula por promedio "
            "ponderado por tamiz (combinación lineal de agregados, método estándar de "
            "diseño de mezclas granulares); la proporción óptima se busca por malla "
            "exhaustiva sobre todas las combinaciones de 0% a 100% ("
            "sin metaheurísticos), minimizando la desviación respecto al punto medio del "
            "huso MTC exigido y sujeta a que la plasticidad cumpla la norma. Si ingresa "
            "OCH/MDS de ambos materiales, el CBR de la mezcla ganadora se estima además "
            "con el modelo de CBR al 100% de la MDS, que tiene una validación más limitada "
            "que el modelo oficial de CBR al 95% y fue entrenado con suelos de calicata. "
            "La estimación es orientativa y el CBR de laboratorio de la mezcla real sigue "
            "siendo obligatorio.")
        lbl_metodologia.setWordWrap(True)
        lbl_metodologia.setStyleSheet("color:#8b96ab; font-size:8pt; font-style:italic; padding:4px;")
        lay_p2.addWidget(lbl_metodologia)

        self.tabla_mat2 = _TablaCurva(
            "Material 2 (liga / corrector)",
            {"2\"": 100.0, "1 1/2\"": 100.0, "1\"": 100.0, "3/4\"": 100.0,
             "3/8\"": 98.0, "N4": 95.0, "N10": 88.0, "N40": 70.0, "N200": 42.0,
             "LL": 22.0, "LP": 17.0, "OCH_pct": 16.0, "MDS_gr_cm3": 1.75})
        lay_p2.addWidget(self.tabla_mat2)

        self.btn_agregar_mat3 = QPushButton("➕ Agregar un tercer material (opcional)")
        self.btn_agregar_mat3.setObjectName("secundario")
        self.btn_agregar_mat3.clicked.connect(self._agregar_material3)
        lay_p2.addWidget(self.btn_agregar_mat3)

        self.contenedor_mat3 = QWidget()
        self.lay_mat3 = QVBoxLayout(self.contenedor_mat3)
        self.lay_mat3.setContentsMargins(0, 0, 0, 0)
        self.tabla_mat3 = None
        lay_p2.addWidget(self.contenedor_mat3)

        self.btn_paso2 = QPushButton("⚙️ CALCULAR DOSIFICACIÓN ÓPTIMA (COMBINACIÓN LINEAL) + CBR")
        self.btn_paso2.clicked.connect(self._calcular_paso2)
        lay_p2.addWidget(self.btn_paso2)

        self.caja_paso2 = CajaResultado("RESULTADO PASO 2")
        lay_p2.addWidget(self.caja_paso2)
        self.v_tablas_requisitos_paso2 = QVBoxLayout()
        lay_p2.addLayout(self.v_tablas_requisitos_paso2)

        self.gb_paso2.setLayout(lay_p2)
        lay.addWidget(self.gb_paso2)
        lay.addStretch()

    def _agregar_material3(self):
        if self.tabla_mat3 is not None:
            return
        self.tabla_mat3 = _TablaCurva(
            "Material 3 (corrector adicional, opcional)",
            {"2\"": 100.0, "1 1/2\"": 100.0, "1\"": 100.0, "3/4\"": 100.0,
             "3/8\"": 100.0, "N4": 98.0, "N10": 95.0, "N40": 85.0, "N200": 55.0,
             "LL": 20.0, "LP": 16.0, "OCH_pct": 11.0, "MDS_gr_cm3": 1.90})
        self.lay_mat3.addWidget(self.tabla_mat3)
        self.btn_agregar_mat3.setEnabled(False)
        self.btn_agregar_mat3.setText("✔ Tercer material agregado")

    def _verificar_aptitud(self):
        while self.v_aptitud.count():
            item = self.v_aptitud.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        usar_mezcla = self.chk_usar_mezcla.isChecked() and self._cbr_mezcla_estimado is not None
        pred = self.estado.prediccion
        if not usar_mezcla and (not pred or "cbr_100" not in pred):
            lbl_na = QLabel(
                "ℹ️ No hay un CBR@100% disponible todavía, primero prediga en la Etapa 3 "
                "con alcance Nacional (el CBR@100% no existe en modo regional), o calcule "
                "primero la dosificación en el Paso 2 con OCH/MDS para usar el CBR de la "
                "mezcla en su lugar.")
            lbl_na.setStyleSheet("color:#8b96ab; padding:4px;")
            lbl_na.setWordWrap(True)
            self.v_aptitud.addWidget(lbl_na)
            return

        if usar_mezcla:
            cbr_100 = self._cbr_mezcla_estimado
            lbl_100 = QLabel(
                f"📐 Verificando con el <b>CBR@100% estimado de la MEZCLA del Paso 2</b> "
                f"(no el de la Etapa 3): <b>{cbr_100:.1f}%</b>. Mismo umbral normativo que "
                "abajo (varía por capa y tipo de vía, no es 100% fijo): sub-base ≥30% "
                "(pavimento rígido) / ≥40% (flexible); base ≥80% (vías locales/colectoras) / "
                "≥100% (arteriales/expresas). Recuerde que este CBR es solo de cribado, "
                "antes de aprobar la cantera, verifíquelo con el ensayo físico de CBR de la "
                "mezcla real. ⚠️ El modelo base se entrenó con suelos de calicata, no con "
                "material de cantera.")
        else:
            cbr_100 = pred["cbr_100"]
            meta_100 = pred["meta_100"]
            lbl_100 = QLabel(
                f"📐 La norma exige medir el CBR de cantera compactado al <b>100% de la MDS</b> "
                "(Tabla 402-02 EG-2013, nota 1) para evaluar sub-base/base, por eso se usa este "
                "modelo aparte, entrenado con CBR@100% y no con el CBR@95% de subrasante. El "
                "UMBRAL que debe cumplir varía por capa y tipo de vía (no es 100% fijo): sub-base "
                "≥30% (pavimento rígido) / ≥40% (flexible); base ≥80% (vías locales/colectoras) / "
                "≥100% (arteriales/expresas), ver el detalle exacto en el cuadro de aptitud más "
                f"abajo. Predicción del modelo CBR@100%: <b>{cbr_100:.1f}%</b>. "
                f"⚠️ Validación menos robusta que el modelo principal: R² LOGO-CV = "
                f"{meta_100['r2_validacion_logocv']:.3f} (IC95% "
                f"[{meta_100['r2_validacion_logocv_ic95'][0]:.2f}, "
                f"{meta_100['r2_validacion_logocv_ic95'][1]:.2f}]), solo "
                f"{meta_100['n_grupos_logo_validacion']} grupos LOGO-CV (menos que el modelo "
                f"principal). Tratar como orientativo, no concluyente. ⚠️ Además, este modelo "
                "se entrenó con suelos de CALICATA (subrasante natural), no con material de "
                "CANTERA real, la predicción extrapola fuera de su dominio de entrenamiento "
                "y no reemplaza el ensayo de CBR sobre la mezcla de cantera que efectivamente "
                "se va a emplear.")
        lbl_100.setWordWrap(True)
        lbl_100.setStyleSheet(
            "color:#f0d896; background:rgba(227,179,65,0.12); border-radius:4px; padding:8px;")
        self.v_aptitud.addWidget(lbl_100)

        tipo_proyecto = self.estado.tipo_proyecto
        ip_valor = self._ip_mezcla if usar_mezcla else self.estado.suelo.get("IP")
        ll_valor = self._ll_mezcla if usar_mezcla else self.estado.suelo.get("LL")
        altitud_proy = self.estado.proyecto.get("altitud")
        capa_objetivo = self.capa.currentText()
        for fila_apt in cbr_core.aptitud_capas_por_cbr(
                cbr_100, tipo_proyecto, ip=ip_valor, ll=ll_valor, altitud_msnm=altitud_proy,
                capa_objetivo=capa_objetivo):
            fila_w = QWidget()
            fila_l = QHBoxLayout(fila_w)
            fila_l.setContentsMargins(0, 2, 0, 2)
            if fila_apt["cumple"] is None:
                pildora = _insignia_pildora("NOTA", "warn")
            else:
                pildora = _insignia_pildora(
                    "CUMPLE" if fila_apt["cumple"] else "NO CUMPLE",
                    "ok" if fila_apt["cumple"] else "bad")
            pildora.setFixedWidth(90)
            fila_l.addWidget(pildora)
            lbl = QLabel(f"<b>{fila_apt['capa']}</b>: {_html.escape(str(fila_apt['detalle']))}")
            lbl.setWordWrap(True)
            fila_l.addWidget(lbl, 1)
            self.v_aptitud.addWidget(fila_w)

        lbl_sep = QLabel("Restricciones adicionales NO VERIFICADAS por el modelo "
                          "(🟡, no asumir que cumplen):")
        lbl_sep.setStyleSheet("color:#e3b341; font-weight:600; padding-top:6px;")
        self.v_aptitud.addWidget(lbl_sep)
        for r in cbr_core.RESTRICCIONES_NO_VERIFICADAS:
            lbl = QLabel(f"🟡 <b>{r['capa']}</b>, {_html.escape(str(r['restriccion']))}: "
                         f"{_html.escape(str(r['detalle']))}")
            lbl.setStyleSheet("color:#f0d896; padding:2px;")
            lbl.setWordWrap(True)
            self.v_aptitud.addWidget(lbl)

    def _estimar_cbr(self, grava_pct, finos_pct, ll, ip, och, mds):
        """Estima el CBR@100% (modelo ML ya validado) de un material -- sea
        una cantera sola o una mezcla -- a partir de sus 6 parametros
        basicos. SUCS se deja como 'Desconocido' porque no hay forma de
        clasificarlo sin mas datos (no se inventa). Devuelve None si falla
        o si faltan OCH/MDS."""
        if och is None or mds is None:
            return None
        try:
            valores = {"Grava_pct": grava_pct, "Finos_pct": finos_pct,
                       "LL": ll if ll is not None else 0.0,
                       "IP": ip if ip is not None else 0.0,
                       "OCH_pct": och, "MDS_gr_cm3": mds}
            meta_100 = self.recursos_nac["metadata_cbr100"]
            gi_texto = cbr_core.clasificar_aashto_automatico(
                valores["Finos_pct"], max(valores["LL"], 0.1), valores["IP"])
            gi_valor = cbr_core.extraer_gi(gi_texto) or 0.0
            region = cbr_core.region_desde_departamento(
                self.estado.proyecto.get("departamento", ""), meta_100["region_categorias"])
            X_100 = cbr_core.construir_vector_nacional(valores, "Desconocido", region, gi_valor, meta_100)
            return float(self.recursos_nac["gb_cbr100"].predict(X_100)[0])
        except Exception:
            return None

    def _texto_aptitud_cbr(self, cbr, ll, ip):
        """Arma un texto corto CUMPLE/NO CUMPLE de los umbrales de CBR (que
        SI varian segun tipo_proyecto -- rigido/flexible/afirmado, como
        pide el proyecto) para la capa elegida arriba, reutilizando la misma
        logica que el boton "¿CUMPLE o NO CUMPLE?" de mas arriba, para que
        ambos resultados no se contradigan nunca."""
        tipo_proyecto = self.estado.tipo_proyecto
        altitud_proy = self.estado.proyecto.get("altitud")
        capa_objetivo = self.capa.currentText()
        filas = cbr_core.aptitud_capas_por_cbr(
            cbr, tipo_proyecto, ip=ip, ll=ll, altitud_msnm=altitud_proy,
            capa_objetivo=capa_objetivo)
        partes = []
        for f in filas:
            if f["cumple"] is None:
                etiqueta = "NOTA"
            else:
                etiqueta = "CUMPLE" if f["cumple"] else "NO CUMPLE"
            partes.append(f"{f['capa']}: {etiqueta}")
        return (f"<b>CBR estimado = {cbr:.1f}%</b> (tipo de proyecto: {tipo_proyecto}), "
                + " · ".join(partes))

    def _mostrar_tablas_requisitos(self, contenedor: QVBoxLayout, cbr, ll, ip):
        """Limpia y repuebla `contenedor` con las tablas de requisitos de
        calidad (Sub-base/Base/Afirmado, Ensayo/Norma/Estado) que ya se
        usan en la Etapa 3 y en el PDF -- aqui evaluadas con el CBR/LL/IP
        de ESTA cantera o mezcla, filtradas segun el tipo de proyecto
        elegido en la Etapa 1 (rígido/flexible/adoquinado/afirmado)."""
        while contenedor.count():
            item = contenedor.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if cbr is None:
            return
        altitud = self.estado.proyecto.get("altitud")
        tipo_proyecto = self.estado.tipo_proyecto
        for info in _tablas_requisitos_por_tipo_proyecto(tipo_proyecto):
            contenedor.addWidget(construir_tabla_requisitos(info, cbr, ll, ip, altitud, tipo_proyecto))

    def _verificar_paso1(self):
        try:
            cantera = self.tabla_cantera.a_material("Cantera candidata")
        except ValueError as exc:
            QMessageBox.warning(self, "Datos inválidos", str(exc))
            return
        capa = self.capa.currentText()
        altitud = self.altitud.value()
        resultado = evaluar_zarandeo_cantera_sola(cantera, capa=capa, altitud_msnm=altitud)
        self._resultado_paso1 = resultado

        grava_pct = 100.0 - cantera.pasa["N4"]
        finos_pct = cantera.pasa["N200"]
        cbr_cantera = self._estimar_cbr(grava_pct, finos_pct, cantera.LL, cantera.IP,
                                         cantera.OCH_pct, cantera.MDS_gr_cm3)
        texto_cbr = (f"<br>{self._texto_aptitud_cbr(cbr_cantera, cantera.LL, cantera.IP)} "
                     "(screening, no reemplaza el ensayo físico)."
                     if cbr_cantera is not None else
                     "<br>Ingrese OCH y MDS de la cantera para estimar también si cumple el "
                     "CBR mínimo (ya vienen con un valor típico precargado).")
        self._mostrar_tablas_requisitos(
            self.v_tablas_requisitos_paso1, cbr_cantera, cantera.LL, cantera.IP)

        if resultado.cumple:
            corte_txt = ("sin necesidad de cribar (la curva natural ya cumple)"
                         if resultado.tamiz_corte is None
                         else f"cribando con tamiz de corte {resultado.tamiz_corte} "
                              f"(se descarta ≈{resultado.pct_material_descartado:.1f}% retenido)")
            self.caja_paso1.actualizar(
                f"Granulometría y plasticidad: CUMPLEN (Gradación {resultado.gradacion})",
                f"No requiere segundo material solo por granulometría. Método: {corte_txt}. "
                "El Paso 2 sigue disponible si de todos modos necesita corregir plasticidad "
                f"(IP) combinando con un ligante.{texto_cbr}",
                "verde")
        else:
            detalle = "; ".join(resultado.detalle_incumplimientos[:4]) or "no se encontró corte que cumpla."
            self.caja_paso1.actualizar(
                "Granulometría y/o plasticidad: NO CUMPLEN solo con zarandeo",
                f"Requiere combinación con 1 o 2 materiales adicionales (Paso 2). "
                f"Mejor opción encontrada: {detalle}{texto_cbr}",
                "rojo")

    def _calcular_paso2(self):
        try:
            cantera = self.tabla_cantera.a_material("Cantera candidata")
            mat2 = self.tabla_mat2.a_material("Material 2 (liga/corrector)")
            materiales = [cantera, mat2]
            if self.tabla_mat3 is not None:
                materiales.append(self.tabla_mat3.a_material("Material 3 (corrector adicional)"))
        except ValueError as exc:
            QMessageBox.warning(self, "Datos inválidos", str(exc))
            return

        capa = self.capa.currentText()
        altitud = self.altitud.value()
        resultado = dosif.optimizar_dosificacion(
            materiales=materiales, capa=capa, altitud_msnm=altitud, paso_pct=5 if len(materiales) == 3 else 1)

        props = " · ".join(f"{n}: {f*100:.0f}%" for n, f in resultado.proporciones.items())
        color = "verde" if resultado.cumple_norma_completa else (
            "amarillo" if resultado.cumple_granulometria else "rojo")

        cbr_100_mezcla = self._estimar_cbr(
            resultado.Grava_pct, resultado.Finos_pct, resultado.LL, resultado.IP,
            resultado.OCH_pct, resultado.MDS_gr_cm3)
        if cbr_100_mezcla is not None:
            self._cbr_mezcla_estimado = cbr_100_mezcla
            self._ll_mezcla = resultado.LL
            self._ip_mezcla = resultado.IP
            self.chk_usar_mezcla.setEnabled(True)
            self.chk_usar_mezcla.setChecked(True)
            texto_cbr = (
                f"<br>{self._texto_aptitud_cbr(cbr_100_mezcla, resultado.LL, resultado.IP)} "
                "(CBR de screening con el modelo ML, NO reemplaza el ensayo físico de CBR "
                "de la mezcla real; marcado ya en \"Verificar aptitud\" arriba).")
        else:
            self._cbr_mezcla_estimado = None
            self.chk_usar_mezcla.setEnabled(False)
            texto_cbr = ("<br>Ingrese OCH y MDS (Proctor) de ambos materiales si desea una "
                          "estimación del CBR de la mezcla antes del ensayo físico (ya vienen "
                          "con un valor típico precargado).")
        self._mostrar_tablas_requisitos(
            self.v_tablas_requisitos_paso2, cbr_100_mezcla, resultado.LL, resultado.IP)

        curva_txt = " · ".join(f"{t}={resultado.curva[t]:.1f}%" for t in dosif.TAMICES)

        self.caja_paso2.actualizar(
            f"Granulometría y plasticidad (Gradación {resultado.gradacion_objetivo})" +
            (": CUMPLEN" if resultado.cumple_norma_completa else ": NO CUMPLEN TOTALMENTE"),
            f"<b>Proporción óptima:</b> {props}<br>"
            f"<b>Granulometría final de la mezcla (% que pasa):</b> {curva_txt}<br>"
            f"<b>LL mezcla:</b> {resultado.LL if resultado.LL is not None else 'N/A'} · "
            f"<b>IP mezcla:</b> {resultado.IP if resultado.IP is not None else 'N/A'} · "
            f"{'; '.join(resultado.detalle_incumplimientos[:3]) if resultado.detalle_incumplimientos else 'sin incumplimientos'}"
            + ("<br><i>Si no cumple: si falla por IP alto, busque un ligante con MENOR IP (o "
               "reduzca su proporción); si falla por exceso/defecto de finos en algún tamiz, "
               "pruebe un material 2 con una curva más gruesa o más fina según corresponda, "
               "el software no sugiere automáticamente qué cantera/ligante conseguir, pero el "
               "detalle de arriba le dice exactamente qué tamiz o parámetro está fallando.</i>"
               if not resultado.cumple_norma_completa else "")
            + f"{texto_cbr}",
            color)


# ============================================================================
# ENCABEZADO
# ============================================================================
class TituloDegradado(QLabel):
    """Texto con degradado diagonal real (blanco -> dorado), como un
    titulo con background-clip:text.
    QSS no soporta gradient-text, asi que se pinta a mano con
    QLinearGradient sobre el QPen del texto."""

    def __init__(self, texto, tamano_pt=20):
        super().__init__()
        self._texto = texto
        self._fuente = QFont("Cambria", tamano_pt, QFont.ExtraBold)
        from PyQt5.QtGui import QFontMetrics
        ancho = QFontMetrics(self._fuente).horizontalAdvance(texto) + 6
        alto = QFontMetrics(self._fuente).height() + 4
        self.setFixedSize(ancho, alto)

    def paintEvent(self, ev):
        from PyQt5.QtGui import QPainter, QLinearGradient, QPen
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(self._fuente)
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, QColor("#ffffff"))
        grad.setColorAt(1.0, QColor("#e0b355"))
        p.setPen(QPen(grad, 0))
        p.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self._texto)


class Encabezado(QWidget):
    accion = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        col = QVBoxLayout()
        titulo = TituloDegradado("GEOPREDICT CBR", 20)
        col.addWidget(titulo)
        subt = QLabel("Estimación de CBR al 95% y al 100% de la MDS mediante "
                       "modelos de aprendizaje automático · GECOTRAN")
        subt.setStyleSheet("color:#8b96ab;")
        col.addWidget(subt)
        lay.addLayout(col)
        lay.addStretch()

        b_nuevo = QPushButton("🆕 Nuevo ensayo")
        b_nuevo.clicked.connect(lambda: self.accion.emit("nuevo"))
        lay.addWidget(b_nuevo)


# ============================================================================
# VENTANA PRINCIPAL
# ============================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1360, 860)
        self.estado = EstadoApp()

        # Carga de los 7 modelos serializados (1 vez, al construir la ventana).
        self.recursos_nac = cbr_core.cargar_recursos_nacionales()
        self.recursos_reg = {
            clave: cbr_core.cargar_recursos_regionales(clave)
            for clave in cbr_core.ALCANCES.values() if clave is not None
        }
        meta_nacional = self.recursos_nac["metadata"]

        central = QWidget()
        self.setCentralWidget(central)
        lay_principal = QVBoxLayout(central)

        self.encabezado = Encabezado()
        self.encabezado.accion.connect(self._accion_toolbar)
        lay_principal.addWidget(self.encabezado)

        self.barra_contexto = BarraContexto(self.estado)
        lay_principal.addWidget(self.barra_contexto)

        cuerpo = QHBoxLayout()
        self.sidebar = SidebarTimeline()
        self.sidebar.etapaSeleccionada.connect(self._ir_a_etapa)
        cuerpo.addWidget(self.sidebar)

        self.etapa1 = Etapa1Proyecto(self.estado)
        self.etapa2 = Etapa2Suelo(self.estado, meta_nacional)
        self.etapa4 = Etapa4Prediccion(self.estado, self.recursos_nac, self.recursos_reg)
        self.etapa5 = Etapa5Limitaciones(self.estado)
        self.etapa6 = Etapa6Reporte(self.estado)
        self.etapa7 = Etapa7Afirmado(self.estado)
        self.etapa8 = Etapa8Dosificacion(self.estado, self.recursos_nac)
        self.etapas = [self.etapa1, self.etapa2, self.etapa4,
                        self.etapa5, self.etapa6, self.etapa7, self.etapa8]

        self.stack = QStackedWidget()
        for et in self.etapas:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(et)
            self.stack.addWidget(scroll)
        cuerpo.addWidget(self.stack, 1)
        lay_principal.addLayout(cuerpo, 1)

        self.statusBar().showMessage("GeoPredict CBR · Modo: Local")

        self.etapa1.actualizado.connect(self.barra_contexto.refrescar)
        self.etapa2.actualizado.connect(self._al_cambiar_suelo)
        self.etapa4.irADosificacion.connect(lambda: self._ir_a_etapa(6))

        self.etapa1._actualizar()
        self._al_cambiar_suelo()
        self._ir_a_etapa(0)

    def _al_cambiar_suelo(self):
        self.barra_contexto.refrescar()
        self._actualizar_completitud()

    def _ir_a_etapa(self, indice):
        self.stack.setCurrentIndex(indice)
        self.sidebar.set_activo(indice)
        if indice == 3:  # Limitaciones: refrescar avisos de extrapolacion
            self.etapa5.refrescar()
        self._actualizar_completitud()

    def _actualizar_completitud(self):
        e = self.estado
        completos = [
            bool(e.proyecto),
            bool(e.suelo),
            e.prediccion is not None,
            e.prediccion is not None,
            False,
            False,
            False,
        ]
        self.sidebar.set_completos(completos)

    def _accion_toolbar(self, clave):
        if clave == "nuevo":
            resp = QMessageBox.question(
                self, "Nuevo ensayo", "¿Reiniciar todos los campos a los valores por defecto?",
                QMessageBox.Yes | QMessageBox.No)
            if resp != QMessageBox.Yes:
                return
            self.estado.prediccion = None
            self.estado.avisos_extrapolacion = []
            self._ir_a_etapa(0)


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE_SHEET)
    icono = ASSETS_DIR / "icono.ico"
    if icono.exists():
        app.setWindowIcon(QIcon(str(icono)))
    ventana = MainWindow()
    ventana.show()
    sys.exit(app.exec_())


def _excepthook_a_archivo(tipo, valor, tb):
    """En modo --windowed (sin consola) un error sin capturar dentro de un
    slot de PyQt se pierde en silencio y el programa simplemente se cierra
    -- nunca se ve el motivo. Este hook escribe cualquier error a un .log
    al lado del .exe (o del script en modo desarrollo) y ademas muestra un
    cuadro de dialogo, en vez de dejar que la app muera sin avisar."""
    import traceback as _tb
    ruta_log = _DIR / "error_geopredict.log"
    texto = "".join(_tb.format_exception(tipo, valor, tb))
    try:
        with open(ruta_log, "a", encoding="utf-8") as f:
            f.write("\n" + "=" * 70 + "\n")
            f.write(texto)
    except Exception:
        pass
    try:
        QMessageBox.critical(
            None, "Error inesperado",
            f"Ocurrio un error y se registro en:\n{ruta_log}\n\n{tipo.__name__}: {valor}")
    except Exception:
        pass


if __name__ == "__main__":
    sys.excepthook = _excepthook_a_archivo
    main()
