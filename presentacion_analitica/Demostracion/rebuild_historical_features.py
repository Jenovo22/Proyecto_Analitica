"""Rebuild the repository's historical model matrix and run inference only."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.metrics import accuracy_score, balanced_accuracy_score, roc_auc_score
from sklearn.utils.validation import check_is_fitted


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE_PATH = ROOT / "data/raw/base_colombia_normalizada.csv"
GLOBAL_PATH = ROOT / "data/raw/global_market_context_homogenized.csv"
DD_PATH = ROOT / "data/raw/dutch_disease.csv"
REGIME_PATH = ROOT / "data/processed/regimes/umap_regimes.csv"
VALIDATION_PATH = ROOT / "data/processed/predictions/best_predictions.csv"
CATALOG_PATH = ROOT / "data/processed/catalogs/best_model_features.csv"
BUNDLE_PATH = ROOT / "models/best_model_bundle.joblib"
CONFIG_PATH = ROOT / "models/best_model_config.json"
MATRIX_PATH = HERE / "historical_validation_feature_matrix.csv.gz"
SAMPLE_PATH = HERE / "compatible_input_sample.csv"
PREDICTIONS_PATH = HERE / "historical_demo_predictions.csv"
SUMMARY_PATH = HERE / "historical_demo_summary.json"

LAGS = (1, 5, 21, 63)
WINDOWS = (21, 63, 126)
GLOBAL_MARKERS = (
    "gld", "iau", "slv", "gc_f", "si_f", "cl_f", "hg_f", "pl_f", "pa_f",
    "dx_y_nyb", "vix", "spy", "qqq", "tnx", "irx",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_and_validate_bundle() -> tuple[dict, list[str], list[dict[str, str]]]:
    with CATALOG_PATH.open(encoding="utf-8-sig", newline="") as stream:
        catalog = list(csv.DictReader(stream))
    catalog_features = [row["feature"] for row in catalog]
    if len(catalog_features) != 2200 or len(set(catalog_features)) != 2200:
        raise RuntimeError("El catálogo no contiene exactamente 2200 features únicos.")
    if [int(row["rank"]) for row in catalog] != list(range(1, 2201)):
        raise RuntimeError("Los ranks del catálogo no son consecutivos de 1 a 2200.")

    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        bundle = joblib.load(BUNDLE_PATH)
    incompatible = [w for w in captured if issubclass(w.category, InconsistentVersionWarning)]
    if incompatible:
        raise RuntimeError("Bundle sklearn incompatible; inferencia abortada: " + "; ".join(str(w.message) for w in incompatible))
    if not isinstance(bundle, dict):
        raise RuntimeError("El bundle local no es un diccionario.")
    features = bundle.get("features")
    if not isinstance(features, list) or len(features) != 2200 or len(set(features)) != 2200:
        raise RuntimeError("bundle['features'] no tiene exactamente 2200 nombres únicos.")
    if features != catalog_features:
        raise RuntimeError("El orden/nombre de bundle['features'] difiere del catálogo oficial.")
    model, imputer = bundle.get("model"), bundle.get("imputer")
    if model is None or imputer is None:
        raise RuntimeError("Faltan model o imputer en el bundle local.")
    check_is_fitted(model)
    check_is_fitted(imputer)
    if getattr(model, "n_features_in_", None) != len(features):
        raise RuntimeError("El estimador no declara 2200 features.")
    if getattr(imputer, "n_features_in_", None) != len(features):
        raise RuntimeError("El imputer no declara 2200 features.")
    if list(getattr(model, "classes_", [])) != [0, 1] or not callable(getattr(model, "predict_proba", None)):
        raise RuntimeError("El modelo no es un clasificador binario con predict_proba.")
    imputer_names = list(getattr(imputer, "feature_names_in_", []))
    if imputer_names and imputer_names != features:
        raise RuntimeError("El orden de feature_names_in_ del imputer no coincide con el bundle.")
    return bundle, features, catalog


def add_time_features(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["year"] = frame["fecha"].dt.year
    frame["month"] = frame["fecha"].dt.month
    frame["quarter"] = frame["fecha"].dt.quarter
    frame["dayofyear"] = frame["fecha"].dt.dayofyear
    frame["month_sin"] = np.sin(2 * np.pi * frame["month"] / 12)
    frame["month_cos"] = np.cos(2 * np.pi * frame["month"] / 12)
    return frame


def add_series_features(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Port of pipeline lines 616–638; intentionally performs no fitting."""
    frame = frame.copy()
    generated: dict[str, pd.Series] = {}
    for column in columns:
        if column not in frame.columns:
            continue
        series = pd.to_numeric(frame[column], errors="coerce")
        if (series.dropna() > 0).mean() > 0.98:
            log_series = np.log(series.where(series > 0))
            generated[f"{column}_log"] = log_series
            generated[f"{column}_logret_1"] = log_series.diff()
            generated[f"{column}_logret_5"] = log_series.diff(5)
            generated[f"{column}_logret_21"] = log_series.diff(21)
        generated[f"{column}_diff_1"] = series.diff()
        generated[f"{column}_pct_21"] = series.pct_change(21)
        for lag in LAGS:
            generated[f"{column}_lag{lag}"] = series.shift(lag)
        for window in WINDOWS:
            rolling = series.rolling(window, min_periods=max(5, window // 4))
            generated[f"{column}_roll_mean{window}"] = rolling.mean()
            generated[f"{column}_roll_std{window}"] = rolling.std()
            generated[f"{column}_dist_max{window}"] = series / rolling.max() - 1
            generated[f"{column}_dist_min{window}"] = series / rolling.min() - 1
    if not generated:
        return frame
    return pd.concat([frame, pd.DataFrame(generated, index=frame.index)], axis=1)


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    import re
    import unicodedata

    def normalize(name: object) -> str:
        value = str(name).strip().replace("\n", " ").replace("\r", " ")
        value = re.sub(r"\s+", "_", value).replace("%", "pct").replace("/", "_").replace("-", "_").replace(".", "_")
        value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
        return re.sub(r"_+", "_", re.sub(r"[^0-9a-zA-Z_]+", "", value)).strip("_").lower()

    frame = frame.copy()
    frame.columns = [normalize(column) for column in frame.columns]
    return frame


def load_dutch_lags(base: pd.DataFrame) -> pd.DataFrame:
    dd = normalize_columns(pd.read_csv(DD_PATH))
    if not {"year", "dd_lag1_dd_score", "dd_lag1_dd_clasificacion"}.issubset(dd.columns):
        raise RuntimeError("La fuente local Dutch Disease no incluye year y los lags usados por el productor.")
    dd = dd.sort_values("year").drop_duplicates("year").copy()
    # The local Dutch Disease export already stores the pipeline's lagged outputs.
    # Verify them against the documented shift, allowing its documented initial sentinel.
    if "dd_score" in dd:
        expected = pd.to_numeric(dd["dd_score"], errors="coerce").shift(1)
        actual = pd.to_numeric(dd["dd_lag1_dd_score"], errors="coerce")
        if not np.allclose(actual.to_numpy(), expected.to_numpy(), equal_nan=True):
            raise RuntimeError("dd_lag1_dd_score no coincide con shift(1) del origen.")
    if "dd_clasificacion" in dd:
        actual = dd["dd_lag1_dd_clasificacion"].astype(str).to_numpy()
        expected = dd["dd_clasificacion"].shift(1).astype(str).to_numpy()
        if not np.array_equal(actual[1:], expected[1:]):
            raise RuntimeError("dd_lag1_dd_clasificacion no coincide con shift(1) salvo el primer sentinel.")
        if actual[0] != "Sin clasificación":
            raise RuntimeError("El sentinel inicial Dutch Disease difiere del export local comprobado.")
    dd["year"] = pd.to_numeric(dd["year"], errors="coerce").astype("Int64")
    dd["dd_lag1_dd_score"] = pd.to_numeric(dd["dd_lag1_dd_score"], errors="coerce")
    base = base.copy()
    base["year"] = base["fecha"].dt.year
    return base.merge(dd[["year", "dd_lag1_dd_score", "dd_lag1_dd_clasificacion"]], on="year", how="left", validate="many_to_one")


def sanitize_numeric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy().replace([np.inf, -np.inf], np.nan)
    numeric_columns = frame.select_dtypes(include=[np.number]).columns
    frame[numeric_columns] = frame[numeric_columns].clip(lower=-1e12, upper=1e12)
    return frame


def build_feature_frame() -> pd.DataFrame:
    base = pd.read_csv(BASE_PATH, parse_dates=["fecha"])
    if base["fecha"].isna().any() or base["fecha"].duplicated().any():
        raise RuntimeError("La fuente Colombia tiene fechas inválidas o duplicadas.")
    for column in base.columns:
        if column != "fecha":
            base[column] = pd.to_numeric(base[column], errors="coerce")
    base = base.sort_values("fecha").reset_index(drop=True)
    base = load_dutch_lags(base)

    frame = add_time_features(base)
    colombia_columns = [
        "demanda_energetica", "trm", "tipm", "precio_brent", "precio_oro",
        "precio_cafe_centusd", "dtf", "bancolombia_price_usd",
        "inflacion_sin_alimentos", "precio_bolsa_nacional_energetica",
        "dd_lag1_dd_score",
    ]
    colombia_columns = [column for column in colombia_columns if column in frame.columns]
    frame = add_series_features(frame, colombia_columns)

    if "tipm" in frame:
        frame["tipm_change_30"] = frame["tipm"].diff(30)
        frame["policy_stance"] = np.select(
            [frame["tipm_change_30"] > 0.05, frame["tipm_change_30"] < -0.05],
            ["tightening", "easing"], default="neutral",
        )
    else:
        frame["policy_stance"] = "unknown"
    for category in ("policy_stance", "dd_lag1_dd_clasificacion"):
        if category in frame:
            dummies = pd.get_dummies(frame[category].astype(str), prefix=category, dummy_na=False)
            frame = pd.concat([frame, dummies], axis=1)

    global_context = normalize_columns(pd.read_csv(GLOBAL_PATH))
    if "fecha" not in global_context:
        raise RuntimeError("Falta fecha en contexto global.")
    global_context["fecha"] = pd.to_datetime(global_context["fecha"], errors="coerce")
    global_context = global_context.dropna(subset=["fecha"]).sort_values("fecha").drop_duplicates("fecha")
    calendar = pd.DataFrame({"fecha": base["fecha"].sort_values().unique()})
    global_context = calendar.merge(global_context, on="fecha", how="left")
    global_columns = [column for column in global_context.columns if column != "fecha"]
    global_context[global_columns] = global_context[global_columns].ffill()
    global_features = add_series_features(global_context, global_columns)
    generated_global_columns = [column for column in global_features.columns if column != "fecha"]
    frame = frame.merge(global_features[["fecha"] + generated_global_columns], on="fecha", how="left", suffixes=("", "_globaldup"), validate="one_to_one")

    numeric_columns = frame.select_dtypes(include=[np.number]).columns
    frame[numeric_columns] = frame[numeric_columns].replace([np.inf, -np.inf], np.nan)
    frame[numeric_columns] = frame[numeric_columns].clip(lower=-1e12, upper=1e12)

    regimes = pd.read_csv(REGIME_PATH, parse_dates=["fecha"])
    regime_columns = ["fecha", "cluster_abs", "cluster_chg"]
    if regimes["fecha"].duplicated().any() or regimes[regime_columns].isna().any().any():
        raise RuntimeError("Labels de régimen ausentes o no únicos; no se usa refit de UMAP/KMeans.")
    frame = frame.drop(columns=["cluster_abs", "cluster_chg"], errors="ignore")
    frame = frame.merge(regimes[regime_columns], on="fecha", how="left", validate="one_to_one")
    if frame[regime_columns[1:]].isna().any().any():
        raise RuntimeError("Faltan labels históricos guardados para algunas fechas.")
    for category in ("cluster_abs", "cluster_chg"):
        dummies = pd.get_dummies(frame[category].astype("Int64").astype(str), prefix=category)
        frame = frame.drop(columns=[column for column in frame.columns if column.startswith(category + "_")], errors="ignore")
        frame = pd.concat([frame, dummies], axis=1)
    frame = sanitize_numeric_frame(frame)
    return frame


def make_comparison(matrix: pd.DataFrame, predicted: np.ndarray, probabilities: np.ndarray, validation: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    if validation["fecha"].duplicated().any():
        raise RuntimeError("best_predictions contiene fechas duplicadas; comparación bloqueada.")
    class_index = list([0, 1]).index(1)
    output = pd.DataFrame({
        "fecha": matrix["fecha"].to_numpy(),
        "bundle_prediction": predicted.astype(int),
        "bundle_probability_up": probabilities[:, class_index].astype(float),
    })
    validation_columns = ["fecha", "y_true", "proba_up", "pred_up_calibrated", "threshold", "block_id", "model", "config_key"]
    validation = validation[validation_columns].rename(columns={
        "y_true": "validation_y_true",
        "proba_up": "validation_probability_up",
        "pred_up_calibrated": "validation_prediction_calibrated",
        "threshold": "validation_threshold",
        "block_id": "validation_block_id",
        "model": "validation_model",
        "config_key": "validation_config_key",
    })
    output = output.merge(validation, on="fecha", how="left", validate="one_to_one")
    overlap = output["validation_y_true"].notna()
    if not overlap.any():
        raise RuntimeError("No hay fechas coincidentes con las predicciones de validación guardadas.")
    output["bundle_prediction_at_validation_threshold"] = pd.Series(pd.NA, index=output.index, dtype="Int64")
    output.loc[overlap, "bundle_prediction_at_validation_threshold"] = (
        output.loc[overlap, "bundle_probability_up"] >= output.loc[overlap, "validation_threshold"]
    ).astype(int)
    actual = output.loc[overlap, "validation_y_true"].astype(int).to_numpy()
    bundle_class = output.loc[overlap, "bundle_prediction"].astype(int).to_numpy()
    calibrated_class = output.loc[overlap, "validation_prediction_calibrated"].astype(int).to_numpy()
    same_threshold_class = output.loc[overlap, "bundle_prediction_at_validation_threshold"].astype(int).to_numpy()
    bundle_probability = output.loc[overlap, "bundle_probability_up"].to_numpy()
    validation_probability = output.loc[overlap, "validation_probability_up"].to_numpy()
    summary = {
        "validation_overlap_rows": int(overlap.sum()),
        "validation_date_start": output.loc[overlap, "fecha"].min().strftime("%Y-%m-%d"),
        "validation_date_end": output.loc[overlap, "fecha"].max().strftime("%Y-%m-%d"),
        "bundle_predict_vs_walkforward_calibrated_class_agreement": float(np.mean(bundle_class == calibrated_class)),
        "bundle_rethresholded_at_walkforward_threshold_class_agreement": float(np.mean(same_threshold_class == calibrated_class)),
        "bundle_vs_walkforward_probability_mae": float(np.mean(np.abs(bundle_probability - validation_probability))),
        "bundle_vs_walkforward_probability_mean_absolute_difference": float(np.mean(np.abs(bundle_probability - validation_probability))),
        "bundle_vs_walkforward_probability_max_absolute_difference": float(np.max(np.abs(bundle_probability - validation_probability))),
        "bundle_accuracy_vs_saved_ground_truth_in_sample_diagnostic": float(accuracy_score(actual, bundle_class)),
        "bundle_balanced_accuracy_vs_saved_ground_truth_in_sample_diagnostic": float(balanced_accuracy_score(actual, bundle_class)),
        "bundle_roc_auc_vs_saved_ground_truth_in_sample_diagnostic": float(roc_auc_score(actual, bundle_probability)),
        "caveat": "The final bundle was fitted on the full historical labeled dataset; overlap metrics are in-sample diagnostics, not out-of-sample validation. Walk-forward probabilities/classes use different block estimators and per-block thresholds.",
    }
    return output, summary


def run() -> dict:
    bundle, features, catalog = load_and_validate_bundle()
    frame = build_feature_frame()
    missing = [feature for feature in features if feature not in frame.columns]
    if missing:
        raise RuntimeError(f"Reconstrucción no produjo {len(missing)} features del bundle: {missing[:20]}")
    nonnumeric = [feature for feature in features if not pd.api.types.is_numeric_dtype(frame[feature])]
    if nonnumeric:
        raise RuntimeError(f"Features reconstruidas no numéricas: {nonnumeric[:20]}")
    # Explicitly preserve and assert bundle order; never derive features or order from an upload.
    matrix = frame[["fecha"] + features].copy()
    boolean_features = [feature for feature in features if pd.api.types.is_bool_dtype(matrix[feature])]
    for feature in boolean_features:
        # pandas exports bool as True/False text; numeric 0/1 preserves dummy semantics and CSV compatibility.
        matrix[feature] = matrix[feature].astype("int8")
    model_frame = matrix[features]
    transformed = bundle["imputer"].transform(model_frame)
    if transformed.ndim != 2 or transformed.shape != (len(matrix), 2200):
        raise RuntimeError(f"El imputer transformó a un shape inesperado: {getattr(transformed, 'shape', None)}")
    model = bundle["model"]
    predictions = model.predict(transformed)
    probabilities = model.predict_proba(transformed)
    if probabilities.shape != (len(matrix), 2) or len(predictions) != len(matrix):
        raise RuntimeError("El estimador devolvió shape de predicción inesperado.")
    if not np.isfinite(probabilities).all() or not np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-8):
        raise RuntimeError("Probabilidades no finitas o que no suman uno; salidas abortadas.")

    validation = pd.read_csv(VALIDATION_PATH, parse_dates=["fecha"])
    results, comparison = make_comparison(matrix[["fecha"]], predictions, probabilities, validation)
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    output_data = {
        "generated_at_local": pd.Timestamp.now().isoformat(),
        "runtime_versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
        "historical_corpus_start": matrix["fecha"].min().strftime("%Y-%m-%d"),
        "historical_corpus_end": matrix["fecha"].max().strftime("%Y-%m-%d"),
        "inference_rows": int(len(matrix)),
        "feature_matrix_export_rows": int(results["validation_y_true"].notna().sum()),
        "feature_count": int(len(features)),
        "boolean_dummy_features_exported_as_0_1": len(boolean_features),
        "feature_order_matches_catalog_and_bundle": True,
        "feature_missing_cells_before_imputation": int(matrix[features].isna().sum().sum()),
        "model_class": type(model).__name__,
        "model_classes": [int(value) for value in model.classes_],
        "model_n_features_in": int(model.n_features_in_),
        "imputer_class": type(bundle["imputer"]).__name__,
        "imputer_n_features_in": int(bundle["imputer"].n_features_in_),
        "bundle_created_at": str(bundle.get("created_at")),
        "bundle_config": config,
        "inference_methods": ["imputer.transform", "model.predict", "model.predict_proba"],
        "training_methods_called": [],
        "reconstruction": {
            "source_script": "scripts/01_pipeline_completo.py",
            "source_sections": "add_time_features/add_series_features (606-679), sanitation (682-693), saved regime merge and cluster dummies (981-989), final bundle feature order (2581-2588)",
            "regime_source": "data/processed/regimes/umap_regimes.csv; labels joined on exact fecha; no UMAP/KMeans fit",
            "dutch_disease_lags": "local Dutch Disease export lag columns checked against score/class shift(1), retaining its initial 'Sin clasificación' sentinel",
            "matrix_export": "only rows whose dates intersect best_predictions, to keep the shareable matrix manageable; all 9283 corpus rows were inferred",
        },
        "validation_comparison": comparison,
    }

    # Write only after model load, full feature-schema validation, transform and inference succeed.
    matched = results["validation_y_true"].notna()
    validation_matrix = matrix.loc[matched, ["fecha"] + features]
    validation_matrix.to_csv(MATRIX_PATH, index=False, compression={"method": "gzip", "compresslevel": 6}, date_format="%Y-%m-%d")
    sample_features = validation_matrix[features].head(50).copy()
    sample_dates = validation_matrix[["fecha"]].head(50).copy()
    if len(sample_features) != 50 or sample_dates["fecha"].duplicated().any():
        raise RuntimeError("La muestra compatible debe contener 50 fechas únicas alineadas.")
    historical_prices = pd.read_csv(BASE_PATH, usecols=["fecha", "precio_oro"], parse_dates=["fecha"])
    if historical_prices["fecha"].isna().any() or historical_prices["fecha"].duplicated().any():
        raise RuntimeError("La fuente histórica de oro contiene fechas inválidas o duplicadas.")
    sample_prices = sample_dates.merge(
        historical_prices, on="fecha", how="left", validate="one_to_one", sort=False,
    )
    if len(sample_prices) != len(sample_features) or sample_prices["precio_oro"].isna().any():
        raise RuntimeError("No se pudo asociar un precio de oro histórico a cada fila de muestra.")
    if not sample_prices["fecha"].reset_index(drop=True).equals(sample_dates["fecha"].reset_index(drop=True)):
        raise RuntimeError("Las fechas del precio inicial no coinciden con el orden de las features.")
    sample = sample_features.copy()
    sample["precio_oro"] = sample_prices["precio_oro"].to_numpy()
    if sample.empty:
        raise RuntimeError("No se pudo seleccionar una muestra histórica validable.")
    if list(sample.columns) != features + ["precio_oro"]:
        raise RuntimeError("La muestra debe conservar 2200 features y precio_oro al final.")
    sample.to_csv(SAMPLE_PATH, index=False)
    results.to_csv(PREDICTIONS_PATH, index=False, date_format="%Y-%m-%d")
    for path in (BASE_PATH, GLOBAL_PATH, DD_PATH, REGIME_PATH, VALIDATION_PATH, CATALOG_PATH, BUNDLE_PATH, CONFIG_PATH):
        output_data.setdefault("input_sha256", {})[str(path.relative_to(ROOT))] = sha256(path)
    output_data["output_sizes_bytes"] = {
        "historical_validation_feature_matrix.csv.gz": MATRIX_PATH.stat().st_size,
        "compatible_input_sample.csv": SAMPLE_PATH.stat().st_size,
        "historical_demo_predictions.csv": PREDICTIONS_PATH.stat().st_size,
    }
    preview = results.loc[matched, [
        "fecha", "bundle_prediction", "bundle_probability_up", "validation_y_true",
        "validation_prediction_calibrated", "validation_probability_up",
        "validation_threshold", "bundle_prediction_at_validation_threshold",
    ]].head(50).copy()
    preview["fecha"] = preview["fecha"].dt.strftime("%Y-%m-%d")
    (HERE / "historical_demo_preview.json").write_text(
        json.dumps(json.loads(preview.to_json(orient="records")), indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    SUMMARY_PATH.write_text(json.dumps(output_data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return output_data


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2, ensure_ascii=False))
