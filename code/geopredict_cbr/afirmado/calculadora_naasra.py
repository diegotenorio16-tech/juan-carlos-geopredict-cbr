"""
calculadora_naasra.py
======================

Modulo de diseno de espesor de afirmado (pavimento no pavimentado / flexible)
mediante el metodo NAASRA, complementario a la prediccion de CBR que ya hace
el software GeoPredict CBR.

Formula y fuente (verificada, NO inventada de memoria):

    e = [219 - 211 * log10(CBR) + 58 * (log10(CBR))**2] * log10(Nrep / 120)

Donde:
    e    = espesor de la capa de afirmado, en mm.
    CBR  = valor del CBR de la subrasante, en %.
    Nrep = numero de repeticiones de Ejes Equivalentes (EE) para el carril
           de diseno.

Fuente: MTC - "Manual de Carreteras: Suelos, Geologia, Geotecnia y
Pavimentos", Capitulo 11 "Afirmado", seccion 11.2 "Secciones de Capas de
Afirmado", pagina impresa 138 (pagina 147 del archivo PDF de 355 paginas).
Archivo del proyecto:
MANUALES GUIAS/MANUAL DE CARRETERAS Y SUELOS.pdf

Ver tambien [carpeta del software]/
afirmado\\METODO_NAASRA.md para la cita textual completa y la validacion de
la formula contra el Cuadro 11.1 (tabla de espesores) del mismo manual.

Rango de validez segun el manual:
    - CBR > 6%  (si CBR < 6%, el manual indica estudio especifico de
      estabilizacion/reemplazo de subrasante; esta funcion lo advierte).
    - Hasta 300,000 EE en el periodo de diseno.
    - Espesor de diseno: la formula se redondea siempre hacia arriba a multiplos
      de 50 mm (150, 200, 250, ...), como en el Cuadro 11.1 del Manual.
    - Espesor minimo constructivo practico: 150 mm (el manual nunca reporta
      espesores menores en su tabla de referencia, aunque la formula pura
      de un valor inferior).
    - Espesor maximo tabulado en el manual: 350 mm (valores de formula que
      excedan ese techo se reportan igual, con una advertencia).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


ESPESOR_MINIMO_MM = 150.0
PASO_REDONDEO_MM = 50.0  # CORRECCION 2026-12-22: redondeo constructivo hacia arriba
ESPESOR_MAXIMO_REFERENCIA_MM = 350.0
CBR_MINIMO_VALIDO = 6.0
EE_MAXIMO_REFERENCIA = 300_000


@dataclass
class ResultadoNaasra:
    cbr: float
    ee: float
    espesor_formula_mm: float
    espesor_diseno_mm: float
    advertencias: list
    referencial: bool = False  # True si CBR < 6 %: la formula no es directamente aplicable

    def __str__(self) -> str:
        txt = (
            f"CBR subrasante = {self.cbr:.1f}%  |  EE diseno = {self.ee:,.0f}\n"
            f"Espesor (formula NAASRA, sin redondear) = {self.espesor_formula_mm:.1f} mm\n"
            f"Espesor de diseno recomendado            = {self.espesor_diseno_mm:.0f} mm"
            + (" (REFERENCIAL)" if self.referencial else "")
        )
        if self.advertencias:
            txt += "\nAdvertencias:\n" + "\n".join(f"  - {a}" for a in self.advertencias)
        return txt


def calcular_espesor_afirmado(cbr: float, ee: float) -> ResultadoNaasra:
    """
    Calcula el espesor de afirmado requerido segun el metodo NAASRA, tal
    como lo adopta el Manual de Carreteras del MTC (Peru), Capitulo 11,
    seccion 11.2 (ver docstring del modulo y METODO_NAASRA.md para la cita
    exacta y pagina).

    Formula:
        e = [219 - 211*log10(CBR) + 58*(log10(CBR))**2] * log10(EE / 120)

    Parametros
    ----------
    cbr : float
        CBR de la subrasante, en porcentaje (ej. 8.5 para 8.5%). Puede venir
        directamente de la prediccion del modelo de CBR ya existente en el
        software, o ingresarse manualmente.
    ee : float
        Numero de Ejes Equivalentes (EE) de diseno, acumulados en el carril
        de diseno durante el periodo de diseno (numero entero positivo,
        tipicamente entre unos miles y 300,000 para este metodo).

    Retorna
    -------
    ResultadoNaasra
        Objeto con el espesor "crudo" de formula (mm), el espesor de diseno
        ya acotado a los limites practicos del manual (minimo 150 mm), y
        advertencias si los parametros caen fuera del rango de validez
        documentado.

    Lanza
    -----
    ValueError
        Si cbr <= 0 o ee <= 0 (la formula usa log10 y no esta definida en
        ese dominio).
    """
    if cbr is None or ee is None:
        raise ValueError("CBR y EE son obligatorios.")
    if cbr <= 0:
        raise ValueError(f"CBR debe ser > 0. Se recibio CBR={cbr}.")
    if ee <= 0:
        raise ValueError(f"EE debe ser > 0. Se recibio EE={ee}.")

    log_cbr = math.log10(cbr)
    base = 219.0 - 211.0 * log_cbr + 58.0 * (log_cbr ** 2)
    factor_trafico = math.log10(ee / 120.0)
    espesor_formula = base * factor_trafico

    advertencias = []

    if cbr < CBR_MINIMO_VALIDO:
        advertencias.append(
            f"CBR={cbr:.1f}% es menor a 6%: corresponde a las categorias S0 "
            "(subrasante inadecuada) o S1 (subrasante insuficiente) del Manual de "
            "Carreteras (Suelos, Geologia, Geotecnia y Pavimentos) y requiere un estudio especifico de "
            "estabilizacion o reemplazo de suelos; la formula NAASRA no es "
            "directamente aplicable en este rango."
        )

    if ee > EE_MAXIMO_REFERENCIA:
        advertencias.append(
            f"EE={ee:,.0f} supera el limite de referencia del metodo (300,000 EE). "
            "El manual recomienda para trafico mayor usar las metodologias de "
            "pavimentos (flexibles/semirrigidos/rigidos) en vez de afirmado."
        )

    if factor_trafico <= 0:
        advertencias.append(
            f"EE={ee:,.0f} es tan bajo (<=120) que el factor de trafico log10(EE/120) "
            "es <= 0, lo que produce un espesor de formula nulo o negativo; se "
            "aplica el espesor minimo constructivo de 150 mm."
        )

    if espesor_formula < ESPESOR_MINIMO_MM:
        espesor_diseno = ESPESOR_MINIMO_MM
        advertencias.append(
            f"Espesor de formula ({espesor_formula:.1f} mm) es menor al minimo "
            f"constructivo practico del manual ({ESPESOR_MINIMO_MM:.0f} mm); se "
            "adopta el minimo."
        )
    else:
        # CORRECCION 2026-12-22: espesor de diseno = formula redondeada SIEMPRE hacia
        # arriba a multiplo de 50 mm (criterio constructivo; Cuadro 11.1 del Manual,
        # p. 139 impresa, p. 148 del PDF). La formula no cambia; round(...,6) evita saltos por error de coma flotante.
        espesor_diseno = max(
            ESPESOR_MINIMO_MM,
            math.ceil(round(espesor_formula, 6) / PASO_REDONDEO_MM) * PASO_REDONDEO_MM)

    if espesor_diseno > ESPESOR_MAXIMO_REFERENCIA_MM:
        advertencias.append(
            f"Espesor calculado ({espesor_diseno:.1f} mm) supera el maximo tabulado "
            f"en el Cuadro 11.1 del manual ({ESPESOR_MAXIMO_REFERENCIA_MM:.0f} mm); "
            "revisar si corresponde otra solucion estructural (pavimento)."
        )

    return ResultadoNaasra(
        cbr=cbr,
        ee=ee,
        espesor_formula_mm=espesor_formula,
        espesor_diseno_mm=espesor_diseno,
        advertencias=advertencias,
        referencial=cbr < CBR_MINIMO_VALIDO,
    )


def _demo():
    """Casos ilustrativos (CBR y EE inventados pero fisicamente razonables)."""
    casos = [
        ("Trocha rural, trafico muy bajo", 6.0, 15_000),
        ("Camino vecinal, trafico medio", 12.0, 80_000),
        ("Via de acceso a cantera, subrasante buena, trafico alto", 25.0, 250_000),
    ]
    for nombre, cbr, ee in casos:
        print(f"\n=== Caso: {nombre} ===")
        resultado = calcular_espesor_afirmado(cbr, ee)
        print(resultado)


if __name__ == "__main__":
    _demo()
