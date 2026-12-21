# Huso granulométrico y límites de plasticidad MTC (EG-2013) — Sub-base y Base Granular

## 1. Fuente verificada (documento oficial del MTC)

Las tablas de esta sección **se extrajeron directamente** (captura de página renderizada y
transcripción manual de los valores, no de memoria) de una publicación de terceros que reproduce las tablas del EG-2013 (copia local no redistribuida).

- Páginas 29–30 del PDF (numeración interna del libro: págs. 28–29): **Tabla 7** y **Tabla 8**,
  reproducidas por el autor del libro desde el *"Manual de Carreteras EG-2013"* del MTC,
  rotuladas explícitamente como **Tabla 402-02** (Sub-base Granular — Requerimientos de
  Ensayos Especiales) y **Tabla 402-01** (Sub-base Granular — Requerimientos Granulométricos).
- Página 31 del PDF (numeración interna: pág. 30): **Tabla 9**, rotulada **Tabla 403-01**
  (Base Granular — Requerimientos Granulométricos), fuente citada dentro de la tabla: ASTM D 1241.

Estas tablas son fotografías/capturas de las tablas originales del EG-2013 insertadas como
imagen dentro del PDF (no texto seleccionable), por lo que fueron leídas visualmente
(render a imagen + lectura) para transcribir los valores exactos que se listan abajo.

No se dispuso del documento oficial completo "EG-2013 Especificaciones Técnicas Generales para
Construcción de Carreteras" en PDF con todas sus secciones; la Sección 402/403 completa no se
consultó directamente.

## 2. Tabla 402-01 — Requerimientos Granulométricos para SUB-BASE Granular

