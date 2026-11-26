"""
SolarCast AI - Data Simulation, Baseline Calculation, and Random Forest Forecaster
Save this file as: modules/forecaster.py
"""

from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

try:
	import streamlit as st
except ModuleNotFoundError: # Allows running outside Streamlit (e.g., CLI or unit tests)
	st = None

STC_IRRADIANCE = 1000.0 # W/m^2 standard test condition

JAMAICA_SITES = {
"Kingston (18.02° N, 76.74° W)": {"lat": 18.02, "lon": -76.74, "seed": 42, "cloud_bias": 0.25},
"Montego Bay (18.47° N, 77.92° W)": {"lat": 18.47, "lon": -77.92, "seed": 104, "cloud_bias": 0.30},
"Mandeville (18.04° N, 77.51° W)": {"lat": 18.04, "lon": -77.51, "seed": 208, "cloud_bias": 0.38},
}


def load_or_generate_weather_data(
site_name: str,
days: int = 30,
csv_path: str | Path | None = None,
) -> pd.DataFrame:
	# Loads an NSRDB CSV if `csv_path` exists (expected columns: timestamp, ghi, cloud_cover, temperature),
	# or generates synthetic hourly Jamaican weather and clear-sky irradiance data.
	if csv_path and Path(csv_path).exists():
		df = pd.read_csv(csv_path)
		df["timestamp"] = pd.to_datetime(df["timestamp"])
		df = df.sort_values("timestamp").reset_index(drop=True)
		if "clear_sky_ghi" not in df.columns:
			hourly_peak = df.groupby(df["timestamp"].dt.hour)["ghi"].transform("max").clip(lower=1.0)
			df["clear_sky_ghi"] = np.where(df["ghi"] > 0, np.maximum(df["ghi"], hourly_peak), 0.0)
		return df

	site_cfg = JAMAICA_SITES.get(site_name, JAMAICA_SITES["Kingston (18.02° N, 76.74° W)"])
	rng = np.random.default_rng(site_cfg["seed"])

	timestamps = pd.date_range("2026-11-01 00:00:00", periods=days * 24, freq="h")
	hours = timestamps.hour.to_numpy()
	day_of_year = timestamps.dayofyear.to_numpy()

	# Daytime clear-sky GHI bell curve (06:00 to 18:00)
	daylight_progress = np.clip((hours - 6.0) / 12.0, 0.0, 1.0)
	solar_curve = np.sin(np.pi * daylight_progress)
	solar_curve[(hours < 6) | (hours > 18)] = 0.0
	seasonal_factor = 1.0 + 0.04 * np.cos(2.0 * np.pi * (day_of_year - 172) / 365.0)
	clear_sky_ghi = 980.0 * seasonal_factor * (solar_curve ** 1.15)

	# Autocorrelated cloud cover (%) with afternoon convective buildup (12:00-16:00)
	cloud_cover = np.zeros(len(timestamps))
	cloud_state = site_cfg["cloud_bias"] * 100.0
	for i, h in enumerate(hours):
		afternoon_lift = 12.0 if 12 <= h <= 16 else 0.0
		noise = rng.normal(0.0, 11.0)
		target_cloud = site_cfg["cloud_bias"] * 100.0 + afternoon_lift
		cloud_state = 0.78 * cloud_state + 0.22 * target_cloud + noise
		cloud_cover[i] = np.clip(cloud_state, 0.0, 100.0)

	# Ambient temperature (°C)
	temp_profile = 24.5 + 7.5 * np.sin(np.pi * np.clip((hours - 7.0) / 14.0, 0.0, 1.0))
	temp_profile[(hours < 7) | (hours > 21)] = 24.5
	temperature = temp_profile - 0.025 * cloud_cover + rng.normal(0.0, 0.5, size=len(timestamps))

	# Cloud attenuation on GHI
	cloud_frac = cloud_cover / 100.0
	transmittance = np.clip(
		1.0 - 0.78 * (cloud_frac ** 1.25) + rng.normal(0.0, 0.025, size=len(timestamps)),
		0.08,
		1.0,
	)
	ghi = np.where(clear_sky_ghi > 0, clear_sky_ghi * transmittance, 0.0)

	return pd.DataFrame(
		{
			"timestamp": timestamps,
			"clear_sky_ghi": np.round(clear_sky_ghi, 2),
			"ghi": np.round(ghi, 2),
			"cloud_cover": np.round(cloud_cover, 1),
			"temperature": np.round(temperature, 1),
		}
	)


