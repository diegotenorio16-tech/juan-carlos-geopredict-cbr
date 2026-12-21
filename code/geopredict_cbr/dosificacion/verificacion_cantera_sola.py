"""
PASO 1 del flujo de dosificacion de sub-base/base granular: verificar si un
UNICO material de cantera, ajustando solo el zarandeo/cribado (seleccionando
que tamiz usar como corte superior, sin agregar un segundo material), ya cae
dentro de alguna gradacion A/B/C/D del huso MTC (EG-2013).

CORRECCION NORMATIVA: el ensayo CBR (MTC E 132) aplica a subrasante, sub-base
Y base. Para sub-base/base la practica normativa real es un flujo de 2 pasos:

  PASO 1 (este modulo): se ensaya el material de cantera SOLO (ya es un
          material granular) y se verifica si, ajustando unicamente el
          zarandeo/cribado (que fracciones de tamiz usar de la MISMA
          cantera, sin agregar un segundo material), ya cumple el huso
          granulometrico y los limites de plasticidad exigidos.
  PASO 2: SOLO si el material de cantera solo no cumple (su curva natural no
          se puede ajustar dentro del huso con cribado), se calcula una
          combinacion con uno o mas materiales adicionales (liga) -- esto ya
          lo hace `calculadora_dosificacion.py` (optimizar_dosificacion,
          generalizado a 2 o 3 materiales).

FUENTES VERIFICADAS (ver HUSO_GRANULOMETRICO_MTC.md seccion 6 para el detalle
y las citas completas; aqui solo el resumen):

1. Alcance del ensayo CBR sobre subrasante/sub-base/base:
   `MANUALES GUIAS/MANUAL DE ENSAYO DE MATERIALES.pdf`
   Norma MTC E 132 "CBR DE SUELOS (LABORATORIO)", pagina 248, numerales
   2.1 y 2.5 ("FINALIDAD Y ALCANCE"):
     2.1: "Este metodo de ensayo se usa para evaluar la resistencia potencial
          de subrasante, subbase y material de base, incluyendo materiales
          reciclados para usar en pavimentos de vias y de campos de
          aterrizaje."
     2.5: "Este indice se utiliza para evaluar la capacidad de soporte de
          los suelos de subrasante y de las capas de base, subbase y de
          afirmado."
   CONFIRMADO TEXTUALMENTE EN EL PDF: el CBR (E-132) aplica a subrasante,
   sub-base Y base. Transcrito hoy desde el render de la pagina 248, no de
   memoria.

2. Zarandeo como metodo valido de dosificacion de un material de cantera
   SIN agregar un segundo material:
   `MANUALES GUIAS/texto de apoyo de pavimentos (no publicado)`,
   pagina 192 (Capitulo V, "Diseño de afirmados", 5.1 Introduccion):
     "Las carreteras no pavimentadas con revestimiento granular en sus capas
     superiores y superficie de rodadura corresponden en general a
     carreteras de bajo volumen de transito [...] Constituidas por una capa
     de revestimiento con materiales de cantera, dosificadas naturalmente o
     por medios mecanicos (zarandeo), que tenga: piedra, arena y finos o
     arcilla."
   Esta cita CONFIRMA que el zarandeo (cribado mecanico de una misma
   cantera) es un metodo normal de dosificacion reconocido en la literatura
   tecnica revisada -- pero es del capitulo de AFIRMADOS, no un protocolo
   formal de "2 pasos" escrito explicitamente para sub-base/base en los PDFs
   disponibles. El flujo de 2 pasos en si (ensayar cantera sola primero,
   combinar con liga solo si no cumple) es el criterio de ingenieria vial
   explicado por el proyecto del proyecto, consistente con esta cita pero NO
   transcrito literalmente de un PDF como un procedimiento numerado. Esto se
   deja explicito aqui para no inventar una cita que no existe.

SUPUESTO DE CALCULO (declarado, no normado explicitamente): al cribar un
material de cantera descartando la fraccion retenida sobre un tamiz de
corte, se asume que:
  (a) la curva granulometrica de la fraccion que pasa el corte se "reescala"
      linealmente (pasa_nuevo(t) = pasa_original(t) / pasa_original(corte) *
      100, para tamices mas finos que el corte), que es la forma estandar de
      calcular la granulometria de una sub-fraccion obtenida por cribado; y
  (b) el Limite Liquido e Indice de Plasticidad del material NO cambian con
      el cribado (se asume que la plasticidad de los finos es uniforme en
      toda la curva de la cantera, no que varia segun el tamaño de
      particula). Esta es una simplificacion conservadora declarada; si en
      campo la plasticidad de los finos varia con el tamaño de grano, debe
      verificarse en laboratorio.

Uso:
    py -3.11 verificacion_cantera_sola.py
"""

