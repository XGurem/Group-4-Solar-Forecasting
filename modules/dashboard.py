import streamlit as st
import pandas as pd
import sklearn as sk


# Solar panel output from solar irradiance alone.

# Core formula:
#     P (watts) = G * A * efficiency * performance_ratio

#     G                 = solar irradiance (W/m^2)
#     A                 = total panel area (m^2)
#     efficiency        = panel efficiency, e.g. 0.20 for 20%
#     performance_ratio = real-world losses (wiring, inverter, dust, etc.),
#                         typically 0.75 - 0.90

# Energy over a period:
#     E (kWh) = P (kW) * hours
#     or, with "peak sun hours" (PSH):  E (kWh/day) = G_stc(1 kW/m^2) * PSH * A * eff * PR

STC_IRRADIANCE = 1000  # W/m^2, standard test condition used for panel ratings




def show_dashboard():

    st.title("Solar Energy Forecaster")
    st.subheader("Solar Panel Output Calculator")
    st.caption("Estimates output from solar irradiance.")


    panel_size = st.number_input(
        label = "Total Panel Wattage(W)",
        min_value = 0.0,
        value = None,
        placeholder = "Enter panel array's peak total watt generation..."                       
    )

    if panel_size is None or panel_size < 0:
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

    # ---- Calculations -----------------------------------------------------------
    output_watts = panel_size * (irradiance / STC_IRRADIANCE) * performance_ratio
    daily_kwh = (panel_size / 1000) * peak_sun_hours * performance_ratio

    # ---- Results ----------------------------------------------------------------
    st.subheader("Results")
    m1, m2, m3 = st.columns(3)
    m1.metric("Power output", f"{output_watts:,.1f} W")
    m2.metric("Power output", f"{output_watts / 1000:,.3f} kW")
    m3.metric("Daily energy", f"{daily_kwh:,.2f} kWh")

    # ---- Chart: output across irradiance levels ---------------------------------
    st.subheader("Output vs Irradiance")
    levels = list(range(0, 1201, 50))
    chart_df = pd.DataFrame(
        {
            "Irradiance (W/m²)": levels,
            "Output (W)": [panel_size * (g / STC_IRRADIANCE) * performance_ratio for g in levels],
        }
    ).set_index("Irradiance (W/m²)")
    st.line_chart(chart_df)

    st.caption(
        f"Formula: {panel_size:,.0f} W × ({irradiance:,.0f} / 1000) × {performance_ratio:.2f} "
        f"= {output_watts:,.1f} W"
    )

    