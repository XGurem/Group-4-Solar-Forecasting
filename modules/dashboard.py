from pathlib import Path
import streamlit as st
import pandas as pd
import altair as alt
import sklearn as sk
import modules.weather_data_extractor as wde
import modules.solar_simulations as ss
import modules.solar_calculations as sc
import modules.solar_forecasting as sf
import modules.stored_files as stf


@st.cache_data(show_spinner="Scoring the forecast model...")
def evaluate_forecast_model(_model, trained_at, complete_weather_data, panel_size):
    # _model is not hashed by streamlit, so trained_at is what refreshes the cache after retraining
    return sf.evaluate_forecast(_model, complete_weather_data, panel_size)


 
@st.cache_resource(show_spinner="Loading forecast model...")
def load_model(model_path, modified_time):
    # modified_time only exists so the cache refreshes when the model file changes
    return sf.load_pretrained_model(Path(model_path))


def band_chart(chart_df, line_colors, band_color, x_type="T"):
    # chart_df needs "P10" and "P90" columns (the shaded range). Every other column is drawn as a line.
    # line_colors has one colour per line column, in order. x_type is "T" for times or "O" for labels like 00:00.
    chart_df = chart_df.reset_index()
    x_name = chart_df.columns[0]
    line_names = [column for column in chart_df.columns if column not in (x_name, "P10", "P90")]
    band_label = "Efficiency range"

    color = alt.Color(
        "Series:N",
        scale=alt.Scale(domain=line_names + [band_label], range=line_colors + [band_color]),
        legend=alt.Legend(title=None, orient="bottom")
    )
    x = alt.X(f"{x_name}:{x_type}", title=None)

    # Faded area between P10 and P90
    band = alt.Chart(chart_df).transform_calculate(
        Series=f'"{band_label}"'
    ).mark_area(opacity=0.25).encode(
        x=x,
        y=alt.Y("P10:Q", title=None),
        y2="P90:Q",
        color=color
    )

    # The normal lines drawn on top of the area
    lines = alt.Chart(chart_df).transform_fold(
        line_names, as_=["Series", "Value"]
    ).mark_line().encode(
        x=x,
        y=alt.Y("Value:Q", title=None),
        color=color
    )

    return alt.layer(band, lines)


