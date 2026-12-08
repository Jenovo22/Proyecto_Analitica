import math
import unittest
import gzip
import json
import csv
import io
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server
import rebuild_historical_features as historical


class CsvSchemaTests(unittest.TestCase):
    def test_local_catalog_is_exact_2200_unique_ordered_features(self):
        features = server.expected_features()
        self.assertEqual(len(features), 2200)
        self.assertEqual(len(set(features)), 2200)

    def test_rejects_missing_extra_and_reordered_columns(self):
        features = ["a", "b", "c"]
        for header in (["a", "b"], ["a", "b", "c", "d"], ["b", "a", "c"]):
            content = (",".join(header) + "\n1,2,3\n").encode()
            with self.subTest(header=header), self.assertRaises(ValueError):
                server.parse_feature_csv(content, features)

    def test_accepts_numeric_data_and_maps_empty_cells_to_nan(self):
        parsed = server.parse_feature_csv(b"a,b\n1,\n", ["a", "b"])
        self.assertEqual(parsed[0][0], 1.0)
        self.assertTrue(math.isnan(parsed[0][1]))

    def test_optional_initial_price_is_metadata_not_a_model_feature(self):
        content = b"a,b,precio_oro\n1,2,123.5\n3,4,\n"
        rows, prices, indices = server.parse_upload_csv(content, ["a", "b"])
        self.assertEqual(rows, [[1.0, 2.0], [3.0, 4.0]])
        self.assertEqual(prices, [123.5, None])
        self.assertEqual(indices, [1, 2])

    def test_rejects_nonfinite_non_numeric_and_row_shape(self):
        for content in (b"a\ninf\n", b"a\nnot-a-number\n", b"a,b\n1\n"):
            with self.subTest(content=content), self.assertRaises(ValueError):
                server.parse_feature_csv(content, ["a"] if content.startswith(b"a\n") else ["a", "b"])

    def test_rejects_upload_and_row_limits(self):
        with self.assertRaises(ValueError):
            server.parse_feature_csv(b"x" * (server.MAX_UPLOAD_BYTES + 1), ["a"])
        body = "a\n" + "1\n" * (server.MAX_ROWS + 1)
        with self.assertRaises(ValueError):
            server.parse_feature_csv(body.encode(), ["a"])


