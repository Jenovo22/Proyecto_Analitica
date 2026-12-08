"""Export the fitted HistGradientBoostingClassifier + SimpleImputer to compact browser JSON/JS."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUNDLE_PATH = ROOT / "models/best_model_bundle.joblib"
CATALOG_PATH = ROOT / "data/processed/catalogs/best_model_features.csv"
SAMPLE_PATH = HERE / "compatible_input_sample.csv"
JSON_OUT = HERE / "model_browser.json"
JS_OUT = HERE / "model_browser.js"


def export_model() -> dict:
    bundle = joblib.load(BUNDLE_PATH)
    model = bundle["model"]
    imputer = bundle["imputer"]
    features = bundle["features"]

    if np.any(getattr(model, "is_categorical_", False)):
        raise RuntimeError("El modelo usa splits categóricos no soportados por el exportador compacto.")
    if list(getattr(model, "classes_", [])) != [0, 1]:
        raise RuntimeError("Solo se soporta clasificación binaria [0, 1].")

    medians = [float(x) for x in imputer.statistics_]
    baseline = float(np.asarray(model._baseline_prediction).ravel()[0])

    # Compact per-tree arrays:
    # For each node i:
    #   is_leaf[i] in {0, 1}
    #   if leaf: value[i]
    #   if internal: feature_idx[i], num_threshold[i], missing_go_to_left[i], left[i], right[i]
    # Represent each tree as 7 flat parallel arrays (only 61 items/tree on average).
    trees = []
    for iter_predictors in model._predictors:
        predictor = iter_predictors[0]
        nodes = predictor.nodes
        if np.any(nodes["is_categorical"]):
            raise RuntimeError("Se detectó un nodo categórico inesperado.")
        trees.append(
            {
                "f": [int(x) for x in nodes["feature_idx"]],
                "t": [0.0 if int(leaf) else float(thr) for leaf, thr in zip(nodes["is_leaf"], nodes["num_threshold"])],
                "m": [int(x) for x in nodes["missing_go_to_left"]],
                "l": [int(x) for x in nodes["left"]],
                "r": [int(x) for x in nodes["right"]],
                "leaf": [int(x) for x in nodes["is_leaf"]],
                "v": [float(val) if int(leaf) else 0.0 for leaf, val in zip(nodes["is_leaf"], nodes["value"])],
            }
        )

    payload = {
        "format": "hgb_binary_v1",
        "model_class": type(model).__name__,
        "n_features": len(features),
        "features": features,
        "medians": medians,
        "baseline": baseline,
        "trees": trees,
    }

    # Verify numerical parity in Python before writing
    sample_df = pd.read_csv(SAMPLE_PATH)
    raw_X = sample_df[features].to_numpy(dtype=float)
    X_imp = imputer.transform(sample_df[features])
    sklearn_probs = model.predict_proba(X_imp)[:, 1]

    exported_probs = np.zeros(len(raw_X), dtype=float)
    med_arr = np.array(medians, dtype=float)
    for row_idx in range(len(raw_X)):
        row = raw_X[row_idx].copy()
        nan_mask = np.isnan(row)
        row[nan_mask] = med_arr[nan_mask]
        score = baseline
        for tree in trees:
            node = 0
            while not tree["leaf"][node]:
                val = row[tree["f"][node]]
                if np.isnan(val):
                    node = tree["l"][node] if tree["m"][node] else tree["r"][node]
                elif val <= tree["t"][node]:
                    node = tree["l"][node]
                else:
                    node = tree["r"][node]
            score += tree["v"][node]
        exported_probs[row_idx] = 1.0 / (1.0 + np.exp(-score))

    max_diff = float(np.max(np.abs(exported_probs - sklearn_probs)))
    if max_diff > 1e-10:
        raise RuntimeError(f"Error de paridad numérica al exportar: max_diff={max_diff}")

    compact_json = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    JSON_OUT.write_text(compact_json, encoding="utf-8")
    JS_OUT.write_text(f"window.__GOLD_MODEL__={compact_json};\n", encoding="utf-8")

    return {
        "json_bytes": JSON_OUT.stat().st_size,
        "js_bytes": JS_OUT.stat().st_size,
        "n_trees": len(trees),
        "total_nodes": sum(len(t["leaf"]) for t in trees),
        "sample_max_abs_diff": max_diff,
    }


if __name__ == "__main__":
    stats = export_model()
    print(json.dumps(stats, indent=2))
