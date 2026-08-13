import os
from datetime import date
import streamlit as st

from analysis import process_date_range, find_h5_files_in_range
from plots import (
    plot_power_levels,
    plot_noise_floors,
    plot_solar_flux_comparison,
    plot_mobile_band,
    plot_sunspots,
)
import solar_flux_public_report
from sunspot_data import get_sunspot_numbers

# Same root the Spectrum Monitoring Data Browser (spectrum-utilities repo)
# reads from. Defaults to the Windows UNC path for running on a Windows
# machine; on the Linux deployment server this must be overridden via
# SPECTRUM_BASE_DATA_DIR to the local mount point (e.g.
# /mnt/Storageserver/Data/Mission-Manager-Server/Default_sweep_mission/continuous_data)
# - reusing that env var name means it can share whatever value is already
# set for the Monitoring Browser's service on that server.
BASE_DIR = os.environ.get(
    "SPECTRUM_BASE_DATA_DIR",
    r"\\10.255.252.27\SpectrumData\Data\Mission-Manager-Server\Default_sweep_mission\continuous_data",
)
SITE_FOLDERS = [
    "Belfast-Computer-Science-Building",
    "Bristol-Bristol-Digital-Futures-Institute",
    "Bristol-HH-Wills-Physics-Laboratory",
    "Bristol-M-Shed",
    "Bristol-Sloane-Robinson-Building",
]

st.set_page_config(page_title="Solar Noise Automation", layout="wide")

st.title("☀️ Solar Noise Automation")
st.caption("Project JOINER · Smart Internet Lab")

# ------------------- Sidebar controls -------------------
with st.sidebar:
    st.header("Settings")

    site = st.selectbox("Site", SITE_FOLDERS, index=SITE_FOLDERS.index("Bristol-HH-Wills-Physics-Laboratory"))
    DATA_DIR = os.path.join(BASE_DIR, site)

    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start date", value=date.today())
    with col2:
        end_date = st.date_input("End date", value=date.today())

    local_paths, missing_dates = [], []
    if start_date > end_date:
        st.error("Start date must be on or before end date.")
    else:
        local_paths, missing_dates = find_h5_files_in_range(DATA_DIR, start_date, end_date)
        if local_paths:
            st.success(f"Found {len(local_paths)} file(s).")
        if missing_dates:
            st.warning(f"Spectrum data for some days doesn't exist: {', '.join(missing_dates)}")

    target_freq_mhz = st.number_input(
        "Target frequency (MHz)", min_value=1.0, max_value=20000.0,
        value=2800.0, step=1.0,
    )
    target_freq = target_freq_mhz * 1e6

    fetch_external = st.checkbox(
        "Fetch solar flux (spaceweather.gc.ca) and sunspot numbers (SILSO)",
        value=True,
        help="Requires internet access from wherever this app is running. Uncheck to skip if offline.",
    )

    has_files = bool(local_paths)
    run_btn = st.button("Run analysis", type="primary", disabled=not has_files)

# ------------------- Main area -------------------
if not has_files:
    st.info("Pick a site and a date range with data in the sidebar to get started.")
    st.stop()

if not run_btn:
    st.info(f"{len(local_paths)} file(s) ready. Click **Run analysis** in the sidebar.")
    st.stop()

# process_date_range NaN-fills any missing day within the range, matching
# the original solar_noise_analysis.py script.
with st.spinner("Parsing sweep data..."):
    results = process_date_range(DATA_DIR, start_date, end_date, target_freq)

dates = results["dates"]
st.success(f"Processed {len(dates)} day(s): {', '.join(dates)}")

if results["missing_dates"]:
    st.warning(
        f"Spectrum data for some days doesn't exist: {', '.join(results['missing_dates'])}"
    )

# ------------------- Fetch external data (optional) -------------------
flux_values = None
sunspot_dates, sunspot_values = None, None

if fetch_external:
    with st.spinner("Fetching solar flux data (Canada spaceweather)..."):
        try:
            flux_values = solar_flux_public_report.get_canada_values(dates)
        except Exception as e:
            st.warning(f"Could not fetch solar flux data: {e}")

    with st.spinner("Fetching sunspot numbers (SILSO)..."):
        try:
            sunspot_dates, sunspot_values = get_sunspot_numbers(min(dates), max(dates))
        except Exception as e:
            st.warning(f"Could not fetch sunspot numbers: {e}")

# ------------------- Summary table -------------------
st.subheader("Daily peak power summary")
table_rows = []
for i, d in enumerate(dates):
    peak_time = results["peak_pwr_perday_times"][i]
    table_rows.append({
        "Date": d,
        "Peak Power (dBm)": round(results["peak_pwr_perday"][i], 2),
        "Time of peak": peak_time.split(" ")[1].split(".")[0] if peak_time else "n/a",
        "F10.7 (SFU)": (
            round(flux_values[i * 3], 2) if flux_values and len(flux_values) > i * 3 else "n/a"
        ),
    })
st.dataframe(table_rows, use_container_width=True)

max_pwr = max(results["peak_pwr_perday"])
if max_pwr > -65:
    max_idx = results["peak_pwr_perday"].index(max_pwr)
    st.warning(f"⚡ Major solar activity was observed on **{dates[max_idx]}**.")
else:
    st.info("No major solar activity was observed during this period.")

# ------------------- Plots -------------------
# Order: Sunspot, Flux comparison, Power, Noise, Mobile band.
fig_sunspot = None
if sunspot_dates is not None and len(sunspot_dates) > 0:
    st.subheader("Sunspot numbers")
    fig_sunspot = plot_sunspots(sunspot_dates, sunspot_values, min(dates), max(dates))
    st.pyplot(fig_sunspot)
    st.caption("Figure 1 - Daily sunspot (values obtained from www.sidc.be)")
    st.divider()

fig_flux = None
if flux_values:
    st.subheader("Daily mean: JOINER power vs F10.7 index")
    fig_flux = plot_solar_flux_comparison(
        dates, results["mean_pwr_perday_17h"], results["mean_pwr_perday_20h"],
        results["mean_pwr_perday_23h"], flux_values,
    )
    st.pyplot(fig_flux)
    st.caption(
        f"Figure 2 - Daily mean solar flux: JOINER NSF power measurement (left y-axis) "
        f"vs F10.7 index (right y-axis), both at {target_freq/1e6} MHz"
    )
    st.divider()

st.subheader("Power levels")
fig_pwr = plot_power_levels(results["time_labels"], results["pwr_dbm"], target_freq)
st.pyplot(fig_pwr)
st.caption(
    f"Figure 3 - Mean power values at {target_freq/1e6} MHz with 100 MHz frequency span. "
    f"Recorded every minute."
)
st.divider()

st.subheader("Noise floors")
fig_noise = plot_noise_floors(
    results["time_labels"], results["max_noise_floor"], results["min_noise_floor"], target_freq
)
st.pyplot(fig_noise)
st.caption(
    f"Figure 4 - Maximum/Minimum noise floor values at {target_freq/1e6} MHz with 100 MHz "
    f"frequency span. Recorded every minute."
)
st.divider()

fig_mobile = None
if len(results["mobile_band_freq"]) > 0:
    st.subheader("UK mobile spectrum allocation")
    fig_mobile = plot_mobile_band(results["mobile_band_freq"], results["mobile_band_sweep"])
    st.pyplot(fig_mobile)
    st.caption(
        f"Figure 5 - Max. of noise level at 10 MHz - 2.9 GHz. "
        f"Recorded at {results['mobile_band_dt'].strftime('%Y-%m-%d %H:%M')}."
    )
