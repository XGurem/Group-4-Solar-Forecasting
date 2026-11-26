"""
SolarCast AI - Streamlit Forecast Dashboard & What-If Simulator
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.forecaster import (
    JAMAICA_SITES,
    STC_IRRADIANCE,
    train_and_evaluate_forest,
)


def _render_forecast_chart(day_df: pd.DataFrame, site_name: str, selected_date) -> None:
    """Renders a cohesive Plotly chart with plenty of vertical spacing so nothing clips."""
    hours = day_df["timestamp"].dt.strftime("%H:%M")

    fig = go.Figure()

    # 1. Clear-Sky Potential (Solar Amber)
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=day_df["clear_sky_kw"],
            mode="lines",
            name="Clear-Sky Potential (kW)",
            line=dict(color="#F59E0B", width=2.5),
        )
    )

    # 2. Random Forest Forecast (Sky Cyan) with shaded cloud-loss gap to Clear-Sky
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=day_df["rf_forecast_kw"],
            mode="lines+markers",
            name="Random Forest Forecast (kW)",
            line=dict(color="#38BDF8", width=3),
            marker=dict(size=5),
            fill="tonexty",
            fillcolor="rgba(245, 158, 11, 0.12)",
        )
    )

    # 3. Irradiance-Only Baseline (Muted Dashed)
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=day_df["baseline_kw"],
            mode="lines",
            name="Irradiance Baseline (kW)",
            line=dict(color="#94A3B8", width=2, dash="dash"),
        )
    )

    # 4. Simulated Ground Truth (Emerald Dotted)
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=day_df["simulated_actual_kw"],
            mode="lines",
            name="Simulated Actual Output (kW)",
            line=dict(color="#34D399", width=2, dash="dot"),
        )
    )

    fig.update_layout(
        xaxis_title="Time of Day",
        yaxis_title="Power Output (kW)",
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
        ),
        margin=dict(l=40, r=20, t=35, b=90),
        height=400,
    )
    st.plotly_chart(fig, use_container_width=True)


def show_dashboard() -> None:
    st.title("SolarCast AI — Grid Solar Forecaster")
    st.caption(
        "Hour-by-hour PV power prediction, clear-sky cloud gap analysis, and Random Forest vs. baseline evaluation."
    )

    # ---- Sidebar: Site, Date & Array Inputs ---------------------------------
    with st.sidebar:
        st.subheader("1. Site & System Configuration")
        site_name = st.selectbox("Jamaican Site", list(JAMAICA_SITES.keys()))

        panel_size = st.number_input(
            "Total Array Capacity (W)",
            min_value=500.0,
            max_value=50_000_000.0,
            value=50_000.0,  # 50 kW default commercial/feeder array
            step=5_000.0,
            help="Total rated DC wattage of the PV installation (e.g., 50,000 W = 50 kW).",
        )

        performance_ratio = st.slider(
            "Performance Ratio (PR)",
            min_value=0.60,
            max_value=0.95,
            value=0.80,
            step=0.01,
            help="Accounts for inverter, wiring, dust, and mismatch losses (typically 0.75–0.85).",
        )

        n_estimators = st.slider(
            "Random Forest Trees",
            min_value=50,
            max_value=300,
            value=150,
            step=25,
        )

    # ---- Train / Fetch Cached Forecast Results ------------------------------
    _, test_df, metrics, importances = train_and_evaluate_forest(
        site_name=site_name,
        panel_watts=panel_size,
        performance_ratio=performance_ratio,
        n_estimators=n_estimators,
    )

    available_dates = sorted(test_df["date"].unique())
    with st.sidebar:
        st.subheader("2. Forecast Day")
        selected_date = st.selectbox(
            "Select Unseen Test Day",
            available_dates,
            index=len(available_dates) - 1,
        )

    day_df = test_df[test_df["date"] == selected_date].copy().reset_index(drop=True)

    # ---- Daily KPI Metrics --------------------------------------------------
    daily_clear_kwh = day_df["clear_sky_kw"].sum()
    daily_rf_kwh = day_df["rf_forecast_kw"].sum()
    daily_actual_kwh = day_df["simulated_actual_kw"].sum()
    cloud_loss_kwh = max(0.0, daily_clear_kwh - daily_rf_kwh)
    cloud_loss_pct = (cloud_loss_kwh / daily_clear_kwh * 100.0) if daily_clear_kwh > 0 else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "Forecast Daily Energy",
        f"{daily_rf_kwh:,.1f} kWh",
        delta=f"{daily_rf_kwh - daily_actual_kwh:+.1f} kWh vs simulated",
    )
    m2.metric(
        "Clear-Sky Potential",
        f"{daily_clear_kwh:,.1f} kWh",
    )
    m3.metric(
        "Expected Cloud Loss",
        f"-{cloud_loss_kwh:,.1f} kWh",
        delta=f"-{cloud_loss_pct:.1f}% vs clear-sky",
        delta_color="inverse",
    )
    m4.metric(
        "Model Daily MAE (Test Set)",
        f"{metrics['rf_daily_mae_kwh']:.2f} kWh",
        delta=f"{metrics['rf_daily_mae_kwh'] - metrics['baseline_daily_mae_kwh']:+.2f} kWh vs baseline",
        delta_color="inverse",
    )

    # ---- Primary Time-Series Forecast Chart ---------------------------------
    st.divider()
    st.subheader(f"Hourly Solar Output Forecast - {site_name} ({selected_date:%Y-%m-%d}")
    _render_forecast_chart(day_df, site_name, selected_date)

    # ---- Dispatcher Operational Callout -------------------------------------
    peak_cloud_row = day_df.loc[day_df["cloud_cover"].idxmax()]
    if cloud_loss_pct >= 30.0:
        st.warning(
            f"**Grid Dispatcher Advisory:** Heavy cloud attenuation projected (-{cloud_loss_pct:.1f}% below clear-sky), "
            f"peaking around **{peak_cloud_row['timestamp'].strftime('%H:%M')}** ({peak_cloud_row['cloud_cover']:.0f}% cloud cover). "
            "Schedule spinning reserves or battery discharge capacity."
        )
    elif cloud_loss_pct >= 15.0:
        st.info(
            f"**Grid Dispatcher Advisory:** Moderate variable cloud cover (-{cloud_loss_pct:.1f}% vs clear-sky), "
            f"highest near **{peak_cloud_row['timestamp'].strftime('%H:%M')}** ({peak_cloud_row['cloud_cover']:.0f}% cloud cover). "
            "Monitor afternoon ramp rates."
        )
    else:
        st.success(
            f"**Grid Dispatcher Advisory:** Mostly clear-sky conditions expected (-{cloud_loss_pct:.1f}% cloud loss). "
            "High solar availability through midday peak."
        )

    # ---- Tabs: Model Diagnostics & Single-Point Calculator ------------------
    tab_eval, tab_table, tab_calc = st.tabs(
        ["Model Evaluation & Feature Importance", "Hourly Forecast Table", "Quick Point Calculator"]
    )

    with tab_eval:
        c1, c2 = st.columns([1, 1.4])
        with c1:
            st.markdown("#### Holdout Test Set Performance")
            eval_df = pd.DataFrame(
                {
                    "Model": ["Irradiance Baseline", "Random Forest"],
                    "Hourly MAE (kW)": [
                        round(metrics["baseline_hourly_mae"], 3),
                        round(metrics["rf_hourly_mae"], 3),
                    ],
                    "Daily Energy MAE (kWh)": [
                        round(metrics["baseline_daily_mae_kwh"], 2),
                        round(metrics["rf_daily_mae_kwh"], 2),
                    ],
                }
            )
            st.dataframe(eval_df, use_container_width=True, hide_index=True)
            st.caption(
                f"Evaluated chronologically on {metrics['test_days']} unseen days "
                f"after training on {metrics['train_days']} prior days."
            )
        with c2:
            st.markdown("#### Top Random Forest Features")
            st.bar_chart(importances.head(8))

    with tab_table:
        display_df = day_df[
            [
                "timestamp",
                "ghi",
                "cloud_cover",
                "temperature",
                "clear_sky_kw",
                "baseline_kw",
                "rf_forecast_kw",
                "simulated_actual_kw",
            ]
        ].copy()
        display_df["timestamp"] = display_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M")
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    with tab_calc:
        st.markdown("#### Instantaneous Panel Output Check")
        col1, col2 = st.columns(2)
        with col1:
            irradiance = st.number_input(
                "Solar irradiance (W/m²)",
                min_value=0.0,
                max_value=1500.0,
                value=800.0,
                step=50.0,
            )
        with col2:
            peak_sun_hours = st.number_input(
                "Peak sun hours per day",
                min_value=0.0,
                max_value=12.0,
                value=5.5,
                step=0.5,
            )
        output_kw = (panel_size * (irradiance / STC_IRRADIANCE) * performance_ratio) / 1000.0
        est_daily_kwh = (panel_size / 1000.0) * peak_sun_hours * performance_ratio
        k1, k2 = st.columns(2)
        k1.metric("Instantaneous Output", f"{output_kw:,.2f} kW")
        k2.metric("Peak-Sun-Hours Estimate", f"{est_daily_kwh:,.2f} kWh")