from __future__ import annotations

from dataclasses import dataclass, field

from calculadora_dosificacion import (
    TAMICES,
    NORMAS_MTC,
    Material,
    _punto_medio,
)


# ---------------------------------------------------------------------------
# 1. CURVA RESULTANTE DE UN CRIBADO (ZARANDEO) CON UN SOLO TAMIZ DE CORTE
# ---------------------------------------------------------------------------

def curva_tras_zarandeo(material: Material, tamiz_corte: str) -> dict[str, float]:
    """Curva granulometrica de la fraccion de `material` que PASA el tamiz de
    corte `tamiz_corte` (se descarta todo lo retenido sobre ese tamiz).

    Para tamices iguales o mas gruesos que el corte: 100% (por definicion, ya
    no hay material retenido mayor al corte en la fraccion resultante).
    Para tamices mas finos que el corte: se reescala el % que pasa original
    dividiendo entre el % que pasaba el corte en la curva original (ver
    supuesto de calculo documentado en el modulo).
    """
    if tamiz_corte not in TAMICES:
        raise ValueError(f"Tamiz de corte invalido: {tamiz_corte}")
    idx_corte = TAMICES.index(tamiz_corte)
    pasa_corte = material.pasa[tamiz_corte]
    if pasa_corte <= 1e-6:
        raise ValueError(
            f"El material '{material.nombre}' practicamente no pasa el tamiz "
            f"{tamiz_corte} ({pasa_corte}%); no se puede usar como corte."
        )

    curva: dict[str, float] = {}
    for i, t in enumerate(TAMICES):
        if i <= idx_corte:
            curva[t] = 100.0
        else:
            curva[t] = min(100.0, material.pasa[t] / pasa_corte * 100.0)
    return curva


# ---------------------------------------------------------------------------
# 2. EVALUACION DE LA CURVA CRIBADA CONTRA EL HUSO (sin segundo material)
# ---------------------------------------------------------------------------

@dataclass
class ResultadoZarandeo:
    cumple: bool
    capa: str
    gradacion: str | None
    tamiz_corte: str | None          # None = material tal cual, sin cribar
    curva: dict[str, float] | None
    pct_material_descartado: float | None   # % retenido sobre el tamiz de corte (se desecha o se usa en otra partida)
    LL: float | None
    IP: float | None
    cumple_granulometria: bool
    cumple_plasticidad: bool
    desviacion_huso: float | None
    detalle_incumplimientos: list[str] = field(default_factory=list)
    candidatos_evaluados: int = 0


