#!/usr/bin/env python3
"""
ClimateLens ML Forecasting Pipeline.
Trains and evaluates chronological, leakage-free time-series & ML models for:
  1. Global Temperature Anomaly (NASA GISTEMP v4, ref 1951-1980, degC)
  2. Global Annual CO2 Emissions (OWID / Global Carbon Project, MtCO2)
  3. Global Renewable Electricity Share (OWID / Ember, % of electricity)

Compares baseline, statistical (ARIMA, Holt Exponential Smoothing), and ML
(XGBoost, Gradient Boosting, Ridge) models using chronological train/test
splits + expanding-window time-series CV. Exports predictions with 95%
intervals and 2030/2040/2050 scenario projections.

IMPORTANT: Long-range statistical extrapolations are labeled as illustrative
projections, NOT authoritative physical climate-model (CMIP6) predictions.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from xgboost import XGBRegressor

warnings.filterwarnings("ignore")
SEED = 42
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
FORE = ROOT / "data" / "forecasts"
MODELS = ROOT / "models"
for d in (FORE, MODELS):
    d.mkdir(parents=True, exist_ok=True)


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mask = np.abs(y_true) > 0.15  # avoid division blow-up near 0 degC anomaly
    mape = float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100) if mask.any() else float("nan")
    return {"MAE": round(mae, 4), "RMSE": round(rmse, 4), "MAPE_pct": round(mape, 2) if not np.isnan(mape) else None}


def make_lag_features(y: np.ndarray, n_lags: int = 5) -> tuple[np.ndarray, np.ndarray]:
    X, target = [], []
    for i in range(n_lags, len(y)):
        X.append(list(y[i - n_lags:i]) + [i])
        target.append(y[i])
    return np.asarray(X, dtype=float), np.asarray(target, dtype=float)


def recursive_forecast(model, history: np.ndarray, steps: int, n_lags: int = 5) -> np.ndarray:
    buf = list(history.astype(float))
    preds = []
    start_idx = len(history)
    for s in range(steps):
        feat = np.asarray([buf[-n_lags:] + [start_idx + s]], dtype=float)
        p = float(model.predict(feat)[0])
        preds.append(p)
        buf.append(p)
    return np.asarray(preds)


def expanding_cv_linear(y: np.ndarray, n_splits: int = 4, horizon: int = 5) -> float:
    errs = []
    n = len(y)
    for i in range(n_splits):
        end = n - (n_splits - i) * horizon
        if end < 15:
            continue
        x_tr = np.arange(end).reshape(-1, 1)
        x_te = np.arange(end, end + horizon).reshape(-1, 1)
        coef = np.polyfit(x_tr.ravel(), y[:end], 1)
        p = np.polyval(coef, x_te.ravel())
        errs.append(float(np.sqrt(mean_squared_error(y[end:end + horizon], p))))
    return round(float(np.mean(errs)), 4) if errs else float("nan")


def run_series_benchmark(
    domain: str,
    units: str,
    years: np.ndarray,
    values: np.ndarray,
    test_size: int,
    forecast_end_year: int,
    clip_bounds: tuple[float | None, float | None],
    use_xgb: bool,
    dsk_ml: int,
    glb_k: int,
) -> tuple[list[dict], list[dict]]:
    n = len(values)
    tr_n = n - test_size
    y_tr, y_te = values[:tr_n], values[tr_n:]
    yrs_tr, yrs_te = years[:tr_n], years[tr_n:]
    last_yr = int(years[-1])
    h_future = max(0, forecast_end_year - last_yr)
    yrs_fut = np.arange(last_yr + 1, forecast_end_year + 1)

    eval_rows: list[dict] = []
    preds_test: dict[str, np.ndarray] = {}
    preds_fut: dict[str, np.ndarray] = {}
    intervals_fut: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    resid_std_map: dict[str, float] = {}

    def clip_arr(a: np.ndarray) -> np.ndarray:
        lo, hi = clip_bounds
        if lo is not None: a = np.maximum(a, lo)
        if hi is not None: a = np.minimum(a, hi)
        return a

    # 1. Linear Trend Baseline
    t_tr, t_te = np.arange(tr_n), np.arange(tr_n, n)
    t_all, t_fut = np.arange(n), np.arange(n, n + h_future)
    c_tr = np.polyfit(t_tr, y_tr, 1)
    p_te = clip_arr(np.polyval(c_tr, t_te))
    c_all = np.polyfit(t_all, values, 1)
    p_fut = clip_arr(np.polyval(c_all, t_fut))
    rstd = float(np.std(y_te - p_te))
    preds_test["Linear Trend (Baseline)"] = p_te
    preds_fut["Linear Trend (Baseline)"] = p_fut
    resid_std_map["Linear Trend (Baseline)"] = rstd
    band = 1.96 * rstd * np.sqrt(1 + np.arange(1, h_future + 1) * 0.12)
    intervals_fut["Linear Trend (Baseline)"] = (clip_arr(p_fut - band), clip_arr(p_fut + band))
    eval_rows.append({"Domain": domain, "ModelName": "Linear Trend (Baseline)", "Units": units,
                      "TrainPeriod": f"{yrs_tr[0]}-{yrs_tr[-1]}", "TestPeriod": f"{yrs_te[0]}-{yrs_te[-1]}",
                      "CV_RMSE_LinearRef": expanding_cv_linear(values), **metrics(y_te, p_te)})

    # 2. Holt Exponential Smoothing
    try:
        hw_tr = ExponentialSmoothing(y_tr, trend="add", damped_trend=True).fit(optimized=True)
        p_te = clip_arr(hw_tr.forecast(test_size))
        hw_all = ExponentialSmoothing(values, trend="add", damped_trend=True).fit(optimized=True)
        p_fut = clip_arr(hw_all.forecast(h_future))
        rstd = float(np.std(y_te - p_te))
        preds_test["Holt Exponential Smoothing"] = p_te
        preds_fut["Holt Exponential Smoothing"] = p_fut
        resid_std_map["Holt Exponential Smoothing"] = rstd
        band = 1.96 * rstd * np.sqrt(1 + np.arange(1, h_future + 1) * 0.18)
        intervals_fut["Holt Exponential Smoothing"] = (clip_arr(p_fut - band), clip_arr(p_fut + band))
        eval_rows.append({"Domain": domain, "ModelName": "Holt Exponential Smoothing", "Units": units,
                          "TrainPeriod": f"{yrs_tr[0]}-{yrs_tr[-1]}", "TestPeriod": f"{yrs_te[0]}-{yrs_te[-1]}",
                          "CV_RMSE_LinearRef": None, **metrics(y_te, p_te)})
    except Exception as e:
        print(f"  Holt failed for {domain}: {e}")

    # 3. ARIMA(1,1,1)
    try:
        ar_tr = ARIMA(y_tr, order=(1, 1, 1)).fit()
        p_te = clip_arr(ar_tr.forecast(steps=test_size))
        ar_all = ARIMA(values, order=(1, 1, 1)).fit()
        fc = ar_all.get_forecast(steps=h_future)
        p_fut = clip_arr(fc.predicted_mean)
        ci = fc.conf_int(alpha=0.05)
        preds_test["ARIMA(1,1,1)"] = p_te
        preds_fut["ARIMA(1,1,1)"] = p_fut
        resid_std_map["ARIMA(1,1,1)"] = float(np.std(y_te - p_te))
        intervals_fut["ARIMA(1,1,1)"] = (clip_arr(ci[:, 0]), clip_arr(ci[:, 1]))
        eval_rows.append({"Domain": domain, "ModelName": "ARIMA(1,1,1)", "Units": units,
                          "TrainPeriod": f"{yrs_tr[0]}-{yrs_tr[-1]}", "TestPeriod": f"{yrs_te[0]}-{yrs_te[-1]}",
                          "CV_RMSE_LinearRef": None, **metrics(y_te, p_te)})
    except Exception as e:
        print(f"  ARIMA failed for {domain}: {e}")

    # 4. ML Model (XGBoost or Ridge/GBR with lag features)
    n_lags = min(5, max(2, tr_n // 6))
    X_tr, tgt_tr = make_lag_features(y_tr, n_lags=n_lags)
    X_all, tgt_all = make_lag_features(values, n_lags=n_lags)
    if use_xgb:
        ml_name = "XGBoost (Lagged)"
        ml_tr = XGBRegressor(n_estimators=120, max_depth=3, learning_rate=0.06, random_state=SEED, verbosity=0)
        ml_all = XGBRegressor(n_estimators=120, max_depth=3, learning_rate=0.06, random_state=SEED, verbosity=0)
    else:
        ml_name = "Ridge Regression (Lagged)"
        ml_tr = Ridge(alpha=1.0)
        ml_all = Ridge(alpha=1.0)
    ml_tr.fit(X_tr, tgt_tr)
    p_te = clip_arr(recursive_forecast(ml_tr, y_tr, test_size, n_lags=n_lags))
    ml_all.fit(X_all, tgt_all)
    p_fut = clip_arr(recursive_forecast(ml_all, values, h_future, n_lags=n_lags))
    rstd = float(np.std(y_te - p_te))
    preds_test[ml_name] = p_te
    preds_fut[ml_name] = p_fut
    resid_std_map[ml_name] = rstd
    band = 1.96 * rstd * np.sqrt(1 + np.arange(1, h_future + 1) * 0.20)
    intervals_fut[ml_name] = (clip_arr(p_fut - band), clip_arr(p_fut + band))
    joblib.dump(ml_all, MODELS / f"{domain.lower().replace(' ', '_')}_{'xgb' if use_xgb else 'ridge'}.joblib")
    eval_rows.append({"Domain": domain, "ModelName": ml_name, "Units": units,
                      "TrainPeriod": f"{yrs_tr[0]}-{yrs_tr[-1]}", "TestPeriod": f"{yrs_te[0]}-{yrs_te[-1]}",
                      "CV_RMSE_LinearRef": None, **metrics(y_te, p_te)})

    # Select best model by test RMSE for scenario projections
    best_row = min(eval_rows, key=lambda r: r["RMSE"])
    best_model = best_row["ModelName"]
    best_row["IsBestModel"] = True
    for r in eval_rows:
        r.setdefault("IsBestModel", False)

    # Emit tidy FactClimateForecast rows
    fact_rows: list[dict] = []
    # Historical actuals (since 1990 for clean chart zoom)
    for yr, val in zip(years, values):
        if yr >= 1980:
            fact_rows.append({
                "Domain": domain, "CountryKey": glb_k, "DateKey": int(yr) * 10000 + 101,
                "Year": int(yr), "ModelName": "Observed Actual", "ScenarioCode": "HISTORICAL",
                "RecordType": "Historical", "HorizonLabel": "Historical",
                "ActualValue": round(float(val), 4), "PredictedValue": None,
                "Lower95": None, "Upper95": None, "Units": units,
                "IsBestModel": False, "DataSourceKey": dsk_ml,
            })

    # Validation period predictions for every model
    for mname, p_arr in preds_test.items():
        rm = next(r for r in eval_rows if r["ModelName"] == mname)
        for yr, act, pred in zip(yrs_te, y_te, p_arr):
            fact_rows.append({
                "Domain": domain, "CountryKey": glb_k, "DateKey": int(yr) * 10000 + 101,
                "Year": int(yr), "ModelName": mname, "ScenarioCode": "VALIDATION",
                "RecordType": "Validation", "HorizonLabel": "Test Split",
                "ActualValue": round(float(act), 4), "PredictedValue": round(float(pred), 4),
                "Lower95": None, "Upper95": None, "Units": units,
                "IsBestModel": (mname == best_model), "DataSourceKey": dsk_ml,
            })

    # Future forecasts (2025/2026 -> 2050) for ALL models (BASELINE) + scenarios for best model
    for mname, p_arr in preds_fut.items():
        lo_arr, hi_arr = intervals_fut[mname]
        for yr, pred, lo, hi in zip(yrs_fut, p_arr, lo_arr, hi_arr):
            hl = str(int(yr)) if int(yr) in (2030, 2040, 2050) else "Projection"
            fact_rows.append({
                "Domain": domain, "CountryKey": glb_k, "DateKey": int(yr) * 10000 + 101,
                "Year": int(yr), "ModelName": mname, "ScenarioCode": "BASELINE",
                "RecordType": "Forecast (Illustrative)", "HorizonLabel": hl,
                "ActualValue": None, "PredictedValue": round(float(pred), 4),
                "Lower95": round(float(lo), 4), "Upper95": round(float(hi), 4), "Units": units,
                "IsBestModel": (mname == best_model), "DataSourceKey": dsk_ml,
            })

    # Illustrative scenario adjustments on the best model (clearly separated from physical models!)
    base_fut = preds_fut[best_model]
    base_lo, base_hi = intervals_fut[best_model]
    frac = np.linspace(0.0, 1.0, len(yrs_fut))
    if domain == "Global CO2 Emissions":
        scen_factors = {"MODERATE": -0.15, "ACCELERATED": -0.35, "AGGRESSIVE": -0.55}
        for sc, chg in scen_factors.items():
            adj = clip_arr(base_fut * (1.0 + chg * frac))
            for yr, pred in zip(yrs_fut, adj):
                fact_rows.append({
                    "Domain": domain, "CountryKey": glb_k, "DateKey": int(yr) * 10000 + 101,
                    "Year": int(yr), "ModelName": best_model, "ScenarioCode": sc,
                    "RecordType": "Scenario Projection", "HorizonLabel": str(int(yr)) if int(yr) in (2030, 2040, 2050) else "Scenario",
                    "ActualValue": None, "PredictedValue": round(float(pred), 4),
                    "Lower95": None, "Upper95": None, "Units": units,
                    "IsBestModel": True, "DataSourceKey": dsk_ml,
                })
    elif domain == "Renewable Electricity Share":
        scen_add = {"MODERATE": 10.0, "ACCELERATED": 22.0, "AGGRESSIVE": 35.0}
        for sc, pts in scen_add.items():
            adj = clip_arr(base_fut + pts * frac)
            for yr, pred in zip(yrs_fut, adj):
                fact_rows.append({
                    "Domain": domain, "CountryKey": glb_k, "DateKey": int(yr) * 10000 + 101,
                    "Year": int(yr), "ModelName": best_model, "ScenarioCode": sc,
                    "RecordType": "Scenario Projection", "HorizonLabel": str(int(yr)) if int(yr) in (2030, 2040, 2050) else "Scenario",
                    "ActualValue": None, "PredictedValue": round(float(pred), 4),
                    "Lower95": None, "Upper95": None, "Units": units,
                    "IsBestModel": True, "DataSourceKey": dsk_ml,
                })
    elif domain == "Global Temperature Anomaly":
        # Illustrative stylized damping bands ONLY (not physical climate-model response)
        scen_delta = {"MODERATE": -0.15, "ACCELERATED": -0.30, "AGGRESSIVE": -0.45}
        for sc, dlt in scen_delta.items():
            adj = base_fut + dlt * frac
            for yr, pred in zip(yrs_fut, adj):
                fact_rows.append({
                    "Domain": domain, "CountryKey": glb_k, "DateKey": int(yr) * 10000 + 101,
                    "Year": int(yr), "ModelName": best_model, "ScenarioCode": sc,
                    "RecordType": "Scenario Projection", "HorizonLabel": str(int(yr)) if int(yr) in (2030, 2040, 2050) else "Scenario",
                    "ActualValue": None, "PredictedValue": round(float(pred), 4),
                    "Lower95": None, "Upper95": None, "Units": units,
                    "IsBestModel": True, "DataSourceKey": dsk_ml,
                })

    return eval_rows, fact_rows


def main() -> int:
    dc = pd.read_csv(PROC / "DimCountry.csv")
    glb_k = int(dc[dc["ISO3"] == "GLB"]["CountryKey"].iloc[0])
    dds = pd.read_csv(PROC / "DimDataSource.csv")
    dsk_ml = int(dds[dds["SourceId"] == "climatelens_ml_forecast"]["DataSourceKey"].iloc[0])

    all_eval: list[dict] = []
    all_fact: list[dict] = []

    # 1. Global Temperature Anomaly (NASA GISTEMP v4 annual average)
    ft = pd.read_csv(PROC / "FactTemperature.csv")
    t_ann = ft[(ft["CountryKey"] == glb_k) & (ft["Granularity"] == "Monthly")].groupby("Year")["AnomalyC"].mean().reset_index()
    t_ann = t_ann[t_ann["Year"] <= 2025].sort_values("Year")
    ev, fr = run_series_benchmark(
        "Global Temperature Anomaly", "degC (ref 1951-1980)",
        t_ann["Year"].to_numpy(), t_ann["AnomalyC"].to_numpy(),
        test_size=15, forecast_end_year=2050, clip_bounds=(-2.0, 5.0),
        use_xgb=False, dsk_ml=dsk_ml, glb_k=glb_k,
    )
    all_eval.extend(ev); all_fact.extend(fr)
    print("Temp models:", [(r["ModelName"], r["RMSE"], r["IsBestModel"]) for r in ev])

    # 2. Global CO2 Emissions (OWID MtCO2, 1950-latest)
    fe = pd.read_csv(PROC / "FactEmissions.csv")
    c_ann = fe[(fe["CountryKey"] == glb_k) & fe["CO2_Mt"].notna() & (fe["Year"] >= 1950)].sort_values("Year")
    ev, fr = run_series_benchmark(
        "Global CO2 Emissions", "MtCO2",
        c_ann["Year"].to_numpy(), c_ann["CO2_Mt"].to_numpy(),
        test_size=10, forecast_end_year=2050, clip_bounds=(0.0, 80000.0),
        use_xgb=True, dsk_ml=dsk_ml, glb_k=glb_k,
    )
    all_eval.extend(ev); all_fact.extend(fr)
    print("CO2 models:", [(r["ModelName"], r["RMSE"], r["IsBestModel"]) for r in ev])

    # 3. Global Renewable Electricity Share (OWID %, 1985-latest)
    fes = pd.read_csv(PROC / "FactEnergySummary.csv")
    r_ann = fes[(fes["CountryKey"] == glb_k) & fes["RenewableShareElecPct"].notna()].sort_values("Year")
    ev, fr = run_series_benchmark(
        "Renewable Electricity Share", "% of electricity",
        r_ann["Year"].to_numpy(), r_ann["RenewableShareElecPct"].to_numpy(),
        test_size=6, forecast_end_year=2050, clip_bounds=(0.0, 100.0),
        use_xgb=False, dsk_ml=dsk_ml, glb_k=glb_k,
    )
    all_eval.extend(ev); all_fact.extend(fr)
    print("Renewables models:", [(r["ModelName"], r["RMSE"], r["IsBestModel"]) for r in ev])

    eval_df = pd.DataFrame(all_eval)
    fact_df = pd.DataFrame(all_fact)

    eval_df.to_csv(FORE / "model_evaluation.csv", index=False)
    (FORE / "model_evaluation.json").write_text(json.dumps({
        "seed": SEED,
        "note": "Prophet unavailable on Python 3.14; compared Linear Trend, Holt Exponential Smoothing, ARIMA(1,1,1), Ridge, and XGBoost.",
        "disclaimer": "Long-range statistical extrapolations are illustrative projections, NOT authoritative physical climate-model (CMIP6) predictions.",
        "results": all_eval,
    }, indent=2), encoding="utf-8")
    fact_df.to_csv(FORE / "FactClimateForecast.csv", index=False)
    fact_df.to_csv(PROC / "FactClimateForecast.csv", index=False)

    print(f"\nSaved FactClimateForecast: {len(fact_df):,} rows | model_evaluation: {len(eval_df)} model runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
