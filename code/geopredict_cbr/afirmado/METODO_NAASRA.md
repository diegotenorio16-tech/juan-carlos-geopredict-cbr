# Método NAASRA: Diseño de espesor de afirmado

## Fuente verificada (fuente primaria del propio proyecto)

**Fuente:** (MTC, "Manual de Carreteras: Suelos, Geología, Geotecnia y Pavimentos", Dirección General de
Caminos y Ferrocarriles).

- **Capítulo 11 "Afirmado"**, sección **11.2 "Secciones de Capas de Afirmado"**.
- **Página impresa del manual: 138** (índice de página del PDF: **147** de 355, contando desde la
  portada; verificado abriendo el PDF con PyMuPDF/fitz y renderizando la página para confirmar
  visualmente la ecuación, porque la extracción de texto plano corrompía el signo "−").
- El **Cuadro 11.1 "Resumen"** (página impresa 139 / página PDF 148) trae la tabla de espesores de
  afirmado ya calculados para CBR 6%–>30% y EE de 10,000 a 300,000, usada aquí solo para
  **validar** la implementación (ver Tarea 2).

## Texto exacto del manual (citado literalmente)

> "Para el dimensionamiento de los espesores de la capa de afirmado se adoptó como representativa
> la siguiente ecuación del método NAASRA, (National Association of Australian State Road
> Authorities, hoy AUSTROADS) que relaciona el valor soporte del suelo (CBR) y la carga actuante
> sobre el afirmado, expresada en número de repeticiones de EE:"

## Fórmula

```
e = [219 − 211 × log10(CBR) + 58 × (log10(CBR))²] × log10(Nrep / 120)
```

Donde (definiciones literales del manual):
- **e** = espesor de la capa de afirmado, en **mm**.
- **CBR** = valor del CBR de la subrasante (en %).
- **Nrep** = número de repeticiones de EE (ejes equivalentes) para el carril de diseño.

### Rango de validez indicado por el manual
- Subrasante: **CBR > 6%** hasta **CBR > 30%**. Si CBR < 6% (categorías S0, inadecuada, y S1, insuficiente, del Manual), el
  manual indica que corresponde un **estudio específico de estabilización o reemplazo de suelos**,
  no el uso directo de esta fórmula.
- Tráfico: hasta **300,000 EE** en el periodo de diseño (más allá de eso se aplican otras
  metodologías de pavimentos, no afirmado).
- El manual también fija un **espesor mínimo constructivo práctico de 150 mm** (ningún valor de la
  tabla de referencia baja de 150 mm, aun cuando la fórmula pura dé un resultado menor).

## Validación contra el Cuadro 11.1 del manual

Se recalculó la fórmula para varios pares (CBR, EE) y se comparó contra el Cuadro 11.1:

| CBR | EE (Nrep) | e fórmula (mm) | e tabla manual (mm) |
|-----|-----------|----------------|----------------------|
| 6   | 10,000    | 172.7          | 200 (redondeado)     |
| 6   | 300,000   | 305.5          | 350 (redondeado)     |
| 30  | 300,000   | 115.2 → <150   | 150 (mínimo práctico)|

El manual redondea sus resultados a espesores constructivos discretos (150/200/250/300/350 mm);
la fórmula reproduce la misma tendencia y orden de magnitud, confirmando que la ecuación
transcrita es la correcta.

## Nota sobre el origen NAASRA

NAASRA (National Association of Australian State Road Authorities, hoy AUSTROADS) es el origen
australiano del método; el Manual de Carreteras peruano (MTC) la adoptó formalmente con la
ecuación anterior, y es la fuente usada en este software por ser normativa peruana vigente y
documento verificado del propio proyecto.

## Redondeo del espesor de diseño (22-dic-2026)

La fórmula no cambia. El espesor de diseño que entrega el software es el de la fórmula redondeado siempre hacia arriba a múltiplos de 50 mm, con mínimo de 150 mm (criterio constructivo; Cuadro 11.1 del Manual, p. 139 impresa, p. 148 del PDF). El valor de la fórmula sin redondear se sigue mostrando aparte. Con los tres pares de la tabla anterior resulta 200, 350 y 150 mm.
