# Demostración en vivo y evaluación fuera de muestra (Oro h21)

Esta carpeta permite ejecutar la demostración del modelo `models/best_model_bundle.joblib` (`HistGradientBoostingClassifier`, 300 árboles, 18.300 nodos, 2.200 features) **en cualquier momento y desde cualquier navegador**, tanto **sin servidor** (en GitHub Pages o abriendo `index.html` con `file://`) como **con backend Python** (local o en la nube vía Docker).

---

## 1. Estructura de la interfaz ([`index.html`](index.html))

1. **Prueba en vivo del modelo (tarjeta principal):**
   - Permite descargar muestras compatibles listas para probar ([`out_of_sample_input.csv`](out_of_sample_input.csv) de 2026 con 120 filas y [`compatible_input_sample.csv`](compatible_input_sample.csv) de 2020 con 50 filas), seleccionar un CSV compatible manualmente y ejecutar inferencia.
   - Muestra tarjetas KPI resumen (filas evaluadas, predicciones `Sube`, predicciones `No sube` y `P(sube)` media) y la tabla fila a fila con pastillas visuales `Sube` / `No sube`.
   - Detecta automáticamente el motor activo: si el backend Python responde en `/health`, corre sobre `scikit-learn`; de lo contrario, usa el motor JavaScript exacto en el navegador (`browser_inference.js` + `model_browser.js`).
2. **Evaluación fuera de muestra (`2025-06-01` en adelante):**
   - Muestra cobertura de features, tabla comparativa frente a `precio_oro` mensual escalonado y frente a `GC=F` diario real a `t+21`, y vista previa de las últimas 40 jornadas bursátiles (también en `file://` vía [`out_of_sample_results.js`](out_of_sample_results.js)).
   - Con el backend Python activo habilita el botón **Actualizar datos de mercado en vivo** (`POST /fetch-live`).
3. **Referencia histórica precargada:**
   - Muestra resumen y 50 filas de comparación histórica (también en `file://` vía [`historical_demo_data.js`](historical_demo_data.js)), junto con las descargas de predicciones, matriz y fuentes crudas.

---

## 2. Evaluación real fuera de muestra (`2025-06-01` en adelante)

El script [`fetch_live_out_of_sample.py`](fetch_live_out_of_sample.py) descarga datos reales posteriores al cierre del dataset (`2025-05-31`) desde fuentes públicas abiertas sin API key:

- **Yahoo Finance v8:** 15 tickers globales diarios (`GLD`, `IAU`, `SLV`, `GC=F`, `SI=F`, `CL=F`, `HG=F`, `PL=F`, `PA=F`, `DX-Y.NYB`, `^VIX`, `SPY`, `QQQ`, `^TNX`, `^IRX` = 1.932 features) más `BZ=F` (Brent), `KC=F` (Café) y `CIB` (Bancolombia).
- **Datos Abiertos Colombia (`32sa-8pi3`):** TRM diaria oficial.
- **BIS SDMX (`WS_CBPOL`):** `tipm` diaria (tasa de política monetaria de Colombia).
- **OECD SDMX (`DSD_STES@DF_FINMARK` y `DSD_PRICES@DF_PRICES_ALL`):** `dtf` mensual (`IR3TIB`) e `inflacion_sin_alimentos` mensual derivada del IPC oficial DANE (`_T` y `CP01` con ponderación COICOP 01 de `15,05 %`).
- **XM Sinergox (`servapibi.xm.com.co/hourly`):** `demanda_energetica` (`DemaReal` en GWh/día) y `precio_bolsa_nacional_energetica` (`PrecBolsNaci` promedio diario en COP/kWh).
- **`data/raw/dutch_disease.csv`:** incluye los registros de enfermedad holandesa rezagada para 2025 y 2026.
- **Proyector KNN congelado de regímenes:** asigna `cluster_abs` y `cluster_chg` sin reentrenar UMAP/KMeans ni el clasificador.
- **Cobertura alcanzada:** **2.200 / 2.200 features** alimentadas en vivo (**99,67 %** de celdas no nulas antes del imputer).

Para regenerar los datos fuera de muestra (`out_of_sample_input.csv`, `out_of_sample_results.json`, `out_of_sample_results.js`):

```bash
presentacion_analitica/Demostracion/.venv/bin/python presentacion_analitica/Demostracion/fetch_live_out_of_sample.py
```

