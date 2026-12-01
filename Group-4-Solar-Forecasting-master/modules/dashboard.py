import streamlit as st
import pandas as pd
import sklearn as sk
import modules.weather_data_extractor as wde
import modules.solar_simulations as ss
import modules.solar_calculations as sc
import modules.solar_forecasting as sf


@st.cache_data(show_spinner="Scoring the forecast model...")
def evaluate_forecast_model(_model, trained_at, complete_weather_data, panel_size):
    # _model is not hashed by streamlit, so trained_at is what refreshes the cache after retraining
    return sf.evaluate_forecast(_model, complete_weather_data, panel_size)


 
def show_dashboard():
 
    st.title("Solar Energy Forecaster")
    st.subheader("Solar Panel Output Calculator")
    st.caption("Estimates output from solar irradiance.")
 
    panel_size = st.number_input(
        label= "Total Panel Wattage(W)",
        min_value=0.0,
        value=None,
        placeholder="Enter panel array's peak total watt generation...",
    )
 
    if panel_size is None or panel_size <= 0:
        st.info(
            "Please enter an Energy Total in watts(W)."
        )
        st.stop()
 
    col1, col2 = st.columns(2)
    with col1:
        irradiance = st.number_input(
            "Solar irradiance (W/m²)",
            min_value=0.0,
            max_value=1500.0,
            value=800.0,
            step=50.0,
            help="Full sun is about 1000 W/m². Cloudy days are often 100-300.",
        )
    with col2:
        performance_ratio = st.slider(
            "Performance ratio",
            min_value=0.50,
            max_value=1.00,
            value=0.80,
            step=0.01,
            help="Real-world losses: wiring, inverter, dust, mismatch. Typically 0.75-0.90.",
        )
 
    with st.expander("Daily energy estimate"):
        peak_sun_hours = st.number_input(
            "Peak sun hours per day",
            min_value=0.0,
            max_value=12.0,
            value=5.0,
            step=0.5,
            help="1 peak sun hour = 1 hour at 1000 W/m². Jamaica is typically about 5-6.",
        )
 
    # ---- Results ----------------------------------------------------------------
    output_watts, daily_kwh = sc.calculate_solar_output(
        panel_size,
        irradiance,
        performance_ratio,
        peak_sun_hours,
    )
 
    st.subheader("Results")
    m1, m2, m3 = st.columns(3)
    m1.metric("Power output", f"{output_watts:,.1f} W")
    m2.metric("Power output", f"{output_watts / 1000:,.3f} kW")
    m3.metric("Daily energy", f"{daily_kwh:,.2f} kWh")
 
    st.caption(
        f"Formula: {panel_size:,.0f} W × ({irradiance:,.0f} / 1000) × {performance_ratio:.2f} "
        f"= {output_watts:,.1f} W"
    )
 
    # ---- Chart: hourly output over a typical day ---------------------------------
    st.subheader("Hourly Output")
    hourly = sc.calculate_hourly_output(panel_size, performance_ratio, peak_sun_hours)
    chart_df = pd.DataFrame(
        {
            "Hour": [f"{h:02d}:00" for h in range(24)],
            "Output (W)": hourly,
        }
    ).set_index("Hour")
    st.line_chart(chart_df)
 
    st.caption(
        f"Typical day shape (sunrise 06:00, sunset 18:00), scaled to {peak_sun_hours:g} peak sun hours. "
        f"Hourly values sum to {sum(hourly) / 1000:,.2f} kWh."
    )
 
 
 
    #======================TRAIN AI FORECAST MODEL=================================================
    st.title("Train AI Forecast Model")
    st.caption("Optional. The model learns from every day in the training file. The forecast below uses it on the uploaded solar record.")

    training_file = st.file_uploader(
        "Upload Training Data Excel or CSV File",
        type=["xlsx", "csv"],
        key="training_file"
    )

    t1, t2 = st.columns(2)
    train_clicked = t1.button("Train model", disabled=training_file is None)

    if train_clicked:
        training_data = wde.parse_weather_data(training_file)

        # parse_weather_data returns None if the file couldn't be read (it already showed the error)
        if training_data is not None:
            with st.spinner("Training the forecast model..."):
                trained = sf.train_forecast_model(training_data["Complete Weather Data"])

            if trained is None:
                st.error(f"Not enough data to train the forecast model. Upload at least {sf.MIN_DAYS_NEEDED} days of hourly data.")
            else:
                st.session_state["trained_model"] = trained

    trained_model = st.session_state.get("trained_model")

    t2.download_button(
        "Export trained model",
        data=trained_model["model_file"] if trained_model else b"",
        file_name="solar_forecast_model.joblib",
        mime="application/octet-stream",
        disabled=trained_model is None
    )

    if trained_model is None:
        st.info("Upload a training file and press Train model.")
    else:
        st.success(
            f"Model trained on {trained_model['train_days']} days "
            f"from {trained_model['train_start']:%d %b %Y} to {trained_model['train_end']:%d %b %Y}."
        )
 
 
 
    #======================SIMULATED VS CALCULATED (CLEARSKY)======================================
    st.title("Comparison Between Simulated and Calculated Solar Output (Clear Sky)")
 
    #An upload box that accepts .xlsx and .csv files. Stop if nothing is uploaded yet.
    uploaded_file = st.file_uploader(
            "Upload Solar Record Excel or CSV File",
            type=["xlsx", "csv"]
        )
 
    if uploaded_file is None:
        st.info(
            "Please Upload a Solar Record Excel or CSV File"
        )
        st.stop()
 
    weather_data = wde.parse_weather_data(uploaded_file)
 
    # parse_weather_data returns None if the file couldn't be read or had no valid rows (it already showed the error)
    if weather_data is None:
        st.stop()
 
    clearsky_ghi = weather_data["Clearsky GHI"]
    ghi = weather_data["GHI"]
    temperature = weather_data["Temperature"]
    wind_speed = weather_data["Wind Speed"]
    forecasted_ghi = weather_data["Forecasted GHI"]
    forecasted_temperature = weather_data["Forecasted Temperature"]
    complete_weather_data = weather_data["Complete Weather Data"]
 
    st.dataframe(
        complete_weather_data,
        use_container_width=True
    )
 
    # ---- Run the simulation on the clearsky GHI values ---------------------------
    result = ss.run_solar_simulation(clearsky_ghi, panel_size)
 
    if result is None:
        st.error("No clearsky GHI data found in the file.")
        st.stop()
 
    # ---- Run the manual calculation on the clearsky GHI values -------------------
    calc_result = sc.calculate_clearsky_output(clearsky_ghi, panel_size, performance_ratio)
 
    if calc_result is None:
        st.error("No clearsky GHI data found in the file.")
        st.stop()
 
    year_df = pd.DataFrame(result["yearly_series"]).set_index("Time")
    calc_df = pd.DataFrame(calc_result["series"]).set_index("Time")
 
    # ---- Search by day -----------------------------------------------------------
    st.subheader("Search by Day")
    # Starts on the second day so it lines up with the AI forecast (which needs a day before it),
    # but the first day can still be picked
    available_days = sorted(set(year_df.index.date))
    default_day = available_days[1] if len(available_days) > 1 else available_days[0]

    selected_date = st.date_input(
        "Select a day",
        value=default_day,
        min_value=year_df.index.min().date(),
        max_value=year_df.index.max().date()
    )
 
    day_df = year_df[year_df.index.normalize() == pd.Timestamp(selected_date)]
    day_calc_df = calc_df[calc_df.index.normalize() == pd.Timestamp(selected_date)]
 
    if day_df.empty or day_calc_df.empty:
        st.warning("No data for that day.")
        st.stop()
 
    # ---- Chart: clearsky GHI across the selected day -----------------------------
    st.subheader(f"Clear Sky GHI and Output on {selected_date:%d %b %Y}")
    st.line_chart(pd.concat(
        [
            day_df["Clearsky GHI (W/m²)"],
            day_calc_df["Calculated Output (W)"],
            day_df["Output (W)"].rename("Simulated Output (W)"),
        ],
        axis=1
    ))
 
    # ---- Calculated results (manual formula) for the selected day ----------------
    calc_day_peak_watts = day_calc_df["Calculated Output (W)"].max()
    calc_day_kwh = day_calc_df["Calculated Output (W)"].sum() / 1000    # hourly data, so W summed over hours = Wh
 
    st.subheader("Calculated Results (Manual Formula)")
    c1, c2, c3 = st.columns(3)
    c1.metric("Peak output (day)", f"{calc_day_peak_watts:,.1f} W")
    c2.metric("Peak output (day)", f"{calc_day_peak_watts / 1000:,.3f} kW")
    c3.metric("Energy (day)", f"{calc_day_kwh:,.2f} kWh")
 
 
    st.caption(calc_result["formula"])
 
    # ---- Simulated results (pvlib) for the selected day --------------------------
    day_peak_watts = day_df["Output (W)"].max()
    day_kwh = day_df["Output (W)"].sum() / 1000     # hourly data, so W summed over hours = Wh
 
    st.subheader("Simulated Results")
    m1, m2, m3 = st.columns(3)
    m1.metric("Peak output (day)", f"{day_peak_watts:,.1f} W")
    m2.metric("Peak output (day)", f"{day_peak_watts / 1000:,.3f} kW")
    m3.metric("Energy (day)", f"{day_kwh:,.2f} kWh")
 
 
    st.caption(result["formula"])
 
 
 
    # ==================== MEASURED GHI ====================================================
    st.title("Comparison Between Simulated and Calculated Solar Output (Measured GHI)")
 
    ghi_result = ss.run_ghi_simulation(ghi, panel_size)
    ghi_calc_result = sc.calculate_ghi_output(ghi, panel_size, performance_ratio)
 
    if ghi_result is None or ghi_calc_result is None:
        st.error("No GHI data found in the file.")
        st.stop()
 
    ghi_year_df = pd.DataFrame(ghi_result["yearly_series"]).set_index("Time")
    ghi_calc_df = pd.DataFrame(ghi_calc_result["series"]).set_index("Time")
 
    ghi_day_df = ghi_year_df[ghi_year_df.index.normalize() == pd.Timestamp(selected_date)]
    ghi_day_calc_df = ghi_calc_df[ghi_calc_df.index.normalize() == pd.Timestamp(selected_date)]
 
    if ghi_day_df.empty or ghi_day_calc_df.empty:
        st.warning("No GHI data for that day.")
        st.stop()
 
    # ---- Chart: measured GHI across the selected day -----------------------------
    st.subheader(f"GHI and Output on {selected_date:%d %b %Y}")
    st.line_chart(pd.concat(
        [
            ghi_day_df["GHI (W/m²)"],
            ghi_day_calc_df["Calculated Output (W)"],
            ghi_day_df["Output (W)"].rename("Simulated Output (W)"),
        ],
        axis=1
    ))
 
    # ---- Calculated results (manual formula) for the selected day ----------------
    ghi_calc_peak_watts = ghi_day_calc_df["Calculated Output (W)"].max()
    ghi_calc_day_kwh = ghi_day_calc_df["Calculated Output (W)"].sum() / 1000
 
    st.subheader("Calculated Results (Manual Formula) - GHI")
    g1, g2, g3 = st.columns(3)
    g1.metric("Peak output (day)", f"{ghi_calc_peak_watts:,.1f} W")
    g2.metric("Peak output (day)", f"{ghi_calc_peak_watts / 1000:,.3f} kW")
    g3.metric("Energy (day)", f"{ghi_calc_day_kwh:,.2f} kWh")
 
 
    st.caption(ghi_calc_result["formula"])
 
    # ---- Simulated results (pvlib) for the selected day --------------------------
    ghi_day_peak_watts = ghi_day_df["Output (W)"].max()
    ghi_day_kwh = ghi_day_df["Output (W)"].sum() / 1000
 
    st.subheader("Simulated Results - GHI")
    s1, s2, s3 = st.columns(3)
    s1.metric("Peak output (day)", f"{ghi_day_peak_watts:,.1f} W")
    s2.metric("Peak output (day)", f"{ghi_day_peak_watts / 1000:,.3f} kW")
    s3.metric("Energy (day)", f"{ghi_day_kwh:,.2f} kWh")
 
 
    st.caption(ghi_result["formula"])

   
   
    # ==================== AI NEXT-DAY FORECAST ===========================================
    st.title("AI Next-Day Solar Forecast (Random Forest)")

    # The forecast only shows once there is a trained model
    if trained_model is None:
        st.info("Train a model above to see the AI forecast.")
        st.stop()

    forecast_result = evaluate_forecast_model(
        trained_model["model"],
        trained_model["trained_at"],
        complete_weather_data,
        panel_size
    )

    if forecast_result is None:
        st.error("Not enough data to score the forecast model. Upload at least 2 days of hourly data.")
        st.stop()

    # Scoring on days the model already trained on would flatter it
    if forecast_result["test_start"] <= trained_model["train_end"] and forecast_result["test_end"] >= trained_model["train_start"]:
        st.warning("The uploaded record overlaps the days the model was trained on, so the accuracy below looks better than it really is.")

    # ---- Accuracy on days the model never saw ------------------------------------
    st.subheader("Forecast Accuracy (Test Days the Model Never Saw)")
    st.caption(
        f"Trained on {trained_model['train_days']} days. "
        f"Tested on {forecast_result['test_days']} days from {forecast_result['test_start']:%d %b %Y} to {forecast_result['test_end']:%d %b %Y}. "
        f"Lower MAE is better."
    )

    metrics_df = pd.DataFrame(forecast_result["metrics"]).set_index("Method")
    st.dataframe(metrics_df, use_container_width=True)

    # ---- Search by day (test days only) ------------------------------------------
    forecast_df = pd.DataFrame(forecast_result["test_series"]).set_index("Time")
    forecast_kwh_df = pd.DataFrame(forecast_result["daily_kwh"]).set_index("Date")

    st.subheader("Forecast by Day")
    forecast_date = st.date_input(
        "Select a day",
        value=forecast_df.index.min().date(),
        min_value=forecast_df.index.min().date(),
        max_value=forecast_df.index.max().date(),
        key="forecast_date"
    )

    forecast_day_df = forecast_df[forecast_df.index.normalize() == pd.Timestamp(forecast_date)]

    if forecast_day_df.empty:
        st.warning("No forecast data for that day.")
        st.stop()

    # ---- Chart: actual vs forecast GHI across the selected day -------------------
    # Only daylight hours (clearsky GHI above 50 W/m²) are forecast
    st.subheader(f"Forecast vs Actual GHI on {forecast_date:%d %b %Y}")
    st.line_chart(forecast_day_df[[
        "Actual GHI (W/m²)",
        "AI Forecast GHI (W/m²)",
        "Clear Sky GHI (W/m²)",
        "Open-Meteo Forecast GHI (W/m²)",
    ]])

    # ---- Energy for the selected day ---------------------------------------------
    forecast_day_kwh = forecast_kwh_df.loc[forecast_date]
    persistence_kwh = forecast_day_kwh["Yesterday's Clearness (kWh)"]
    open_meteo_kwh = forecast_day_kwh["Open-Meteo Forecast (kWh)"]

    st.subheader("Energy (Day)")
    f1, f2, f3, f4, f5 = st.columns(5)
    f1.metric("Actual", f"{forecast_day_kwh['Actual (kWh)']:,.2f} kWh")
    f2.metric(
        "AI forecast",
        f"{forecast_day_kwh['AI Forecast (kWh)']:,.2f} kWh",
        delta=f"{forecast_day_kwh['AI Forecast (kWh)'] - forecast_day_kwh['Actual (kWh)']:+,.2f} kWh vs actual",
        delta_color="off"
    )
    f3.metric("Clear sky (baseline)", f"{forecast_day_kwh['Clear Sky (kWh)']:,.2f} kWh")
    f4.metric("Yesterday's clearness (baseline)", f"{persistence_kwh:,.2f} kWh")
    f5.metric("Open-Meteo forecast (baseline)", f"{open_meteo_kwh:,.2f} kWh")

    st.caption(forecast_result["formula"])
    