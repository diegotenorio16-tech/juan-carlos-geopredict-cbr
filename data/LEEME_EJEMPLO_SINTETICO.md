# Ejemplo sintético / Synthetic example

**ES.** `ejemplo_sintetico_cbr.csv` es un **ejemplo sintético, no corresponde a ningún expediente ni ensayo real**. Lo genera `code/analysis/generar_ejemplo_sintetico.py` (semilla fija) con relaciones empíricas sencillas más ruido aleatorio. Sirve solo para que el software arranque y se pruebe. No sirve para investigar, para diseñar ni para reproducir cifras del artículo.

**EN.** `ejemplo_sintetico_cbr.csv` is a **synthetic example; it does not correspond to any real dossier or test**. It is produced by `code/analysis/generar_ejemplo_sintetico.py` (fixed seed) from simple empirical relations plus random noise. It only lets the software start and be tested. It is not valid for research, design, or reproducing the article's figures.

Esquema de columnas / column schema (CSV con `;`, UTF-8):
`id_ensayo; Fuente; GrupoLOGO; Region; Grava_pct; Arena_pct; Finos_pct; LL; LP; IP; AASHTO; SUCS; OCH_pct; MDS_gr_cm3; CBR_95pct; CBR_100pct`

Los valores vacíos en `AASHTO` y `SUCS` son faltantes simulados. / Empty `AASHTO`/`SUCS` cells are simulated missing values.
