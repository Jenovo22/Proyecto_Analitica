"""Fetch real post-2025-05-31 market/Colombia data and evaluate the frozen model out-of-sample."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import io
import json
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    roc_auc_score,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler

import rebuild_historical_features as historical


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

GLOBAL_TICKERS = [
    ("GLD", "gld"),
    ("IAU", "iau"),
    ("SLV", "slv"),
    ("GC=F", "gc_f"),
    ("SI=F", "si_f"),
    ("CL=F", "cl_f"),
    ("HG=F", "hg_f"),
    ("PL=F", "pl_f"),
    ("PA=F", "pa_f"),
    ("DX-Y.NYB", "dx_y_nyb"),
    ("^VIX", "vix"),
    ("SPY", "spy"),
    ("QQQ", "qqq"),
    ("^TNX", "tnx"),
    ("^IRX", "irx"),
]

LOCAL_YAHOO_TICKERS = {
    "BZ=F": "precio_brent",
    "KC=F": "precio_cafe_centusd",
    "CIB": "bancolombia_price_usd",
}

REGIME_COLS = [
    "demanda_energetica",
    "trm",
    "tipm",
    "precio_brent",
    "precio_oro",
    "precio_cafe_centusd",
    "dtf",
    "bancolombia_price_usd",
    "inflacion_sin_alimentos",
    "precio_bolsa_nacional_energetica",
    "tipm_change_30",
    "dd_lag1_dd_score",
]


def _http_get_json(url: str, timeout: int = 25) -> dict | list:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) ProyectoAnaliticaDemo/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_yahoo_daily(symbol: str, start_date: str = "2025-05-01") -> pd.DataFrame:
    start_ts = int(datetime.fromisoformat(start_date).replace(tzinfo=timezone.utc).timestamp())
    end_ts = int(datetime.now(timezone.utc).timestamp()) + 86400
    encoded = urllib.parse.quote(symbol, safe="")
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}"
        f"?period1={start_ts}&period2={end_ts}&interval=1d&events=history"
    )
    payload = _http_get_json(url)
    results = payload.get("chart", {}).get("result") or []
    if not results:
        raise RuntimeError(f"Sin datos de Yahoo Finance para {symbol}")
    res = results[0]
    timestamps = res.get("timestamp") or []
    quote = (res.get("indicators", {}).get("quote") or [{}])[0]
    adj = (res.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose")
    dates = [datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d") for ts in timestamps]
    frame = pd.DataFrame(
        {
            "fecha": pd.to_datetime(dates),
            "open": quote.get("open", [np.nan] * len(dates)),
            "high": quote.get("high", [np.nan] * len(dates)),
            "low": quote.get("low", [np.nan] * len(dates)),
            "close": quote.get("close", [np.nan] * len(dates)),
            "adj_close": adj if adj is not None else quote.get("close", [np.nan] * len(dates)),
            "volume": quote.get("volume", [np.nan] * len(dates)),
        }
    )
    frame = frame.dropna(subset=["fecha"]).sort_values("fecha").drop_duplicates("fecha", keep="last")
    return frame


def _http_get_text(url: str, headers: dict[str, str] | None = None, timeout: int = 25) -> str:
    req_headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) ProyectoAnaliticaDemo/1.0",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def _http_post_json(url: str, body: dict, timeout: int = 25) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) ProyectoAnaliticaDemo/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_bis_tipm(start_date: str = "2025-05-01") -> pd.DataFrame:
    url = (
        f"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/D.CO"
        f"?startPeriod={start_date}&format=csv"
    )
    text = _http_get_text(url)
    df = pd.read_csv(io.StringIO(text))
    if not {"TIME_PERIOD", "OBS_VALUE"}.issubset(df.columns):
        raise RuntimeError("Respuesta BIS WS_CBPOL sin columnas TIME_PERIOD/OBS_VALUE.")
    out = pd.DataFrame({
        "fecha": pd.to_datetime(df["TIME_PERIOD"], errors="coerce"),
        "tipm": pd.to_numeric(df["OBS_VALUE"], errors="coerce"),
    }).dropna(subset=["fecha", "tipm"])
    if out.empty:
        raise RuntimeError("BIS WS_CBPOL no devolvió registros para Colombia.")
    return out.sort_values("fecha").drop_duplicates("fecha", keep="last")


def fetch_oecd_dtf(start_ym: str = "2025-05") -> pd.DataFrame:
    url = (
        f"https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_FINMARK/"
        f"COL.M.IR3TIB.PA.....?startPeriod={start_ym}&dimensionAtObservation=AllDimensions"
    )
    text = _http_get_text(url, headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
    df = pd.read_csv(io.StringIO(text))
    if not {"TIME_PERIOD", "OBS_VALUE"}.issubset(df.columns):
        raise RuntimeError("Respuesta OECD IR3TIB sin columnas TIME_PERIOD/OBS_VALUE.")
    out = pd.DataFrame({
        "ym": df["TIME_PERIOD"].astype(str).str.slice(0, 7),
        "dtf": pd.to_numeric(df["OBS_VALUE"], errors="coerce"),
    }).dropna(subset=["ym", "dtf"])
    if out.empty:
        raise RuntimeError("OECD IR3TIB no devolvió registros para Colombia.")
    return out.sort_values("ym").drop_duplicates("ym", keep="last")


def fetch_oecd_inflacion_sin_alimentos(start_ym: str = "2025-05") -> pd.DataFrame:
    # DANE COICOP 01 (Alimentos y bebidas no alcohólicas) official IPC weight = 15.05%
    food_weight = 0.1505
    url = (
        f"https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL/"
        f"COL.M.N.CPI.PA..N.GY?startPeriod={start_ym}&dimensionAtObservation=AllDimensions"
    )
    text = _http_get_text(url, headers={"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"})
    df = pd.read_csv(io.StringIO(text))
    if not {"EXPENDITURE", "TIME_PERIOD", "OBS_VALUE"}.issubset(df.columns):
        raise RuntimeError("Respuesta OECD CPI sin columnas esperadas.")
    sub = df[df["EXPENDITURE"].isin(["_T", "CP01"])].copy()
    sub["OBS_VALUE"] = pd.to_numeric(sub["OBS_VALUE"], errors="coerce")
    piv = sub.pivot_table(index="TIME_PERIOD", columns="EXPENDITURE", values="OBS_VALUE", aggfunc="first")
    if not {"_T", "CP01"}.issubset(piv.columns):
        raise RuntimeError("OECD CPI no contiene series _T y CP01 para Colombia.")
    piv = piv.dropna(subset=["_T", "CP01"]).copy()
    piv["inflacion_sin_alimentos"] = (piv["_T"] - food_weight * piv["CP01"]) / (1.0 - food_weight)
    out = pd.DataFrame({
        "ym": piv.index.astype(str).str.slice(0, 7),
        "inflacion_sin_alimentos": piv["inflacion_sin_alimentos"].to_numpy(dtype=float),
    })
    if out.empty:
        raise RuntimeError("No se pudo calcular inflación sin alimentos desde OECD/DANE.")
    return out.sort_values("ym").drop_duplicates("ym", keep="last")


def _fetch_xm_chunk(metric_id: str, start_date: str, end_date: str) -> list[dict]:
    js = _http_post_json(
        "https://servapibi.xm.com.co/hourly",
        {"MetricId": metric_id, "StartDate": start_date, "EndDate": end_date, "Entity": "Sistema"},
    )
    records = []
    for item in js.get("Items", []):
        date_str = str(item.get("Date", ""))[:10]
        entities = item.get("HourlyEntities") or []
        if not date_str or not entities:
            continue
        values_dict = entities[0].get("Values") or {}
        hours = [
            float(v)
            for k, v in values_dict.items()
            if k.startswith("Hour") and v is not None
        ]
        if not hours:
            continue
        val = (sum(hours) / 1e6) if metric_id == "DemaReal" else (sum(hours) / len(hours))
        records.append({"fecha": date_str, "val": val})
    return records


def fetch_xm_series(metric_id: str, col_name: str, start_date: str, end_date: str) -> pd.DataFrame:
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    chunks = []
    cur = start_ts
    while cur <= end_ts:
        nxt = min(cur + pd.Timedelta(days=29), end_ts)
        chunks.append((cur.strftime("%Y-%m-%d"), nxt.strftime("%Y-%m-%d")))
        cur = nxt + pd.Timedelta(days=1)

    all_records: list[dict] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_fetch_xm_chunk, metric_id, s, e) for s, e in chunks]
        for fut in futures:
            all_records.extend(fut.result())

    df = pd.DataFrame(all_records)
    if df.empty:
        raise RuntimeError(f"XM Sinergox no devolvió registros para {metric_id}.")
    df["fecha"] = pd.to_datetime(df["fecha"])
    df = df.rename(columns={"val": col_name})
    return df.sort_values("fecha").drop_duplicates("fecha", keep="last")


def fetch_colombia_trm(start_date: str = "2025-05-01") -> pd.DataFrame:
    where = urllib.parse.quote(f"vigenciadesde >= '{start_date}'")
    url = (
        f"https://www.datos.gov.co/resource/32sa-8pi3.json"
        f"?$where={where}&$order=vigenciadesde%20ASC&$limit=5000"
    )
    rows = _http_get_json(url)
    records = []
    for row in rows:
        fecha_raw = str(row.get("vigenciadesde", ""))[:10]
        valor_raw = row.get("valor")
        if fecha_raw and valor_raw is not None:
            records.append({"fecha": fecha_raw, "trm": float(valor_raw)})
    df = pd.DataFrame(records)
    if df.empty:
        raise RuntimeError("No se obtuvieron registros de TRM desde datos.gov.co")
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df.sort_values("fecha").drop_duplicates("fecha", keep="last")


def fit_frozen_regime_projectors(
    hist_base: pd.DataFrame, hist_dd: pd.DataFrame, hist_regimes: pd.DataFrame
) -> dict:
    """Fit auxiliary KNN projectors strictly on <= 2025-05-31 to assign ABS/CHG regimes to new dates."""
    merged = hist_base.copy()
    merged["year"] = merged["fecha"].dt.year
    merged = merged.merge(hist_dd[["year", "dd_lag1_dd_score"]], on="year", how="left")
    merged["tipm_change_30"] = merged["tipm"].diff(30)
    merged = merged.merge(hist_regimes[["fecha", "cluster_abs", "cluster_chg"]], on="fecha", how="inner")

    cols = [c for c in REGIME_COLS if c in merged.columns]
    # ABS projector
    imp_abs = SimpleImputer(strategy="median")
    scl_abs = StandardScaler()
    X_abs = scl_abs.fit_transform(imp_abs.fit_transform(merged[cols]))
    knn_abs = KNeighborsClassifier(n_neighbors=15, weights="distance")
    knn_abs.fit(X_abs, merged["cluster_abs"].astype(int).to_numpy())
    abs_hist_acc = float(np.mean(knn_abs.predict(X_abs) == merged["cluster_abs"].astype(int).to_numpy()))

    # CHG projector (diff 21)
    chg_df = pd.DataFrame({f"{c}_chg": pd.to_numeric(merged[c], errors="coerce").diff(21) for c in cols})
    imp_chg = SimpleImputer(strategy="median")
    scl_chg = StandardScaler()
    X_chg = scl_chg.fit_transform(imp_chg.fit_transform(chg_df))
    knn_chg = KNeighborsClassifier(n_neighbors=15, weights="distance")
    knn_chg.fit(X_chg, merged["cluster_chg"].astype(int).to_numpy())
    chg_hist_acc = float(np.mean(knn_chg.predict(X_chg) == merged["cluster_chg"].astype(int).to_numpy()))

    return {
        "cols": cols,
        "abs": (imp_abs, scl_abs, knn_abs, abs_hist_acc),
        "chg": (imp_chg, scl_chg, knn_chg, chg_hist_acc),
    }


def apply_regime_projectors(df_full: pd.DataFrame, projectors: dict, hist_regimes: pd.DataFrame) -> pd.DataFrame:
    out = df_full.copy()
    cols = projectors["cols"]
    imp_abs, scl_abs, knn_abs, _ = projectors["abs"]
    imp_chg, scl_chg, knn_chg, _ = projectors["chg"]

    X_abs = scl_abs.transform(imp_abs.transform(out[cols]))
    pred_abs = knn_abs.predict(X_abs)

    chg_df = pd.DataFrame({f"{c}_chg": pd.to_numeric(out[c], errors="coerce").diff(21) for c in cols})
    X_chg = scl_chg.transform(imp_chg.transform(chg_df))
    pred_chg = knn_chg.predict(X_chg)

    out["cluster_abs"] = pred_abs
    out["cluster_chg"] = pred_chg
    # Preserve exact historical regime labels on dates <= 2025-05-31
    hist_map = hist_regimes.set_index("fecha")[["cluster_abs", "cluster_chg"]]
    mask_hist = out["fecha"].isin(hist_map.index)
    out.loc[mask_hist, "cluster_abs"] = out.loc[mask_hist, "fecha"].map(hist_map["cluster_abs"]).astype(int)
    out.loc[mask_hist, "cluster_chg"] = out.loc[mask_hist, "fecha"].map(hist_map["cluster_chg"]).astype(int)
    return out


def build_monthly_stepped_gold(
    hist_base: pd.DataFrame, future_dates: pd.DatetimeIndex, gc_f_daily: pd.Series
) -> pd.Series:
    """Replicate the monthly-stepped gold convention observed in base_colombia_normalizada.csv.

    In the training dataset, `precio_oro` updates at the last business day of each month to
    that month's average gold price (~World Bank Pink Sheet monthly average).
    """
    last_hist_date = hist_base["fecha"].max()
    last_hist_gold = float(hist_base.loc[hist_base["fecha"] == last_hist_date, "precio_oro"].iloc[0])

    # Daily gc_f forward-filled on calendar days
    daily = gc_f_daily.reindex(future_dates).ffill()
    monthly_means = daily.groupby(daily.index.to_period("M")).mean()

    # For each month after 2025-05, find the last weekday (Mon-Fri) as update trigger
    result = pd.Series(index=future_dates, dtype=float)
    current_val = last_hist_gold
    periods = sorted(future_dates.to_period("M").unique())
    update_dates: dict[pd.Timestamp, float] = {}
    for p in periods:
        month_dates = future_dates[future_dates.to_period("M") == p]
        weekdays = month_dates[month_dates.day_of_week < 5]
        trigger = weekdays[-1] if len(weekdays) else month_dates[-1]
        if p in monthly_means.index and pd.notna(monthly_means.loc[p]):
            update_dates[trigger] = float(monthly_means.loc[p])

    for dt in future_dates:
        if dt in update_dates:
            current_val = update_dates[dt]
        result.loc[dt] = current_val
    return result


def compute_eval_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray) -> dict:
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]
    auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) == 2 else None
    return {
        "n": int(len(y_true)),
        "positive_rate": float(np.mean(y_true)),
        "predicted_positive_rate": float(np.mean(y_pred)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "roc_auc": auc,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def run_fetch_and_evaluate() -> dict:
    bundle, features, _ = historical.load_and_validate_bundle()

    hist_base = pd.read_csv(historical.BASE_PATH, parse_dates=["fecha"]).sort_values("fecha").reset_index(drop=True)
    hist_global = historical.normalize_columns(pd.read_csv(historical.GLOBAL_PATH))
    hist_global["fecha"] = pd.to_datetime(hist_global["fecha"])
    hist_global = hist_global.sort_values("fecha").drop_duplicates("fecha").reset_index(drop=True)
    hist_regimes = pd.read_csv(historical.REGIME_PATH, parse_dates=["fecha"])

    dd = historical.normalize_columns(pd.read_csv(historical.DD_PATH))
    dd["year"] = pd.to_numeric(dd["year"], errors="coerce").astype("Int64")
    dd["dd_lag1_dd_score"] = pd.to_numeric(dd["dd_lag1_dd_score"], errors="coerce")

    cutoff = pd.Timestamp("2025-05-31")

    # 1. Fetch global tickers from Yahoo Finance
    global_parts = []
    fetched_tickers = {}
    for symbol, prefix in GLOBAL_TICKERS:
        df_t = fetch_yahoo_daily(symbol, start_date="2025-05-01")
        df_t = df_t.rename(
            columns={
                c: f"{prefix}_{c}" for c in ("open", "high", "low", "close", "adj_close", "volume")
            }
        )
        global_parts.append(df_t)
        fetched_tickers[symbol] = {
            "rows": int(len(df_t)),
            "start": df_t["fecha"].min().strftime("%Y-%m-%d"),
            "end": df_t["fecha"].max().strftime("%Y-%m-%d"),
        }

    live_global = global_parts[0]
    for part in global_parts[1:]:
        live_global = live_global.merge(part, on="fecha", how="outer")
    live_global = live_global.sort_values("fecha").drop_duplicates("fecha")

    # Determine end date from GC=F (main global gold benchmark)
    max_live_date = live_global["fecha"].max()
    if max_live_date <= cutoff:
        raise RuntimeError(f"No hay fechas nuevas posteriores a {cutoff.date()}.")

    future_calendar = pd.date_range(cutoff + pd.Timedelta(days=1), max_live_date, freq="D")

    # 2. Fetch local Colombia open series
    trm_df = fetch_colombia_trm(start_date="2025-05-01")
    local_live = pd.DataFrame({"fecha": future_calendar})
    local_live = local_live.merge(trm_df, on="fecha", how="left")

    for symbol, col_name in LOCAL_YAHOO_TICKERS.items():
        df_l = fetch_yahoo_daily(symbol, start_date="2025-05-01")[["fecha", "close"]].rename(columns={"close": col_name})
        local_live = local_live.merge(df_l, on="fecha", how="left")
        fetched_tickers[symbol] = {
            "rows": int(len(df_l)),
            "start": df_l["fecha"].min().strftime("%Y-%m-%d"),
            "end": df_l["fecha"].max().strftime("%Y-%m-%d"),
        }

    # Build gc_f_close daily reference and stepped monthly precio_oro
    gc_f_raw = live_global.set_index("fecha")["gc_f_close"].dropna()
    gold_stepped = build_monthly_stepped_gold(hist_base, future_calendar, gc_f_raw)
    local_live["precio_oro"] = local_live["fecha"].map(gold_stepped)

    # Fetch remaining 5 Colombian series from BIS, OECD (DANE CPI & IR3TIB) and XM Sinergox
    extra_live_sources: list[str] = []
    imputed_local_cols: list[str] = []
    max_date_str = max_live_date.strftime("%Y-%m-%d")

    try:
        tipm_df = fetch_bis_tipm(start_date="2025-05-01")
        local_live = local_live.merge(tipm_df, on="fecha", how="left")
        extra_live_sources.append(f"BIS SDMX WS_CBPOL (tipm diaria hasta {tipm_df['fecha'].max().strftime('%Y-%m-%d')})")
    except Exception as exc:
        local_live["tipm"] = np.nan
        imputed_local_cols.append(f"tipm ({exc})")

    local_live["_ym"] = local_live["fecha"].dt.strftime("%Y-%m")
    try:
        dtf_df = fetch_oecd_dtf(start_ym="2025-05")
        local_live = local_live.merge(dtf_df, left_on="_ym", right_on="ym", how="left").drop(columns=["ym"])
        extra_live_sources.append(f"OECD SDMX IR3TIB (DTF mensual hasta {dtf_df['ym'].max()})")
    except Exception as exc:
        local_live["dtf"] = np.nan
        imputed_local_cols.append(f"dtf ({exc})")

    try:
        inf_df = fetch_oecd_inflacion_sin_alimentos(start_ym="2025-05")
        local_live = local_live.merge(inf_df, left_on="_ym", right_on="ym", how="left").drop(columns=["ym"])
        extra_live_sources.append(f"OECD SDMX / DANE IPC sin alimentos (mensual hasta {inf_df['ym'].max()})")
    except Exception as exc:
        local_live["inflacion_sin_alimentos"] = np.nan
        imputed_local_cols.append(f"inflacion_sin_alimentos ({exc})")
    local_live = local_live.drop(columns=["_ym"])

    for metric_id, col_name in (
        ("DemaReal", "demanda_energetica"),
        ("PrecBolsNaci", "precio_bolsa_nacional_energetica"),
    ):
        try:
            xm_df = fetch_xm_series(metric_id, col_name, "2025-06-01", max_date_str)
            local_live = local_live.merge(xm_df, on="fecha", how="left")
            extra_live_sources.append(
                f"XM Sinergox {metric_id} ({col_name} hasta {xm_df['fecha'].max().strftime('%Y-%m-%d')})"
            )
        except Exception as exc:
            local_live[col_name] = np.nan
            imputed_local_cols.append(f"{col_name} ({exc})")

    # Forward-fill daily/monthly Colombian series from last historical observation
    for col in (
        "trm", "precio_brent", "precio_cafe_centusd", "bancolombia_price_usd",
        "tipm", "dtf", "inflacion_sin_alimentos", "demanda_energetica", "precio_bolsa_nacional_energetica",
    ):
        if local_live[col].notna().any():
            last_hist_val = hist_base[col].dropna().iloc[-1]
            s = local_live[col].copy()
            if pd.isna(s.iloc[0]):
                s.iloc[0] = last_hist_val
            local_live[col] = s.ffill()

    # Reorder columns to match hist_base
    local_live = local_live[hist_base.columns]

    # 3. Concatenate historical tail (last 250 days) + live future calendar for clean rolling/lags
    hist_tail_base = hist_base.tail(250).copy()
    combined_base = pd.concat([hist_tail_base, local_live], ignore_index=True)
    combined_base = combined_base.sort_values("fecha").drop_duplicates("fecha").reset_index(drop=True)

    # Dutch disease lags (2025 and 2026 already present in dutch_disease.csv; fallback to latest year if beyond)
    combined_base["year"] = combined_base["fecha"].dt.year
    max_dd_year = int(dd["year"].max())
    dd_map_years = combined_base["year"].clip(upper=max_dd_year)
    combined_base["dd_year_join"] = dd_map_years
    dd_lookup = dd[["year", "dd_lag1_dd_score", "dd_lag1_dd_clasificacion"]].rename(columns={"year": "dd_year_join"})
    combined_base = combined_base.merge(dd_lookup, on="dd_year_join", how="left")
    combined_base = combined_base.drop(columns=["dd_year_join"])

    # Fit frozen regime projectors strictly on full historical data <= 2025-05-31
    projectors = fit_frozen_regime_projectors(hist_base, dd, hist_regimes)

    # Add time & Colombia series features
    frame = historical.add_time_features(combined_base)
    colombia_columns = [
        "demanda_energetica", "trm", "tipm", "precio_brent", "precio_oro",
        "precio_cafe_centusd", "dtf", "bancolombia_price_usd",
        "inflacion_sin_alimentos", "precio_bolsa_nacional_energetica",
        "dd_lag1_dd_score",
    ]
    frame = historical.add_series_features(frame, [c for c in colombia_columns if c in frame.columns])

    frame["tipm_change_30"] = frame["tipm"].diff(30)
    frame["policy_stance"] = np.select(
        [frame["tipm_change_30"] > 0.05, frame["tipm_change_30"] < -0.05],
        ["tightening", "easing"],
        default="neutral",
    )
    for category in ("policy_stance", "dd_lag1_dd_clasificacion"):
        dummies = pd.get_dummies(frame[category].astype(str), prefix=category, dummy_na=False)
        frame = pd.concat([frame, dummies], axis=1)

    # 4. Combine historical global tail + live global data on the combined calendar
    hist_tail_global = hist_global[hist_global["fecha"] >= hist_tail_base["fecha"].min()].copy()
    combined_global = pd.concat([hist_tail_global, live_global], ignore_index=True)
    combined_global = combined_global.sort_values("fecha").drop_duplicates("fecha", keep="last")
    calendar_df = pd.DataFrame({"fecha": combined_base["fecha"].sort_values().unique()})
    combined_global = calendar_df.merge(combined_global, on="fecha", how="left")
    global_cols = [c for c in combined_global.columns if c != "fecha"]
    combined_global[global_cols] = combined_global[global_cols].ffill()
    global_features = historical.add_series_features(combined_global, global_cols)
    generated_global_cols = [c for c in global_features.columns if c != "fecha"]
    frame = frame.merge(global_features[["fecha"] + generated_global_cols], on="fecha", how="left", validate="one_to_one")

    # Apply frozen regime projection
    frame = apply_regime_projectors(frame, projectors, hist_regimes)
    for category in ("cluster_abs", "cluster_chg"):
        dummies = pd.get_dummies(frame[category].astype("Int64").astype(str), prefix=category)
        frame = frame.drop(columns=[c for c in frame.columns if c.startswith(category + "_")], errors="ignore")
        frame = pd.concat([frame, dummies], axis=1)

    frame = historical.sanitize_numeric_frame(frame)

    # Ensure every expected dummy/column exists (fill missing dummy categories with 0)
    missing_dummy_cols = {f: 0 for f in features if f not in frame.columns}
    if missing_dummy_cols:
        frame = pd.concat([frame, pd.DataFrame(missing_dummy_cols, index=frame.index)], axis=1)

    # Keep strictly out-of-sample rows (> 2025-05-31)
    oos = frame[frame["fecha"] > cutoff].copy().reset_index(drop=True)
    for f in features:
        if pd.api.types.is_bool_dtype(oos[f]):
            oos[f] = oos[f].astype("int8")

    # 5. Run frozen bundle inference (no fit!)
    X_oos = bundle["imputer"].transform(oos[features])
    preds = bundle["model"].predict(X_oos)
    probs = bundle["model"].predict_proba(X_oos)[:, 1]

    # Sensitivity check: what if cluster_* features are left NaN (median-imputed) instead of KNN projected?
    oos_nan_reg = oos[features].copy()
    for c in [col for col in features if col.startswith("cluster_")]:
        oos_nan_reg[c] = np.nan
    X_nan_reg = bundle["imputer"].transform(oos_nan_reg)
    preds_nan_reg = bundle["model"].predict(X_nan_reg)
    regime_sensitivity_agreement = float(np.mean(preds == preds_nan_reg))

    # 6. Ground-truth evaluation on dates with t+21 available
    oos["pred_class"] = preds.astype(int)
    oos["prob_up"] = probs.astype(float)
    oos["gc_f_daily"] = oos["gc_f_close"]
    oos["is_trading_day"] = oos["fecha"].isin(gc_f_raw.index)

    # Target A: monthly-stepped precio_oro (training target definition)
    oos["target_stepped_h21"] = (np.log(oos["precio_oro"].shift(-21)) - np.log(oos["precio_oro"]) > 0).astype("float")
    oos.loc[oos["precio_oro"].shift(-21).isna(), "target_stepped_h21"] = np.nan

    # Target B: real daily GC=F at t+21 (true daily gold price, no monthly step)
    oos["target_daily_gcf_h21"] = (np.log(oos["gc_f_daily"].shift(-21)) - np.log(oos["gc_f_daily"]) > 0).astype("float")
    oos.loc[oos["gc_f_daily"].shift(-21).isna(), "target_daily_gcf_h21"] = np.nan

    eval_df = oos.dropna(subset=["target_stepped_h21", "target_daily_gcf_h21"]).copy()
    y_stepped = eval_df["target_stepped_h21"].astype(int).to_numpy()
    y_daily = eval_df["target_daily_gcf_h21"].astype(int).to_numpy()
    p_eval = eval_df["pred_class"].to_numpy()
    prob_eval = eval_df["prob_up"].to_numpy()

    trading_eval = eval_df[eval_df["is_trading_day"]].copy()

    metrics_stepped_all = compute_eval_metrics(y_stepped, p_eval, prob_eval)
    metrics_daily_all = compute_eval_metrics(y_daily, p_eval, prob_eval)
    metrics_daily_trading = compute_eval_metrics(
        trading_eval["target_daily_gcf_h21"].astype(int).to_numpy(),
        trading_eval["pred_class"].to_numpy(),
        trading_eval["prob_up"].to_numpy(),
    )
    mean_thr = float(bundle.get("mean_threshold", 0.3103407486887806))
    p_eval_thr = (prob_eval >= mean_thr).astype(int)
    metrics_stepped_at_mean_thr = compute_eval_metrics(y_stepped, p_eval_thr, prob_eval)
    metrics_daily_at_mean_thr = compute_eval_metrics(y_daily, p_eval_thr, prob_eval)

    # Coverage diagnostics
    missing_before_imp = int(oos[features].isna().sum().sum())
    total_cells = int(len(oos) * len(features))
    available_features = int((oos[features].notna().sum(axis=0) > 0).sum())

    # 7. Export compatible upload CSV (last 120 out-of-sample rows, <= 5 MiB)
    upload_slice = oos.tail(120).copy()
    upload_df = upload_slice[features].copy()
    upload_df["precio_oro"] = upload_slice["gc_f_daily"].round(2).to_numpy()
    upload_path = HERE / "out_of_sample_input.csv"
    upload_df.to_csv(upload_path, index=False)

    # Preview rows for UI table (last 40 evaluated trading days)
    preview_src = trading_eval.tail(40).copy()
    preview_rows = [
        {
            "fecha": row["fecha"].strftime("%Y-%m-%d"),
            "gc_f_close": round(float(row["gc_f_daily"]), 2),
            "precio_oro_mensual": round(float(row["precio_oro"]), 2),
            "trm": round(float(row["trm"]), 2) if pd.notna(row["trm"]) else None,
            "pred_class": int(row["pred_class"]),
            "prob_up": round(float(row["prob_up"]), 4),
            "actual_daily_gcf_h21": int(row["target_daily_gcf_h21"]),
            "actual_stepped_h21": int(row["target_stepped_h21"]),
        }
        for _, row in preview_src.iterrows()
    ]

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "out_of_sample_start": oos["fecha"].min().strftime("%Y-%m-%d"),
        "out_of_sample_end": oos["fecha"].max().strftime("%Y-%m-%d"),
        "total_oos_calendar_rows": int(len(oos)),
        "evaluated_rows_with_h21": int(len(eval_df)),
        "evaluated_trading_days_with_h21": int(len(trading_eval)),
        "upload_sample_rows": int(len(upload_df)),
        "upload_sample_start": upload_slice["fecha"].min().strftime("%Y-%m-%d"),
        "upload_sample_end": upload_slice["fecha"].max().strftime("%Y-%m-%d"),
        "upload_sample_bytes": int(upload_path.stat().st_size),
        "feature_coverage": {
            "total_features": len(features),
            "features_with_live_values": available_features,
            "features_imputed_by_bundle_median": len(features) - available_features,
            "non_null_cell_ratio": round(1.0 - (missing_before_imp / total_cells), 4),
            "live_sources": [
                "Yahoo Finance v8 (15 tickers globales = 1.932 features + BZ=F, KC=F, CIB, GC=F)",
                "Datos Abiertos Colombia Socrata 32sa-8pi3 (TRM diaria)",
                "data/raw/dutch_disease.csv (registros 2025-2026 ya disponibles)",
                "Proyector KNN congelado sobre histórico <= 2025-05-31 para cluster_abs/cluster_chg",
                *extra_live_sources,
            ],
            "imputed_via_bundle_median": imputed_local_cols,
            "regime_projector_hist_fit_acc": {
                "abs": round(projectors["abs"][3], 4),
                "chg": round(projectors["chg"][3], 4),
            },
            "regime_nan_vs_knn_prediction_agreement": round(regime_sensitivity_agreement, 4),
        },
        "metrics": {
            "mean_walkforward_threshold": mean_thr,
            "vs_monthly_stepped_gold_all_days": metrics_stepped_all,
            "vs_monthly_stepped_gold_at_mean_threshold": metrics_stepped_at_mean_thr,
            "vs_daily_gcf_gold_all_days": metrics_daily_all,
            "vs_daily_gcf_gold_at_mean_threshold": metrics_daily_at_mean_thr,
            "vs_daily_gcf_gold_trading_days": metrics_daily_trading,
        },
        "fetched_tickers": fetched_tickers,
        "preview_rows": preview_rows,
    }

    json_path = HERE / "out_of_sample_results.json"
    js_path = HERE / "out_of_sample_results.js"
    json_text = json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False)
    json_path.write_text(json_text + "\n", encoding="utf-8")
    js_path.write_text(f"window.__OUT_OF_SAMPLE_RESULTS__ = {json_text};\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run_fetch_and_evaluate()
    print(json.dumps({k: v for k, v in out.items() if k != "preview_rows"}, indent=2, ensure_ascii=False))
