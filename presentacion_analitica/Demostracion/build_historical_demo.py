"""Build a date-aligned raw historical reference table; this is NOT model input."""

from pathlib import Path

import pandas as pd


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE_PATH = ROOT / "data/raw/base_colombia_normalizada.csv"
GLOBAL_PATH = ROOT / "data/raw/global_market_context_homogenized.csv"
REGIMES_PATH = ROOT / "data/processed/regimes/umap_regimes.csv"
OUTPUT_PATH = HERE / "historical_raw_regimes.csv"


def build() -> pd.DataFrame:
    base = pd.read_csv(BASE_PATH, parse_dates=["fecha"])
    global_context = pd.read_csv(GLOBAL_PATH, parse_dates=["fecha"])
    regimes = pd.read_csv(REGIMES_PATH, parse_dates=["fecha"])
    for name, frame in (("Colombia", base), ("global", global_context), ("regimes", regimes)):
        if "fecha" not in frame or frame["fecha"].isna().any():
            raise ValueError(f"{name}: fechas inválidas o ausentes.")
        if frame["fecha"].duplicated().any():
            raise ValueError(f"{name}: fechas duplicadas; no se puede hacer join 1:1.")
    if not base["fecha"].equals(global_context["fecha"]) or not base["fecha"].equals(regimes["fecha"]):
        raise ValueError("Las fuentes no tienen las mismas fechas ordenadas; no se exporta una matriz parcial.")
    merged = base.merge(global_context, on="fecha", how="inner", validate="one_to_one")
    merged = merged.merge(regimes, on="fecha", how="inner", validate="one_to_one")
    if len(merged) != len(base) or len(merged) != 9283:
        raise ValueError(f"Filas inesperadas en join histórico: {len(merged)}.")
    merged.to_csv(OUTPUT_PATH, index=False, date_format="%Y-%m-%d")
    return merged


if __name__ == "__main__":
    result = build()
    print(f"Escrito {OUTPUT_PATH}: {len(result)} filas x {len(result.columns)} columnas")
    print(f"Periodo: {result.fecha.min().date()} – {result.fecha.max().date()}")
