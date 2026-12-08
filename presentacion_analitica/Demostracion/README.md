# Demostración histórica local

## Resultado

Se reconstruyeron las 2.200 features históricas en orden exacto y se ejecutaron `predict` y `predict_proba` del bundle local sobre **9.283 filas** del corpus disponible (2000-01-01–2025-05-31). No hubo `fit`, entrenamiento ni refit de UMAP/KMeans. La matriz comprimida que se distribuye tiene las **1.826 filas** que coinciden con fechas de la referencia walk-forward; la salida de predicciones cubre las 9.283 fechas.

## Bundle, esquema y versiones

Se cargó solamente `models/best_model_bundle.joblib`, ruta fija de este repositorio. El bundle contiene `model`, `imputer`, `features`, `config`, `mean_threshold`, `regime_version`, `regime_design` y `created_at`. El estimador ajustado es `HistGradientBoostingClassifier`, clases `[0, 1]`, `n_features_in_=2200`; el transformador guardado es `SimpleImputer`, también ajustado con `n_features_in_=2200`.

| Comprobación | Resultado |
|---|---|
| Entorno aislado de esta prueba | Python 3.12.3; los 10 paquetes están fijados en [`requirements.txt`](requirements.txt) |
| Advertencias sklearn durante la carga | Ninguna |
| `bundle['features']` vs catálogo `best_model_features.csv` | 2200 nombres únicos, igualdad exacta de lista y orden |
| `imputer.feature_names_in_` vs `bundle['features']` | Igualdad exacta |
| Filas/columnas con salida de probabilidades | 9.283 × 2 |
| Valores faltantes antes del imputer | 1.003.020 celdas; procesadas con el imputer guardado |

La carga de `joblib` usa pickle y puede ejecutar código. Solo se confía en el bundle fijo local; la API no admite bundles subidos. El archivo `historical_demo_summary.json` incluye versión, fecha de ejecución y hashes SHA-256 de las fuentes y del bundle usados.

Las versiones de `requirements.txt` se capturaron del entorno que permitió cargar este bundle durante esta prueba; **no** se obtuvieron de un manifiesto histórico asociado al modelo. `scikit-learn==1.6.1` conserva compatibilidad con la carga comprobada, no reconstruye necesariamente el entorno original de entrenamiento.

## Reconstrucción y fuentes

`rebuild_historical_features.py` implementa, sin ejecutar el pipeline entero, las transformaciones verificadas de `scripts/01_pipeline_completo.py`: features de calendario; logs, diferencias, cambios porcentuales, lags 1/5/21/63 y rolling 21/63/126; la postura monetaria y dummies; forward-fill del contexto global en el calendario Colombia; saneamiento de infinitos/extremos; y unión por fecha de los labels guardados de `umap_regimes.csv`, seguidos por sus dummies. El orden final se toma del bundle y solo se continúa si coincide con catálogo e imputer.

El Dutch Disease CSV local ya incluye `dd_lag1_dd_score` y `dd_lag1_dd_clasificacion`; el builder comprobó los lags contra `shift(1)` del score/categoría original y retuvo el sentinel inicial `Sin clasificación` almacenado. No se usa el registro anual 2026 para ampliar el corpus diario. Las tres fuentes diarias (Colombia, global, regímenes) tienen las mismas 9.283 fechas únicas, sin duplicados. No se ejecutaron los scripts completos `01/02/03`.

Las dummies booleanas se exportan como `0/1` para un CSV numérico; esto conserva los valores binarios que procesa el imputer y permite el contrato estricto de la API. El CSV completo de 9.283 × 2.200 features ocuparía aproximadamente 120 MB comprimido. Para mantener el recurso de intercambio razonable, `historical_validation_feature_matrix.csv.gz` contiene únicamente las 1.826 filas de fechas coincidentes con `best_predictions.csv` (2.200 features más `fecha`, 25.636.385 bytes). Se infirieron las 9.283 filas; `historical_demo_predictions.csv` guarda todas las fechas y agrega ground truth/referencia walk-forward donde coincide.

## Comparación observada

Las 1.826 fechas coincidentes abarcan 2020-05-01 a 2025-04-30. El bundle final fue entrenado sobre el histórico completo; por eso las métricas contra ese ground truth son **diagnósticos in-sample**, no una medición de generalización:

| Diagnóstico en las fechas compartidas | Valor |
|---|---:|
| Acuerdo de clase `bundle.predict` vs clase walk-forward calibrada | 88,7733 % |
| Acuerdo tras aplicar a la probabilidad del bundle el umbral walk-forward de cada fecha | 88,9376 % |
| MAE entre P(subida) del bundle y P(subida) walk-forward | 0,164665 |
| Máxima diferencia absoluta de probabilidades | 0,960776 |
| Accuracy / balanced accuracy / ROC AUC del bundle vs ground truth guardado | 1,000 / 1,000 / 1,000, **in-sample; no evidencia predictiva** |

