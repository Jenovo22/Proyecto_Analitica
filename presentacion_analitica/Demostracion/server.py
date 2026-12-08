"""Local/container CSV inference server for the repository's trusted model bundle."""

from __future__ import annotations

import csv
import io
import json
import math
import os
import subprocess
import sys
import warnings
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCHEMA_PATH = ROOT / "data/processed/catalogs/best_model_features.csv"
BUNDLE_PATH = ROOT / "models/best_model_bundle.joblib"
PAGE_PATH = HERE / "index.html"
FIXED_FILES = {
    "/historical-data": (HERE / "historical_raw_regimes.csv", "text/csv; charset=utf-8"),
    "/historical_raw_regimes.csv": (HERE / "historical_raw_regimes.csv", "text/csv; charset=utf-8"),
    "/demo-summary.json": (HERE / "historical_demo_summary.json", "application/json; charset=utf-8"),
    "/historical_demo_summary.json": (HERE / "historical_demo_summary.json", "application/json; charset=utf-8"),
    "/demo-preview.json": (HERE / "historical_demo_preview.json", "application/json; charset=utf-8"),
    "/historical_demo_preview.json": (HERE / "historical_demo_preview.json", "application/json; charset=utf-8"),
    "/historical_demo_data.js": (HERE / "historical_demo_data.js", "text/javascript; charset=utf-8"),
    "/demo-results.csv": (HERE / "historical_demo_predictions.csv", "text/csv; charset=utf-8"),
    "/historical_demo_predictions.csv": (HERE / "historical_demo_predictions.csv", "text/csv; charset=utf-8"),
    "/sample-input.csv": (HERE / "compatible_input_sample.csv", "text/csv; charset=utf-8"),
    "/compatible_input_sample.csv": (HERE / "compatible_input_sample.csv", "text/csv; charset=utf-8"),
    "/feature-matrix.csv.gz": (HERE / "historical_validation_feature_matrix.csv.gz", "application/gzip"),
    "/historical_validation_feature_matrix.csv.gz": (HERE / "historical_validation_feature_matrix.csv.gz", "application/gzip"),
    "/out_of_sample_input.csv": (HERE / "out_of_sample_input.csv", "text/csv; charset=utf-8"),
    "/out_of_sample_results.json": (HERE / "out_of_sample_results.json", "application/json; charset=utf-8"),
    "/out_of_sample_results.js": (HERE / "out_of_sample_results.js", "text/javascript; charset=utf-8"),
    "/model_browser.json": (HERE / "model_browser.json", "application/json; charset=utf-8"),
    "/model_browser.js": (HERE / "model_browser.js", "text/javascript; charset=utf-8"),
    "/browser_inference.js": (HERE / "browser_inference.js", "text/javascript; charset=utf-8"),
}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000
PRICE_COLUMN = "precio_oro"
_BUNDLE_CACHE: dict | None = None


def expected_features(schema_path: Path = SCHEMA_PATH) -> list[str]:
    with schema_path.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or not {"rank", "feature"}.issubset(rows[0]):
        raise ValueError("El catálogo local de features no tiene el esquema esperado.")
    ordered = [row["feature"] for row in rows]
    if len(ordered) != 2200 or len(set(ordered)) != 2200:
        raise ValueError("El catálogo local debe contener 2200 features únicos.")
    if [int(row["rank"]) for row in rows] != list(range(1, 2201)):
        raise ValueError("El catálogo local no tiene ranks consecutivos 1–2200.")
    return ordered


