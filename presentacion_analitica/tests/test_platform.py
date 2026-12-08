"""Verificaciones descriptivas contra las fuentes, sin dependencias externas."""
import csv
import json
import math
import importlib.util
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'presentacion_analitica'


def csv_rows(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (APP / 'data.js').read_text(encoding='utf-8')
        cls.data = json.loads(text.removeprefix('window.PLATFORM_DATA = ').removesuffix(';\n'))
        text = (APP / 'presentation_data.js').read_text(encoding='utf-8')
        cls.prior = json.loads(text.removeprefix('window.PRESENTATION_DATA = ').removesuffix(';\n'))
        cls.base = csv_rows('data/raw/base_colombia_normalizada.csv')

    def test_complete_sources_and_columns(self):
        for name, content in self.data['raw'].items():
            rows = csv_rows(f'data/raw/{name}.csv')
            self.assertEqual(content['rows'], rows)
            self.assertEqual(content['columns'], list(rows[0]))
        self.assertEqual(len(self.data['raw']), 5)

    def test_gold_and_horizon_diagnostics(self):
        prices = [float(r['precio_oro']) for r in self.base]
        self.assertEqual((len(prices), len(set(prices))), (9283, 305))
        returns = [math.log(prices[i+21]/prices[i]) for i in range(len(prices)-21)]
        diag = csv_rows('data/processed/metrics/target_diagnostics.csv')[0]
        self.assertEqual(len(returns), int(diag['n']))
        self.assertAlmostEqual(sum(x>0 for x in returns)/len(returns), float(diag['positive_share']))
        self.assertAlmostEqual(sum(x==0 for x in returns)/len(returns), float(diag['zero_return_share']))
        self.assertEqual(sum(x>0 for x in returns)+sum(x<0 for x in returns)+sum(x==0 for x in returns), len(returns))

    def test_demo_navigation_and_file_url_api_notice(self):
        page = (APP / 'index.html').read_text(encoding='utf-8')
        self.assertIn('href="Demostracion/index.html"', page)
        self.assertIn('file://', page)
        self.assertRegex(page, r'file://.{0,180}(?:no inicia|no activa).{0,50}API')
        self.assertIn('Demostracion/README.md', page)

    def test_processed_snapshots_are_exact(self):
        paths = {'features':'catalogs/best_model_features.csv', 'results':'metrics/classification_results.csv',
                 'regimes':'regimes/umap_regimes.csv', 'magnitude':'predictions/magnitude_predictions.csv',
                 'transition_abs':'regimes/cluster_transition_abs.csv', 'transition_chg':'regimes/cluster_transition_chg.csv',
                 'opt_abs':'regimes/umap_optimization_abs.csv', 'opt_chg':'regimes/umap_optimization_chg.csv',
                 'magnitude_summary':'metrics/magnitude_summary.csv', 'magnitude_results':'metrics/magnitude_results.csv'}
        for key, path in paths.items():
            with self.subTest(key=key):
                self.assertEqual(self.data[key]['rows'], csv_rows('data/processed/'+path))
        self.assertEqual(len(self.data['features']['rows']), 2200)

    def test_both_snapshots_reproduce_sources(self):
        spec = importlib.util.spec_from_file_location('platform_extractor', APP/'extract_data.py')
        extractor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(extractor)
        fresh = extractor.extract()
        self.assertEqual(self.data, fresh)
        self.assertEqual(self.prior, extractor.extract_presentation(fresh))
        sources = {'summary':'metrics/classification_summary.csv',
                          'design':'regimes/regime_design_6_7.csv',
                          'abs':'regimes/cluster_profile_abs.csv',
                          'chg':'regimes/cluster_profile_chg.csv',
                          'coverage':'audit/coverage.csv',
                          'target':'metrics/target_diagnostics.csv',
                          'president_metrics':'metrics/model_performance_by_presidential_period.csv',
                          'audit':'audit/audit_summary.csv',
                          'predictions':'predictions/best_predictions.csv'}
        self.assertEqual(set(self.prior), set(sources) | {'presidents', 'config', 'gold', 'blocks'})
        for key, path in sources.items():
            self.assertEqual(self.prior[key], csv_rows('data/processed/'+path), key)
        self.assertEqual(self.prior['presidents'], csv_rows('data/raw/presidential_periods.csv'))
        self.assertEqual(self.prior['config'], json.loads((ROOT/'models/best_model_config.json').read_text(encoding='utf-8')))
        self.assertEqual(self.prior['gold'], [{'fecha': r['fecha'], 'precio_oro': r['precio_oro']}
                         for i,r in enumerate(self.base) if i%30==0 or i==len(self.base)-1])
        self.assertEqual(self.prior['blocks'], [r for r in self.data['results']['rows']
                         if r['model']=='HistGradientBoostingClassifier' and r['feature_set']=='colombia_plus_global_full'
                         and r['train_window_years']=='all' and r['weight_strategy']=='balanced'])
        for name in ('best_ablation_feature_importance.png','best_ablation_permutation_importance.png'):
            self.assertEqual((APP/'assets'/name).read_bytes(), (ROOT/'outputs/figures'/name).read_bytes())

    def test_annual_lag_matches_previous_score(self):
        annual = self.data['raw']['dutch_disease']['rows']
        for previous, current in zip(annual, annual[1:]):
            self.assertEqual(current['dd_lag1_dd_score'], previous['dd_score'])

    def test_categorical_fixture_and_combined_filter_against_source(self):
        annual = csv_rows('data/raw/dutch_disease.csv')
        self.assertEqual(Counter(row['dd_clasificacion'] for row in annual), {
            'Indicios parciales': 14, 'Sin evidencia suficiente': 10,
            'Datos insuficientes': 2, 'Probable enfermedad holandesa': 1,
        })
        self.assertEqual(sum(row['dd_clasificacion']=='Indicios parciales' and int(row['year'])>=2010 for row in annual), 10)
        self.assertEqual(sum(not row['dd_lag1_dd_score'].strip() for row in annual), 1)

    def test_predictions_dates_and_observed_horizon(self):
        predictions = self.prior['predictions']
        self.assertEqual(predictions, csv_rows('data/processed/predictions/best_predictions.csv'))
        self.assertEqual(len(predictions), 1826)
        idx = {r['fecha']: i for i, r in enumerate(self.base)}
        for key in ('regimes', 'magnitude'):
            dates = [r['fecha'] for r in self.data[key]['rows']]
            self.assertEqual(len(dates), len(set(dates)))
            self.assertTrue(set(r['fecha'] for r in predictions).issubset(dates))
        for row in predictions:
            i = idx[row['fecha']]
            actual = math.log(float(self.base[i+21]['precio_oro'])/float(self.base[i]['precio_oro']))
            self.assertAlmostEqual(actual, float(row['real_return_h21']), places=12)
            self.assertEqual(int(float(row['y_true'])), int(actual>0))

    def test_walkforward_recorded_bounds_match_predictions(self):
        for block in self.prior['blocks']:
            dates = sorted(r['fecha'] for r in self.prior['predictions'] if r['block_id']==block['block_id'])
            self.assertEqual(len(dates), int(block['n_test']))
            self.assertGreaterEqual(dates[0], block['test_start'])
            self.assertLess(dates[-1], block['test_end'])

    def test_president_annual_cross_counts_preserve_rows(self):
        periods = csv_rows('data/raw/presidential_periods.csv')
        annual = {r['year']: r for r in csv_rows('data/raw/dutch_disease.csv')}
        for column in ('dd_clasificacion', 'dd_lag1_dd_clasificacion'):
            counts = Counter()
            for row in self.base:
                matches = [p for p in periods if p['inicio'] <= row['fecha'] <= p['fin']]
                self.assertLessEqual(len(matches), 1)
                president = matches[0]['periodo_presidencial'] if matches else 'Sin período'
                category = annual.get(row['fecha'][:4], {}).get(column) or 'Sin dato'
                counts[(president, category)] += 1
            self.assertEqual(sum(counts.values()), len(self.base))
        self.assertEqual(sum(int(r['n']) for r in self.prior['president_metrics']), len(self.prior['predictions']))

    def test_chg_difference_and_contingency(self):
        by_date = {r['fecha']:r for r in self.data['regimes']['rows']}
        counts = [[0]*7 for _ in range(7)]
        changes = []
        for i, row in enumerate(self.base):
            r = by_date[row['fecha']]
            counts[int(r['cluster_abs'])][int(r['cluster_chg'])] += 1
            if i >= 21 and r['cluster_chg'] == '0':
                changes.append(float(row['precio_oro']) - float(self.base[i-21]['precio_oro']))
        self.assertEqual(sum(map(sum, counts)), len(self.base))
        self.assertTrue(changes)
        self.assertTrue(any(value != 0 for value in changes))

    def test_structure_and_no_presentation_navigation(self):
        html = (APP/'index.html').read_text(encoding='utf-8')
        js = (APP/'js/main.js').read_text(encoding='utf-8')
        for target in ('inicio','bases','series','preproceso','contexto','clusters','entrenamiento','modelos','predicciones','conclusiones'):
            self.assertIn('href="#'+target+'"', html)
        self.assertNotIn('id="progress"', html)
        self.assertNotIn('../', html)
        self.assertNotIn('http:', html)
        self.assertNotIn('https:', html)
        self.assertNotIn('best_predictions.csv', js.split('const dateIndex=')[1])


if __name__ == '__main__':
    unittest.main()
