"""
solar_forecasting.py

Next-day solar forecast using a Random Forest (scikit-learn).

The model does NOT predict watts directly. It predicts the clearness index (kt):

    kt = measured GHI / clearsky GHI

Clearsky GHI is known for any day in advance, so the Random Forest only has to
learn how much cloud will reduce it. The forecast GHI is then:

    forecast GHI = predicted kt x clearsky GHI

and the forecast GHI goes through the same pvlib PVWatts simulation used in
solar_simulations.py to give watts and kWh.

NO DATA LEAKAGE
    To forecast a day, the model only uses values that would be known the evening before:
        * the hour, the day of the year and that day's clearsky GHI (clearsky GHI comes
          from the sun's position, so it is known in advance)
        * the Open-Meteo day-ahead forecast for that hour: the forecast clearness index
          (forecast GHI / clearsky GHI) and the forecast temperature
        * yesterday's clearness index at the same hour
        * yesterday's average clearness index
        * yesterday's average temperature
    The forecast day's own measured GHI and temperature are never used as inputs.

BASELINES (no AI)
    1. Clear sky only:        forecast GHI = clearsky GHI
    2. Yesterday's clearness: forecast GHI = yesterday's kt at this hour x clearsky GHI
    3. Open-Meteo forecast:   forecast GHI = the Open-Meteo day-ahead GHI, used as it comes

ASSUMPTIONS
    * Hourly data (one record per hour), the same as the rest of the app.
    * Only hours with clearsky GHI above MIN_CLEARSKY_GHI are forecast. Below that the
      sun is at the horizon and the kt ratio is unstable.
    * The model is trained on ALL the days in the training file. The test days come from a
      SEPARATE test file, so the two files should not cover the same dates (the dashboard
      warns when they do).
    * The first day of every file is skipped, because it has no yesterday to learn from.
    * The "Forecasted" columns are Open-Meteo day-ahead forecasts (issued the day before),
      so the test days use real forecasts, not measured weather.
    * The GHI the model is scored against is NSRDB satellite-derived GHI, not a ground
      sensor, and the Open-Meteo point is a few km from the NSRDB point. Say this when
      presenting.

Requires: pip install scikit-learn   (joblib is installed with it)
"""

import io
import json
import math
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestRegressor

import modules.solar_simulations as ss

# ---- Constants ---------------------------------------------------------------
MIN_CLEARSKY_GHI = 50.0        # W/m2, hours below this are skipped (sunrise, sunset, night)
MAX_CLEARNESS_INDEX = 1.2      # kt can pass 1 a little when clouds reflect extra light
MIN_DAYS_NEEDED = 30           # fewer days than this is not enough to train on
EXPECTED_FEATURES = 9          # number of inputs build_examples() gives the model

# Folders searched for .joblib models. New models are always saved to the first one.
PROJECT_DIR = Path(__file__).resolve().parent.parent
MODEL_DIRS = [
    PROJECT_DIR / "models",
    PROJECT_DIR / "model",
    PROJECT_DIR / "modules" / "models",
    PROJECT_DIR / "modules" / "model",
    Path.cwd() / "models",
    Path.cwd() / "model",
]


# ---- Helpers -----------------------------------------------------------------
def calculate_clearness_index(ghi, clearsky_ghi):
    """kt = GHI / clearsky GHI, or None when the sun is too low for the ratio to mean anything."""
    if clearsky_ghi <= MIN_CLEARSKY_GHI:
        return None

    kt = ghi / clearsky_ghi
    return max(0.0, min(kt, MAX_CLEARNESS_INDEX))


def calculate_mae(actual, predicted):
    """MAE = (sum of |actual - predicted|) / number of predictions"""
    total_error = 0.0
    for actual_value, predicted_value in zip(actual, predicted):
        total_error += abs(actual_value - predicted_value)

    return total_error / len(actual)


def prepare_records(complete_weather_data):
    """
    complete_weather_data = weather_data["Complete Weather Data"] from parse_weather_data()

    Returns the records in time order, each with a Time, a Date and its clearness index.
    """
    records = []

    for record in complete_weather_data:
        time = datetime(record["Year"], record["Month"], record["Day"],
                        record["Hour"], record["Minute"])

        records.append({
            "Time": time,
            "Date": time.date(),
            "Hour": record["Hour"],
            "GHI": record["GHI"],
            "Clearsky GHI": record["Clearsky GHI"],
            "Temperature": record["Temperature"],
            "Forecasted GHI": record["Forecasted GHI"],
            "Forecasted Temperature": record["Forecasted Temperature"],
            "Clearness Index": calculate_clearness_index(record["GHI"], record["Clearsky GHI"]),
        })

    records.sort(key=lambda record: record["Time"])
    return records