class InferenceSafetyTests(unittest.TestCase):
    def test_inference_source_contains_no_training_calls(self):
        for path in (Path(server.__file__), Path(historical.__file__)):
            source = path.read_text(encoding="utf-8")
            self.assertNotIn(".fit(", source)
            self.assertNotIn("fit_transform(", source)
        source = Path(historical.__file__).read_text(encoding="utf-8")
        self.assertIn("model.predict(transformed)", source)
        self.assertIn("model.predict_proba(transformed)", source)

    def test_real_local_bundle_is_fitted_and_catalog_order_is_exact(self):
        bundle, features, _ = historical.load_and_validate_bundle()
        self.assertEqual(len(features), 2200)
        self.assertEqual(list(bundle["imputer"].feature_names_in_), features)
        self.assertEqual(bundle["model"].n_features_in_, 2200)
        self.assertEqual(list(bundle["model"].classes_), [0, 1])

    def test_generated_real_outputs_are_complete_and_aligned(self):
        summary = json.loads((Path(server.HERE) / "historical_demo_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["inference_rows"], 9283)
        self.assertEqual(summary["feature_matrix_export_rows"], 1826)
        self.assertEqual(summary["feature_count"], 2200)
        self.assertEqual(summary["training_methods_called"], [])
        self.assertEqual(summary["validation_comparison"]["validation_overlap_rows"], 1826)
        with gzip.open(Path(server.HERE) / "historical_validation_feature_matrix.csv.gz", "rt", newline="", encoding="utf-8") as stream:
            reader = csv.reader(stream)
            self.assertEqual(next(reader), ["fecha"] + historical.load_and_validate_bundle()[1])
            self.assertEqual(sum(1 for _ in reader), 1826)
        with (Path(server.HERE) / "historical_demo_predictions.csv").open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
        self.assertEqual(len(rows), 9283)
        self.assertTrue(all(row["bundle_probability_up"] != "" for row in rows))
        self.assertEqual(sum(row["validation_y_true"] != "" for row in rows), 1826)

    def test_real_upload_inference_matches_saved_local_predictions(self):
        features = server.expected_features()
        sample_path = Path(server.HERE) / "compatible_input_sample.csv"
        rows = server.parse_feature_csv(sample_path.read_bytes(), features)
        actual = server.infer(rows, features)
        with (Path(server.HERE) / "historical_demo_predictions.csv").open(encoding="utf-8", newline="") as stream:
            expected = [row for row in csv.DictReader(stream) if row["validation_y_true"]][:50]
        self.assertEqual(len(actual), len(expected))
        for position, (output, reference) in enumerate(zip(actual, expected), start=1):
            self.assertEqual(output["class"], int(reference["bundle_prediction"]))
            self.assertEqual(output["class_explanation"], "Sube" if output["class"] == 1 else "No sube")
            self.assertAlmostEqual(output["probabilities"]["1"], float(reference["bundle_probability_up"]), places=12)
            self.assertIsNone(output["initial_gold_price"])
            self.assertEqual(output["row_index"], position)

    def test_downloadable_sample_has_prices_joined_by_historical_date(self):
        sample_path = Path(server.HERE) / "compatible_input_sample.csv"
        with sample_path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            header = reader.fieldnames
            rows = list(reader)
        features = server.expected_features()
        self.assertEqual(header, features + ["precio_oro"])
        self.assertEqual(len(rows), 50)
        with gzip.open(Path(server.HERE) / "historical_validation_feature_matrix.csv.gz", "rt", encoding="utf-8", newline="") as stream:
            matrix_reader = csv.DictReader(stream)
            matrix_header = matrix_reader.fieldnames
            matrix_rows = [next(matrix_reader) for _ in range(50)]
        self.assertEqual(matrix_header, ["fecha"] + features)
        historical_path = Path(server.ROOT) / "data/raw/base_colombia_normalizada.csv"
        with historical_path.open(encoding="utf-8-sig", newline="") as stream:
            historical = {row["fecha"]: row["precio_oro"] for row in csv.DictReader(stream)}
        for sample_row, matrix_row in zip(rows, matrix_rows):
            date = matrix_row["fecha"]
            self.assertEqual(sample_row["precio_oro"], historical[date])
            self.assertEqual([sample_row[feature] for feature in features], [matrix_row[feature] for feature in features])

    def test_real_bundle_maps_prices_and_preserves_row_index(self):
        features = server.expected_features()
        source = Path(server.HERE, "compatible_input_sample.csv").read_text(encoding="utf-8")
        reader = csv.reader(io.StringIO(source))
        next(reader)
        rows = [row[:len(features)] for row in list(reader)[:50]]
        prices = [1000.0 + i for i in range(len(rows))]
        actual = server.infer([[float(value) if value else float("nan") for value in row] for row in rows], features, prices, list(range(2, 52)))
        self.assertEqual(len(actual), 50)
        self.assertEqual([item["row_index"] for item in actual], list(range(2, 52)))
        self.assertEqual([item["initial_gold_price"] for item in actual], prices)
        self.assertTrue(all(item["class_explanation"] in ("Sube", "No sube") for item in actual))

    def test_file_picker_is_manual_and_never_auto_submits(self):
        html = Path(server.HERE, "index.html").read_text(encoding="utf-8")
        js = Path(server.HERE, "app.js").read_text(encoding="utf-8")
        self.assertIn('type="file"', html)
        self.assertIn('id="run" type="button"', html)
        self.assertIn("fileInput.addEventListener('change'", js)
        self.assertIn("addEventListener('click'", js)
        self.assertNotIn("fileInput.addEventListener('change', async", js)

    def test_inference_compares_bundle_schema_before_model_calls(self):
        source = Path(server.__file__).read_text(encoding="utf-8")
        check = source.index('bundle.get("features") != features')
        predict = source.index("labels = model.predict(matrix)")
        self.assertLess(check, predict)

    def test_saved_output_comparison_calculates_exact_agreement_and_mae(self):
        # Unit test for the comparison arithmetic only; this does not simulate or claim inference.
        result = server.compare_predictions(
            [1, 0], [0.8, 0.1],
            [{"pred_up_calibrated": 1, "proba_up": 0.7}, {"pred_up_calibrated": 1, "proba_up": 0.3}],
        )
        self.assertEqual(result["class_match_count"], 1)
        self.assertEqual(result["class_match_rate"], 0.5)
        self.assertAlmostEqual(result["probability_mae"], 0.15)

    def test_saved_output_comparison_rejects_unaligned_rows(self):
        with self.assertRaises(ValueError):
            server.compare_predictions([1], [0.7], [])

    def test_raw_historical_dataset_is_not_the_model_feature_matrix(self):
        import csv

        path = Path(server.HERE) / "historical_raw_regimes.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader)
            rows = sum(1 for _ in reader)
        self.assertEqual(rows, 9283)
        self.assertEqual(len(header), 107)
        self.assertIn("fecha", header)
        self.assertIn("cluster_abs", header)
        self.assertNotEqual([c for c in header if c != "fecha"], server.expected_features())


if __name__ == "__main__":
    unittest.main()
