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

import math
from datetime import datetime

STC_IRRADIANCE = 1000  # W/m^2, standard test condition used for panel ratings

# Typical real-world performance ratio range, used as the efficiency range band around the manual
# calculation. P10 = pessimistic end (PR 0.75), P90 = optimistic end (PR 0.90).
# NOTE: these are not statistical percentiles of measured data, just the usual
# 75-90% performance ratio range. Adjust here if your source quotes different numbers.
PERFORMANCE_RATIO_P10 = 0.75
PERFORMANCE_RATIO_P90 = 0.90


def calculate_solar_output(panel_size, irradiance, performance_ratio, peak_sun_hours):
    """
    panel_size        = total array rating at STC (W)
    irradiance        = current solar irradiance (W/m^2)
    performance_ratio = real-world loss factor (0-1)
    peak_sun_hours    = equivalent hours of 1000 W/m^2 sun per day

    Returns (output_watts, daily_kwh).
    """

    # ---- Calculations -----------------------------------------------------------
    output_watts = panel_size * (irradiance / STC_IRRADIANCE) * performance_ratio
    daily_kwh = (panel_size / 1000) * peak_sun_hours * performance_ratio

    return output_watts, daily_kwh


def calculate_output_range(panel_size, irradiance):
    """Returns (p10_watts, p90_watts) for one irradiance using the 0.75 / 0.90 performance ratios."""
    p10 = panel_size * (irradiance / STC_IRRADIANCE) * PERFORMANCE_RATIO_P10
    p90 = panel_size * (irradiance / STC_IRRADIANCE) * PERFORMANCE_RATIO_P90
    return p10, p90


def calculate_hourly_output(panel_size, performance_ratio, peak_sun_hours,
                            sunrise=6, sunset=18):
    """
    Returns a list of 24 values: average power (W) for each hour of the day
    (index 0 = 00:00-01:00). Each value is also the energy in Wh for that hour.

    Irradiance is modelled as a half-sine between sunrise and sunset, scaled
    so the daily total equals peak_sun_hours * 1000 Wh/m^2. The hourly outputs
    therefore sum to the same daily kWh as calculate_solar_output().
    """
    day_length = sunset - sunrise
    if day_length <= 0 or peak_sun_hours <= 0:
        return [0.0] * 24

    # Peak of the sine curve so that its area = peak_sun_hours * STC_IRRADIANCE
    g_max = peak_sun_hours * STC_IRRADIANCE * math.pi / (2 * day_length)

    hourly_watts = []
    for hour in range(24):
        start = max(hour, sunrise)
        end = min(hour + 1, sunset)
        if end <= start:
            hourly_watts.append(0.0)
            continue
        a0 = math.pi * (start - sunrise) / day_length
        a1 = math.pi * (end - sunrise) / day_length
        # Exact integral of the sine over this hour -> irradiation in Wh/m^2
        irradiation = g_max * (day_length / math.pi) * (math.cos(a0) - math.cos(a1))
        hourly_watts.append(panel_size * (irradiation / STC_IRRADIANCE) * performance_ratio)

    return hourly_watts


