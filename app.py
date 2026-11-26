"""
SolarCast AI - Main Streamlit Application Entry Point
"""

import pandas as pd
import streamlit as st
from modules.dashboard import show_dashboard

st.set_page_config(
page_title="SolarCast AI — Energy Forecasting",
layout="wide",
)

st.sidebar.title("SolarCast AI")
st.sidebar.caption("Grid-Ready Solar Irradiance & PV Forecasting")
st.sidebar.divider()

menu = st.sidebar.radio(
"Navigation",
[
"Forecast Dashboard",
"Methodology & Data Notes",
],
)

if menu == "Forecast Dashboard":
    show_dashboard()
elif menu == "Methodology & Data Notes":
    st.title("Methodology & Data Pipeline")
    st.caption("How SolarCast AI simulates PV generation, engineers weather features, and evaluates Random Forest predictions.")

    st.markdown(
        """
        ### 1. Data & Physics Simulation
        - **Weather & Irradiance Inputs:** Timestamp, Global Horizontal Irradiance (`GHI`, W/m²), Cloud Cover (%), and Ambient Temperature (°C) modeled on Jamaican coordinates (`18.02° N, 76.74° W`).
        - **Clear-Sky Reference:** Theoretical upper-bound generation under zero cloud attenuation.
        - **Simulated Ground Truth:** Combines irradiance conversion (`Wattage × GHI/1000 × PR`) with cell-temperature thermal derating above 25°C (~0.4% efficiency drop per °C).

        ### 2. Baseline vs. Random Forest
        - **Irradiance Baseline:** Direct linear irradiance scaling (`Wattage × GHI/1000 × PR`) without thermal or lagged weather dynamics.
        - **Random Forest Regressor:** Trained on 13 engineered time, weather, and lagged/rolling features using a strict **chronological train/test split** (first 80% days for training, final 20% unseen days for evaluation) to prevent temporal leakage.
        - **Evaluation Metric:** Mean Absolute Error (`MAE`) measured in both hourly `kW` and daily `kWh`.

        ### 3. Random Forest Feature Dictionary (All 13 Features)
        Each decision tree splits on combinations of the following features to capture daily sun angles, cloud attenuation, heat losses, and weather persistence:
        """
    )

    feature_docs = pd.DataFrame(
        [
            ("hour_sin", "Cyclical Time", "Sine transform of hour (0–23) so 23:00 and 00:00 sit adjacent on a continuous 24-hour cycle."),
            ("hour_cos", "Cyclical Time", "Cosine transform of hour (0–23); pairs with hour_sin to uniquely pinpoint time of day and solar elevation."),
            ("doy_sin", "Cyclical Time", "Sine transform of day-of-year (1–365) so Dec 31 smoothly connects to Jan 1 across seasons."),
            ("doy_cos", "Cyclical Time", "Cosine transform of day-of-year (1–365); captures seasonal shifts in daylight intensity."),
            ("ghi", "Current Weather", "Global Horizontal Irradiance (W/m²) hitting the array right now—the primary driver of PV power output."),
            ("clear_sky_ghi", "Current Weather", "Theoretical maximum irradiance (W/m²) with zero clouds, letting the model distinguish dusk/dawn from heavy cloud cover."),
            ("cloud_cover", "Current Weather", "Percentage of sky covered by clouds (0–100%), capturing non-linear shading and afternoon convective buildup."),
            ("temperature", "Current Weather", "Ambient air temperature (°C); helps the model learn cell-heating efficiency losses above 25°C."),
            ("ghi_lag_1h", "Lagged & Rolling", "GHI from 1 hour earlier, giving trees context on whether sunlight is ramping up or dropping off."),
            ("cloud_lag_1h", "Lagged & Rolling", "Cloud cover (%) from 1 hour earlier to detect incoming or clearing cloud banks."),
            ("cloud_lag_2h", "Lagged & Rolling", "Cloud cover (%) from 2 hours earlier to capture multi-hour weather front movement."),
            ("ghi_roll_3h", "Lagged & Rolling", "3-hour rolling mean of GHI, smoothing short-term fluctuations into a local irradiance trend."),
            ("cloud_roll_3h", "Lagged & Rolling", "3-hour rolling mean of cloud cover (%), indicating sustained overcast vs. brief scattered clouds."),
        ],
        columns=["Feature Name", "Category", "What It Does in the Model"],
    )
    st.dataframe(feature_docs, use_container_width=True, hide_index=True)

    with st.expander("Why group features into these three categories?"):
        st.markdown(
            """
            - **Cyclical Time (`hour_sin`, `hour_cos`, `doy_sin`, `doy_cos`):** Standard integer hours create an artificial jump between `23` and `0`. Encoding time on a circle keeps sunrise, solar noon, and sunset transitions smooth.
            - **Current Weather (`ghi`, `clear_sky_ghi`, `cloud_cover`, `temperature`):** Establishes instantaneous energy supply (`ghi`), clear-sky ceiling (`clear_sky_ghi`), cloud shading (`cloud_cover`), and thermal derating (`temperature`).
            - **Lagged & Rolling (`_lag_1h`, `_lag_2h`, `_roll_3h`):** Gives a static tabular model memory of recent weather momentum so it recognizes persistent cloud cover versus clear mornings.
            """
        )
