"""Genera una copia descriptiva local sin ejecutar el pipeline ni modificar fuentes."""
import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / 'data.js'
HERE = OUT.parent
RAW = ['base_colombia_normalizada', 'dutch_disease', 'global_market_context_homogenized', 'gold_series', 'presidential_periods']
PROCESSED = {
    'features': 'catalogs/best_model_features.csv',
    'results': 'metrics/classification_results.csv',
    'regimes': 'regimes/umap_regimes.csv',
    'transition_abs': 'regimes/cluster_transition_abs.csv',
    'transition_chg': 'regimes/cluster_transition_chg.csv',
    'opt_abs': 'regimes/umap_optimization_abs.csv',
    'opt_chg': 'regimes/umap_optimization_chg.csv',
    'magnitude': 'predictions/magnitude_predictions.csv',
    'magnitude_summary': 'metrics/magnitude_summary.csv',
    'magnitude_results': 'metrics/magnitude_results.csv',
}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        return {'columns': reader.fieldnames, 'rows': list(reader)}


def extract():
    raw = {name: read_csv(ROOT / 'data' / 'raw' / (name + '.csv')) for name in RAW}
    processed = {key: read_csv(ROOT / 'data' / 'processed' / path) for key, path in PROCESSED.items()}
    return {'raw': raw, **processed}


def extract_presentation(data):
    """Reproduce el snapshot anterior desde los CSV, sin importar su copia antigua."""
    def rows(path):
        return read_csv(ROOT / path)['rows']
    base = data['raw']['base_colombia_normalizada']['rows']
    results = data['results']['rows']
    return {
        'gold': [{'fecha': r['fecha'], 'precio_oro': r['precio_oro']}
                 for i, r in enumerate(base) if i % 30 == 0 or i == len(base) - 1],
        'coverage': rows('data/processed/audit/coverage.csv'),
        'target': rows('data/processed/metrics/target_diagnostics.csv'),
        'summary': rows('data/processed/metrics/classification_summary.csv'),
        'blocks': [r for r in results if r['model'] == 'HistGradientBoostingClassifier'
                   and r['feature_set'] == 'colombia_plus_global_full'
                   and r['train_window_years'] == 'all' and r['weight_strategy'] == 'balanced'],
        'abs': rows('data/processed/regimes/cluster_profile_abs.csv'),
        'chg': rows('data/processed/regimes/cluster_profile_chg.csv'),
        'design': rows('data/processed/regimes/regime_design_6_7.csv'),
        'presidents': data['raw']['presidential_periods']['rows'],
        'president_metrics': rows('data/processed/metrics/model_performance_by_presidential_period.csv'),
        'audit': rows('data/processed/audit/audit_summary.csv'),
        'predictions': rows('data/processed/predictions/best_predictions.csv'),
        'config': json.loads((ROOT / 'models/best_model_config.json').read_text(encoding='utf-8')),
    }


def write_snapshot(path, name, data):
    path.write_text('window.' + name + ' = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n', encoding='utf-8')


if __name__ == '__main__':
    data = extract()
    write_snapshot(OUT, 'PLATFORM_DATA', data)
    write_snapshot(HERE / 'presentation_data.js', 'PRESENTATION_DATA', extract_presentation(data))
    for name in ('best_ablation_feature_importance.png', 'best_ablation_permutation_importance.png'):
        shutil.copyfile(ROOT / 'outputs' / 'figures' / name, HERE / 'assets' / name)