| Tamiz | Gradación A (1) | Gradación B | Gradación C | Gradación D |
|---|---|---|---|---|
| 50 mm (2")   | 100   | 100   | –     | –     |
| 25 mm (1")   | –     | 75–95 | 100   | 100   |
| 9.5 mm (3/8")| 30–65 | 40–75 | 50–85 | 60–100|
| 4.75 mm (N°4)| 25–55 | 30–60 | 35–65 | 50–85 |
| 2.0 mm (N°10)| 15–40 | 20–45 | 25–50 | 40–70 |
| 425 µm (N°40)| 8–20  | 15–30 | 15–30 | 25–45 |
| 75 µm (N°200)| 2–8   | 5–15  | 5–15  | 8–15  |

(1) La curva de Gradación "A" deberá emplearse en zonas cuya altitud sea igual o superior a 3000 msnm.
Fuente citada en el libro: ASTM D 1241 (equivalente a Tabla 402-01 del Manual de Carreteras EG-2013).

### Tabla 402-02 — Requerimientos de Ensayos Especiales (Sub-base Granular)

| Ensayo | Norma MTC | < 3000 msnm | ≥ 3000 msnm |
|---|---|---|---|
| Abrasión Los Ángeles | MTC E 207 | 50% máx. | 50% máx. |
| CBR (1) | MTC E 132 | 40% mín. | 40% mín. |
| Límite Líquido | MTC E 110 | 25% máx. | 25% máx. |
| Índice de Plasticidad | MTC E 111 | 6% máx. | 4% máx. |
| Equivalente de Arena | MTC E 114 | 25% mín. | 35% mín. |
| Sales Solubles | MTC E 219 | 1% máx. | 1% máx. |
| Partículas Chatas y Alargadas | — (D 4791) | 20% máx. | 20% máx. |

(1) Referido al 100% de la Máxima Densidad Seca y una Penetración de Carga de 0.1" (2.5 mm).

## 3. Tabla 403-01 — Requerimientos Granulométricos para BASE Granular

| Tamiz | Gradación A | Gradación B | Gradación C | Gradación D |
|---|---|---|---|---|
| 50 mm (2")   | 100   | 100   | –     | –     |
| 25 mm (1")   | –     | 75–95 | 100   | 100   |
| 9.5 mm (3/8")| 30–65 | 40–75 | 50–85 | 60–100|
| 4.75 mm (N°4)| 25–55 | 30–60 | 35–65 | 50–85 |
| 2.0 mm (N°10)| 15–40 | 20–45 | 25–50 | 40–70 |
| 425 µm (N°40)| 8–20  | 15–30 | 15–30 | 25–45 |
| 75 µm (N°200)| 2–8   | 5–15  | 5–15  | 8–15  |

Nota de la fuente: para zonas con altitud ≥ 3000 msnm se debe seleccionar la Gradación "A"
(menos finos, menor riesgo de congelamiento del agua atrapada).

(Nota del redactor del presente documento: en el EG-2013 real los porcentajes que pasan
de la Tabla 403-01 de Base Granular son, en efecto, numéricamente iguales a los de la
Tabla 402-01 de Sub-base Granular; lo que cambia entre sub-base y base son los demás
requisitos de calidad — CBR mínimo, abrasión, equivalente de arena, IP — no el huso
granulométrico. Esto es consistente con lo encontrado en el archivo local.)

## 4. Límites de plasticidad para BASE Granular (Tabla 403-02) — NO verificado localmente

El libro fuente (`texto de apoyo de pavimentos (no publicado)`) no incluye, dentro de las páginas
revisadas (29–53), la tabla equivalente a la 403-02 (Ensayos Especiales para Base Granular)
con sus valores de Límite Líquido e Índice de Plasticidad — solo trae la tabla granulométrica
403-01 y luego pasa a los requisitos de la norma RNE CE.010 (vías urbanas, no EG-2013).

Por lo tanto, los valores que usa la calculadora para el filtro de plasticidad de BASE
granular **son de conocimiento general de ingeniería vial peruana, no de un archivo
verificado del proyecto**, y se marcan así explícitamente en el código:

- Límite Líquido: ≤ 25% máx.
- Índice de Plasticidad: ≤ 4% máx. (ambos rangos de altitud)
- CBR mínimo: 80% (tránsito ≤ 10×10⁶ ejes equivalentes) / 100% (tránsito > 10×10⁶ ejes
  equivalentes, confirmado también en el "Manual de Carreteras: Suelos, Geología, Geotecnia
  y Pavimentos" 2013, Cuadro N° 10.2, pág. 132).

Si se requiere el valor exacto y oficial de la Tabla 403-02, se recomienda conseguir el PDF
oficial del MTC "EG-2013 Especificaciones Técnicas Generales para Construcción de
Carreteras" (Resolución Directoral N° 22-2013-MTC/14), que no se consultó completo.

## 5bis. Alcance del ensayo CBR (MTC E 132) sobre subrasante/sub-base/base — VERIFICADO

Corrección normativa, verificada contra la norma MTC E 132 (copia local no redistribuida):

**Norma MTC E 132 "CBR DE SUELOS (LABORATORIO)", página 248 del PDF, sección "2.0 FINALIDAD Y
ALCANCE"**, transcrito textualmente del render de esa página (no de memoria):

> 2.1 "Este método de ensayo se usa para evaluar la resistencia potencial de **subrasante,
> subbase y material de base**, incluyendo materiales reciclados para usar en pavimentos de
> vías y de campos de aterrizaje. El valor de CBR obtenido en esta prueba forma una parte
> integral de varios métodos de diseño de pavimento flexible."
>
> 2.5 "Este índice se utiliza para evaluar la capacidad de soporte de los suelos de
> **subrasante y de las capas de base, subbase y de afirmado**."

**Confirmado: el ensayo CBR (E-132) aplica explícitamente a subrasante, sub-base Y base**
(y afirmado). Esto respalda que la calculadora de dosificación pueda usarse tanto para
sub-base (402-01/402-02) como para base (403-01), tal como ya hacía.

**Equivalencia ASTM** (misma página 248, sección "3.0 REFERENCIAS NORMATIVAS", 3.1):
> "ASTM D 1883: Standard Test Method for CBR (California Bearing Ratio) of
> Laboratory-Compacted Soils."

Es decir **MTC E 132 ≡ ASTM D 1883**, citado explícitamente en el encabezado normativo del
propio manual (no es una equivalencia asumida de memoria). No se buscó ni se confirmó en este
PDF una equivalencia AASHTO explícita para el CBR (el manual solo cita ASTM D 1883 en esta
sección); si se necesita la equivalencia AASHTO, debe verificarse aparte — no se da por buena
aquí.

### Flujo de 2 pasos para sub-base/base (criterio de ingeniería vial)

Dado que el CBR aplica a un material de cantera que de por sí ya es granular, la práctica
normativa real para sub-base/base **no es "siempre mezclar 2 materiales"**. Es un flujo de
2 pasos:

1. **Paso 1** — ensayar el material de cantera SOLO y verificar si, ajustando únicamente el
   zarandeo/cribado (seleccionando qué fracción de tamiz usar de la MISMA cantera, sin agregar
   un segundo material), su curva granulométrica ya cae dentro de alguna gradación A/B/C/D del
   huso (402-01 sub-base o 403-01 base) y cumple los límites de plasticidad. Implementado en
   `verificacion_cantera_sola.py` (función `evaluar_zarandeo_cantera_sola`).
2. **Paso 2** — SOLO si el material de cantera solo no cumple con ningún corte de zarandeo, se
   calcula una combinación con uno o más materiales adicionales (liga) para corregir la curva.
   Esto es lo que ya hacía `calculadora_dosificacion.py` (`optimizar_dosificacion`), ahora
   generalizado para aceptar de 2 a 3 materiales simultáneos (a veces se necesita un corrector
   de granulometría y otro de plasticidad por separado).

Sobre la fuente de este flujo: el zarandeo como método de dosificación de UNA sola cantera (sin
segundo material) está respaldado por `texto de apoyo de pavimentos (no publicado)`, página 192 (Capítulo V,
"Diseño de afirmados", 5.1 Introducción): *"Constituidas por una capa de revestimiento con
materiales de cantera, dosificadas naturalmente o por medios mecánicos (zarandeo), que tenga:
piedra, arena y finos o arcilla."* Esta cita confirma el zarandeo como método reconocido, pero
pertenece al capítulo de afirmados, no es un procedimiento "Paso 1 / Paso 2" numerado
explícitamente para sub-base/base en los PDFs disponibles. El flujo de 2 pasos en sí es el
criterio de ingeniería vial — consistente con esta cita,
pero no transcrito literalmente como un protocolo normado. Se deja esto explícito para no
inventar una cita que no existe.

**Supuesto de cálculo del Paso 1 (declarado, no normado):** al cribar descartando la fracción
retenida sobre un tamiz de corte, la curva de la fracción que pasa se reescala linealmente
(`%pasa_nuevo(t) = %pasa_original(t) / %pasa_original(corte) × 100`) y se asume que el LL/IP del
material no cambia con el cribado (plasticidad de finos uniforme en toda la curva). Ver
docstring completo de `verificacion_cantera_sola.py`.

## 5ter. Generalización a 2–3 materiales (Paso 2)

`optimizar_dosificacion()` ya era genérico para N≥2 materiales (grid de combinaciones de
enteros que suman 100%); se confirmó y se documenta explícitamente que soporta 2 o 3 materiales
(p. ej. cantera principal + corrector de granulometría + corrector de plasticidad). El requisito
de plasticidad por altitud (Tabla 402-02: IP≤6% si <3000 msnm, IP≤4% si ≥3000 msnm) se evalúa
siempre sobre el resultado FINAL de la mezcla (no por material individual), por lo que aplica
igual con 2 o con 3 materiales — no requirió cambios en la lógica de `evaluar_mezcla`.

## 5. Resumen de qué se usa en la calculadora

La calculadora (`calculadora_dosificacion.py`) usa:
- Huso granulométrico de Sub-base (Tabla 402-01) y de Base (Tabla 403-01) — **verificados**,
  transcritos de `texto de apoyo de pavimentos (no publicado)`.
- Límites de plasticidad de Sub-base (Tabla 402-02: LL≤25%, IP≤6%/4% según altitud) — **verificados**.
- Límite de plasticidad de Base: IP según CE.010 Tabla 9 (4 % <3000 msnm; 2 % ≥3000 msnm), verificado el 20-dic-2026; LL≤25% — **de conocimiento general, NO verificado
  en archivo local**, claramente marcado con la bandera `fuente="conocimiento_general"` en
  el diccionario de normas del script.
