import csv
import json
import math
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys

import numpy as np
import pandas as pd

DEMO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEMO_DIR))

import server  # noqa: E402
import rebuild_historical_features as historical  # noqa: E402


def eval_exported_model(model_json: dict, csv_path: Path) -> list[dict]:
    features = model_json["features"]
    medians = model_json["medians"]
    baseline = model_json["baseline"]
    trees = model_json["trees"]

    df = pd.read_csv(csv_path)
    X = df[features].to_numpy(dtype=float)
    out = []
    for row_idx in range(len(X)):
        row = X[row_idx].copy()
        nan_mask = np.isnan(row)
        row[nan_mask] = np.asarray(medians, dtype=float)[nan_mask]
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
        p_up = 1.0 / (1.0 + math.exp(-score))
        out.append({"class": 1 if p_up >= 0.5 else 0, "p_up": p_up})
    return out


class OutOfSampleAndBrowserParityTests(unittest.TestCase):
    def test_out_of_sample_results_are_strictly_post_dataset(self):
        results = json.loads((DEMO_DIR / "out_of_sample_results.json").read_text(encoding="utf-8"))
        self.assertGreater(results["out_of_sample_start"], "2025-05-31")
        self.assertGreaterEqual(results["evaluated_rows_with_h21"], 100)
        self.assertGreaterEqual(results["feature_coverage"]["features_with_live_values"], 2000)
        self.assertIn("vs_monthly_stepped_gold_all_days", results["metrics"])
        self.assertIn("vs_daily_gcf_gold_trading_days", results["metrics"])

        js_text = (DEMO_DIR / "out_of_sample_results.js").read_text(encoding="utf-8")
        self.assertTrue(js_text.startswith("window.__OUT_OF_SAMPLE_RESULTS__ = "))

    def test_out_of_sample_input_csv_matches_strict_schema(self):
        features = server.expected_features()
        oos_csv = DEMO_DIR / "out_of_sample_input.csv"
        rows, prices, row_indices = server.parse_upload_csv(oos_csv.read_bytes(), features)
        self.assertGreaterEqual(len(rows), 50)
        self.assertEqual(len(prices), len(rows))
        self.assertEqual(len(row_indices), len(rows))
        self.assertTrue(all(p is not None and math.isfinite(p) for p in prices))

    def test_exported_browser_model_exact_parity_against_sklearn(self):
        model_json = json.loads((DEMO_DIR / "model_browser.json").read_text(encoding="utf-8"))
        bundle, features, _ = historical.load_and_validate_bundle()
        self.assertEqual(model_json["features"], features)

        for csv_name in ("compatible_input_sample.csv", "out_of_sample_input.csv"):
            csv_path = DEMO_DIR / csv_name
            rows, prices, indices = server.parse_upload_csv(csv_path.read_bytes(), features)
            sk_out = server.infer(rows, features, prices, indices)
            br_out = eval_exported_model(model_json, csv_path)
            self.assertEqual(len(sk_out), len(br_out))
            max_diff = max(abs(a["probabilities"]["1"] - b["p_up"]) for a, b in zip(sk_out, br_out))
            self.assertLess(max_diff, 1e-10, f"Parity diff too large for {csv_name}: {max_diff}")
            self.assertEqual([a["class"] for a in sk_out], [b["class"] for b in br_out])

    def test_http_server_live_endpoints_and_out_of_sample_predict(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health") as resp:
                self.assertEqual(resp.status, 200)
                health = json.loads(resp.read().decode())
                self.assertEqual(health["status"], "ok")

            for route in ("/", "/browser_inference.js", "/model_browser.js", "/out_of_sample_results.json", "/out_of_sample_input.csv"):
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}") as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertGreater(len(resp.read()), 0)

            payload = (DEMO_DIR / "out_of_sample_input.csv").read_bytes()
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/predict",
                data=payload,
                headers={"Content-Type": "text/csv"},
                method="POST",
            )
            with urllib.request.urlopen(req) as resp:
                self.assertEqual(resp.status, 200)
                body = json.loads(resp.read().decode())
                self.assertEqual(body["count"], 120)
                self.assertEqual(body["engine"], "python-sklearn-live")
                self.assertTrue(all(r["class_explanation"] in ("Sube", "No sube") for r in body["rows"]))
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
