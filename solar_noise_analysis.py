import json
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

plot_flg = True
node = "physics"
start_date = '2026-03-21'
end_date = '2026-03-22'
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
time_labels = []

for date in  dates:
    json_name = data_dir+"/"+date+"/"+"sweep-data.json"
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
            
            pwr_dbm.append(item['values'][idx_target_frq])
            time_labels.append(item['_repr'].removesuffix(' UTC'))


if plot_flg:
    plt.figure(figsize=(12, 8))
    plt.xticks(range(0, len(time_labels), 200), time_labels[::200], rotation=45)
    plt.title(f"Power Levels at {target_freq/1e6} MHz")
    plt.ylabel("Power (dBm)")
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.plot(time_labels, pwr_dbm, color='blue', linewidth=1)
    plt.show()
    ccc=0
