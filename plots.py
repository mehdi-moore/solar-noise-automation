"""
Plotting functions, adapted from solar_noise_analysis.py to return matplotlib
Figure objects (for Streamlit rendering) instead of only saving PNGs directly.
"""
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

# Figures were scaled to 70% of their original (12, 8) / (10, 5) inch size;
# these scale matplotlib's default font sizes (title 12, label/tick/legend 10,
# mobile-band annotation 8) by the same 0.7 factor to keep the original
# text-to-plot proportions.
TITLE_SIZE = 8.4
LABEL_SIZE = 7.0
TICK_SIZE = 7.0
LEGEND_SIZE = 7.0
BAND_LABEL_SIZE = 5.6

UK_MOBILE_BANDS = [
    (694e6, 790e6, "700", "#FF6B6B"),
    (791e6, 862e6, "800", "#FFB347"),
    (880e6, 960e6, "900", "#FFD700"),
    (1427e6, 1452e6, "1.4G", "#90EE90"),
    (1710e6, 1880e6, "1.8G", "#87CEEB"),
    (1920e6, 2170e6, "2.1G", "#DDA0DD"),
    (2300e6, 2400e6, "2.3G", "#F08080"),
    (2496e6, 2690e6, "2.6G", "#98FB98"),
]


def plot_power_levels(time_labels, pwr_dbm, target_freq):
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    x = list(range(len(time_labels)))
    ax.plot(x, pwr_dbm, color="blue", linewidth=1)
    step = max(1, len(x) // 10)
    ax.set_xticks(range(0, len(x), step))
    ax.set_xticklabels([time_labels[i] for i in range(0, len(x), step)], rotation=90, fontsize=TICK_SIZE)
    ax.set_title(f"Power Levels at {target_freq/1e6} MHz", fontsize=TITLE_SIZE)
    ax.set_ylabel("Power (dBm)", fontsize=LABEL_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    ax.grid(True, linestyle="--", alpha=0.7)
    if len(pwr_dbm) > 1:
        ax.set_xlim(0, len(pwr_dbm) - 1)
    fig.tight_layout()
    return fig


def plot_noise_floors(time_labels, max_noise_floor, min_noise_floor, target_freq):
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    x = list(range(len(time_labels)))
    ax.plot(x, max_noise_floor, color="red", linestyle="-", linewidth=1.5, label="Max Noise Floor")
    ax.plot(x, min_noise_floor, color="green", linestyle="--", linewidth=1.5, label="Min Noise Floor")
    step = max(1, len(x) // 10)
    ax.set_xticks(range(0, len(x), step))
    ax.set_xticklabels([time_labels[i] for i in range(0, len(x), step)], rotation=90, fontsize=TICK_SIZE)
    ax.set_title(f"Noise Floors at {target_freq/1e6} MHz", fontsize=TITLE_SIZE)
    ax.set_ylabel("Noise Floor (dBm)", fontsize=LABEL_SIZE)
    ax.set_xlabel("Time", fontsize=LABEL_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    ax.grid(True, linestyle="--", alpha=0.7)
    if len(min_noise_floor) > 1:
        ax.set_xlim(0, len(min_noise_floor) - 1)
    ax.legend(fontsize=LEGEND_SIZE)
    fig.tight_layout()
    return fig


def plot_solar_flux_comparison(dates, mean_pwr_17h, mean_pwr_20h, mean_pwr_23h, flux_values):
    hours = [17, 20, 23]
    x_combined = [datetime.strptime(f"{d} {h}:00", "%Y-%m-%d %H:%M") for d in dates for h in hours]
    y_combined = [v for trio in zip(mean_pwr_17h, mean_pwr_20h, mean_pwr_23h) for v in trio]
    y_flux = [v for trio in zip(*[iter(flux_values)] * 3) for v in trio]

    fig, ax1 = plt.subplots(figsize=(8.4, 5.6))
    ax1.plot(x_combined, y_combined, color="tab:orange", marker="o")
    ax1.set_xlabel("Date", fontsize=LABEL_SIZE)
    ax1.set_ylabel("Power (dBm)", color="tab:orange", fontsize=LABEL_SIZE)
    ax1.tick_params(axis="y", labelcolor="tab:orange", labelsize=TICK_SIZE)
    ax1.tick_params(axis="x", labelsize=TICK_SIZE)
    ax1.xaxis.set_major_locator(mdates.DayLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    ax1.xaxis.set_minor_locator(mdates.HourLocator(byhour=hours))
    plt.setp(ax1.get_xticklabels(), rotation=45, ha="right")

    ax2 = ax1.twinx()
    ax2.plot(x_combined, y_flux, color="tab:green", marker="o", linestyle="-")
    ax2.set_ylabel("Observed Flux (SFU)", color="tab:green", fontsize=LABEL_SIZE)
    ax2.tick_params(axis="y", labelcolor="tab:green", labelsize=TICK_SIZE)
    fig.tight_layout()
    return fig


def plot_mobile_band(mobile_band_freq, mobile_band_sweep):
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.set_title("UK Mobile Spectrum Allocation (10MHz - 2.85GHz)", fontsize=TITLE_SIZE)
    ax.set_ylabel("Power (dBm)", fontsize=LABEL_SIZE)
    ax.tick_params(labelsize=TICK_SIZE)
    ax.grid(True, linestyle="--", alpha=0.7)
    ax.plot(mobile_band_freq, mobile_band_sweep, color="blue", linewidth=1)

    y_min, y_max = ax.get_ylim()
    for start, end, label, color in UK_MOBILE_BANDS:
        ax.axvspan(start, end, alpha=0.25, color=color, zorder=0)
        ax.text(
            (start + end) / 2, y_max - (y_max - y_min) * 0.05,
            label, ha="center", va="top", fontsize=BAND_LABEL_SIZE, fontweight="bold", color="black",
        )
    fig.tight_layout()
    return fig


def plot_sunspots(dates, values, start_date, end_date):
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.plot(dates, values, marker="o", linestyle="-", linewidth=2, markersize=6)
    ax.set_title(f"Sunspot Numbers from {start_date} to {end_date}", fontsize=TITLE_SIZE)
    ax.set_xlabel("Date", fontsize=LABEL_SIZE)
    ax.set_ylabel("Sunspot Number", fontsize=LABEL_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    ax.grid(True, linestyle="--", alpha=0.7)
    plt.setp(ax.get_xticklabels(), rotation=90, fontsize=TICK_SIZE)
    fig.tight_layout()
    return fig
