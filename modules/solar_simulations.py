"""
solar_simulations.py

PV output simulation driven ONLY by NSRDB clearsky GHI values, using pvlib
(https://pvlib-python.readthedocs.io), the standard open-source PV modelling library.

The simulation runs automatically over every clearsky GHI value in the uploaded file.
No month/day/hour or irradiance needs to be entered.

Model: NREL PVWatts, via pvlib
    1. Irradiance on the panel : clearsky GHI (from the NSRDB "Clearsky GHI" column)
    2. DC power                : pvlib.pvsystem.pvwatts_dc   (cell temp fixed at 25 C, gamma = 0,
                                 so there is no temperature effect)
    3. System losses           : P_dc * (1 - system_losses)
    4. DC -> AC                : pvlib.inverter.pvwatts      (PVWatts inverter model with clipping)

No temperature, wind, cloud or measured-GHI values are used.

ASSUMPTIONS
    * Clearsky GHI is used as the irradiance reaching the panel (low-tilt approximation).
    * Clearsky means a cloudless sky, so results are best-case output.
    * system_losses (default 14%) is the commonly quoted PVWatts default  [CHECK against
      the PVWatts v5 manual before presenting].

Requires: pip install pvlib
"""

from datetime import datetime

from pvlib import inverter, pvsystem

# ---- Constants ---------------------------------------------------------------
STC_CELL_TEMPERATURE = 25.0   # deg C, held constant so there is no temperature effect
INVERTER_NOMINAL_EFFICIENCY = 0.96
INVERTER_REFERENCE_EFFICIENCY = 0.9637


# ---- Physics (pvlib) ---------------------------------------------------------
def simulate_power(clearsky_ghi, panel_size_w, system_losses=0.14, dc_ac_ratio=1.1):
    """Clearsky GHI (W/m2) -> AC watts using pvlib's PVWatts functions."""
    if clearsky_ghi <= 0:
        return 0.0

    # DC power at STC cell temperature (gamma_pdc = 0 removes any temperature derating)
    # Positional arguments: (irradiance, cell temp, array size, gamma, reference temp).
    # Positional is used because pvlib renamed the first keyword between versions.
    pdc = pvsystem.pvwatts_dc(
        clearsky_ghi,
        STC_CELL_TEMPERATURE,
        panel_size_w,
        0.0,
        STC_CELL_TEMPERATURE,
    )

    # System losses (soiling, wiring, mismatch, etc.)
    pdc = pdc * (1 - system_losses)

    # PVWatts inverter. pdc0 here is the inverter's DC input rating:
    # AC nameplate = array size / DC-AC ratio, DC input rating = AC nameplate / nominal efficiency
    inverter_pac_rating = panel_size_w / dc_ac_ratio
    inverter_pdc0 = inverter_pac_rating / INVERTER_NOMINAL_EFFICIENCY
    pac = inverter.pvwatts(
        pdc,
        inverter_pdc0,
        INVERTER_NOMINAL_EFFICIENCY,
        INVERTER_REFERENCE_EFFICIENCY,
    )

    return max(0.0, float(pac))