def evaluar_zarandeo_cantera_sola(
    material: Material,
    capa: str,                 # "subbase" o "base"
    altitud_msnm: float,
    gradaciones_a_probar: list[str] | None = None,
) -> ResultadoZarandeo:
    """PASO 1: evalua si el material de cantera, tal cual o cribado con algun
    tamiz de corte, cumple el huso + plasticidad de la capa/gradacion
    objetivo SIN agregar un segundo material.

    Prueba, para cada gradacion (A/B/C/D), la curva original (sin cribar) y
    la curva cribada con cada tamiz de TAMICES como corte (de mas grueso a
    mas fino). Entre todas las opciones que cumplen huso + plasticidad,
    prefiere:
      1) el corte que descarta MENOS material (mayor aprovechamiento de
         cantera), y
      2) a igualdad de descarte, la menor desviacion cuadratica media al
         punto medio del huso.

    Si ninguna opcion cumple, retorna `cumple=False` con el mejor resultado
    encontrado (el de menor desviacion) para que el usuario vea que tan lejos
    esta, y el software debe entonces activar el PASO 2 (segundo material).
    """
    norma = NORMAS_MTC[capa]
    gradaciones = gradaciones_a_probar or list(norma["huso"].keys())
    rango_altitud = ">=3000msnm" if altitud_msnm >= 3000 else "<3000msnm"
    LL_max = norma["LL_max"][rango_altitud]
    IP_max = norma["IP_max"][rango_altitud]

    # Candidatos: None = material tal cual (sin descartar nada), luego cada
    # tamiz como corte. No tiene sentido cortar en N200 (quedaria solo el
    # fondo), asi que se excluye.
    candidatos_corte: list[str | None] = [None] + [t for t in TAMICES if t != "N200"]

    mejor_que_cumple: ResultadoZarandeo | None = None
    mejor_sin_cumplir: ResultadoZarandeo | None = None
    n_evaluados = 0

    for gradacion in gradaciones:
        huso = norma["huso"][gradacion]
        for corte in candidatos_corte:
            n_evaluados += 1
            try:
                curva = curva_tras_zarandeo(material, corte) if corte is not None else dict(material.pasa)
            except ValueError:
                continue
            pct_descartado = 0.0 if corte is None else round(100.0 - material.pasa[corte], 2)

            desviacion = 0.0
            n_tamices_normados = 0
            incumplimientos: list[str] = []
            cumple_granulometria = True
            for t in TAMICES:
                rango = huso.get(t)
                if rango is None:
                    continue
                n_tamices_normados += 1
                pm = _punto_medio(rango)
                valor = curva[t]
                desviacion += (valor - pm) ** 2
                if not (rango[0] - 1e-6 <= valor <= rango[1] + 1e-6):
                    cumple_granulometria = False
                    incumplimientos.append(
                        f"Tamiz {t}: {valor:.1f}% fuera del rango [{rango[0]}-{rango[1]}]%"
                    )
            if n_tamices_normados:
                desviacion /= n_tamices_normados

            # La plasticidad se asume igual a la del material original (ver
            # supuesto de calculo documentado arriba): el cribado no cambia
            # LL/IP de los finos en este modelo.
            LL, IP = material.LL, material.IP
            cumple_plasticidad = True
            if LL is not None and LL > LL_max + 1e-6:
                cumple_plasticidad = False
                incumplimientos.append(f"LL={LL:.1f}% > LL_max={LL_max}% ({rango_altitud})")
            if IP is not None and IP > IP_max + 1e-6:
                cumple_plasticidad = False
                incumplimientos.append(f"IP={IP:.1f}% > IP_max={IP_max}% ({rango_altitud})")

            resultado = ResultadoZarandeo(
                cumple=cumple_granulometria and cumple_plasticidad,
                capa=capa,
                gradacion=gradacion,
                tamiz_corte=corte,
                curva=curva,
                pct_material_descartado=pct_descartado,
                LL=LL,
                IP=IP,
                cumple_granulometria=cumple_granulometria,
                cumple_plasticidad=cumple_plasticidad,
                desviacion_huso=desviacion,
                detalle_incumplimientos=incumplimientos,
            )

            if resultado.cumple:
                if mejor_que_cumple is None or (
                    (pct_descartado, resultado.desviacion_huso)
                    < (mejor_que_cumple.pct_material_descartado, mejor_que_cumple.desviacion_huso)
                ):
                    mejor_que_cumple = resultado
            else:
                if mejor_sin_cumplir is None or resultado.desviacion_huso < mejor_sin_cumplir.desviacion_huso:
                    mejor_sin_cumplir = resultado

    final = mejor_que_cumple if mejor_que_cumple is not None else mejor_sin_cumplir
    if final is None:
        # No debería pasar (siempre hay al menos "sin cribar"), pero por si acaso:
        final = ResultadoZarandeo(
            cumple=False, capa=capa, gradacion=None, tamiz_corte=None, curva=None,
            pct_material_descartado=None, LL=material.LL, IP=material.IP,
            cumple_granulometria=False, cumple_plasticidad=False, desviacion_huso=None,
            detalle_incumplimientos=["No se pudo evaluar ningun corte de zarandeo."],
        )
    final.candidatos_evaluados = n_evaluados
    return final


# ---------------------------------------------------------------------------
# 3. REPORTE LEGIBLE
# ---------------------------------------------------------------------------