def summarise_days(records):
    """
    Returns a dict: date -> {
        kt_by_hour        dict of hour -> clearness index for that day
        mean_kt           average clearness index of the day (None if no daylight hours)
        mean_temperature  average temperature of the day
    }
    """
    daily = {}

    for record in records:
        if record["Date"] not in daily:
            daily[record["Date"]] = {"kt_by_hour": {}, "kt_values": [], "temperatures": []}

        day = daily[record["Date"]]
        day["temperatures"].append(record["Temperature"])

        if record["Clearness Index"] is not None:
            day["kt_by_hour"][record["Hour"]] = record["Clearness Index"]
            day["kt_values"].append(record["Clearness Index"])

    for day in daily.values():
        if day["kt_values"]:
            day["mean_kt"] = sum(day["kt_values"]) / len(day["kt_values"])
        else:
            day["mean_kt"] = None
        day["mean_temperature"] = sum(day["temperatures"]) / len(day["temperatures"])

    return daily


def build_examples(records, daily):
    """
    One example per daylight hour. Each example holds the model inputs (Features),
    the answer the model must learn (Clearness Index) and the values needed to score it.

    Features, in order:
        hour, day of year (sin), day of year (cos), clearsky GHI,
        forecast kt (Open-Meteo forecast GHI / clearsky GHI), forecast temperature,
        yesterday's kt at this hour, yesterday's mean kt, yesterday's mean temperature
    """
    examples = []

    for record in records:
        kt = record["Clearness Index"]
        if kt is None:
            continue

        # Needs yesterday's data, so the first day in the file is skipped
        yesterday = daily.get(record["Date"] - timedelta(days=1))
        if yesterday is None or yesterday["mean_kt"] is None:
            continue

        yesterday_kt_same_hour = yesterday["kt_by_hour"].get(record["Hour"])
        if yesterday_kt_same_hour is None:
            continue

        # The Open-Meteo day-ahead forecast for this hour, as a clearness index
        forecast_kt = calculate_clearness_index(record["Forecasted GHI"], record["Clearsky GHI"])

        # Sin and cos let the model see that day 365 is next to day 1
        day_of_year = record["Date"].timetuple().tm_yday
        year_angle = 2 * math.pi * day_of_year / 365.25

        examples.append({
            "Time": record["Time"],
            "Date": record["Date"],
            "Features": [
                record["Hour"],
                math.sin(year_angle),
                math.cos(year_angle),
                record["Clearsky GHI"],
                forecast_kt,
                record["Forecasted Temperature"],
                yesterday_kt_same_hour,
                yesterday["mean_kt"],
                yesterday["mean_temperature"],
            ],
            "Clearness Index": kt,
            "GHI": record["GHI"],
            "Clearsky GHI": record["Clearsky GHI"],
            "Forecast GHI": record["Forecasted GHI"],
            "Persistence GHI": yesterday_kt_same_hour * record["Clearsky GHI"],
        })

    return examples


def export_model(model):
    """Returns the trained model as bytes (a joblib file) for st.download_button."""
    buffer = io.BytesIO()
    joblib.dump(model, buffer)
    return buffer.getvalue()


def calculate_daily_kwh(examples, ghi_values, panel_size):
    """
    Converts a list of GHI values (one per example) to energy per day.
    Each GHI goes through the pvlib PVWatts simulation, then W summed over
    hourly records = Wh, so divide by 1000 for kWh.

    Returns a dict: date -> kWh
    """
    daily_wh = {}

    for example, ghi in zip(examples, ghi_values):
        watts = ss.simulate_power(max(ghi, 0.0), panel_size)
        daily_wh[example["Date"]] = daily_wh.get(example["Date"], 0.0) + watts

    return {date: wh / 1000 for date, wh in daily_wh.items()}


def list_model_paths():
    """
    Looks in the model folders (MODEL_DIRS) for .joblib files.
    Returns a list of Paths, newest first (empty when there are none).
    A file name found in more than one folder is only listed once.
    """
    paths = []
    names = set()

    for folder in MODEL_DIRS:
        if not folder.is_dir():
            continue

        for path in folder.iterdir():
            # Checked by hand so MODEL.JOBLIB is found too
            if not path.is_file() or path.suffix.lower() != ".joblib":
                continue

            if path.name not in names:
                names.add(path.name)
                paths.append(path)

    paths.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return paths


