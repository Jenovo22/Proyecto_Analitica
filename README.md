# Oro Colombia Regime ML

Repositorio final depurado para el proyecto de predicción direccional del oro en Colombia usando regímenes macrofinancieros, enfermedad holandesa y modelos de aprendizaje de máquinas.

## Resumen

El proyecto analiza el oro colombiano como una serie temporal influida por:

- variables locales de Colombia,
- contexto global de mercados,
- commodities,
- TRM,
- política monetaria,
- enfermedad holandesa,
- periodos presidenciales,
- regímenes macrofinancieros UMAP/KMeans.

La tarea principal es predecir si el oro sube o no sube en el horizonte `h21`, aproximadamente un mes operativo.

## Resultado principal

El mejor modelo reportado fue:

```text
HistGradientBoostingClassifier
feature_set: colombia_plus_global_full
horizon: h21
weight_strategy: balanced
regime_version: umap_k6_7_structural
```

Métricas aproximadas:

```text
Balanced accuracy media: 87.34 %
Accuracy media: 88.77 %
ROC-AUC media: 0.948
```

## Estructura

```text
.
├── README.md
├── requirements.txt
├── MANIFEST.md
├── data/
│   ├── raw/
│   └── processed/
├── models/
├── notebooks/
├── scripts/
├── dashboard/
├── outputs/
├── reports/
├── presentacion_analitica/
│   └── Demostracion/
└── docs/
```

## Uso rápido

Instalar dependencias:

```bash
pip install -r requirements.txt
```

Validar estructura:

```bash
python scripts/00_check_project.py
```

Ejecutar prueba rápida sin reentrenar:

```bash
python scripts/02_quick_test.py
```

Abrir dashboard original:

```bash
python scripts/04_run_dashboard_server.py
```

## Plataforma académica y demostración en vivo

Además del dashboard original, el repositorio incluye la plataforma web autocontenida y la demostración interactiva de inferencia real:

- **Plataforma web:** [presentacion_analitica/index.html](presentacion_analitica/index.html) (explorable directo con `file://`, documentación en [presentacion_analitica/README.md](presentacion_analitica/README.md)).
- **Demostración en vivo del modelo:** [presentacion_analitica/Demostracion/index.html](presentacion_analitica/Demostracion/index.html) (documentación en [presentacion_analitica/Demostracion/README.md](presentacion_analitica/Demostracion/README.md)).
  - **Sin servidor (`file://` o GitHub Pages):** ejecuta inferencia exacta en el navegador con el motor JS exportado del mismo `best_model_bundle.joblib` (paridad `0.0` vs `scikit-learn`) e incluye la muestra real fuera de muestra `out_of_sample_input.csv` (`2026`, 120 filas, `2.200/2.200` features alimentadas).
  - **Con servidor Python local (un comando):**

    ```bash
    bash presentacion_analitica/Demostracion/run_demo.sh
    ```

    Luego abre `http://127.0.0.1:8765` (también permite actualizar datos recientes desde Yahoo Finance, Datos Abiertos Colombia, BIS, OECD/DANE y XM Sinergox).
  - **Con Docker (24/7 en nube):** [presentacion_analitica/Demostracion/Dockerfile](presentacion_analitica/Demostracion/Dockerfile).

## Cuaderno final

Solo se incluye un cuaderno final depurado:

```text
notebooks/proyecto_oro_colombia_final.ipynb
```

El cuaderno tiene modo rápido y modo completo:

```python
RUN_PROFILE = "quick"  # prueba rápida
RUN_PROFILE = "full"   # corrida completa
```

## Scripts

El código principal exportado está en:

```text
scripts/01_pipeline_completo.py
```

Además hay scripts para validación, inspección del modelo, prueba rápida y servidor del dashboard.

## Dashboard

El dashboard final está en:

```text
dashboard/dashboard_interactivo_final.html
```

Incluye exploración de modelos, regímenes, errores, explicabilidad, auditoría y simulación.

## Datos

- `data/raw/`: bases fuente/homogeneizadas.
- `data/processed/`: resultados del pipeline.
- `models/`: modelo final entrenado.
- `outputs/figures/`: figuras finales.

## Advertencia

Este proyecto es académico. El simulador de inversión es exploratorio y no constituye recomendación financiera.