El comparador walk-forward usa estimadores entrenados por bloque y umbrales calibrados; el bundle final es otro estimador, y `predict` usa su regla de clase propia. Por lo tanto, los desacuerdos son esperables y no implican por sí solos un error ni una reproducción exacta de validación. La aparente perfección contra ground truth ocurre porque la inferencia final se evaluó sobre datos usados para ajustar el bundle; no debe presentarse como rendimiento fuera de muestra.

## Interfaz local

El selector de archivo es manual: elegir un archivo solo confirma su nombre; la inferencia empieza únicamente al pulsar **Ejecutar inferencia local**. La API conserva exactamente las 2.200 columnas del modelo en el orden del catálogo. Se puede añadir opcionalmente `precio_oro` como última columna auxiliar, sin incorporarla al input del estimador; el valor se asocia a la misma fila y se devuelve como precio inicial informado. Si está vacío, se informa como no disponible. La fuente/diccionario no documenta unidad monetaria para ese campo, por lo que la interfaz no le asigna una.

La clase se conserva de `model.predict`: class=1 se muestra como **Sube** y class=0 como **No sube**. La segunda etiqueta incluye tanto caída como igualdad; el clasificador binario no distingue esos resultados. La probabilidad de subida se presenta aparte como porcentaje y no reemplaza la clase mediante un umbral añadido. No se estima precio futuro: no hay un regresor serializado en esta demo.

## Ejecutar desde un clone fresco

Desde la raíz del repositorio, creá el entorno virtual dentro de la carpeta de la demo e instalá las dependencias fijadas desde PyPI:

```bash
python3.12 -m venv presentacion_analitica/Demostracion/.venv
presentacion_analitica/Demostracion/.venv/bin/python -m pip install -r presentacion_analitica/Demostracion/requirements.txt
```

Para volver a generar inferencia y resultados congelados, ejecutá primero el reconstruidor de features/inferencia. Si también querés regenerar la tabla raw de referencia (no es input del modelo), corré después su builder; ambos necesitan las fuentes locales indicadas en sus scripts. Luego iniciá el servidor:

```bash
presentacion_analitica/Demostracion/.venv/bin/python presentacion_analitica/Demostracion/rebuild_historical_features.py
presentacion_analitica/Demostracion/.venv/bin/python presentacion_analitica/Demostracion/build_historical_demo.py
presentacion_analitica/Demostracion/.venv/bin/python presentacion_analitica/Demostracion/server.py
```

La reconstrucción no hace falta para servir los resultados congelados ya incluidos. Abrí `http://127.0.0.1:8765`. La página precarga un resumen histórico **congelado** de la ejecución real (no “en vivo”) y permite descargar matriz, predicciones y datos raw. También se puede descargar la muestra compatible de 50 filas y seleccionarla manualmente; contiene las 2.200 features seguidas de `precio_oro`, unido por fecha a las mismas primeras 50 filas históricas. La web **no la adjunta ni la envía automáticamente**. Ese POST sí corre en localhost el bundle real sobre las 2.200 features; excluye el auxiliar del estimador y devuelve `predict`/`predict_proba` más el precio inicial alineado.

La API solo acepta 2.200 encabezados numéricos en el orden exacto y, opcionalmente, `precio_oro` como columna final auxiliar; máximo 10 MiB y 5.000 filas. Procesa el cuerpo en memoria, sin persistir uploads. No recibe input arbitrario de ruta ni modelo. Un CSV raw arbitrario no es transformable por este endpoint: el usuario debe seleccionar una matriz compatible preexistente en su computadora. El CSV raw histórico con regímenes guardados se identifica explícitamente como contexto, no como matriz de modelo. Servidor solo loopback, sin CORS.

Verificación de API local con la muestra regenerada: POST real produjo HTTP 200 para 50 filas; las 50/50 predicciones y probabilidades coinciden exactamente con las salidas precomputadas y los 50/50 precios coinciden con `base_colombia_normalizada.csv` unido por las fechas de las mismas filas de la matriz. Otra carga comprobó que un precio vacío se representa como no disponible. Los tests comprueban asignación, explicación binaria y selección manual sin auto-envío.

## Tests y limitaciones

```bash
PYTHONDONTWRITEBYTECODE=1 presentacion_analitica/Demostracion/.venv/bin/python -m unittest discover -s presentacion_analitica/Demostracion/tests -v
node --check presentacion_analitica/Demostracion/app.js
```

`.venv/` está excluido por `Demostracion/.gitignore`. Con autorización del usuario, se descargaron desde PyPI las dependencias fijadas en `requirements.txt`; no se descargaron datos de mercado ni se actualizaron las fuentes históricas. La exportación observó `Pandas4Warning` al usar `.dt.dayofyear`, igual que la función fuente del pipeline; los valores se generaron, pero conviene actualizar la función fuente en un cambio futuro coordinado. Los históricos locales terminan en mayo de 2025, aunque la fecha de ejecución sea posterior. No se modificaron originales, pipeline, fuentes ni bundle.