def parse_upload_csv(content: bytes, features: list[str]) -> tuple[list[list[float]], list[float | None], list[int]]:
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("El archivo supera el límite de 10 MiB.")
    try:
        text = content.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("El CSV debe estar codificado como UTF-8.") from exc
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        header = next(reader)
    except (StopIteration, csv.Error) as exc:
        raise ValueError("El CSV está vacío o mal formado.") from exc
    has_price = len(header) == len(features) + 1 and header[-1] == PRICE_COLUMN
    if header != features and not (has_price and header[:-1] == features):
        missing = len(set(features) - set(header))
        extra = len(set(header) - set(features))
        if missing or extra:
            raise ValueError(f"Esquema inválido: faltan {missing} y sobran {extra} columnas.")
        raise ValueError("Las columnas están desordenadas; se requiere el orden exacto del catálogo.")
    data: list[list[float]] = []
    prices: list[float | None] = []
    row_indices: list[int] = []
    try:
        for row_number, row in enumerate(reader, start=2):
            if not row or row == [""]:
                continue
            if len(data) >= MAX_ROWS:
                raise ValueError(f"El CSV supera el máximo de {MAX_ROWS} filas.")
            expected_width = len(features) + int(has_price)
            if len(row) != expected_width:
                raise ValueError(f"Fila {row_number}: se esperaban {expected_width} valores y llegaron {len(row)}.")
            values = []
            for column, cell in zip(features, row[:len(features)]):
                if cell.strip() == "":
                    values.append(float("nan"))
                    continue
                try:
                    value = float(cell)
                except ValueError as exc:
                    raise ValueError(f"Fila {row_number}, columna {column}: se esperaba un número.") from exc
                if not math.isfinite(value):
                    raise ValueError(f"Fila {row_number}, columna {column}: no se permiten infinitos/NaN explícitos.")
                values.append(max(-1e12, min(1e12, value)))
            data.append(values)
            row_indices.append(row_number - 1)
            price: float | None = None
            if has_price and row[-1].strip():
                try:
                    price = float(row[-1])
                except ValueError as exc:
                    raise ValueError(f"Fila {row_number}, columna {PRICE_COLUMN}: se esperaba un número o celda vacía.") from exc
                if not math.isfinite(price):
                    raise ValueError(f"Fila {row_number}, columna {PRICE_COLUMN}: se esperaba un número finito o celda vacía.")
            prices.append(price)
    except csv.Error as exc:
        raise ValueError("CSV mal formado.") from exc
    if not data:
        raise ValueError("El CSV debe incluir al menos una fila de features.")
    return data, prices, row_indices


def parse_feature_csv(content: bytes, features: list[str]) -> list[list[float]]:
    """Compatibility wrapper returning model features only."""
    return parse_upload_csv(content, features)[0]


def _load_bundle_once() -> dict:
    global _BUNDLE_CACHE
    if _BUNDLE_CACHE is not None:
        return _BUNDLE_CACHE
    # joblib is pickle-based: only load the fixed repository artifact, never user input.
    import joblib
    from sklearn.exceptions import InconsistentVersionWarning

    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        bundle = joblib.load(BUNDLE_PATH)
    version_warnings = [w for w in captured if issubclass(w.category, InconsistentVersionWarning)]
    if version_warnings:
        details = "; ".join(str(w.message) for w in version_warnings)
        raise RuntimeError(f"Bundle sklearn incompatible; inferencia abortada: {details}")
    _BUNDLE_CACHE = bundle
    return bundle


def infer(rows: list[list[float]], features: list[str], initial_prices: list[float | None] | None = None, row_indices: list[int] | None = None) -> list[dict[str, object]]:
    import pandas as pd
    from sklearn.utils.validation import check_is_fitted

    bundle = _load_bundle_once()
    if not isinstance(bundle, dict) or bundle.get("features") != features:
        raise RuntimeError("El esquema del bundle local no coincide exactamente con el catálogo (2200 features).")
    model, imputer = bundle.get("model"), bundle.get("imputer")
    if model is None or imputer is None:
        raise RuntimeError("El bundle no contiene model e imputer utilizables.")

    try:
        check_is_fitted(model)
        check_is_fitted(imputer)
    except Exception as exc:
        raise RuntimeError(f"Modelo o imputer no están ajustados; inferencia abortada: {exc}") from exc
    if getattr(model, "n_features_in_", None) != len(features):
        raise RuntimeError("El estimador no declara exactamente 2200 features; inferencia abortada.")
    if getattr(imputer, "n_features_in_", None) != len(features):
        raise RuntimeError("El imputer no declara exactamente 2200 features; inferencia abortada.")
    if not callable(getattr(model, "predict_proba", None)):
        raise RuntimeError("El bundle no ofrece predict_proba; inferencia abortada.")
    frame = pd.DataFrame(rows, columns=features)
    matrix = imputer.transform(frame)
    # Deliberately no fit/fit_transform: this endpoint only executes inference methods.
    labels = model.predict(matrix)
    probabilities = model.predict_proba(matrix)
    classes = list(getattr(model, "classes_", []))
    output = []
    if initial_prices is None:
        initial_prices = [None] * len(rows)
    if len(initial_prices) != len(rows):
        raise ValueError("Los precios iniciales deben alinearse con las filas de entrada.")
    if row_indices is None:
        row_indices = list(range(1, len(rows) + 1))
    if len(row_indices) != len(rows):
        raise ValueError("Los índices deben alinearse con las filas de entrada.")
    for index, label in enumerate(labels):
        class_value = int(label)
        item: dict[str, object] = {
            "row_index": row_indices[index],
            "class": class_value,
            "class_explanation": "Sube" if class_value == 1 else "No sube",
            "initial_gold_price": initial_prices[index],
        }
        if probabilities is not None:
            item["probabilities"] = {
                str(cls.item() if hasattr(cls, "item") else cls): float(probabilities[index, j])
                for j, cls in enumerate(classes)
            }
        output.append(item)
    return output