def clean_model_name(name):
    """Keeps letters, digits, - and _ so the name is safe to use as a file name. Returns '' if nothing is left."""
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name.strip()).strip("_")


def load_pretrained_model(path):
    """
    Loads a model file from the model folder.

    path : a Path from list_model_paths()

    Returns a dict shaped like train_forecast_model()'s result so the dashboard can
    use either one, plus:
        file     the file name it was loaded from
    A bare .joblib file does not record which days it was trained on. Models saved by
    save_trained_model() have a .json file next to them with that information. Without it
    train_days / train_start / train_end are None.

    Returns {"error": message} if the file cannot be used (corrupt, wrong type or
    wrong number of inputs).
    """
    try:
        model = joblib.load(path)
    except Exception as error:
        return {"error": f"Could not read {path.name}: {error}"}

    if not isinstance(model, RandomForestRegressor):
        return {"error": f"{path.name} is not a Random Forest model saved by this app."}

    if getattr(model, "n_features_in_", None) != EXPECTED_FEATURES:
        return {"error": f"{path.name} expects {getattr(model, 'n_features_in_', '?')} inputs but this app uses {EXPECTED_FEATURES}. Retrain the model."}

    train_days = None
    train_start = None
    train_end = None

    # Training details saved next to the model (optional)
    info_path = path.with_suffix(".json")
    if info_path.is_file():
        try:
            info = json.loads(info_path.read_text())
            train_days = info["train_days"]
            train_start = date.fromisoformat(info["train_start"])
            train_end = date.fromisoformat(info["train_end"])
        except Exception:
            train_days = None
            train_start = None
            train_end = None

    return {
        "model": model,
        "model_file": path.read_bytes(),
        "trained_at": datetime.fromtimestamp(path.stat().st_mtime),
        "train_days": train_days,
        "train_start": train_start,
        "train_end": train_end,
        "file": path.name,
    }


def save_trained_model(trained, name):
    """
    Saves a model from train_forecast_model() into the first model folder, as <name>.joblib,
    with its training details in <name>.json. An existing model with the same name is replaced.

    Returns the file name that was saved, e.g. "my_model.joblib".
    """
    name = clean_model_name(name)
    if not name:
        name = "solar_forecast_model"

    MODEL_DIRS[0].mkdir(parents=True, exist_ok=True)

    model_path = MODEL_DIRS[0] / f"{name}.joblib"
    model_path.write_bytes(trained["model_file"])

    info = {
        "train_days": trained["train_days"],
        "train_start": trained["train_start"].isoformat(),
        "train_end": trained["train_end"].isoformat(),
    }
    model_path.with_suffix(".json").write_text(json.dumps(info))

    return model_path.name


