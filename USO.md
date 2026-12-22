# Manual breve de uso

## 1. Antes de empezar
Instalar y entrenar los modelos de demostración según el `README.md` (instalación y paso 1). Sin la carpeta `code/geopredict_cbr/modelos/` el programa no arranca. Esos modelos se entrenan con datos sintéticos y **no sirven para diseñar**.

## 2. La interfaz (siete etapas, barra lateral)
| Etapa | Qué se hace |
|---|---|
| 1 Proyecto | Nombre, departamento, altitud, tipo de proyecto (flexible, rígido, adoquinado, afirmado), IMDA y longitud |
| 2 Suelo | Grava, finos, LL, IP, OCH, MDS, AASHTO y SUCS (si falta el AASHTO, el índice de grupo se imputa con la mediana) |
| 3 Predicción | CBR al 95 % (modelo principal: Random Forest), categoría S0 a S5, verificación cruzada (MLP) y, solo con propósito de cantera, CBR al 100 % |
| 4 Limitaciones | Texto de alcance y advertencias |
| 5 Reporte | Informe PDF |
| 6 Afirmado (NAASRA) | Espesor de afirmado (fórmula NAASRA, redondeado hacia arriba a múltiplos de 50 mm, mínimo 150 mm) |
| 7 Dosificación | Mezcla de materiales contra el huso granulométrico; aptitud de sub-base y base |

Cómo leer el resultado: el valor es **puntual** (sin intervalo). Si el programa avisa que un dato está fuera del rango típico del entrenamiento (p05 a p95), la predicción es menos confiable. La categoría S0 no tiene desempeño demostrado: un suelo blando puede aparecer como S2 a S5. En obra, confirmar siempre con el ensayo.

## 3. Ejemplo de entrada y salida (sin interfaz)
Entrada: la fila SIN0002 del CSV sintético. Comando:
```powershell
py -3.11 -P code\geopredict_cbr\ejemplo_entrada_salida.py
```
Salida literal (modelos de demostración, Random Forest, entrenados con `entrenar_produccion.py 2`, solo CPU, `OMP_NUM_THREADS=2`, scikit-learn 1.7.2; con otras versiones los decimales pueden variar):
```
=== ENTRADA ===
Grava (%, retenido malla N°4)              24
Finos (%, pasante malla N°200)             51.3
Límite Líquido LL (%)                      40.6
Índice Plástico IP (%)                     7.6
Óptimo Contenido de Humedad OCH (%)        16.42
Máxima Densidad Seca MDS (gr/cm³)          1.749
AASHTO A-4(3) | SUCS CL | Departamento Ayacucho | 2750 msnm | Pavimento Flexible

=== SALIDA ===
Region usada por el modelo: Ayacucho | GI = 3
CBR al 95 % de la MDS (modelo principal): 15.26 %
Categoria MTC: S3 (10% – 20%) -- Subrasante Buena
Verificacion cruzada (MLP): 16.83 %
CBR al 100 % de la MDS (segundo modelo): 21.51 %
Avisos de extrapolacion: ninguno

Texto de accion segun categoria:
Subrasante aceptable para el diseño directo del pavimento según su categoría (ver cuadro). No se evalúa aquí su aptitud como material de sub-base/base (requiere CBR ≥ 40% y otros criterios -- ver Etapa 7).

Texto obligatorio de limitacion:
Este software es una herramienta de apoyo, no un sustituto del ensayo de laboratorio de CBR. La predicción es menos confiable en suelos muy pobres (CBR por debajo de 6%, categorías S0/S1). Ante un proyecto crítico, se debe confirmar siempre con el ensayo físico de CBR.

=== APTITUD DE SUB-BASE (CBR al 100 % ingresado a mano, no predicho) ===

Material inventado A (cumple LL, IP y CBR): CBR100 = 45 %, LL = 21 %, IP = 3.5 %, 3500 msnm, flexible
  [CUMPLE] Sub-base granular: CBR ≥ 40% (EG-2013 Tabla 402-02: pavimento flexible, norma primaria (coincide con NTP 339.145:1999 y con CE.010 Pavimentos Urbanos Tabla 5 para el caso urbano)).
  [CUMPLE] Sub-base granular — Índice de Plasticidad: IP = 3.5% (máx. 4% a 3500 msnm (≥3000 msnm), EG-2013 Tabla 402-02).
  [CUMPLE] Sub-base granular — Límite Líquido: LL = 21% (máx. 25% en ambas altitudes, EG-2013 Tabla 402-02).

Material inventado B (no cumple solo por IP): CBR100 = 80 %, LL = 21 %, IP = 9 %, 3500 msnm, flexible
  [CUMPLE] Sub-base granular: CBR ≥ 40% (EG-2013 Tabla 402-02: pavimento flexible, norma primaria (coincide con NTP 339.145:1999 y con CE.010 Pavimentos Urbanos Tabla 5 para el caso urbano)).
  [NO CUMPLE] Sub-base granular — Índice de Plasticidad: IP = 9% (máx. 4% a 3500 msnm (≥3000 msnm), EG-2013 Tabla 402-02).
  [CUMPLE] Sub-base granular — Límite Líquido: LL = 21% (máx. 25% en ambas altitudes, EG-2013 Tabla 402-02).
```
Los materiales A y B son valores inventados que ilustran las reglas de aptitud de sub-base; no vienen de ningún expediente. La salida del modelo es la de un modelo sintético: no tiene validez de ingeniería. Las cifras de los casos «mediano», «P90» y «máximo» de la sección 4 (errores de 4,48, 15,16 y 64,61 puntos) son del modelo anterior (Gradient Boosting) y no se recalcularon con Random Forest; sí se recalcularon los casos de requisito (ids 1364 y 274, ver sección 4).