def show_dashboard():
 
    st.title("Solar Energy Forecaster")
    st.subheader("Solar Panel Output Calculator")
    st.caption("Estimates output from solar irradiance.")

    # Streamlit forgets an input when it is not drawn (for example while another menu page is open),
    # so every input below is also saved in session_state under a "saved_" name and used as the
    # starting value next time. A new browser session starts empty.
    panel_size = st.number_input(
        label= "Total Panel Wattage(W)",
        min_value=0.0,
        value=st.session_state.get("saved_panel_size"),
        placeholder="Enter panel array's peak total watt generation...",
    )
    st.session_state["saved_panel_size"] = panel_size
 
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
            value=st.session_state.get("saved_irradiance", 800.0),
            step=50.0,
            help="Full sun is about 1000 W/m². Cloudy days are often 100-300.",
        )
        st.session_state["saved_irradiance"] = irradiance
    with col2:
        performance_ratio = st.slider(
            "Performance ratio",
            min_value=0.50,
            max_value=1.00,
            value=st.session_state.get("saved_performance_ratio", 0.80),
            step=0.01,
            help="Real-world losses: wiring, inverter, dust, mismatch. Typically 0.75-0.90.",
        )
        st.session_state["saved_performance_ratio"] = performance_ratio
 
    with st.expander("Daily energy estimate"):
        peak_sun_hours = st.number_input(
            "Peak sun hours per day",
            min_value=0.0,
            max_value=12.0,
            value=st.session_state.get("saved_peak_sun_hours", 5.0),
            step=0.5,
            help="1 peak sun hour = 1 hour at 1000 W/m². Jamaica is typically about 5-6.",
        )
        st.session_state["saved_peak_sun_hours"] = peak_sun_hours
 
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

    p10_watts, p90_watts = sc.calculate_output_range(panel_size, irradiance)
    st.caption(
        f"Efficiency range (performance ratio {sc.PERFORMANCE_RATIO_P10:.2f}–{sc.PERFORMANCE_RATIO_P90:.2f}): "
        f"{p10_watts:,.1f} W – {p90_watts:,.1f} W"
    )
 
    # ---- Chart: hourly output over a typical day ---------------------------------
    st.subheader("Hourly Output")
    hourly = sc.calculate_hourly_output(panel_size, performance_ratio, peak_sun_hours)
    hourly_p10 = sc.calculate_hourly_output(panel_size, sc.PERFORMANCE_RATIO_P10, peak_sun_hours)
    hourly_p90 = sc.calculate_hourly_output(panel_size, sc.PERFORMANCE_RATIO_P90, peak_sun_hours)
    chart_df = pd.DataFrame(
        {
            "Hour": [f"{h:02d}:00" for h in range(24)],
            "Output (W)": hourly,
            "P10": hourly_p10,
            "P90": hourly_p90,
        }
    ).set_index("Hour")
    st.altair_chart(band_chart(chart_df, ["#2e7d32"], "#2e7d32", x_type="O"), use_container_width=True)
 
    st.caption(
        f"Typical day shape (sunrise 06:00, sunset 18:00), scaled to {peak_sun_hours:g} peak sun hours. "
        f"Hourly values sum to {sum(hourly) / 1000:,.2f} kWh. Shaded area = efficiency range."
    )
 
 
 
    #======================AI FORECAST MODEL=================================================
    st.title("AI Forecast Model")
    st.caption(
        "Choose which model the forecast below uses. Models are saved to the models folder from the Training page."
    )

    # List every model in the models folder, newest first
    model_paths = sf.list_model_paths()
    trained_model = None

    if model_paths:
        model_names = [path.name for path in model_paths]

        # Forget a selection whose file has been deleted
        if st.session_state.get("saved_selected_model") not in model_names:
            st.session_state.pop("saved_selected_model", None)

        selected_name = st.selectbox(
            "Forecast model",
            model_names,
            index=model_names.index(st.session_state.get("saved_selected_model", model_names[0]))
        )
        st.session_state["saved_selected_model"] = selected_name
        selected_path = model_paths[model_names.index(selected_name)]

        trained_model = load_model(str(selected_path), selected_path.stat().st_mtime)
        if "error" in trained_model:
            st.warning(f"Model not used. {trained_model['error']}")
            trained_model = None

    if trained_model is None:
        st.info("No model available. Train one on the Training page, or place a .joblib model in the models folder.")
    elif trained_model["train_start"] is None:
        st.success(f"Using model: {trained_model['file']}.")
    else:
        st.success(
            f"Using model: {trained_model['file']}, trained on {trained_model['train_days']} days "
            f"from {trained_model['train_start']:%d %b %Y} to {trained_model['train_end']:%d %b %Y}."
        )
 
 
 
    #======================SIMULATED VS CALCULATED (CLEARSKY)======================================
    st.title("Comparison Between Simulated and Calculated Solar Output (Clear Sky)")
 
    #An upload box that accepts .xlsx and .csv files. Stop if nothing is uploaded yet.
    #The file is kept for the rest of the browser session (see modules/stored_files.py).
    uploaded_file = stf.upload_and_remember(
        "Upload Solar Record Excel or CSV File",
        ["xlsx", "csv"],
        "record_file"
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

    # Use the kept day if it is inside the uploaded record, otherwise the default (for example after a different file is uploaded)
    kept_day = st.session_state.get("saved_selected_date")
    if kept_day is None or not (year_df.index.min().date() <= kept_day <= year_df.index.max().date()):
        kept_day = default_day

    selected_date = st.date_input(
        "Select a day",
        value=kept_day,
        min_value=year_df.index.min().date(),
        max_value=year_df.index.max().date()
    )
    st.session_state["saved_selected_date"] = selected_date
 
    day_df = year_df[year_df.index.normalize() == pd.Timestamp(selected_date)]
    day_calc_df = calc_df[calc_df.index.normalize() == pd.Timestamp(selected_date)]
 
    if day_df.empty or day_calc_df.empty:
        st.warning("No data for that day.")
        st.stop()
 
    # ---- Chart: clearsky GHI across the selected day -----------------------------
    st.subheader(f"Clear Sky GHI and Output on {selected_date:%d %b %Y}")
    st.altair_chart(band_chart(
        pd.concat(
            [
                day_df["Clearsky GHI (W/m²)"],
                day_calc_df["Calculated Output (W)"],
                day_df["Output (W)"].rename("Simulated Output (W)"),
                day_calc_df["Calculated Output P10 (W)"].rename("P10"),
                day_calc_df["Calculated Output P90 (W)"].rename("P90"),
            ],
            axis=1
        ),
        ["#9aa0a6", "#2e7d32", "#1f77b4"],
        "#2e7d32"
    ), use_container_width=True)
 
    # ---- Calculated results (manual formula) for the selected day ----------------
    calc_day_peak_watts = day_calc_df["Calculated Output (W)"].max()
    calc_day_kwh = day_calc_df["Calculated Output (W)"].sum() / 1000    # hourly data, so W summed over hours = Wh
 
    st.subheader("Calculated Results (Manual Formula)")
    c1, c2, c3 = st.columns(3)
    c1.metric("Peak output (day)", f"{calc_day_peak_watts:,.1f} W")
    c2.metric("Peak output (day)", f"{calc_day_peak_watts / 1000:,.3f} kW")
    c3.metric("Energy (day)", f"{calc_day_kwh:,.2f} kWh")
 
 
    st.caption(calc_result["formula"])

    p10_peak = day_calc_df["Calculated Output P10 (W)"].max()
    p90_peak = day_calc_df["Calculated Output P90 (W)"].max()
    p10_kwh = day_calc_df["Calculated Output P10 (W)"].sum() / 1000
    p90_kwh = day_calc_df["Calculated Output P90 (W)"].sum() / 1000
    st.caption(
        f"{calc_result['range_note']} For this day: peak {p10_peak:,.1f}–{p90_peak:,.1f} W, "
        f"energy {p10_kwh:,.2f}–{p90_kwh:,.2f} kWh."
    )
 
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
    st.altair_chart(band_chart(
        pd.concat(
            [
                ghi_day_df["GHI (W/m²)"],
                ghi_day_calc_df["Calculated Output (W)"],
                ghi_day_df["Output (W)"].rename("Simulated Output (W)"),
                ghi_day_calc_df["Calculated Output P10 (W)"].rename("P10"),
                ghi_day_calc_df["Calculated Output P90 (W)"].rename("P90"),
            ],
            axis=1
        ),
        ["#9aa0a6", "#2e7d32", "#1f77b4"],
        "#2e7d32"
    ), use_container_width=True)
 
    # ---- Calculated results (manual formula) for the selected day ----------------
    ghi_calc_peak_watts = ghi_day_calc_df["Calculated Output (W)"].max()
    ghi_calc_day_kwh = ghi_day_calc_df["Calculated Output (W)"].sum() / 1000
 
    st.subheader("Calculated Results (Manual Formula) - GHI")
    g1, g2, g3 = st.columns(3)
    g1.metric("Peak output (day)", f"{ghi_calc_peak_watts:,.1f} W")
    g2.metric("Peak output (day)", f"{ghi_calc_peak_watts / 1000:,.3f} kW")
    g3.metric("Energy (day)", f"{ghi_calc_day_kwh:,.2f} kWh")
 
 
    st.caption(ghi_calc_result["formula"])

    ghi_p10_peak = ghi_day_calc_df["Calculated Output P10 (W)"].max()
    ghi_p90_peak = ghi_day_calc_df["Calculated Output P90 (W)"].max()
    ghi_p10_kwh = ghi_day_calc_df["Calculated Output P10 (W)"].sum() / 1000
    ghi_p90_kwh = ghi_day_calc_df["Calculated Output P90 (W)"].sum() / 1000
    st.caption(
        f"{ghi_calc_result['range_note']} For this day: peak {ghi_p10_peak:,.1f}–{ghi_p90_peak:,.1f} W, "
        f"energy {ghi_p10_kwh:,.2f}–{ghi_p90_kwh:,.2f} kWh."
    )
 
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
        st.info("Train a model on the Training page, or add a .joblib model to the models folder, to see the AI forecast.")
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
    # (a model file without a .json next to it does not record its training dates, so the overlap can't be checked)
    if trained_model["train_start"] is None:
        st.caption("This model's training dates are unknown, so make sure the uploaded record is not part of its training data.")
    elif forecast_result["test_start"] <= trained_model["train_end"] and forecast_result["test_end"] >= trained_model["train_start"]:
        st.warning("The uploaded record overlaps the days the model was trained on, so the accuracy below looks better than it really is.")

    # ---- Accuracy on days the model never saw ------------------------------------
    st.subheader("Forecast Accuracy (Test Days the Model Never Saw)")
    if trained_model["train_days"] is None:
        trained_on = f"Model: {trained_model['file']}. "
    else:
        trained_on = f"Trained on {trained_model['train_days']} days. "

    st.caption(
        f"{trained_on}"
        f"Tested on {forecast_result['test_days']} days from {forecast_result['test_start']:%d %b %Y} to {forecast_result['test_end']:%d %b %Y}. "
        f"Lower MAE is better."
    )

    metrics_df = pd.DataFrame(forecast_result["metrics"]).set_index("Method")
    st.dataframe(metrics_df, use_container_width=True)

    # ---- Search by day (test days only) ------------------------------------------
    forecast_df = pd.DataFrame(forecast_result["test_series"]).set_index("Time")
    forecast_kwh_df = pd.DataFrame(forecast_result["daily_kwh"]).set_index("Date")

    st.subheader("Forecast by Day")
    # Use the kept day if it is one of the test days, otherwise the first test day (for example after a different file or model is picked)
    kept_forecast_day = st.session_state.get("saved_forecast_date")
    if kept_forecast_day is None or not (forecast_df.index.min().date() <= kept_forecast_day <= forecast_df.index.max().date()):
        kept_forecast_day = forecast_df.index.min().date()

    forecast_date = st.date_input(
        "Select a day",
        value=kept_forecast_day,
        min_value=forecast_df.index.min().date(),
        max_value=forecast_df.index.max().date(),
        key="forecast_date"
    )
    st.session_state["saved_forecast_date"] = forecast_date

    forecast_day_df = forecast_df[forecast_df.index.normalize() == pd.Timestamp(forecast_date)]

    if forecast_day_df.empty:
        st.warning("No forecast data for that day.")
        st.stop()

    # ---- Chart: actual vs forecast GHI across the selected day -------------------
    # Only daylight hours (clearsky GHI above 50 W/m²) are forecast
    st.subheader(f"Forecast vs Actual GHI on {forecast_date:%d %b %Y}")
    # Colours are in the same order as the columns: clear sky, actual, AI forecast, Open-Meteo.
    # Open-Meteo is drawn as a dotted line, the rest are solid.
    forecast_columns = [
        "Clear Sky GHI (W/m²)",
        "Actual GHI (W/m²)",
        "AI Forecast GHI (W/m²)",
        "Open-Meteo Forecast GHI (W/m²)",
    ]
    forecast_colors = ["#87ceeb", "#0068c9", "#2e7d32", "#ff2b2b"]
    forecast_dashes = [[1, 0], [1, 0], [1, 0], [2, 4]]

    forecast_legend = alt.Legend(title=None, orient="bottom")
    st.altair_chart(
        alt.Chart(forecast_day_df[forecast_columns].reset_index()).transform_fold(
            forecast_columns, as_=["Series", "Value"]
        ).mark_line().encode(
            x=alt.X("Time:T", title=None),
            y=alt.Y("Value:Q", title=None),
            color=alt.Color(
                "Series:N",
                scale=alt.Scale(domain=forecast_columns, range=forecast_colors),
                legend=forecast_legend
            ),
            strokeDash=alt.StrokeDash(
                "Series:N",
                scale=alt.Scale(domain=forecast_columns, range=forecast_dashes),
                legend=forecast_legend
            )
        ),
        use_container_width=True
    )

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