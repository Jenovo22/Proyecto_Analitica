# Seguimiento: demostración en vivo y evaluación fuera de muestra

## Objetivo

Disponer de una demostración ejecutable por cualquier usuario (tanto sin servidor en navegador/`file://`/GitHub Pages como con backend Python/Docker), que ejecute el clasificador guardado `models/best_model_bundle.joblib` sin reentrenar y permita evaluarlo con datos reales posteriores al cierre del dataset (`> 2025-05-31`).

## Alcance y restricciones

- Trabajar dentro de `presentacion_analitica/Demostracion/` y mantener la plataforma principal sincronizada.
- No reentrenar el clasificador ni modificar el pipeline, las fuentes originales `data/raw/*` ni `models/best_model_bundle.joblib`.
- Cargar únicamente el bundle fijo local del repositorio; validar exactamente las 2.200 características del catálogo antes de inferir.
- No afirmar equivalencia con los bloques walk-forward cuando los estimadores o umbrales difieren; reportar con transparencia la cobertura y las dos referencias de evaluación fuera de muestra.

## Fase 1: Demostración histórica base

1. [x] Inspeccionar productor, config, catálogo, fuentes y bundle local (`HistGradientBoostingClassifier`, 300 árboles, 2.200 features exactas en orden del catálogo/imputer, `classes_=[0,1]`).
2. [x] Reconstruir row-wise en `rebuild_historical_features.py` con funciones del pipeline y labels UMAP/KMeans guardados sin fit/refit; generar `historical_validation_feature_matrix.csv.gz` (1.826 filas comparables) y ejecutar `predict` + `predict_proba` sobre las 9.283 filas históricas.
3. [x] Validar contrato estricto de CSV (2.200 columnas + `precio_oro` auxiliar opcional), selector manual sin auto-envío y explicación binaria (`Sube` / `No sube`).
4. [x] Enlazar la demostración desde `presentacion_analitica/index.html`.

## Fase 2: Datos reales fuera de muestra, ejecución cero-servidor y mejoras de UI (diciembre 2026)

1. [x] Crear entorno aislado Python 3.12 (`uv` + `.venv`) con `scikit-learn==1.6.1` exacto y verificar `server.py` + `test_server.py` (17/17 OK).
2. [x] Implementar `fetch_live_out_of_sample.py`: descarga abierta (`2025-05-01` a `2026-12-08`) desde Yahoo Finance v8 (15 tickers globales + `BZ=F`, `KC=F`, `CIB`, `GC=F`), Datos Abiertos Colombia (`32sa-8pi3` para TRM), BIS SDMX (`WS_CBPOL` para `tipm`), OECD SDMX (`IR3TIB` para `dtf` e IPC DANE `_T`/`CP01` para `inflacion_sin_alimentos`) y XM Sinergox (`DemaReal` y `PrecBolsNaci`), más `dutch_disease.csv` (2025–2026) y proyector KNN congelado de regímenes (`<= 2025-05-31`).
3. [x] Alcanzar cobertura total de **2.200 / 2.200 features** en vivo (**99,67 %** de celdas no nulas antes del imputer), exportando `out_of_sample_input.csv` (120 filas recientes, ~4,4 MiB), `out_of_sample_results.json` y `out_of_sample_results.js`.
4. [x] Implementar `export_browser_model.py` (`model_browser.json` / `model_browser.js`, ~750 KB) y `browser_inference.js` con paridad numérica exacta (`0.0` diferencia máxima vs `scikit-learn`) para inferencia 100 % en navegador sin servidor (compatible con `file://` y GitHub Pages).
5. [x] Generar `historical_demo_data.js` (~17 KB) y traducir encabezados para que la referencia histórica precargada también cargue completa en `file://`.
6. [x] Actualizar `server.py` (caché de bundle, `/health`, `/fetch-live`, `HOST`/`PORT` por entorno, alias relativos) y crear `run_demo.sh` + `Dockerfile` para despliegue local en un comando o continuo en nube.
7. [x] Reordenar `index.html` y `app.js` priorizando la sección **1. Prueba en vivo del modelo** como tarjeta protagonista con barra de muestras descargables, KPIs resumen y pastillas de resultado, seguida de **2. Evaluación fuera de muestra** y **3. Referencia histórica precargada**.
8. [x] Añadir `tests/test_out_of_sample_and_browser.py` y verificar las suites completas (`Demostracion/tests`: 21/21 OK; `presentacion_analitica/tests`: 12/12 OK).