# ---- Main functions used by the app -------------------------------------------
def train_forecast_model(complete_weather_data):
    """
    Trains the Random Forest on EVERY day in the file.

    complete_weather_data : weather_data["Complete Weather Data"] from parse_weather_data()
                            (a list of dicts with Year, Month, Day, Hour, Minute,
                            Clearsky GHI, GHI, Temperature, Wind Speed,
                            Forecasted GHI, Forecasted Temperature)

    Returns a dict:
        model         the trained RandomForestRegressor
        model_file    the model as bytes (joblib), ready for st.download_button
        trained_at    when the model was trained (used to refresh cached results)
        train_days    number of days used for training
        train_start   first day used for training
        train_end     last day used for training
    Returns None if there are too few days to train on.
    """
    records = prepare_records(complete_weather_data)
    daily = summarise_days(records)

    if len(daily) < MIN_DAYS_NEEDED:
        return None

    examples = build_examples(records, daily)

    if not examples:
        return None

    # ---- Train the Random Forest on kt (not on watts) ----------------------------
    model = RandomForestRegressor(
        n_estimators=200,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(
        [example["Features"] for example in examples],
        [example["Clearness Index"] for example in examples],
    )

    train_dates = sorted({example["Date"] for example in examples})

    return {
        "model": model,
        "model_file": export_model(model),
        "trained_at": datetime.now(),
        "train_days": len(train_dates),
        "train_start": train_dates[0],
        "train_end": train_dates[-1],
    }


def evaluate_forecast(model, complete_weather_data, panel_size):
    """
    Scores a trained model, and the three baselines, on the days in the test file.
    Every day in the test file is a test day (nothing is split off).

    model                 : a trained RandomForestRegressor from train_forecast_model()
    complete_weather_data : weather_data["Complete Weather Data"] of the TEST file
    panel_size            : array size in W (STC)

    Returns a dict:
        test_days     number of days tested
        test_start    first day tested
        test_end      last day tested
        metrics       list of dicts (Method, Hourly MAE (W/m²), Daily MAE (kWh))
                      for the three baselines and the Random Forest
        test_series   list of dicts (Time, Actual GHI (W/m²), AI Forecast GHI (W/m²),
                      Clear Sky GHI (W/m²), Yesterday's Clearness GHI (W/m²),
                      Open-Meteo Forecast GHI (W/m²)) - every daylight hour in the
                      test file, for plotting
        daily_kwh     list of dicts (Date, Actual (kWh), AI Forecast (kWh), Clear Sky (kWh),
                      Yesterday's Clearness (kWh), Open-Meteo Forecast (kWh)) - one per test day
        formula       text explaining the forecast (for st.caption)
    Returns None if the file has no days that can be forecast (needs at least 2 days).
    """
    records = prepare_records(complete_weather_data)
    daily = summarise_days(records)
    test_examples = build_examples(records, daily)

    if not test_examples:
        return None

    predicted_kt = model.predict([example["Features"] for example in test_examples]).tolist()

    # ---- Forecast GHI for the test hours: the AI and the three baselines ---------
    actual_ghi = [example["GHI"] for example in test_examples]
    clearsky_baseline_ghi = [example["Clearsky GHI"] for example in test_examples]
    persistence_baseline_ghi = [example["Persistence GHI"] for example in test_examples]
    forecast_baseline_ghi = [example["Forecast GHI"] for example in test_examples]
    ai_ghi = [
        max(0.0, kt) * example["Clearsky GHI"]
        for kt, example in zip(predicted_kt, test_examples)
    ]

    methods = [
        ("Clear sky only (baseline)", clearsky_baseline_ghi),
        ("Yesterday's clearness (baseline)", persistence_baseline_ghi),
        ("Open-Meteo forecast (baseline)", forecast_baseline_ghi),
        ("Random Forest (AI)", ai_ghi),
    ]

    # ---- Score every method ------------------------------------------------------
    actual_daily_kwh = calculate_daily_kwh(test_examples, actual_ghi, panel_size)
    test_dates = sorted(actual_daily_kwh)

    metrics = []
    daily_kwh_by_method = {}

    for name, ghi_values in methods:
        method_daily_kwh = calculate_daily_kwh(test_examples, ghi_values, panel_size)
        daily_kwh_by_method[name] = method_daily_kwh

        metrics.append({
            "Method": name,
            "Hourly MAE (W/m²)": round(calculate_mae(actual_ghi, ghi_values), 2),
            "Daily MAE (kWh)": round(calculate_mae(
                [actual_daily_kwh[date] for date in test_dates],
                [method_daily_kwh[date] for date in test_dates],
            ), 3),
        })

    # ---- Series for plotting and the day-by-day energy table ---------------------
    test_series = []
    for index, example in enumerate(test_examples):
        test_series.append({
            "Time": example["Time"],
            "Actual GHI (W/m²)": example["GHI"],
            "AI Forecast GHI (W/m²)": round(ai_ghi[index], 1),
            "Clear Sky GHI (W/m²)": example["Clearsky GHI"],
            "Yesterday's Clearness GHI (W/m²)": round(persistence_baseline_ghi[index], 1),
            "Open-Meteo Forecast GHI (W/m²)": round(forecast_baseline_ghi[index], 1),
        })

    daily_kwh = []
    for date in test_dates:
        daily_kwh.append({
            "Date": date,
            "Actual (kWh)": round(actual_daily_kwh[date], 2),
            "AI Forecast (kWh)": round(daily_kwh_by_method["Random Forest (AI)"][date], 2),
            "Clear Sky (kWh)": round(daily_kwh_by_method["Clear sky only (baseline)"][date], 2),
            "Yesterday's Clearness (kWh)": round(daily_kwh_by_method["Yesterday's clearness (baseline)"][date], 2),
            "Open-Meteo Forecast (kWh)": round(daily_kwh_by_method["Open-Meteo forecast (baseline)"][date], 2),
        })

    formula = (
        f"Forecast GHI = predicted clearness index × clearsky GHI. pvlib PVWatts then converts "
        f"it to watts for a {panel_size:,.0f} W array (same model as the simulations above). "
        f"Inputs: hour, day of year, clearsky GHI, the Open-Meteo day-ahead forecast clearness and temperature, "
        f"and yesterday's clearness index and temperature."
    )

    return {
        "test_days": len(test_dates),
        "test_start": test_dates[0],
        "test_end": test_dates[-1],
        "metrics": metrics,
        "test_series": test_series,
        "daily_kwh": daily_kwh,
        "formula": formula,
    }