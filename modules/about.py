import streamlit as st


def show_about():

    # ===================================
    # ABOUT PAGE
    # ===================================
    st.title("About Solar Energy Forecasting")
    st.caption("Reliable Solar Management")

    st.subheader("What this app does")
    st.write(
        "This app estimates how much power a solar panel array can produce and forecasts "
        "next-day solar irradiance using machine learning. It lets you compare three things side by side: "
        "a simple manual formula, a pvlib (NREL PVWatts) simulation, and an AI forecast."
    )

    st.subheader("Main features")
    st.markdown(
        """
- **Solar Panel Output Calculator.** Enter your array's total wattage, the irradiance and a performance
  ratio to get instant power (W, kW) and daily energy (kWh) estimates, with an efficiency range
  (performance ratio 0.75 to 0.90).
- **Clear sky and measured GHI comparison.** Upload a solar record (Excel or CSV) and compare the manual
  calculation against the pvlib simulation for any day in the file.
- **AI next-day forecast.** A Random Forest model predicts the clearness index (measured GHI divided by clear sky GHI)
  for the next day. It is scored against three baselines: clear sky only, yesterday's clearness,
  and the Open-Meteo day-ahead forecast.
- **Model training.** Train your own forecast model from a historical data file on the Training page, then
  select it on the Home page.
        """
    )

    st.subheader("How the forecast works")
    st.write(
        "The model does not predict watts directly. It predicts the clearness index (kt), which says how much "
        "cloud reduces the clear sky GHI. Forecast GHI is then kt × clear sky GHI, and the result is passed through "
        "the same pvlib PVWatts simulation to give watts and kWh."
    )
    st.write(
        "To avoid data leakage, the model only uses information that would be known the evening before: "
        "the hour, the day of the year, clear sky GHI, the Open-Meteo day-ahead forecast, and yesterday's "
        "clearness index and temperature."
    )

    st.subheader("Data sources and technology")
    st.markdown(
        """
- **NSRDB** satellite-derived irradiance (GHI and clear sky GHI), temperature and wind speed.
- **Open-Meteo** day-ahead forecasts of GHI and temperature.
- **pvlib** (NREL PVWatts model) for the PV simulation.
- **scikit-learn** (Random Forest) for the AI forecast.
- **Streamlit**, **pandas** and **Altair** for the interface and charts.
        """
    )
    st.info(
        "The GHI used to score the model is satellite-derived, not measured by a ground sensor, and the "
        "Open-Meteo point is a few kilometres from the NSRDB point. Accuracy figures should be read with this in mind."
    )

    st.subheader("Limitations")
    st.markdown(
        """
- Results are **estimates**, not guarantees of real-world output.
- The clear sky results show best-case output for a cloudless sky.
- The efficiency range (P10 / P90) is the usual 0.75 to 0.90 performance ratio range, not a statistical percentile of measured data.
- Forecast accuracy depends on the quality and amount of training data (at least 30 days of hourly data are required).
        """
    )

#     st.subheader("The team")
#     st.write("Group 4")
#     st.markdown(
#         """
# | Member | Role |
# |---|---|
# | Charlon Smith | Team Lead |
# | Aaliyah Marshalleck | Interface Data |
# | Jermi-Lee Davis | Interface Data |
# | Ronaldo Leighton | Data and Model Developer |
# | Paul McKenzie | Data and Model Developer |
# | Brian White | Tester and Presenter |
# | Jahbarie Boota | Tester and Presenter |
#         """
#     )