def compare_predictions(predicted: list[int], probabilities: list[float], reference: list[dict[str, object]]) -> dict[str, object]:
    """Compare aligned demo outputs to saved historical direction predictions."""
    if len(predicted) != len(probabilities) or len(predicted) != len(reference):
        raise ValueError("Predicciones, probabilidades y referencia deben tener la misma longitud.")
    if not predicted:
        raise ValueError("No hay filas alineadas para comparar.")
    matches = [int(pred == int(ref["pred_up_calibrated"])) for pred, ref in zip(predicted, reference)]
    errors = [abs(float(prob) - float(ref["proba_up"])) for prob, ref in zip(probabilities, reference)]
    return {
        "n": len(predicted),
        "class_match_count": sum(matches),
        "class_match_rate": sum(matches) / len(matches),
        "probability_mae": sum(errors) / len(errors),
        "interpretation": "Diagnostic only: saved rows may come from different walk-forward block models.",
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "HistoricalDemo/1.1"

    def _send(self, status: int, payload: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        route = self.path.split("?", 1)[0]
        if route == "/health":
            self._send(200, b'{"status":"ok","engine":"python-sklearn-live"}', "application/json; charset=utf-8")
            return
        if route in FIXED_FILES:
            data_path, content_type = FIXED_FILES[route]
            if not data_path.is_file():
                self._send(404, b"Recurso no disponible", "text/plain; charset=utf-8")
                return
            self._send(200, data_path.read_bytes(), content_type)
            return
        if route == "/app.js":
            self._send(200, (HERE / "app.js").read_bytes(), "text/javascript; charset=utf-8")
            return
        if route not in ("/", "/index.html"):
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        self._send(200, PAGE_PATH.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self) -> None:
        route = self.path.split("?", 1)[0]
        if route == "/fetch-live":
            try:
                proc = subprocess.run(
                    [sys.executable, str(HERE / "fetch_live_out_of_sample.py")],
                    cwd=str(ROOT),
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False,
                )
                if proc.returncode != 0:
                    msg = (proc.stderr or proc.stdout or "Error ejecutando descarga en vivo.").strip()[-400:]
                    self._send(502, json.dumps({"error": msg}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
                    return
                results_path = HERE / "out_of_sample_results.json"
                self._send(200, results_path.read_bytes(), "application/json; charset=utf-8")
            except Exception as exc:
                self._send(502, json.dumps({"error": str(exc)}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            return
        if route != "/predict":
            self._send(404, b'{"error":"Ruta no encontrada."}', "application/json; charset=utf-8")
            return
        if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "text/csv":
            self._send(415, '{"error":"Enviá el archivo como text/csv."}'.encode(), "application/json; charset=utf-8")
            return
        try:
            size = int(self.headers.get("Content-Length", "-1"))
            if size < 0 or size > MAX_UPLOAD_BYTES:
                raise ValueError("El archivo supera el límite de 10 MiB o el tamaño es inválido.")
            payload = self.rfile.read(size)
            if len(payload) != size:
                raise ValueError("Carga incompleta.")
            features = expected_features()
            rows, prices, row_indices = parse_upload_csv(payload, features)
            result = {"rows": infer(rows, features, prices, row_indices), "count": len(rows), "engine": "python-sklearn-live"}
            self._send(200, json.dumps(result, allow_nan=False).encode(), "application/json; charset=utf-8")
        except (ValueError, OSError, RuntimeError, ImportError) as exc:
            self._send(400, json.dumps({"error": str(exc)}, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep logs free of request bodies and user data.
        super().log_message(fmt, *args)


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Demostración en vivo en http://{host}:{port} . Ctrl+C para salir.")
    server.serve_forever()


if __name__ == "__main__":
    main()
