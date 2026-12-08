# Solar Energy Forecasting

**Reliable Solar Management** — a Streamlit app that estimates forecasts next-day solar irradiance with a Random Forest model.

## Group 4

| Member | Role |
|---|---|
| Charlon Smith | Team Lead |
| Aaliyah Marshalleck | Interface Data |
| Jermi-Lee Davis | Interface Data |
| Ronaldo Leighton | Data and Model Developer |
| Paul McKenzie | Data and Model Developer |
| Brian White | Tester and Presenter |
| Jahbarie Boota | Tester and Presenter |

## Features

- **Solar panel output calculator.** Enter total panel wattage, irradiance and performance ratio to get power (W, kW) and daily energy (kWh), with an efficiency range (performance ratio 0.75 to 0.90) and a typical hourly output chart.
- **Clear sky and measured GHI comparison.** Upload a weather record and compare, for any day, the manual formula against a pvlib (NREL PVWatts) simulation.
- **AI next-day forecast.** A Random Forest predicts the clearness index (measured GHI / clear sky GHI). Forecast GHI = predicted kt × clear sky GHI, which is then run through the PVWatts simulation to give watts and kWh.
- **Baseline comparison.** The AI is scored (hourly MAE in W/m², daily MAE in kWh) against three non-AI baselines: clear sky only, yesterday's clearness, and the Open-Meteo day-ahead forecast.
- **Model training.** Train, name and save your own model on the Training page, then pick it on the Home page.
- **Info pages.** About, Conditions of Use and Privacy Notice.

## How to run

**Requirements:** Python 3.10 or newer.

1. Open a terminal in the project folder.
2. (Recommended) create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the app:
   ```bash
   streamlit run app.py
   ```
5. Open the address Streamlit prints (usually http://localhost:8501).

## Using the app

1. **Training page:** upload a training file, enter a model name, and click *Train and save model*. At least 30 days of hourly data are needed.
2. **Home page:** enter your array's total wattage, then choose a model under *AI Forecast Model*.
3. Upload a **different** solar record (test file) to see the simulations and forecast accuracy. Use dates the model was not trained on, otherwise the app warns that accuracy looks better than it really is.
4. Pick a day with the date selectors to view charts and energy figures.

A pre-trained `solar_forecast_model.joblib` can also be placed in the `models/` folder and will appear in the model list.

## Data file format

Excel (`.xlsx`) or CSV. Column headings are on **row 3** and data starts on **row 4**. Hourly records with these numeric columns are required:

`Year, Month, Day, Hour, Minute, Clearsky GHI, GHI, Temperature, Wind Speed, Forecasted GHI, Forecasted Temperature`

Rows with missing or non-numeric values are reported and left out of all calculations.

Data sources: NSRDB satellite-derived irradiance (GHI, clear sky GHI, temperature, wind) and Open-Meteo day-ahead forecasts (`Forecasted GHI`, `Forecasted Temperature`).

## Project structure

```
app.py                         Main app: sidebar menu and page routing
requirements.txt               Python dependencies
models/                        Saved models (.joblib + .json with training dates)
modules/
  dashboard.py                 Home page: calculator, simulations, AI forecast
  training.py                  Training page
  about.py                     About page
  conditions.py                Conditions of Use page
  privacy.py                   Privacy Notice page
  solar_calculations.py        Manual formula calculations
  solar_simulations.py         pvlib PVWatts simulation
  solar_forecasting.py         Random Forest training, saving and evaluation
  weather_data_extractor.py    Reads and validates uploaded files
  stored_files.py              Keeps uploaded files for the browser session
```

## Notes and limitations

- Results are **estimates**, not guarantees of real-world output. Clear sky results are best-case.
- Forecasts are scored against NSRDB satellite-derived GHI, not a ground sensor, and the Open-Meteo point is a few km from the NSRDB point.
- The efficiency range (P10 / P90) is the usual 0.75 to 0.90 performance ratio range, not a statistical percentile.
- The model only uses information known the evening before (no data leakage), and the first day of every file is skipped because it has no "yesterday".
- Uploaded files live in the browser session only; saved models stay in the `models/` folder until deleted or replaced.