def simulate_pv_series(
weather_df: pd.DataFrame,
panel_watts: float,
performance_ratio: float = 0.80,
) -> pd.DataFrame:
	"""
	Computes:
	- clear_sky_kw: max theoretical output under zero clouds
	- baseline_kw: simple irradiance-only formula (Wattage * GHI/1000 * PR)
	- simulated_actual_kw: physics-simulated output including cell-temperature derating
	"""
	df = weather_df.copy()
	array_kw = panel_watts / 1000.0

	df["clear_sky_kw"] = array_kw * (df["clear_sky_ghi"] / STC_IRRADIANCE) * performance_ratio
	df["baseline_kw"] = array_kw * (df["ghi"] / STC_IRRADIANCE) * performance_ratio

	# Cell temperature rises above ambient under irradiance; ~0.4% loss per °C above 25°C
	cell_temp_c = df["temperature"] + (df["ghi"] / 800.0) * 22.0
	temp_derating = np.clip(1.0 - 0.004 * np.maximum(0.0, cell_temp_c - 25.0), 0.82, 1.02)

	df["simulated_actual_kw"] = np.where(
		df["ghi"] > 0,
		array_kw * (df["ghi"] / STC_IRRADIANCE) * performance_ratio * temp_derating,
		0.0,
	)
	return df


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer cyclical time features plus lagged and rolling weather signals."""
    features = pd.DataFrame(index=df.index)
    hours = df["timestamp"].dt.hour
    day_of_year = df["timestamp"].dt.dayofyear

    features["hour_sin"] = np.sin(2.0 * np.pi * hours / 24.0)
    features["hour_cos"] = np.cos(2.0 * np.pi * hours / 24.0)
    features["doy_sin"] = np.sin(2.0 * np.pi * day_of_year / 365.0)
    features["doy_cos"] = np.cos(2.0 * np.pi * day_of_year / 365.0)

    features["ghi"] = df["ghi"]
    features["clear_sky_ghi"] = df["clear_sky_ghi"]
    features["cloud_cover"] = df["cloud_cover"]
    features["temperature"] = df["temperature"]

    features["ghi_lag_1h"] = df["ghi"].shift(1).bfill()
    features["cloud_lag_1h"] = df["cloud_cover"].shift(1).bfill()
    features["cloud_lag_2h"] = df["cloud_cover"].shift(2).bfill()
    features["ghi_roll_3h"] = df["ghi"].rolling(3, min_periods=1).mean()
    features["cloud_roll_3h"] = df["cloud_cover"].rolling(3, min_periods=1).mean()

    return features


def _cache_resource_if_available(func):
    if st is not None:
        return st.cache_resource(show_spinner=False)(func)
    return func


@_cache_resource_if_available
def train_and_evaluate_forest(
    site_name: str,
    panel_watts: float = 50_000.0,
    performance_ratio: float = 0.80,
    n_estimators: int = 150,
    days: int = 30,
    csv_path: str | Path | None = None,
    random_state: int = 42,
):
    """
    Train a RandomForestRegressor using a chronological 80/20 split (snapped to full days)
    and evaluate MAE in both kW (hourly) and kWh/day (daily energy) against the baseline.
    """
    weather_df = load_or_generate_weather_data(site_name=site_name, days=days, csv_path=csv_path)
    sim_df = simulate_pv_series(weather_df, panel_watts=panel_watts, performance_ratio=performance_ratio)

    X = build_features(sim_df)
    y = sim_df["simulated_actual_kw"].to_numpy()

    split_idx = (int(len(sim_df) * 0.80) // 24) * 24
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train = y[:split_idx]

    model = RandomForestRegressor(
        n_estimators=n_estimators,
        max_depth=12,
        min_samples_leaf=2,
        random_state=random_state,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    preds = np.clip(model.predict(X_test), 0.0, None)
    preds = np.where(X_test["clear_sky_ghi"].to_numpy() == 0, 0.0, preds)

    test_df = sim_df.iloc[split_idx:].copy().reset_index(drop=True)
    test_df["rf_forecast_kw"] = preds
    test_df["date"] = test_df["timestamp"].dt.date

    baseline_hourly_mae = mean_absolute_error(test_df["simulated_actual_kw"], test_df["baseline_kw"])
    rf_hourly_mae = mean_absolute_error(test_df["simulated_actual_kw"], test_df["rf_forecast_kw"])

    daily_df = test_df.groupby("date")[["simulated_actual_kw", "baseline_kw", "rf_forecast_kw"]].sum()
    baseline_daily_mae = mean_absolute_error(daily_df["simulated_actual_kw"], daily_df["baseline_kw"])
    rf_daily_mae = mean_absolute_error(daily_df["simulated_actual_kw"], daily_df["rf_forecast_kw"])

    importances = pd.Series(model.feature_importances_, index=X.columns).sort_values(ascending=False)

    metrics = {
        "baseline_hourly_mae": float(baseline_hourly_mae),
        "rf_hourly_mae": float(rf_hourly_mae),
        "baseline_daily_mae_kwh": float(baseline_daily_mae),
        "rf_daily_mae_kwh": float(rf_daily_mae),
        "train_days": int(split_idx // 24),
        "test_days": int((len(sim_df) - split_idx) // 24),
    }

    return model, test_df, metrics, importances


def save_model(model: RandomForestRegressor, output_path: str | Path = "models/rf_solar_model.joblib") -> Path:
    """Save a trained Random Forest model to disk."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return path


def load_model(model_path: str | Path = "models/rf_solar_model.joblib") -> RandomForestRegressor:
    """Load a saved Random Forest model from disk."""
    return joblib.load(model_path)


if __name__ == "__main__":
    raw_fn = getattr(train_and_evaluate_forest, "__wrapped__", train_and_evaluate_forest)
    rf_model, eval_df, eval_metrics, feat_imp = raw_fn("Kingston (18.02° N, 76.74° W)")
    saved_file = save_model(rf_model)
    print("Saved model to:", saved_file)
    print("Metrics:", eval_metrics)
    print("Top features:\n", feat_imp.head(5))