Resultados observados en la descarga hasta `2026-12-08` (535 días calendario / 370 jornadas bursátiles con `t+21` observado):
- **Contra `precio_oro` mensual escalonado:** ROC-AUC `0,9410`, con umbral `0.5` accuracy `70,28%` / balanced acc `57,94%`, y con umbral walk-forward `0.3103` accuracy `74,21%` / balanced acc `63,49%`.
- **Contra `GC=F` diario real a `t+21`:** ROC-AUC `0,5850` (todos los días) / `0,5934` (jornadas bursátiles), accuracy `~51,4–53,5%`, balanced accuracy `~51,8–53,8%`.

---

## 3. Cómo garantizar que cualquier usuario ejecute la demo en cualquier momento

### Opción A: Cero servidor (funciona en GitHub Pages y abriendo `index.html` local)
[`export_browser_model.py`](export_browser_model.py) exporta los 300 árboles y las 2.200 medianas exactas de `best_model_bundle.joblib` a [`model_browser.js`](model_browser.js) / [`model_browser.json`](model_browser.json) (~750 KB) y [`browser_inference.js`](browser_inference.js) ejecuta la inferencia **exacta** en JavaScript puro (diferencia máxima vs `scikit-learn`: `0.0`).
- Cualquier persona puede abrir `presentacion_analitica/Demostracion/index.html` directamente en su navegador o alojar el repositorio en **GitHub Pages**, descargar [`out_of_sample_input.csv`](out_of_sample_input.csv) (o [`compatible_input_sample.csv`](compatible_input_sample.csv)) y correr predicciones en vivo sin instalar Python.

### Opción B: Un comando local con servidor Python
Requiere Python 3.12 (`uv` o `python3.12`) con las dependencias fijadas en [`requirements.txt`](requirements.txt) (`scikit-learn==1.6.1`, etc.). Desde la raíz del repositorio:

```bash
bash presentacion_analitica/Demostracion/run_demo.sh
```

Luego abre `http://127.0.0.1:8765`. Con el servidor activo también funciona el botón **Actualizar datos de mercado en vivo** (`POST /fetch-live`).

### Opción C: Despliegue 24/7 en la nube (Docker / Hugging Face Spaces / Render / Railway)
Usa el [`Dockerfile`](Dockerfile) incluido en esta carpeta (expone `0.0.0.0:7860`, configurable por `HOST` y `PORT`):

```bash
docker build -f presentacion_analitica/Demostracion/Dockerfile -t oro-demo .
docker run --rm -p 7860:7860 oro-demo
```

---

## 4. Archivos principales de la carpeta

- **Interfaz y motor en navegador:** [`index.html`](index.html), [`app.js`](app.js), [`browser_inference.js`](browser_inference.js), [`model_browser.js`](model_browser.js), [`model_browser.json`](model_browser.json), [`export_browser_model.py`](export_browser_model.py).
- **Backend y despliegue:** [`server.py`](server.py), [`run_demo.sh`](run_demo.sh), [`Dockerfile`](Dockerfile), [`requirements.txt`](requirements.txt).
- **Datos fuera de muestra (post mayo 2025):** [`fetch_live_out_of_sample.py`](fetch_live_out_of_sample.py), [`out_of_sample_input.csv`](out_of_sample_input.csv), [`out_of_sample_results.json`](out_of_sample_results.json), [`out_of_sample_results.js`](out_of_sample_results.js).
- **Referencia histórica:** [`rebuild_historical_features.py`](rebuild_historical_features.py), [`build_historical_demo.py`](build_historical_demo.py), [`compatible_input_sample.csv`](compatible_input_sample.csv), [`historical_demo_predictions.csv`](historical_demo_predictions.csv), [`historical_demo_preview.json`](historical_demo_preview.json), [`historical_demo_summary.json`](historical_demo_summary.json), [`historical_demo_data.js`](historical_demo_data.js), [`historical_raw_regimes.csv`](historical_raw_regimes.csv), [`historical_validation_feature_matrix.csv.gz`](historical_validation_feature_matrix.csv.gz).

---

## 5. Seguridad, límites y pruebas automáticas

- La carga de `joblib` usa pickle; el servidor carga únicamente `models/best_model_bundle.joblib` del repositorio y no admite bundles subidos por el usuario.
- La API solo acepta CSV UTF-8 con las 2.200 columnas exactas del catálogo en orden (más `precio_oro` opcional al final), hasta 10 MiB y 5.000 filas, procesado en memoria sin guardar archivos subidos.
- Suites de verificación:

```bash
PYTHONDONTWRITEBYTECODE=1 presentacion_analitica/Demostracion/.venv/bin/python -m unittest discover -s presentacion_analitica/Demostracion/tests -v
PYTHONDONTWRITEBYTECODE=1 presentacion_analitica/Demostracion/.venv/bin/python -m unittest discover -s presentacion_analitica/tests -v
```
