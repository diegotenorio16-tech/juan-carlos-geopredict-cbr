# Limitaciones conocidas del software y del modelo

Listadas tal como se hallaron en el inventario del código. **No se corrigieron**: cada punto espera la decisión de los autores. Las líneas se refieren a los archivos de este repositorio (la numeración puede variar unas líneas respecto al inventario original por la limpieza de comentarios).

## Inconsistencias internas del código
1. **IP máximo de la base a ≥ 3000 msnm:** corregido el 20-dic-2026. Ambos módulos (`code/geopredict_cbr/app/cbr_core.py`, ~línea 601, y `code/geopredict_cbr/dosificacion/calculadora_dosificacion.py`, ~línea 81) usan ahora 2 % a esa altitud, según la CE.010 (Tabla 9). La EG-2013 (ámbito rural) plantea un criterio distinto, que el código documenta; el software sigue la norma urbana.
2. **Umbral de tráfico de la base:** `cbr_core.py` usa «< 10^6 EE» (~línea 558) y la tabla impresa dice «≤ 10×10⁶ EE» (~línea 917).
3. **LL y CBR mínimo de la base en la dosificación** marcados «NO verificado» en `calculadora_dosificacion.py` (~líneas 22-25 y 78).
4. **Versiones de `cbr_core.py`:** la de este repositorio es la que usa el artículo; versiones anteriores del código pueden mostrar etiquetas distintas de las categorías S1 («Pobre») y S5 («Extraordinaria»).
5. La tabla de calicatas por IMDA es «elaboración propia» a partir de la RD 037-2008-MTC/14 y el Manual de Ensayo de Materiales; el código admite que una versión previa tenía otros valores para 3 y 4 carriles por sentido.
6. Los comentarios del código pueden conservar referencias a análisis internos no publicados.

## Alcance del software
- No diseña espesores de subbase ni de base; solo verifica aptitud (CBR, LL, IP, altitud). El único espesor que calcula es el de afirmado (NAASRA, validado solo de forma cualitativa contra el Cuadro 11.1 del Manual: la fórmula da 172,7 mm donde la tabla redondea a 200 mm).
- No evalúa Los Ángeles, equivalente de arena, sales solubles ni durabilidad (no son entradas).
- Las verificaciones de aptitud de capas sobre un CBR **predicho** caen fuera del dominio del modelo (entrenado solo con calicatas de subrasante).
- El mapa usa recursos en línea (Leaflet y teselas de OpenStreetMap); sin internet no se dibuja.
- La litología INGEMMET es solo informativa; el modelo no se entrenó con litología.

## Modelo y datos
- **Este repositorio no incluye datos de expedientes ni modelos entrenados.** Solo trae un ejemplo sintético (`data/ejemplo_sintetico_cbr.csv`). Las cifras del artículo (por ejemplo R² = 0,568 en validación por expediente) se obtienen con la base completa, disponible a solicitud razonable; con el ejemplo sintético no se reproducen y cualquier métrica calculada sobre él carece de significado.
- Validación por expediente (LOGO): el desempeño en proyectos nuevos es moderado; la partición aleatoria lo sobreestima.
- Categoría S0 (CBR < 3 %): sin desempeño demostrado; el ensayo no se sustituye.
- Hiperparámetros del modelo principal elegidos con todos los expedientes (no anidados); el índice de grupo faltante se imputa con la mediana global; el SUCS agrupado se calcula con todo el conjunto.
- La clasificación AASHTO y SUCS falta en una parte de los ensayos de la base completa, sobre todo por expedientes completos.
- Modelos regionales (cuando se generan con una base que los permita): muestras menores, usar con cautela. CBR al 100 %: exploratorio.
- Sin la carpeta `modelos/` la interfaz no arranca: `cargar_recursos_nacionales` lee `modelos/metadata_modelos.json` y los `.pkl`, y la falta del archivo produce un `FileNotFoundError` (se muestra como «Error inesperado» y se escribe en `error_geopredict.log`). Los modelos no se distribuyen; se generan con `code/analysis/entrenar_produccion.py` (por ejemplo `python entrenar_produccion.py 4`, según el README) antes de abrir la interfaz. El CBR al 100 % y los alcances regionales se desactivan si faltan sus archivos.
- Las métricas de validación que muestra la interfaz (R², recalls, precisiones) son las del modelo cargado, leídas del bloque `metricas_validacion` de `metadata_modelos.json`; si ese bloque no existe en los metadatos, la interfaz muestra «n.d.». Las cifras del artículo no están escritas en el código.
- Con modelos entrenados sobre el ejemplo sintético, la interfaz funciona, pero sus predicciones no tienen validez ingenieril.