## 4. Casos usados en el artículo (solo descripción de entradas)
Los datos de estos casos son de terceros y no se publican; se citan solo por su identificador en la base completa (no publicada) y por la regla que los eligió: error de la predicción con validación por proyecto, sobre los ensayos elegibles (sin las 40 filas de procedencia dudosa ni las 13 de cantera y base). Esta exclusión vale solo para elegir los casos de ejemplo: esas filas sí forman parte de la base de entrenamiento (ver `LIMITACIONES_CONOCIDAS.md`). Esta exclusión vale solo para elegir los casos de ejemplo: esas filas sí forman parte de la base de entrenamiento (ver `LIMITACIONES_CONOCIDAS.md`).

| Caso | Regla | Identificador | Qué ilustra |
|---|---|---|---|
| Mediano | Error igual a la mediana (4,48 puntos) | id 711 | Suelo granular de baja plasticidad; la predicción acierta la categoría (S4) |
| P90 | Error igual al percentil 90 (15,16 puntos) | id 1734 | Suelo granular no plástico (LL e IP en cero); sobreestima una categoría (S4 medido, S5 predicho) |
| Máximo | Error máximo (64,61 puntos) | id 1514 | Arcilla de baja plasticidad con CBR medido muy alto para su clasificación; subestima tres categorías. Sospechoso de problema de dato, no verificado en el expediente |
| Requisito, cumple | Material que cumple LL, IP y CBR de sub-base bajo y sobre 3000 msnm | id 1364 | Grava arenosa limpia; cumple sub-base flexible y rígida |
| Requisito, no cumple | Material que cumple LL y CBR pero no IP (IP = 9 %) | id 274 | Rechazo solo por plasticidad con CBR muy alto: es un caso de la norma, no del modelo |

Con el Random Forest, validación por proyecto (el caso fuera del entrenamiento): id 1364, CBR al 95 % medido 37,9 y predicho 36,1; id 274, medido 52,3 y predicho 51,0 (la tabla de casos no se publica porque contiene datos de terceros). Se omiten las cifras de entrada de cada caso. Sus fuentes originales irán en `PROCEDENCIA_DATOS.md` cuando los autores la completen. Los materiales A y B de la sección 3 muestran el mismo tipo de salida con valores inventados.

## 5. Límites que hay que recordar
- Las cifras de desempeño del modelo (Random Forest entrenado con la base del artículo, 2370 ensayos y 249 proyectos: R² 0,559, MAE 6,76 puntos, validación por proyecto no anidada) están en el `README.md`; origen `validacion/validacion_RF.json`. El error crece con el CBR medido alto: con Random Forest la mediana del error absoluto es 10,44 puntos para CBR ≥ 30 (4,68 para todos los ensayos), y el sesgo es de −11,5 puntos en S5 (`validacion/error_por_categoria_95.csv`).
- Lima y la selva tienen poca o ninguna representación en los datos de los autores; las arcillas de alta plasticidad (LL ≥ 50 %), los suelos orgánicos y los estabilizados quedan fuera del dominio.
- La aptitud de sub-base y base calculada sobre un CBR **predicho** es orientativa y está fuera del dominio del modelo.
- Los datos originales no se publican (son de terceros; ver `PROCEDENCIA_DATOS.md`); los modelos entrenados tampoco.
