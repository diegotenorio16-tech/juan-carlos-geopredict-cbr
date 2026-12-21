"""
Calculadora DETERMINISTICA de dosificacion de materiales para sub-base / base
granular vial, segun la normativa peruana MTC (EG-2013).

NO usa IA/ML. Es un calculo geometrico + busqueda en grilla.

Dados dos (o mas) materiales, cada uno con su propia curva granulometrica
(% que pasa por tamiz) y sus limites de Atterberg (LL, LP, IP), encuentra la
proporcion de mezcla que:
  (a) minimiza la desviacion de la curva de la MEZCLA respecto al punto medio
      del huso granulometrico objetivo (Gradacion A/B/C/D de la Tabla 402-01
      para sub-base o Tabla 403-01 para base), en cada tamiz, y
  (b) cumple los limites de plasticidad (LL, IP) exigidos por la norma.

FUENTE DE LOS HUSOS Y LIMITES: ver HUSO_GRANULOMETRICO_MTC.md en esta misma
carpeta. Los husos granulometricos (402-01 subbase, 403-01 base) y los
limites de plasticidad de SUB-BASE (402-02) fueron verificados contra el
archivo local:
    MANUALES GUIAS/texto de apoyo de pavimentos (no publicado)
    (paginas 29-31, Tablas 7/8/9 = Tablas 402-01, 402-02, 403-01)

Los limites de plasticidad de BASE granular (LL<=25%, IP<=4%) NO se
encontraron en ese archivo (no esta la tabla 403-02 completa) y se usan de
CONOCIMIENTO GENERAL de ingenieria vial peruana -> quedan marcados con
fuente="conocimiento_general" en NORMAS_MTC. Ver el .md para el detalle.

Uso:
    py -3.11 calculadora_dosificacion.py
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# 1. TAMICES ESTANDAR Y HUSOS GRANULOMETRICOS MTC (EG-2013)
# ---------------------------------------------------------------------------

# Orden de tamices de mayor a menor abertura. Se listan todos los que pide la
# tarea (2", 1 1/2", 1", 3/4", 3/8", N4, N10, N40, N200) aunque el huso de
# sub-base/base-granular del EG-2013 solo define limites para un subconjunto
# de ellos (2", 1", 3/8", N4, N10, N40, N200); 1 1/2" y 3/4" no tienen limite
# normado en esta tabla especifica y se dejan como None (sin restriccion).
TAMICES = ["2\"", "1 1/2\"", "1\"", "3/4\"", "3/8\"", "N4", "N10", "N40", "N200"]

# Huso granulometrico Tabla 402-01 (Sub-base Granular) -- VERIFICADO
# (libro de pavimentos citado en las referencias, pag. 30)
HUSO_SUBBASE_402_01 = {
    "A": {"2\"": (100, 100), "1 1/2\"": None, "1\"": None, "3/4\"": None,
          "3/8\"": (30, 65), "N4": (25, 55), "N10": (15, 40), "N40": (8, 20), "N200": (2, 8)},
    "B": {"2\"": (100, 100), "1 1/2\"": None, "1\"": (75, 95), "3/4\"": None,
          "3/8\"": (40, 75), "N4": (30, 60), "N10": (20, 45), "N40": (15, 30), "N200": (5, 15)},
    "C": {"2\"": None, "1 1/2\"": None, "1\"": (100, 100), "3/4\"": None,
          "3/8\"": (50, 85), "N4": (35, 65), "N10": (25, 50), "N40": (15, 30), "N200": (5, 15)},
    "D": {"2\"": None, "1 1/2\"": None, "1\"": (100, 100), "3/4\"": None,
          "3/8\"": (60, 100), "N4": (50, 85), "N10": (40, 70), "N40": (25, 45), "N200": (8, 15)},
}

# Huso granulometrico Tabla 403-01 (Base Granular) -- VERIFICADO
# (mismo archivo, pag. 31). Numericamente igual al de sub-base; lo que
# cambia entre sub-base y base son otros requisitos (CBR, abrasion, etc.),
# no el huso. Ver HUSO_GRANULOMETRICO_MTC.md seccion 3.
HUSO_BASE_403_01 = {k: dict(v) for k, v in HUSO_SUBBASE_402_01.items()}

# Limites de plasticidad y otros requisitos (Tabla 402-02 para sub-base,
# VERIFICADOS; para base, NO verificados -> conocimiento general).
NORMAS_MTC = {
    "subbase": {
        "fuente": "verificado_texto_apoyo_pavimentos_pag29_Tabla402-02",
        "huso": HUSO_SUBBASE_402_01,
        "LL_max": {"<3000msnm": 25, ">=3000msnm": 25},
        "IP_max": {"<3000msnm": 6, ">=3000msnm": 4},
        "CBR_min": {"<3000msnm": 40, ">=3000msnm": 40},
    },
    "base": {
        "fuente": "IP: CE.010 Tabla 9 (4 % <3000 msnm, 2 % >=3000 msnm); LL y CBR: conocimiento_general_NO_verificado_en_archivo_local",
        "huso": HUSO_BASE_403_01,
        "LL_max": {"<3000msnm": 25, ">=3000msnm": 25},
        "IP_max": {"<3000msnm": 4, ">=3000msnm": 2},
        "CBR_min": {"<3000msnm": 80, ">=3000msnm": 80},
    },
}


# ---------------------------------------------------------------------------
# 2. ESTRUCTURAS DE DATOS
# ---------------------------------------------------------------------------

@dataclass
class Material:
    """Un material de aporte a la mezcla (p.ej. material grueso de cantera o
    material fino de liga), con su curva granulometrica y sus limites de
    Atterberg (si aplica, p.ej. el material fino)."""

    nombre: str
    # % que pasa por tamiz. Debe cubrir todos los tamices en TAMICES; usar
    # 100.0 para tamices donde el material pasa completo (p.ej. un material
    # fino pasa 100% la malla 2").
    pasa: dict[str, float]
    LL: float | None = None  # Limite Liquido (%)
    LP: float | None = None  # Limite Plastico (%)
    IP: float | None = None  # Indice de Plasticidad (%) = LL - LP
    # Opcionales, SOLO necesarios si se quiere una estimacion de CBR de la
    # mezcla (via el modelo de ML ya entrenado) ademas de la verificacion
    # granulometrica/plasticidad -- si falta en cualquiera de los
    # materiales, simplemente no se calcula la estimacion de CBR.
    OCH_pct: float | None = None       # Optimo Contenido de Humedad (Proctor)
    MDS_gr_cm3: float | None = None    # Maxima Densidad Seca (Proctor)

    def __post_init__(self):
        faltantes = [t for t in TAMICES if t not in self.pasa]
        if faltantes:
            raise ValueError(f"Material '{self.nombre}': faltan tamices {faltantes}")
        if self.IP is None and self.LL is not None and self.LP is not None:
            self.IP = round(self.LL - self.LP, 2)


@dataclass
class ResultadoMezcla:
    proporciones: dict[str, float]          # {nombre_material: fraccion 0-1}
    curva: dict[str, float]                 # % que pasa por tamiz de la MEZCLA
    LL: float | None
    IP: float | None
    desviacion_huso: float                  # suma de desviaciones^2 respecto al punto medio del huso (tamices normados)
    cumple_granulometria: bool
    cumple_plasticidad: bool
    gradacion_objetivo: str
    detalle_incumplimientos: list[str] = field(default_factory=list)
    # Grava/Finos de la mezcla (derivados de la curva: Grava = retenido N4,
    # Finos = pasante N200) y OCH/MDS por promedio ponderado por masa, si
    # todos los materiales los traen -- son los 6 parametros que necesita el
    # modelo de ML para dar una ESTIMACION de CBR de la mezcla (screening,
    # no reemplaza el ensayo fisico).
    Grava_pct: float | None = None
    Finos_pct: float | None = None
    OCH_pct: float | None = None
    MDS_gr_cm3: float | None = None

    @property
    def cumple_norma_completa(self) -> bool:
        return self.cumple_granulometria and self.cumple_plasticidad


# ---------------------------------------------------------------------------
# 3. CALCULO DE LA CURVA RESULTANTE DE LA MEZCLA
# ---------------------------------------------------------------------------

def curva_mezcla(materiales: list[Material], fracciones: list[float]) -> dict[str, float]:
    """Curva granulometrica de la mezcla = promedio ponderado por tamiz del
    % que pasa de cada material, ponderado por su fraccion en peso en la
    mezcla. Este es el metodo estandar de combinacion de agregados (regla de
    mezcla lineal por tamiz), ampliamente usado en diseño de mezclas
    granulares cuando no se dispone de curvas de densidad empaquetada."""
    if abs(sum(fracciones) - 1.0) > 1e-6:
        raise ValueError("Las fracciones deben sumar 1.0")
    curva = {}
    for tamiz in TAMICES:
        curva[tamiz] = sum(m.pasa[tamiz] * f for m, f in zip(materiales, fracciones))
    return curva


def plasticidad_mezcla(materiales: list[Material], fracciones: list[float]) -> tuple[float | None, float | None]:
    """LL e IP de la mezcla.

    Metodo usado (documentado, el mas simple y defendible cuando no hay una
    formula normada unica de ponderacion de plasticidad de agregados mezclados):
    se pondera LL e IP por la fraccion de material que efectivamente aporta
    FINOS (pasa la malla N200) de cada componente, es decir por el producto
    (fraccion_en_mezcla * %pasa_N200_del_material). Esto es mas realista que
    ponderar por la fraccion total en peso, porque la plasticidad de una
    mezcla la define casi exclusivamente la fraccion fina, y un material
    grueso que casi no tiene finos (p.ej. 2% pasa N200) no deberia "diluir"
    la plasticidad proporcionalmente a su peso total sino a su aporte real
    de finos.

    Si ningun material tiene LL/IP definidos, se retorna (None, None).
    """
    aportes_finos = []
    for m, f in zip(materiales, fracciones):
        pct_finos_que_aporta = f * (m.pasa["N200"] / 100.0)
        aportes_finos.append(pct_finos_que_aporta)
    total_finos = sum(aportes_finos)

    # Solo consideramos materiales que (a) tienen LL/IP definido y (b) estan
    # aportando realmente finos a la mezcla (aporte > 0); si un material con
    # LL/IP conocido entra con fraccion 0% a la mezcla, no debe participar en
    # el promedio ponderado.
    materiales_con_LL = [(m, a) for m, a in zip(materiales, aportes_finos) if m.LL is not None and a > 1e-9]
    if not materiales_con_LL or total_finos <= 1e-9:
        return None, None

    LL_mezcla = sum(m.LL * a for m, a in materiales_con_LL) / sum(a for _, a in materiales_con_LL)
    materiales_con_IP = [(m, a) for m, a in zip(materiales, aportes_finos) if m.IP is not None and a > 1e-9]
    IP_mezcla = (
        sum(m.IP * a for m, a in materiales_con_IP) / sum(a for _, a in materiales_con_IP)
        if materiales_con_IP else None
    )
    return (round(LL_mezcla, 2) if LL_mezcla is not None else None,
            round(IP_mezcla, 2) if IP_mezcla is not None else None)


def compactacion_mezcla(materiales: list[Material], fracciones: list[float]) -> tuple[float | None, float | None]:
    """OCH (%) y MDS (gr/cm3) de la mezcla, por promedio ponderado por
    fraccion EN PESO (a diferencia de la plasticidad, aqui no hay una razon
    para ponderar por finos: son propiedades de compactacion del material
    completo). Es una APROXIMACION de ingenieria -- el valor real depende
    del ensayo Proctor sobre la mezcla fisica, no de un promedio de sus
    componentes; se usa unicamente para dar una ESTIMACION preliminar de
    CBR antes del ensayo, nunca como sustituto de el.

    Si algun material no tiene OCH/MDS cargado, se retorna (None, None) y
    el llamador simplemente no calcula la estimacion de CBR."""
    if any(m.OCH_pct is None or m.MDS_gr_cm3 is None for m in materiales):
        return None, None
    och = sum(m.OCH_pct * f for m, f in zip(materiales, fracciones))
    mds = sum(m.MDS_gr_cm3 * f for m, f in zip(materiales, fracciones))
    return round(och, 2), round(mds, 3)


# ---------------------------------------------------------------------------
# 4. EVALUACION CONTRA LA NORMA (huso + plasticidad) Y DESVIACION AL PUNTO MEDIO
# ---------------------------------------------------------------------------

def _punto_medio(rango: tuple[float, float] | None) -> float | None:
    if rango is None:
        return None
    return (rango[0] + rango[1]) / 2.0


def evaluar_mezcla(
    materiales: list[Material],
    fracciones: list[float],
    capa: str,            # "subbase" o "base"
    gradacion: str,       # "A", "B", "C" o "D"
    altitud_msnm: float,
) -> ResultadoMezcla:
    norma = NORMAS_MTC[capa]
    huso = norma["huso"][gradacion]
    rango_altitud = ">=3000msnm" if altitud_msnm >= 3000 else "<3000msnm"

    curva = curva_mezcla(materiales, fracciones)
    LL, IP = plasticidad_mezcla(materiales, fracciones)
    OCH, MDS = compactacion_mezcla(materiales, fracciones)
    grava_pct = round(100.0 - curva["N4"], 2)
    finos_pct = round(curva["N200"], 2)

    desviacion = 0.0
    n_tamices_normados = 0
    incumplimientos = []
    cumple_granulometria = True
    for tamiz in TAMICES:
        rango = huso.get(tamiz)
        if rango is None:
            continue
        n_tamices_normados += 1
        pm = _punto_medio(rango)
        valor = curva[tamiz]
        desviacion += (valor - pm) ** 2
        if not (rango[0] - 1e-6 <= valor <= rango[1] + 1e-6):
            cumple_granulometria = False
            incumplimientos.append(
                f"Tamiz {tamiz}: mezcla={valor:.1f}% fuera del rango permitido [{rango[0]}-{rango[1]}]%"
            )
    if n_tamices_normados:
        desviacion /= n_tamices_normados  # promedio para que sea comparable entre husos

    cumple_plasticidad = True
    LL_max = norma["LL_max"][rango_altitud]
    IP_max = norma["IP_max"][rango_altitud]
    if LL is not None and LL > LL_max + 1e-6:
        cumple_plasticidad = False
        incumplimientos.append(f"LL mezcla={LL:.1f}% > LL_max={LL_max}% ({rango_altitud})")
    if IP is not None and IP > IP_max + 1e-6:
        cumple_plasticidad = False
        incumplimientos.append(f"IP mezcla={IP:.1f}% > IP_max={IP_max}% ({rango_altitud})")

    return ResultadoMezcla(
        proporciones={m.nombre: f for m, f in zip(materiales, fracciones)},
        curva=curva,
        LL=LL,
        IP=IP,
        desviacion_huso=desviacion,
        cumple_granulometria=cumple_granulometria,
        cumple_plasticidad=cumple_plasticidad,
        gradacion_objetivo=gradacion,
        detalle_incumplimientos=incumplimientos,
        Grava_pct=grava_pct,
        Finos_pct=finos_pct,
        OCH_pct=OCH,
        MDS_gr_cm3=MDS,
    )


# ---------------------------------------------------------------------------
# 5. OPTIMIZADOR: BUSQUEDA EN GRID SOBRE LAS PROPORCIONES
# ---------------------------------------------------------------------------

def optimizar_dosificacion(
    materiales: list[Material],
    capa: str,
    altitud_msnm: float,
    paso_pct: int = 1,
    gradaciones_a_probar: list[str] | None = None,
    exigir_cumplimiento_plasticidad: bool = True,
) -> ResultadoMezcla:
    """Busca, para cada gradacion del huso objetivo (A/B/C/D), la proporcion
    de mezcla (grid de 0% a 100% en pasos de `paso_pct`, valido para 2 o mas
    materiales) que minimiza la desviacion cuadratica media respecto al
    punto medio del huso en los tamices normados, sujeta a que la
    plasticidad cumpla la norma (si exigir_cumplimiento_plasticidad=True).

    Si ninguna combinacion cumple plasticidad y exigir_cumplimiento_plasticidad
    es True, igual retorna la mejor por granulometria (con cumple_plasticidad=False)
    para que el usuario vea que proporcion es la mas cercana y por que falla.

    Retorna el ResultadoMezcla optimo entre todas las gradaciones probadas
    (se reporta la gradacion que logro menor desviacion con cumplimiento).
    """
    n = len(materiales)
    if n < 2:
        raise ValueError("Se requieren al menos 2 materiales para dosificar")

    gradaciones = gradaciones_a_probar or list(NORMAS_MTC[capa]["huso"].keys())

    pasos = list(range(0, 100 + paso_pct, paso_pct))

    mejor_global: ResultadoMezcla | None = None
    mejor_global_sin_restriccion: ResultadoMezcla | None = None

    for gradacion in gradaciones:
        mejor_grad: ResultadoMezcla | None = None
        mejor_grad_sin_restriccion: ResultadoMezcla | None = None

        if n == 2:
            combinaciones = [(p, 100 - p) for p in pasos]
        else:
            # grid general para n materiales: todas las combinaciones de
            # enteros que suman 100 en pasos de paso_pct
            combinaciones = [
                combo for combo in itertools.product(pasos, repeat=n)
                if sum(combo) == 100
            ]

        for combo in combinaciones:
            fracciones = [c / 100.0 for c in combo]
            resultado = evaluar_mezcla(materiales, fracciones, capa, gradacion, altitud_msnm)

            if mejor_grad_sin_restriccion is None or resultado.desviacion_huso < mejor_grad_sin_restriccion.desviacion_huso:
                mejor_grad_sin_restriccion = resultado

            if resultado.cumple_granulometria and (resultado.cumple_plasticidad or not exigir_cumplimiento_plasticidad):
                if mejor_grad is None or resultado.desviacion_huso < mejor_grad.desviacion_huso:
                    mejor_grad = resultado

        if mejor_grad is not None:
            if mejor_global is None or mejor_grad.desviacion_huso < mejor_global.desviacion_huso:
                mejor_global = mejor_grad
        if mejor_grad_sin_restriccion is not None:
            if mejor_global_sin_restriccion is None or mejor_grad_sin_restriccion.desviacion_huso < mejor_global_sin_restriccion.desviacion_huso:
                mejor_global_sin_restriccion = mejor_grad_sin_restriccion

    return mejor_global if mejor_global is not None else mejor_global_sin_restriccion


# ---------------------------------------------------------------------------
# 6. REPORTE LEGIBLE
# ---------------------------------------------------------------------------

def imprimir_reporte(resultado: ResultadoMezcla, capa: str, altitud_msnm: float):
    print("=" * 70)
    print(f"DOSIFICACION OPTIMA -- capa: {capa.upper()}  |  altitud: {altitud_msnm} msnm")
    print(f"Gradacion objetivo usada: {resultado.gradacion_objetivo}")
    print("-" * 70)
    print("Proporciones:")
    for nombre, frac in resultado.proporciones.items():
        print(f"  - {nombre}: {frac*100:.0f} %")
    print("-" * 70)
    print("Curva granulometrica resultante de la mezcla:")
    huso = NORMAS_MTC[capa]["huso"][resultado.gradacion_objetivo]
    for tamiz in TAMICES:
        rango = huso.get(tamiz)
        valor = resultado.curva[tamiz]
        if rango is None:
            print(f"  {tamiz:8s}: {valor:6.1f} %  (sin limite normado en esta tabla)")
        else:
            ok = "OK" if rango[0] - 1e-6 <= valor <= rango[1] + 1e-6 else "FUERA DE HUSO"
            print(f"  {tamiz:8s}: {valor:6.1f} %   huso=[{rango[0]}-{rango[1]}]%   -> {ok}")
    print("-" * 70)
    print(f"LL mezcla: {resultado.LL if resultado.LL is not None else 'N/A'}")
    print(f"IP mezcla: {resultado.IP if resultado.IP is not None else 'N/A'}")
    print(f"Desviacion cuadratica media al punto medio del huso: {resultado.desviacion_huso:.3f}")
    print("-" * 70)
    print(f"Cumple granulometria: {resultado.cumple_granulometria}")
    print(f"Cumple plasticidad:   {resultado.cumple_plasticidad}")
    print(f"CUMPLE NORMA COMPLETA: {resultado.cumple_norma_completa}")
    if resultado.detalle_incumplimientos:
        print("Incumplimientos:")
        for inc in resultado.detalle_incumplimientos:
            print(f"  - {inc}")
    print("=" * 70)


# ---------------------------------------------------------------------------
# 7. EJEMPLO ILUSTRATIVO (datos inventados pero fisicamente razonables)
#    ESTO NO ES UN CASO REAL -- es solo para probar que la calculadora
#    funciona de principio a fin.
# ---------------------------------------------------------------------------

def ejemplo_ilustrativo():
    print("\n" + "#" * 70)
    print("# EJEMPLO ILUSTRATIVO (datos inventados, NO es un caso real de campo)")
    print("#" * 70 + "\n")

    # Material A: grava / material grueso de cantera, con pocos finos y sin
    # plasticidad medible (material granular limpio, no plastico -> IP ~ 0).
    material_grueso = Material(
        nombre="Material A (grava de cantera)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 95.0, "1\"": 80.0, "3/4\"": 65.0,
            "3/8\"": 42.0, "N4": 28.0, "N10": 14.0, "N40": 6.0, "N200": 2.5,
        },
        LL=None, LP=None, IP=0.0,  # no plastico
    )

    # Material B: material fino de "liga" (p.ej. arcilla arenosa/limo de
    # prestamo), con bastante fino y plasticidad moderada.
    material_fino = Material(
        nombre="Material B (ligante fino)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 100.0, "1\"": 100.0, "3/4\"": 100.0,
            "3/8\"": 98.0, "N4": 95.0, "N10": 88.0, "N40": 70.0, "N200": 42.0,
        },
        LL=22.0, LP=17.0,  # IP se calcula automaticamente = 5.0
    )

    print(f"{material_grueso.nombre}: IP={material_grueso.IP}")
    print(f"{material_fino.nombre}: LL={material_fino.LL}, LP={material_fino.LP}, IP={material_fino.IP}\n")

    for capa in ("subbase", "base"):
        for altitud in (2800, 3500):
            print(f"\n>>> Caso: capa={capa}, altitud={altitud} msnm")
            resultado = optimizar_dosificacion(
                materiales=[material_grueso, material_fino],
                capa=capa,
                altitud_msnm=altitud,
                paso_pct=1,
            )
            imprimir_reporte(resultado, capa, altitud)


def ejemplo_ilustrativo_3_materiales():
    """Caso 3 (inventado, NO es un caso real de campo): cantera principal +
    2 materiales correctores distintos -- uno aporta mas finos/granulometria
    (corrector A) y otro aporta mas plasticidad controlada (corrector B).
    Confirma que optimizar_dosificacion() funciona igual de bien con 3
    materiales (n=3) que con 2, sin cambios en la logica de evaluacion."""
    print("\n" + "#" * 70)
    print("# EJEMPLO 3 ILUSTRATIVO (3 materiales, datos inventados)")
    print("#" * 70 + "\n")

    cantera_principal = Material(
        nombre="Cantera principal (gruesa, pocos finos)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 92.0, "1\"": 75.0, "3/4\"": 60.0,
            "3/8\"": 35.0, "N4": 20.0, "N10": 10.0, "N40": 4.0, "N200": 1.5,
        },
        LL=None, LP=None, IP=0.0,
    )
    corrector_granulometrico = Material(
        nombre="Corrector A (arena con finos, ajusta curva)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 100.0, "1\"": 100.0, "3/4\"": 100.0,
            "3/8\"": 95.0, "N4": 85.0, "N10": 65.0, "N40": 40.0, "N200": 18.0,
        },
        LL=24.0, LP=19.0,  # IP = 5.0, dentro de limites
    )
    corrector_plasticidad = Material(
        nombre="Corrector B (fino de liga, ajusta plasticidad)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 100.0, "1\"": 100.0, "3/4\"": 100.0,
            "3/8\"": 100.0, "N4": 98.0, "N10": 95.0, "N40": 85.0, "N200": 55.0,
        },
        LL=20.0, LP=16.0,  # IP = 4.0
    )

    print(f"{cantera_principal.nombre}: IP={cantera_principal.IP}")
    print(f"{corrector_granulometrico.nombre}: LL={corrector_granulometrico.LL}, IP={corrector_granulometrico.IP}")
    print(f"{corrector_plasticidad.nombre}: LL={corrector_plasticidad.LL}, IP={corrector_plasticidad.IP}\n")

    for capa in ("subbase", "base"):
        for altitud in (2800, 3500):
            print(f"\n>>> Caso 3 materiales: capa={capa}, altitud={altitud} msnm")
            resultado = optimizar_dosificacion(
                materiales=[cantera_principal, corrector_granulometrico, corrector_plasticidad],
                capa=capa,
                altitud_msnm=altitud,
                paso_pct=5,  # grid mas grueso: n=3 crece O(pasos^2), 5% es suficiente para el ejemplo
            )
            imprimir_reporte(resultado, capa, altitud)


if __name__ == "__main__":
    ejemplo_ilustrativo()
    ejemplo_ilustrativo_3_materiales()