def calculate_clearsky_output(clearsky_ghi, panel_size, performance_ratio, timestep_hours=1.0):
    """
    Manual calculation (no pvlib) of PV output for every clearsky GHI value in the file.

    clearsky_ghi      = the "Clearsky GHI" list from parse_weather_data(), i.e.
                        weather_data["Clearsky GHI"]
                        (a list of dicts with Year, Month, Day, Hour, Minute, Clearsky GHI)
    panel_size        = total array rating at STC (W)
    performance_ratio = real-world loss factor (0-1)
    timestep_hours    = length of each weather record in hours (NSRDB hourly data = 1.0)

    Uses the same formula as calculate_solar_output():
        P (W) = panel_size * (GHI / 1000) * performance_ratio

    Returns a dict:
        output_watts   peak power across the whole file (W)
        output_kw      same in kW
        daily_kwh      average energy per day across the whole file (kWh)
        peak_time      dict (Year, Month, Day, Hour, Minute) of the peak output
        series         list of dicts (Time, Calculated Output (W), Calculated Output P10 (W),
                       Calculated Output P90 (W), Clearsky GHI (W/m²)), every record in
                       time order, for plotting
        daily_kwh_p10 / daily_kwh_p90   average daily energy at the 0.75 / 0.90 performance ratios
        range_note     text describing the efficiency range band (for st.caption)
        formula        text explaining the calculation at the peak moment (for st.caption)
    Returns None if the list is empty.
    """
    if not clearsky_ghi:
        return None

    total_wh = 0.0
    total_wh_p10 = 0.0
    total_wh_p90 = 0.0
    peak_watts = -1.0
    peak_record = None
    days = set()
    series = []

    for record in clearsky_ghi:
        ghi = record["Clearsky GHI"]
        watts = panel_size * (ghi / STC_IRRADIANCE) * performance_ratio if ghi > 0 else 0.0

        p10_watts = 0.0
        p90_watts = 0.0
        if ghi > 0:
            p10_watts, p90_watts = calculate_output_range(panel_size, ghi)

        total_wh += watts * timestep_hours
        total_wh_p10 += p10_watts * timestep_hours
        total_wh_p90 += p90_watts * timestep_hours
        days.add((record["Year"], record["Month"], record["Day"]))

        series.append({
            "Time": datetime(record["Year"], record["Month"], record["Day"],
                             record["Hour"], record["Minute"]),
            "Calculated Output (W)": round(watts, 1),
            "Calculated Output P10 (W)": round(p10_watts, 1),
            "Calculated Output P90 (W)": round(p90_watts, 1),
            "Clearsky GHI (W/m²)": ghi,
        })

        if watts > peak_watts:
            peak_watts = watts
            peak_record = record

    peak_ghi = peak_record["Clearsky GHI"]

    formula = (
        f"Manual calculation at peak: {panel_size:,.0f} W × ({peak_ghi:,.0f} / 1000) × "
        f"{performance_ratio:.2f} = {peak_watts:,.1f} W"
    )

    range_note = (
        f"Efficiency range: performance ratio {PERFORMANCE_RATIO_P10:.2f} to "
        f"{PERFORMANCE_RATIO_P90:.2f}, i.e. {PERFORMANCE_RATIO_P10 * 100:.0f}–{PERFORMANCE_RATIO_P90 * 100:.0f}% "
        f"of the ideal output."
    )

    return {
        "output_watts": peak_watts,
        "output_kw": peak_watts / 1000,
        "daily_kwh": total_wh / 1000 / len(days),
        "daily_kwh_p10": total_wh_p10 / 1000 / len(days),
        "daily_kwh_p90": total_wh_p90 / 1000 / len(days),
        "peak_time": {key: peak_record[key] for key in ("Year", "Month", "Day", "Hour", "Minute")},
        "series": series,
        "range_note": range_note,
        "formula": formula,
    }


def calculate_ghi_output(ghi_records, panel_size, performance_ratio, timestep_hours=1.0):
    """
    Manual calculation (no pvlib) of PV output for every measured GHI value in the file.
    Same formula and return shape as calculate_clearsky_output(), but reads the
    "GHI" key instead of "Clearsky GHI".

    ghi_records = weather_data["GHI"] (list of dicts with Year, Month, Day, Hour, Minute, GHI)
    Returns None if the list is empty.
    """
    if not ghi_records:
        return None

    total_wh = 0.0
    total_wh_p10 = 0.0
    total_wh_p90 = 0.0
    peak_watts = -1.0
    peak_record = None
    days = set()
    series = []

    for record in ghi_records:
        ghi = record["GHI"]
        watts = panel_size * (ghi / STC_IRRADIANCE) * performance_ratio if ghi > 0 else 0.0

        p10_watts = 0.0
        p90_watts = 0.0
        if ghi > 0:
            p10_watts, p90_watts = calculate_output_range(panel_size, ghi)

        total_wh += watts * timestep_hours
        total_wh_p10 += p10_watts * timestep_hours
        total_wh_p90 += p90_watts * timestep_hours
        days.add((record["Year"], record["Month"], record["Day"]))

        series.append({
            "Time": datetime(record["Year"], record["Month"], record["Day"],
                             record["Hour"], record["Minute"]),
            "Calculated Output (W)": round(watts, 1),
            "Calculated Output P10 (W)": round(p10_watts, 1),
            "Calculated Output P90 (W)": round(p90_watts, 1),
            "GHI (W/m²)": ghi,
        })

        if watts > peak_watts:
            peak_watts = watts
            peak_record = record

    peak_ghi = peak_record["GHI"]

    formula = (
        f"Manual calculation at peak (GHI): {panel_size:,.0f} W × ({peak_ghi:,.0f} / 1000) × "
        f"{performance_ratio:.2f} = {peak_watts:,.1f} W"
    )

    range_note = (
        f"Efficiency range: performance ratio {PERFORMANCE_RATIO_P10:.2f} to "
        f"{PERFORMANCE_RATIO_P90:.2f}, i.e. {PERFORMANCE_RATIO_P10 * 100:.0f}–{PERFORMANCE_RATIO_P90 * 100:.0f}% "
        f"of the ideal output."
    )

    return {
        "output_watts": peak_watts,
        "output_kw": peak_watts / 1000,
        "daily_kwh": total_wh / 1000 / len(days),
        "daily_kwh_p10": total_wh_p10 / 1000 / len(days),
        "daily_kwh_p90": total_wh_p90 / 1000 / len(days),
        "peak_time": {key: peak_record[key] for key in ("Year", "Month", "Day", "Hour", "Minute")},
        "series": series,
        "range_note": range_note,
        "formula": formula,
    }