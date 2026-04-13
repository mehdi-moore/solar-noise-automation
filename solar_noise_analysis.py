import os
from pathlib import Path
import json
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import write_report as write_report
import solar_flux_public_report as solar_flux_public_report

# this code assumes data are collected on 1 min intervals, i.e., every day we collect 24x60(=1440) points of data

plot_flg = True
node = "physics"
start_date = '2026-03-23'
end_date = '2026-03-29'
target_freq = 2.8e9

if node.lower()=="physics":
    data_dir = "data/Joiner-Physics-Building-Bristol"

start = datetime.strptime(start_date, '%Y-%m-%d')
end = datetime.strptime(end_date, '%Y-%m-%d')
delta = end - start
dates = [(start + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(delta.days + 1)]
print(dates)

idx_target_frq = None
pwr_dbm = []
mean_pwr_perday = []
peak_pwr_perday = []
time_labels = []
max_noise_floor=[]
min_noise_floor=[]
missing_dates = []
for date in  dates:
    pwr_dbm_day = []
    peak_pwr_day = []
    json_name = data_dir+"/"+date+"/"+"sweep-data.json"

    if not os.path.exists(json_name):
        missing_dates.append(date)
        pwr_dbm_day.extend([float('nan')] * 1440)
        pwr_dbm.extend([float('nan')] * 1440)
        max_noise_floor.extend([float('nan')] * 1440)
        min_noise_floor.extend([float('nan')] * 1440)
        time_labels.extend((datetime.strptime(date, '%Y-%m-%d') + timedelta(minutes=i)).strftime('%d %B %Y, %H:%M:%S') for i in range(1440))
        mean_pwr_perday.append(float('nan'))
        peak_pwr_perday.append(float('nan'))
    else:
        with open(json_name, 'r') as f:
            data = reversed(json.load(f))
            for item in data:
                #if idx_target_frq is None: # find idx_target_frq just once
                start_freq = item['start_frequency_requested']
                end_freq = item['end_frequency_requested']
                n_freq_bins = len(item['values'])
                freq_list = np.linspace(start_freq, end_freq, n_freq_bins) # Create the frequency scale and find the closest index
                idx_target_frq = np.argmin(np.abs(freq_list - target_freq))
                #print(f"Index for {target_freq} Hz found at: {idx_target_frq}")
                
                pwr_dbm_day.append(item['values'][idx_target_frq])
                pwr_dbm.append(item['values'][idx_target_frq])
                max_noise_floor.append(item['max_noise_floor'][idx_target_frq])
                min_noise_floor.append(item['min_noise_floor'][idx_target_frq])
                time_labels.append(item['_repr'].removesuffix(' UTC'))
            mean_pwr_perday.append(np.mean(pwr_dbm_day))
            peak_pwr_perday.append(np.max(pwr_dbm_day))
solar_flux_values_canada_18oclock = solar_flux_public_report.get_canada_values(dates)

if plot_flg:
    base_plot_name = f"{start_date}_{end_date}_freq{target_freq/1e6:.2f}MHz.png"
    os.makedirs('results/plots', exist_ok=True)
    filename_pwr = f"results/plots/power_levels_{base_plot_name}"
    
    # plot power levels
    plt.figure(figsize=(12, 8))
    plt.xticks(range(0, len(time_labels), 200), time_labels[::200], rotation=45)
    plt.title(f"Power Levels at {target_freq/1e6} MHz")
    plt.ylabel("Power (dBm)")
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.plot(time_labels, pwr_dbm, color='blue', linewidth=1)
    plt.xlim(0, len(pwr_dbm)-1)
    plt.savefig(filename_pwr, dpi=300, bbox_inches='tight')  # adjust dpi/bbox as needed
    #plt.show()

    # plot noise floors
    filename_noise = f"results/plots/noise_floors_{base_plot_name}"
    plt.figure(figsize=(12, 8))
    plt.xticks(range(0, len(time_labels), 200), time_labels[::200], rotation=45)

    plt.title(f"Noise Floors at {target_freq/1e6} MHz")
    plt.ylabel("Noise Floor (dBm)")
    plt.xlabel("Time")
    plt.grid(True, linestyle='--', alpha=0.7)

    plt.plot(time_labels, max_noise_floor, color='red', linestyle='-', linewidth=1.5, label='Max Noise Floor')
    plt.plot(time_labels, min_noise_floor, color='green', linestyle='--', linewidth=1.5, label='Min Noise Floor')
    plt.xlim(0, len(min_noise_floor)-1)
    plt.legend()

    # Save the figure (before show)
    plt.savefig(filename_noise, dpi=300, bbox_inches='tight')
    #plt.show()


    # mean solar flux -comparison(JOINER vs Canada Observatory)
    filename_solar_flux = f"results/plots/solar_flux_{base_plot_name}"
    fig, ax1 = plt.subplots(figsize=(12, 8))
    ax1.plot(dates, mean_pwr_perday, color='tab:orange')
    ax1.set_xlabel('Days')
    ax1.set_ylabel('Power (dBm)', color='tab:orange')
    ax1.tick_params(axis='y', labelcolor='tab:orange')


    ax2 = ax1.twinx()
    ax2.plot(dates, solar_flux_values_canada_18oclock, color='tab:green')
    ax2.set_ylabel('Observed Flux (SFU) at 18:00', color='tab:green')
    ax2.tick_params(axis='y', labelcolor='tab:green')

    plt.setp(ax1.get_xticklabels(), rotation=45)
    plt.autoscale(enable=True, axis='y')
    plt.title('Power vs Observed Flux')
    plt.xlim(0, len(mean_pwr_perday)-1)
    plt.savefig(filename_solar_flux, dpi=300, bbox_inches='tight')
    #plt.show()

write_report.create_solar_noise_report(dates,target_freq, peak_pwr_perday, solar_flux_values_canada_18oclock, missing_dates, filename_solar_flux, filename_pwr,filename_noise)