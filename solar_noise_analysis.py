import os
import glob
from pathlib import Path
import h5py
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta, timezone
import write_report as write_report
import solar_flux_public_report as solar_flux_public_report
from sunspot_data import get_sunspot_numbers


# this code assumes data are collected on 1 min intervals, i.e., every day we collect 24x60(=1440) points of data

plot_flg = True
start_date = '2026-07-31'
end_date = '2026-08-02'
target_freq = 2.8e9
data_dir = "data"
start = datetime.strptime(start_date, '%Y-%m-%d')
end = datetime.strptime(end_date, '%Y-%m-%d')
delta = end - start
dates = [(start + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(delta.days + 1)]
print(dates)

idx_target_frq = None
pwr_dbm = []
mean_pwr_perday = []
peak_pwr_perday = []
peak_pwr_perday_times = []
mean_pwr_perday_17h = []
mean_pwr_perday_20h = []
mean_pwr_perday_23h = []
time_labels = []
max_noise_floor=[]
min_noise_floor=[]
missing_dates = []
peak_noise_pwr_period = -10000000
mobile_band_sweep = []
mobile_band_freq  = []
mobile_band_dt    = []
for date in  dates:
    print(datetime.strptime(date, '%Y-%m-%d'))
    pwr_dbm_day = []
    pwr_dbm_day_times = []
    peak_pwr_day = []
    pwr_dbm_day_17h = []  # initialise alongside pwr_dbm_day = []
    pwr_dbm_day_20h = []
    pwr_dbm_day_23h = []

    year, month, day = date.split("-")
    dir_path = os.path.join(data_dir, year, month, day)
    matches = (
        glob.glob(os.path.join(dir_path, "sweep_Default_sweep_mission_continuous_data*"))+
        glob.glob(os.path.join(dir_path, "sweep_Joiner-Physics-Building-Bristol*.h5")) +
        glob.glob(os.path.join(dir_path, "sweep_Near_continous_data_jk_continous_data_Joiner-Physics-Building-Bristol*.h5"))
    )
    if matches:
        h5_name = matches[0] 
    else:
        h5_name = None

    if h5_name is None or not os.path.exists(h5_name):
        missing_dates.append(date)
        pwr_dbm_day.extend([float('nan')] * 1440)
        pwr_dbm.extend([float('nan')] * 1440)
        max_noise_floor.extend([float('nan')] * 1440)
        min_noise_floor.extend([float('nan')] * 1440)
        time_labels.extend((datetime.strptime(date, '%Y-%m-%d') + timedelta(minutes=i)).strftime('%d %B %Y, %H:%M:%S') for i in range(1440))
        mean_pwr_perday.append(float('nan'))
        peak_pwr_perday.append(float('nan'))
        peak_pwr_perday_times.append(None)
        pwr_dbm_day_17h.append('nan')
        pwr_dbm_day_20h.append('nan')
        pwr_dbm_day_23h.append('nan')
        mean_pwr_perday_17h.append(float('nan'))
        mean_pwr_perday_20h.append(float('nan'))
        mean_pwr_perday_23h.append(float('nan'))
    else:
        with h5py.File(h5_name, 'r') as h5f:
            timestamps    = h5f["columns/timestamp"][:]
            start_freqs   = h5f["columns/start_frequency"][:]
            end_freqs     = h5f["columns/end_frequency"][:]
            power_matrix  = h5f["arrays/values"][:]
            max_nf_matrix = h5f["arrays/max_noise_floor"][:]
            min_nf_matrix = h5f["arrays/min_noise_floor"][:]

        prev_minute = 0
        for i in range(len(timestamps)):
            dt = datetime.fromisoformat(timestamps[i].decode("utf-8"))
            #dt = datetime.fromtimestamp(float(timestamps[i]), tz=timezone.utc)
            current_minute = (dt.hour, dt.minute)
            if current_minute == prev_minute:  #process one capture per min (if there is more than one capture per min)
                continue
            prev_minute = current_minute
            formatted_dt = dt.strftime('%Y-%m-%d %H:%M:%S.%f')  # matches old '_repr' without ' UTC' suffix
            start_freq = start_freqs[i]
            end_freq = end_freqs[i]
            values = power_matrix[i]
            max_nf_row = max_nf_matrix[i]
            min_nf_row = min_nf_matrix[i]
            n_freq_bins = len(values)
            freq_list = np.linspace(start_freq, end_freq, n_freq_bins) # Create the frequency scale and find the closest index
            idx_target_frq = np.argmin(np.abs(freq_list - target_freq))
            pwr_dbm_day.append(values[idx_target_frq])
            pwr_dbm_day_times.append(formatted_dt)
            pwr_dbm.append(values[idx_target_frq])
            max_noise_floor.append(max_nf_row[idx_target_frq])
            min_noise_floor.append(min_nf_row[idx_target_frq])
            time_labels.append(formatted_dt)
            if max_noise_floor[-1] > peak_noise_pwr_period:
                peak_noise_pwr_period = max_noise_floor[-1]
                idx_10MHz   = np.argmin(np.abs(freq_list - 10e6))
                idx_2900MHz = np.argmin(np.abs(freq_list - 2.9e9))
                mobile_band_sweep = max_nf_row[idx_10MHz:idx_2900MHz]
                mobile_band_freq  = freq_list[idx_10MHz:idx_2900MHz]
                mobile_band_dt    = dt

            if dt.hour == 17:
                pwr_dbm_day_17h.append(values[idx_target_frq])
            if dt.hour == 20:
                pwr_dbm_day_20h.append(values[idx_target_frq])
            if dt.hour == 23:
                pwr_dbm_day_23h.append(values[idx_target_frq])
        mean_pwr_perday.append(np.mean(pwr_dbm_day))
        peak_idx = np.argmax(pwr_dbm_day)
        peak_pwr_perday.append(pwr_dbm_day[peak_idx])
        peak_pwr_perday_times.append(pwr_dbm_day_times[peak_idx])
        mean_pwr_perday_17h.append(np.mean(pwr_dbm_day_17h))
        mean_pwr_perday_20h.append(np.mean(pwr_dbm_day_20h))
        mean_pwr_perday_23h.append(np.mean(pwr_dbm_day_23h))

solar_flux_values_canada_18oclock = solar_flux_public_report.get_canada_values(dates)

if plot_flg:
    base_plot_name = f"{start_date}_{end_date}_freq{target_freq/1e6:.2f}MHz.png"
    os.makedirs('results/plots', exist_ok=True)

    # plot power levels

    # plot power levels
    filename_pwr = f"results/plots/power_levels_{base_plot_name}"
    plt.figure(figsize=(12, 8))
    x = list(range(len(time_labels)))
    plt.plot(x, pwr_dbm, color='blue', linewidth=1)
    plt.xticks(
        range(0, len(x), 200),
        [time_labels[i] for i in range(0, len(x), 200)],
        rotation=90
    )
    plt.title(f"Power Levels at {target_freq/1e6} MHz")
    plt.ylabel("Power (dBm)")
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.xlim(0, len(pwr_dbm) - 1)
    plt.savefig(filename_pwr, dpi=300, bbox_inches='tight')  # adjust dpi/bbox as needed
    #plt.show()

    # plot noise floors
    filename_noise = f"results/plots/noise_floors_{base_plot_name}"
    plt.figure(figsize=(12, 8))

    x = list(range(len(time_labels)))

    plt.plot(x, max_noise_floor, color='red', linestyle='-', linewidth=1.5, label='Max Noise Floor')
    plt.plot(x, min_noise_floor, color='green', linestyle='--', linewidth=1.5, label='Min Noise Floor')

    plt.xticks(
        range(0, len(x), 200),
        [time_labels[i] for i in range(0, len(x), 200)],
        rotation=90
    )

    plt.title(f"Noise Floors at {target_freq/1e6} MHz")
    plt.ylabel("Noise Floor (dBm)")
    plt.xlabel("Time")
    plt.grid(True, linestyle='--', alpha=0.7)

    plt.xlim(0, len(min_noise_floor) - 1)
    plt.legend()

    plt.savefig(filename_noise, dpi=300, bbox_inches='tight')



    # mean solar flux - comparison (JOINER vs Canada Observatory)
    filename_solar_flux = f"results/plots/solar_flux_{base_plot_name}"
    fig, ax1 = plt.subplots(figsize=(12, 8))

    # Build datetime x-axis so overnight gaps are proportionally wider
    hours = [17, 20, 23]
    x_combined = []
    for date in dates:
        for hour in hours:
            x_combined.append(datetime.strptime(f"{date} {hour}:00", "%Y-%m-%d %H:%M") )

    y_combined = [val for trio in zip(mean_pwr_perday_17h, mean_pwr_perday_20h, mean_pwr_perday_23h) for val in trio]
    y_flux     = [val for trio in zip(*[iter(solar_flux_values_canada_18oclock)]*3) for val in trio]  # same shape

    ax1.plot(x_combined, y_combined, color='tab:orange', marker='o')
    ax1.set_xlabel('Date')
    ax1.set_ylabel('Power (dBm)', color='tab:orange')
    ax1.tick_params(axis='y', labelcolor='tab:orange')

    # Format x-axis: one label per day, rotated
    ax1.xaxis.set_major_locator(mdates.DayLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax1.xaxis.set_minor_locator(mdates.HourLocator(byhour=[17, 20, 23]))
    plt.setp(ax1.get_xticklabels(), rotation=45, ha='right')

    ax2 = ax1.twinx()
    ax2.plot(x_combined, y_flux, color='tab:green', marker='o', linestyle='-')
    ax2.set_ylabel('Observed Flux (SFU)', color='tab:green')
    ax2.tick_params(axis='y', labelcolor='tab:green')
    fig.tight_layout()
    plt.savefig(filename_solar_flux, dpi=300, bbox_inches='tight')

    # plot mobile band
    filename_mobile_band = f"results/plots/mobile_and_{base_plot_name}"
    plt.figure(figsize=(12, 8))
    plt.title(f"UK Mobile Spectrum Allocation (10MHz - 2.85GHz)")
    plt.ylabel("Power (dBm)")
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.plot(mobile_band_freq, mobile_band_sweep, color='blue', linewidth=1)
    # overlay UK Mobile band allocations [start_hz, end_hz, label, color]
    uk_mobile_bands = [
        (694e6,   790e6,  "700",  "#FF6B6B"),
        (791e6,   862e6,  "800",  "#FFB347"),
        (880e6,   960e6,  "900",  "#FFD700"),
        (1427e6, 1452e6,  "1.4G", "#90EE90"),
        (1710e6, 1880e6,  "1.8G", "#87CEEB"),
        (1920e6, 2170e6,  "2.1G", "#DDA0DD"),
        (2300e6, 2400e6,  "2.3G", "#F08080"),
        (2496e6, 2690e6,  "2.6G", "#98FB98"),
    ]

    ax = plt.gca()
    y_min, y_max = ax.get_ylim()

    for start, end, label, color in uk_mobile_bands:
        plt.axvspan(start, end, alpha=0.25, color=color, zorder=0)
        plt.text((start + end) / 2, y_max - (y_max - y_min) * 0.05,
                label, ha='center', va='top', fontsize=8,
                fontweight='bold', color='black')

    plt.tight_layout()
    plt.savefig(filename_mobile_band, dpi=300, bbox_inches='tight')  # adjust dpi/bbox as needed
    #plt.show()


selected_dates, selected_values = get_sunspot_numbers(start_date, end_date)

plt.figure(figsize=(10, 5))
plt.plot(selected_dates, selected_values, marker='o', linestyle='-', linewidth=2, markersize=6)
plt.title(f'Sunspot Numbers from {start_date} to {end_date}')
plt.xlabel('Date')
plt.ylabel('Sunspot Number')
plt.grid(True, linestyle='--', alpha=0.7)
plt.xticks(rotation=90)
plt.tight_layout()
#plt.show()
filename_sunspot = f"results/plots/sunspot_{base_plot_name}"
plt.savefig(filename_sunspot, dpi=300, bbox_inches='tight')


write_report.create_solar_noise_report(dates,target_freq, peak_pwr_perday, peak_pwr_perday_times, solar_flux_values_canada_18oclock, missing_dates, filename_solar_flux, filename_pwr,filename_noise, filename_mobile_band, filename_sunspot, mobile_band_dt)