def imprimir_reporte_zarandeo(resultado: ResultadoZarandeo):
    print("=" * 70)
    print(f"PASO 1 -- VERIFICACION DE CANTERA SOLA (zarandeo)  |  capa: {resultado.capa.upper()}")
    print("-" * 70)
    if resultado.cumple:
        corte_txt = (
            "sin necesidad de cribar (curva natural ya cumple)"
            if resultado.tamiz_corte is None
            else f"zarandeando/cribando con tamiz de corte {resultado.tamiz_corte} "
                 f"(se descarta ~{resultado.pct_material_descartado:.1f}% retenido sobre ese tamiz)"
        )
        print(f"RESULTADO: CUMPLE CON ZARANDEO, NO REQUIERE SEGUNDO MATERIAL")
        print(f"  Gradacion lograda: {resultado.gradacion}")
        print(f"  Metodo: {corte_txt}")
    else:
        print("RESULTADO: NO CUMPLE SOLO CON ZARANDEO -> REQUIERE COMBINACION CON SEGUNDO MATERIAL (PASO 2)")
        print(f"  Mejor opcion encontrada (gradacion {resultado.gradacion}, "
              f"corte={resultado.tamiz_corte or 'sin cribar'}):")
    if resultado.curva:
        print("-" * 70)
        print("Curva evaluada:")
        for t in TAMICES:
            print(f"  {t:8s}: {resultado.curva[t]:6.1f} %")
    print("-" * 70)
    print(f"LL: {resultado.LL if resultado.LL is not None else 'N/A'}   "
          f"IP: {resultado.IP if resultado.IP is not None else 'N/A'}")
    print(f"Cumple granulometria: {resultado.cumple_granulometria}")
    print(f"Cumple plasticidad:   {resultado.cumple_plasticidad}")
    if resultado.detalle_incumplimientos:
        print("Incumplimientos:")
        for inc in resultado.detalle_incumplimientos:
            print(f"  - {inc}")
    print(f"(candidatos de corte evaluados: {resultado.candidatos_evaluados})")
    print("=" * 70)


# ---------------------------------------------------------------------------
# 4. EJEMPLOS ILUSTRATIVOS (datos inventados, NO son casos reales de campo)
# ---------------------------------------------------------------------------

def ejemplo_cantera_cumple_con_zarandeo():
    """Caso 1: una cantera cuya curva natural (tal cual, sin cribar) tiene
    demasiado material grueso para Gradacion B de sub-base, pero si se criba
    descartando lo retenido sobre el tamiz de 3/4" (quedandose solo con la
    fraccion que pasa 3/4"), la curva resultante SI entra en el huso.
    """
    print("\n" + "#" * 70)
    print("# EJEMPLO 1 (inventado): cantera SOLA que SI cumple con zarandeo")
    print("#" * 70 + "\n")
    cantera = Material(
        nombre="Cantera X (ejemplo)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 90.0, "1\"": 78.0, "3/4\"": 70.0,
            "3/8\"": 46.0, "N4": 33.0, "N10": 22.0, "N40": 12.0, "N200": 6.0,
        },
        LL=None, LP=None, IP=0.0,
    )
    resultado = evaluar_zarandeo_cantera_sola(cantera, capa="subbase", altitud_msnm=2800)
    imprimir_reporte_zarandeo(resultado)


def ejemplo_cantera_no_cumple_requiere_segundo_material():
    """Caso 2: una cantera muy gruesa y limpia (casi sin finos en ningun
    corte posible) que, cribada como sea, no logra meter suficiente material
    fino dentro del huso -> requiere Paso 2 (combinar con un material de
    liga con mas finos).
    """
    print("\n" + "#" * 70)
    print("# EJEMPLO 2 (inventado): cantera SOLA que NO cumple -> requiere Paso 2")
    print("#" * 70 + "\n")
    cantera_gruesa = Material(
        nombre="Cantera Y (ejemplo, grava limpia)",
        pasa={
            "2\"": 100.0, "1 1/2\"": 88.0, "1\"": 60.0, "3/4\"": 45.0,
            "3/8\"": 20.0, "N4": 10.0, "N10": 5.0, "N40": 2.0, "N200": 0.8,
        },
        LL=None, LP=None, IP=0.0,
    )
    resultado = evaluar_zarandeo_cantera_sola(cantera_gruesa, capa="subbase", altitud_msnm=2800)
    imprimir_reporte_zarandeo(resultado)
    print("\n-> Como no cumple, el software debe habilitar el PASO 2 (calculadora_dosificacion.py)")
    print("   para combinar esta cantera con un segundo (y opcionalmente tercer) material.")


if __name__ == "__main__":
    ejemplo_cantera_cumple_con_zarandeo()
    ejemplo_cantera_no_cumple_requiere_segundo_material()
