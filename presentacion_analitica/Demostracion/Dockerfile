FROM python:3.12-slim

WORKDIR /app

COPY presentacion_analitica/Demostracion/requirements.txt /app/presentacion_analitica/Demostracion/requirements.txt
RUN pip install --no-cache-dir -r /app/presentacion_analitica/Demostracion/requirements.txt

COPY models/best_model_bundle.joblib /app/models/best_model_bundle.joblib
COPY models/best_model_config.json /app/models/best_model_config.json
COPY data/processed/catalogs/best_model_features.csv /app/data/processed/catalogs/best_model_features.csv
COPY data/processed/regimes/umap_regimes.csv /app/data/processed/regimes/umap_regimes.csv
COPY data/raw/base_colombia_normalizada.csv /app/data/raw/base_colombia_normalizada.csv
COPY data/raw/global_market_context_homogenized.csv /app/data/raw/global_market_context_homogenized.csv
COPY data/raw/dutch_disease.csv /app/data/raw/dutch_disease.csv
COPY presentacion_analitica/Demostracion /app/presentacion_analitica/Demostracion

ENV HOST=0.0.0.0
ENV PORT=7860
EXPOSE 7860

CMD ["python", "presentacion_analitica/Demostracion/server.py"]