# ---- Main function used by the app --------------------------------------------
def run_solar_simulation(clearsky_ghi, panel_size, system_losses=0.14,
                         dc_ac_ratio=1.1, timestep_hours=1.0):
    """
    Simulates PV output for every clearsky GHI value in clearsky_ghi.

    clearsky_ghi   : the "Clearsky GHI" list from parse_weather_data(), i.e. weather_data["Clearsky GHI"]
                     (a list of dicts with Year, Month, Day, Hour, Minute, Clearsky GHI)
    panel_size     : array size in W (STC)
    timestep_hours : length of each weather record in hours (NSRDB hourly data = 1.0)

    Returns a dict:
        irradiance        clearsky GHI at the moment of peak output (W/m2)
        output_watts      peak AC power across the whole file (W)
        output_kw         same in kW
        daily_kwh         average AC energy per day across the whole file (kWh)
        peak_time         dict (Year, Month, Day, Hour, Minute) of the peak output
        monthly_kwh       list of dicts (Month, Energy (kWh))
        yearly_series     list of dicts (Time, Output (W), Clearsky GHI (W/m²)) - every record
                          in the file in time order, for plotting the whole year
        hourly_profile    list of dicts (Hour, Average Output (W), Average Clearsky GHI (W/m²))
                          - average over every day in the file, for each hour of the day
        irradiance_curve  list of dicts (Irradiance (W/m²), Output (W))
        formula           text explaining the calculation at the peak moment (for st.caption)
    Returns None if the file has no clearsky GHI records.
    """
    records = clearsky_ghi
    if not records:
        return None

    total_wh = 0.0
    peak_pac = -1.0
    peak_record = None
    days = set()
    monthly_wh = {}
    yearly_series = []  # one entry per record: the full time series
    hourly_pac = {}     # hour of day -> sum of AC watts
    hourly_ghi = {}     # hour of day -> sum of clearsky GHI
    hourly_count = {}   # hour of day -> number of records

    for record in records:
        ghi = record["Clearsky GHI"]
        pac = simulate_power(ghi, panel_size, system_losses, dc_ac_ratio)
        energy_wh = pac * timestep_hours

        total_wh += energy_wh
        days.add((record["Year"], record["Month"], record["Day"]))
        monthly_wh[record["Month"]] = monthly_wh.get(record["Month"], 0.0) + energy_wh

        yearly_series.append({
            "Time": datetime(record["Year"], record["Month"], record["Day"],
                             record["Hour"], record["Minute"]),
            "Output (W)": round(pac, 1),
            "Clearsky GHI (W/m²)": ghi,
        })

        hour = record["Hour"]
        hourly_pac[hour] = hourly_pac.get(hour, 0.0) + pac
        hourly_ghi[hour] = hourly_ghi.get(hour, 0.0) + ghi
        hourly_count[hour] = hourly_count.get(hour, 0) + 1

        if pac > peak_pac:
            peak_pac = pac
            peak_record = record

    peak_ghi = peak_record["Clearsky GHI"]

    # Output vs irradiance curve
    curve = [
        {
            "Irradiance (W/m²)": level,
            "Output (W)": round(simulate_power(level, panel_size, system_losses, dc_ac_ratio), 1),
        }
        for level in range(0, 1201, 50)
    ]

    formula = (
        f"pvlib PVWatts at peak: {panel_size:,.0f} W × ({peak_ghi:,.0f} / 1000) × (1 − {system_losses:.2f}) "
        f"→ PVWatts inverter (DC/AC {dc_ac_ratio}) = {peak_pac:,.1f} W"
    )

    return {
        "irradiance": peak_ghi,
        "output_watts": peak_pac,
        "output_kw": peak_pac / 1000,
        "daily_kwh": total_wh / 1000 / len(days),
        "peak_time": {key: peak_record[key] for key in ("Year", "Month", "Day", "Hour", "Minute")},
        "monthly_kwh": [
            {"Month": month, "Energy (kWh)": round(wh / 1000, 2)}
            for month, wh in sorted(monthly_wh.items())
        ],
        "yearly_series": yearly_series,
        "hourly_profile": [
            {
                "Hour": hour,
                "Average Output (W)": round(hourly_pac[hour] / hourly_count[hour], 1),
                "Average Clearsky GHI (W/m²)": round(hourly_ghi[hour] / hourly_count[hour], 1),
            }
            for hour in sorted(hourly_count)
        ],
        "irradiance_curve": curve,
        "formula": formula,
    }


def run_ghi_simulation(ghi_records, panel_size, system_losses=0.14,
                       dc_ac_ratio=1.1, timestep_hours=1.0):
    """
    Simulates PV output (pvlib PVWatts) for every measured GHI value in ghi_records.
    Reuses simulate_power(); only the input column differs from run_solar_simulation().

    ghi_records = weather_data["GHI"] (list of dicts with Year, Month, Day, Hour, Minute, GHI)
    Returns None if the list is empty.
    """
    if not ghi_records:
        return None

    total_wh = 0.0
    peak_pac = -1.0
    peak_record = None
    days = set()
    yearly_series = []

    for record in ghi_records:
        ghi = record["GHI"]
        pac = simulate_power(ghi, panel_size, system_losses, dc_ac_ratio)

        total_wh += pac * timestep_hours
        days.add((record["Year"], record["Month"], record["Day"]))

        yearly_series.append({
            "Time": datetime(record["Year"], record["Month"], record["Day"],
                             record["Hour"], record["Minute"]),
            "Output (W)": round(pac, 1),
            "GHI (W/m²)": ghi,
        })

        if pac > peak_pac:
            peak_pac = pac
            peak_record = record

    peak_ghi = peak_record["GHI"]

    formula = (
        f"pvlib PVWatts at peak (GHI): {panel_size:,.0f} W × ({peak_ghi:,.0f} / 1000) × (1 − {system_losses:.2f}) "
        f"→ PVWatts inverter (DC/AC {dc_ac_ratio}) = {peak_pac:,.1f} W"
    )

    return {
        "irradiance": peak_ghi,
        "output_watts": peak_pac,
        "output_kw": peak_pac / 1000,
        "daily_kwh": total_wh / 1000 / len(days),
        "peak_time": {key: peak_record[key] for key in ("Year", "Month", "Day", "Hour", "Minute")},
        "yearly_series": yearly_series,
        "formula": formula,
    }
