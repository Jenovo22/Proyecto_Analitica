window.__OUT_OF_SAMPLE_RESULTS__ = {
  "generated_at_utc": "2026-12-08T23:51:37Z",
  "out_of_sample_start": "2025-06-01",
  "out_of_sample_end": "2026-12-08",
  "total_oos_calendar_rows": 556,
  "evaluated_rows_with_h21": 535,
  "evaluated_trading_days_with_h21": 370,
  "upload_sample_rows": 120,
  "upload_sample_start": "2026-08-11",
  "upload_sample_end": "2026-12-08",
  "upload_sample_bytes": 4627644,
  "feature_coverage": {
    "total_features": 2200,
    "features_with_live_values": 2200,
    "features_imputed_by_bundle_median": 0,
    "non_null_cell_ratio": 0.9967,
    "live_sources": [
      "Yahoo Finance v8 (15 tickers globales = 1.932 features + BZ=F, KC=F, CIB, GC=F)",
      "Datos Abiertos Colombia Socrata 32sa-8pi3 (TRM diaria)",
      "data/raw/dutch_disease.csv (registros 2025-2026 ya disponibles)",
      "Proyector KNN congelado sobre histórico <= 2025-05-31 para cluster_abs/cluster_chg",
      "BIS SDMX WS_CBPOL (tipm diaria hasta 2026-11-20)",
      "OECD SDMX IR3TIB (DTF mensual hasta 2026-10)",
      "OECD SDMX / DANE IPC sin alimentos (mensual hasta 2026-10)",
      "XM Sinergox DemaReal (demanda_energetica hasta 2026-12-05)",
      "XM Sinergox PrecBolsNaci (precio_bolsa_nacional_energetica hasta 2026-12-05)"
    ],
    "imputed_via_bundle_median": [],
    "regime_projector_hist_fit_acc": {
      "abs": 1.0,
      "chg": 1.0
    },
    "regime_nan_vs_knn_prediction_agreement": 1.0
  },
  "metrics": {
    "mean_walkforward_threshold": 0.3103407486887806,
    "vs_monthly_stepped_gold_all_days": {
      "n": 535,
      "positive_rate": 0.3532710280373832,
      "predicted_positive_rate": 0.056074766355140186,
      "accuracy": 0.702803738317757,
      "balanced_accuracy": 0.5793650793650793,
      "roc_auc": 0.940988469890204,
      "tn": 346,
      "fp": 0,
      "fn": 159,
      "tp": 30
    },
    "vs_monthly_stepped_gold_at_mean_threshold": {
      "n": 535,
      "positive_rate": 0.3532710280373832,
      "predicted_positive_rate": 0.09532710280373832,
      "accuracy": 0.7420560747663552,
      "balanced_accuracy": 0.6349206349206349,
      "roc_auc": 0.940988469890204,
      "tn": 346,
      "fp": 0,
      "fn": 138,
      "tp": 51
    },
    "vs_daily_gcf_gold_all_days": {
      "n": 535,
      "positive_rate": 0.5046728971962616,
      "predicted_positive_rate": 0.056074766355140186,
      "accuracy": 0.514018691588785,
      "balanced_accuracy": 0.5181691125087351,
      "roc_auc": 0.5850174703004892,
      "tn": 255,
      "fp": 10,
      "fn": 250,
      "tp": 20
    },
    "vs_daily_gcf_gold_at_mean_threshold": {
      "n": 535,
      "positive_rate": 0.5046728971962616,
      "predicted_positive_rate": 0.09532710280373832,
      "accuracy": 0.5345794392523364,
      "balanced_accuracy": 0.5383647798742138,
      "roc_auc": 0.5850174703004892,
      "tn": 250,
      "fp": 15,
      "fn": 234,
      "tp": 36
    },
    "vs_daily_gcf_gold_trading_days": {
      "n": 370,
      "positive_rate": 0.5027027027027027,
      "predicted_positive_rate": 0.05405405405405406,
      "accuracy": 0.518918918918919,
      "balanced_accuracy": 0.5213300607760636,
      "roc_auc": 0.5934431977559608,
      "tn": 178,
      "fp": 6,
      "fn": 172,
      "tp": 14
    }
  },
  "fetched_tickers": {
    "GLD": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "IAU": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "SLV": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "GC=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "SI=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "CL=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "HG=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "PL=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "PA=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "DX-Y.NYB": {
      "rows": 491,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "^VIX": {
      "rows": 419,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "SPY": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "QQQ": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "^TNX": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "^IRX": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "BZ=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "KC=F": {
      "rows": 407,
      "start": "2025-05-01",
      "end": "2026-12-08"
    },
    "CIB": {
      "rows": 404,
      "start": "2025-05-01",
      "end": "2026-12-08"
    }
  },
  "preview_rows": [
    {
      "fecha": "2026-09-23",
      "gc_f_close": 4318.4,
      "precio_oro_mensual": 4456.62,
      "trm": 3208.66,
      "pred_class": 0,
      "prob_up": 0.0788,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-09-24",
      "gc_f_close": 4298.0,
      "precio_oro_mensual": 4456.62,
      "trm": 3264.39,
      "pred_class": 0,
      "prob_up": 0.2758,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-09-25",
      "gc_f_close": 4321.2,
      "precio_oro_mensual": 4456.62,
      "trm": 3329.61,
      "pred_class": 0,
      "prob_up": 0.1375,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-09-28",
      "gc_f_close": 4168.4,
      "precio_oro_mensual": 4456.62,
      "trm": 3306.86,
      "pred_class": 0,
      "prob_up": 0.1105,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-09-29",
      "gc_f_close": 4179.7,
      "precio_oro_mensual": 4456.62,
      "trm": 3349.63,
      "pred_class": 0,
      "prob_up": 0.0569,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-09-30",
      "gc_f_close": 4186.7,
      "precio_oro_mensual": 4380.42,
      "trm": 3341.23,
      "pred_class": 0,
      "prob_up": 0.0014,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-01",
      "gc_f_close": 4202.3,
      "precio_oro_mensual": 4380.42,
      "trm": 3312.84,
      "pred_class": 0,
      "prob_up": 0.0007,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-02",
      "gc_f_close": 4162.3,
      "precio_oro_mensual": 4380.42,
      "trm": 3307.73,
      "pred_class": 0,
      "prob_up": 0.0013,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-05",
      "gc_f_close": 4156.8,
      "precio_oro_mensual": 4380.42,
      "trm": 3273.49,
      "pred_class": 0,
      "prob_up": 0.0019,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-06",
      "gc_f_close": 4187.1,
      "precio_oro_mensual": 4380.42,
      "trm": 3209.78,
      "pred_class": 0,
      "prob_up": 0.0022,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-07",
      "gc_f_close": 4140.7,
      "precio_oro_mensual": 4380.42,
      "trm": 3216.01,
      "pred_class": 0,
      "prob_up": 0.0018,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-08",
      "gc_f_close": 4157.0,
      "precio_oro_mensual": 4380.42,
      "trm": 3238.88,
      "pred_class": 0,
      "prob_up": 0.0015,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-09",
      "gc_f_close": 4216.3,
      "precio_oro_mensual": 4380.42,
      "trm": 3218.75,
      "pred_class": 0,
      "prob_up": 0.0033,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-12",
      "gc_f_close": 4190.6,
      "precio_oro_mensual": 4380.42,
      "trm": 3194.44,
      "pred_class": 0,
      "prob_up": 0.003,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-13",
      "gc_f_close": 4177.3,
      "precio_oro_mensual": 4380.42,
      "trm": 3194.44,
      "pred_class": 0,
      "prob_up": 0.0019,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-14",
      "gc_f_close": 4107.9,
      "precio_oro_mensual": 4380.42,
      "trm": 3181.74,
      "pred_class": 0,
      "prob_up": 0.0017,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-15",
      "gc_f_close": 4170.1,
      "precio_oro_mensual": 4380.42,
      "trm": 3197.65,
      "pred_class": 0,
      "prob_up": 0.0022,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-16",
      "gc_f_close": 4181.1,
      "precio_oro_mensual": 4380.42,
      "trm": 3170.46,
      "pred_class": 0,
      "prob_up": 0.0055,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-19",
      "gc_f_close": 4160.1,
      "precio_oro_mensual": 4380.42,
      "trm": 3174.67,
      "pred_class": 0,
      "prob_up": 0.0031,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-20",
      "gc_f_close": 4142.6,
      "precio_oro_mensual": 4380.42,
      "trm": 3156.32,
      "pred_class": 0,
      "prob_up": 0.0035,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-21",
      "gc_f_close": 4150.0,
      "precio_oro_mensual": 4380.42,
      "trm": 3163.76,
      "pred_class": 0,
      "prob_up": 0.0037,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-22",
      "gc_f_close": 4060.4,
      "precio_oro_mensual": 4380.42,
      "trm": 3191.47,
      "pred_class": 0,
      "prob_up": 0.0037,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-23",
      "gc_f_close": 4007.9,
      "precio_oro_mensual": 4380.42,
      "trm": 3185.01,
      "pred_class": 0,
      "prob_up": 0.0026,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-26",
      "gc_f_close": 4038.4,
      "precio_oro_mensual": 4380.42,
      "trm": 3158.43,
      "pred_class": 0,
      "prob_up": 0.002,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-27",
      "gc_f_close": 4074.6,
      "precio_oro_mensual": 4380.42,
      "trm": 3157.94,
      "pred_class": 0,
      "prob_up": 0.0021,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-28",
      "gc_f_close": 4051.6,
      "precio_oro_mensual": 4380.42,
      "trm": 3148.02,
      "pred_class": 0,
      "prob_up": 0.0026,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-29",
      "gc_f_close": 4031.4,
      "precio_oro_mensual": 4380.42,
      "trm": 3162.35,
      "pred_class": 0,
      "prob_up": 0.0019,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-10-30",
      "gc_f_close": 3898.9,
      "precio_oro_mensual": 4119.34,
      "trm": 3166.91,
      "pred_class": 0,
      "prob_up": 0.001,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-02",
      "gc_f_close": 3969.6,
      "precio_oro_mensual": 4119.34,
      "trm": 3182.99,
      "pred_class": 0,
      "prob_up": 0.0008,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-03",
      "gc_f_close": 3940.4,
      "precio_oro_mensual": 4119.34,
      "trm": 3182.99,
      "pred_class": 0,
      "prob_up": 0.0006,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-04",
      "gc_f_close": 4073.0,
      "precio_oro_mensual": 4119.34,
      "trm": 3235.59,
      "pred_class": 0,
      "prob_up": 0.0027,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-05",
      "gc_f_close": 4113.5,
      "precio_oro_mensual": 4119.34,
      "trm": 3221.19,
      "pred_class": 0,
      "prob_up": 0.0051,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-06",
      "gc_f_close": 4074.9,
      "precio_oro_mensual": 4119.34,
      "trm": 3228.26,
      "pred_class": 0,
      "prob_up": 0.0052,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-09",
      "gc_f_close": 4114.5,
      "precio_oro_mensual": 4119.34,
      "trm": 3237.83,
      "pred_class": 0,
      "prob_up": 0.0122,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-10",
      "gc_f_close": 4030.2,
      "precio_oro_mensual": 4119.34,
      "trm": 3269.88,
      "pred_class": 0,
      "prob_up": 0.0074,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-11",
      "gc_f_close": 4000.5,
      "precio_oro_mensual": 4119.34,
      "trm": 3297.07,
      "pred_class": 0,
      "prob_up": 0.0067,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-12",
      "gc_f_close": 3885.3,
      "precio_oro_mensual": 4119.34,
      "trm": 3297.07,
      "pred_class": 0,
      "prob_up": 0.0013,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-13",
      "gc_f_close": 3886.3,
      "precio_oro_mensual": 4119.34,
      "trm": 3301.91,
      "pred_class": 0,
      "prob_up": 0.0015,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-16",
      "gc_f_close": 3853.0,
      "precio_oro_mensual": 4119.34,
      "trm": 3316.7,
      "pred_class": 0,
      "prob_up": 0.0011,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    },
    {
      "fecha": "2026-11-17",
      "gc_f_close": 3864.2,
      "precio_oro_mensual": 4119.34,
      "trm": 3316.7,
      "pred_class": 0,
      "prob_up": 0.001,
      "actual_daily_gcf_h21": 0,
      "actual_stepped_h21": 0
    }
  ]
};
