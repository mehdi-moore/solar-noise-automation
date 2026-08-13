"""
Core solar-noise analysis logic.

This is a refactor of the original solar_noise_analysis.py script: same
per-minute h5 parsing, same metrics, same filename-matching and missing-day
NaN-fill behavior, but organized as reusable functions instead of one linear
script. Two entry points are provided:

- process_files: driven by a list of uploaded/local .h5 file paths (date is
  read from each file's own timestamps). Used for the "Upload files" mode.
- process_date_range: driven by a data_dir + start/end date, globbing
  data_dir/YYYY/MM/DD like the original script, including its NaN-filled
  placeholder days for any date with no matching file. Used for the "Local
  data folder" mode.
"""
import glob
import os
import numpy as np
import h5py
from datetime import datetime, timedelta

# Same filename patterns as the original solar_noise_analysis.py, plus one
# for the server's naming convention (which inserts an extra "sweepdata_"),
# all restricted to *.h5 (the original's first pattern lacked that suffix,
# which risked matching a same-prefix .json.gz sitting in the same folder
# instead of the .h5 file - a real issue on the server, where both exist
# side by side). Only the first match per day is used.
SWEEP_FILE_PATTERNS = [
    "sweep_Default_sweep_mission_continuous_data*.h5",
    "sweep_sweepdata_Default_sweep_mission_continuous_data*.h5",
    "sweep_Joiner-Physics-Building-Bristol*.h5",
    "sweep_Near_continous_data_jk_continous_data_Joiner-Physics-Building-Bristol*.h5",
]


def find_h5_for_date(data_dir, day):
    """Return the first matching sweep file path for a given date, or None."""
    day_dir = os.path.join(data_dir, f"{day:%Y}", f"{day:%m}", f"{day:%d}")
    matches = []
    for pattern in SWEEP_FILE_PATTERNS:
        matches.extend(glob.glob(os.path.join(day_dir, pattern)))
    return matches[0] if matches else None


def find_h5_files_in_range(data_dir, start_date, end_date):
    """
    Preview which dates in [start_date, end_date] have a matching sweep file
    under data_dir/YYYY/MM/DD. Returns (paths, missing_dates).
    """
    paths = []
    missing_dates = []
    current = start_date
    while current <= end_date:
        h5_path = find_h5_for_date(data_dir, current)
        if h5_path:
            paths.append(h5_path)
        else:
            missing_dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)
    return paths, missing_dates


def process_day_file(h5_path, target_freq, date_str=None):
    """
    Parse a single day's .h5 sweep file and return per-minute + per-day metrics,
    matching the logic of the original solar_noise_analysis.py loop body.

    date_str, if given, is used as the day's date instead of the date read
    from the file's own timestamps (used by process_date_range so a file is
    always attributed to the requested folder date, matching the original
    script's behavior).

    Reads only the target-frequency column of arrays/values,
    arrays/max_noise_floor and arrays/min_noise_floor (plus one row's worth
    of mobile-band-width data) instead of loading the full (rows x frequency
    bins) matrices into memory. The .h5 files here are chunked one full
    frequency-row per chunk, so this doesn't reduce network bytes
    transferred (every chunk still has to be fetched/decompressed), but it
    keeps peak Python memory to a few small 1-D arrays instead of several
    multi-gigabyte float32 matrices, which avoids swapping on large files.
    """
    with h5py.File(h5_path, "r") as h5f:
        timestamps = h5f["columns/timestamp"][:]
        start_freqs = h5f["columns/start_frequency"][:]
        end_freqs = h5f["columns/end_frequency"][:]
        n_rows = len(timestamps)
        n_freq_bins = h5f["arrays/values"].shape[1]

        # start/end frequency is constant across a day's file in practice,
        # but group by distinct (start, end) pairs to stay correct if a file
        # ever mixes sweep configs - each group needs its own target column.
        freq_pairs = np.stack([start_freqs, end_freqs], axis=1)
        unique_pairs, inverse = np.unique(freq_pairs, axis=0, return_inverse=True)

        values_col = np.empty(n_rows, dtype=np.float32)
        max_nf_col = np.empty(n_rows, dtype=np.float32)
        min_nf_col = np.empty(n_rows, dtype=np.float32)

        for g in range(len(unique_pairs)):
            start_freq, end_freq = unique_pairs[g]
            freq_list = np.linspace(start_freq, end_freq, n_freq_bins)
            idx_target = int(np.argmin(np.abs(freq_list - target_freq)))

            group_mask = inverse == g
            values_col[group_mask] = h5f["arrays/values"][:, idx_target][group_mask]
            max_nf_col[group_mask] = h5f["arrays/max_noise_floor"][:, idx_target][group_mask]
            min_nf_col[group_mask] = h5f["arrays/min_noise_floor"][:, idx_target][group_mask]

        # one capture per minute, same dedup rule as the original loop
        kept_idx = []
        prev_minute = None
        for i in range(n_rows):
            dt = datetime.fromisoformat(timestamps[i].decode("utf-8"))
            current_minute = (dt.hour, dt.minute)
            if current_minute == prev_minute:
                continue
            prev_minute = current_minute
            kept_idx.append(i)
        kept_idx = np.array(kept_idx, dtype=np.int64)

        pwr_dbm_day = values_col[kept_idx].tolist()
        max_noise_floor_day = max_nf_col[kept_idx].tolist()
        min_noise_floor_day = min_nf_col[kept_idx].tolist()

        kept_dt = [datetime.fromisoformat(timestamps[i].decode("utf-8")) for i in kept_idx]
        time_labels_day = [dt.strftime("%Y-%m-%d %H:%M:%S.%f") for dt in kept_dt]
        pwr_dbm_day_times = time_labels_day

        pwr_dbm_day_17h = [v for v, dt in zip(pwr_dbm_day, kept_dt) if dt.hour == 17]
        pwr_dbm_day_20h = [v for v, dt in zip(pwr_dbm_day, kept_dt) if dt.hour == 20]
        pwr_dbm_day_23h = [v for v, dt in zip(pwr_dbm_day, kept_dt) if dt.hour == 23]

        # mobile-band slice from whichever kept row has the day's highest
        # noise floor at the target frequency (same rule as the original).
        day_peak_noise = -1e7
        day_mobile_band_sweep, day_mobile_band_freq, day_mobile_band_dt = [], [], None
        if max_noise_floor_day:
            peak_pos = int(np.argmax(max_noise_floor_day))
            day_peak_noise = max_noise_floor_day[peak_pos]
            peak_row = int(kept_idx[peak_pos])
            g = int(inverse[peak_row])
            start_freq, end_freq = unique_pairs[g]
            freq_list = np.linspace(start_freq, end_freq, n_freq_bins)
            idx_10MHz = int(np.argmin(np.abs(freq_list - 10e6)))
            idx_2900MHz = int(np.argmin(np.abs(freq_list - 2.9e9)))
            day_mobile_band_sweep = h5f["arrays/max_noise_floor"][peak_row, idx_10MHz:idx_2900MHz]
            day_mobile_band_freq = freq_list[idx_10MHz:idx_2900MHz]
            day_mobile_band_dt = kept_dt[peak_pos]

        day_date = date_str if date_str else datetime.fromisoformat(
            timestamps[0].decode("utf-8")
        ).strftime("%Y-%m-%d") if n_rows else date_str

    peak_idx = int(np.argmax(pwr_dbm_day)) if pwr_dbm_day else None

    return {
        "date": day_date,
        "pwr_dbm": pwr_dbm_day,
        "time_labels": time_labels_day,
        "max_noise_floor": max_noise_floor_day,
        "min_noise_floor": min_noise_floor_day,
        "mean_pwr": float(np.mean(pwr_dbm_day)) if pwr_dbm_day else float("nan"),
        "peak_pwr": pwr_dbm_day[peak_idx] if peak_idx is not None else float("nan"),
        "peak_pwr_time": pwr_dbm_day_times[peak_idx] if peak_idx is not None else None,
        "mean_pwr_17h": float(np.mean(pwr_dbm_day_17h)) if pwr_dbm_day_17h else float("nan"),
        "mean_pwr_20h": float(np.mean(pwr_dbm_day_20h)) if pwr_dbm_day_20h else float("nan"),
        "mean_pwr_23h": float(np.mean(pwr_dbm_day_23h)) if pwr_dbm_day_23h else float("nan"),
        "peak_noise": day_peak_noise,
        "mobile_band_sweep": day_mobile_band_sweep,
        "mobile_band_freq": day_mobile_band_freq,
        "mobile_band_dt": day_mobile_band_dt,
    }


def _missing_day_result(date_str):
    """
    Placeholder metrics for a day with no matching file, mirroring the
    NaN-fill block in the original solar_noise_analysis.py so every requested
    date still appears (as a gap) in the aggregated results.
    """
    date_dt = datetime.strptime(date_str, "%Y-%m-%d")
    time_labels_day = [
        (date_dt + timedelta(minutes=i)).strftime("%d %B %Y, %H:%M:%S")
        for i in range(1440)
    ]
    return {
        "date": date_str,
        "pwr_dbm": [float("nan")] * 1440,
        "time_labels": time_labels_day,
        "max_noise_floor": [float("nan")] * 1440,
        "min_noise_floor": [float("nan")] * 1440,
        "mean_pwr": float("nan"),
        "peak_pwr": float("nan"),
        "peak_pwr_time": None,
        "mean_pwr_17h": float("nan"),
        "mean_pwr_20h": float("nan"),
        "mean_pwr_23h": float("nan"),
        "peak_noise": -1e7,
        "mobile_band_sweep": [],
        "mobile_band_freq": [],
        "mobile_band_dt": None,
    }


def _aggregate_day_results(day_results):
    dates = [d["date"] for d in day_results]

    pwr_dbm, time_labels = [], []
    max_noise_floor, min_noise_floor = [], []
    mean_pwr_perday, peak_pwr_perday, peak_pwr_perday_times = [], [], []
    mean_pwr_perday_17h, mean_pwr_perday_20h, mean_pwr_perday_23h = [], [], []

    peak_noise_pwr_period = -1e7
    mobile_band_sweep, mobile_band_freq, mobile_band_dt = [], [], None

    for d in day_results:
        pwr_dbm.extend(d["pwr_dbm"])
        time_labels.extend(d["time_labels"])
        max_noise_floor.extend(d["max_noise_floor"])
        min_noise_floor.extend(d["min_noise_floor"])
        mean_pwr_perday.append(d["mean_pwr"])
        peak_pwr_perday.append(d["peak_pwr"])
        peak_pwr_perday_times.append(d["peak_pwr_time"])
        mean_pwr_perday_17h.append(d["mean_pwr_17h"])
        mean_pwr_perday_20h.append(d["mean_pwr_20h"])
        mean_pwr_perday_23h.append(d["mean_pwr_23h"])

        if d["peak_noise"] > peak_noise_pwr_period:
            peak_noise_pwr_period = d["peak_noise"]
            mobile_band_sweep = d["mobile_band_sweep"]
            mobile_band_freq = d["mobile_band_freq"]
            mobile_band_dt = d["mobile_band_dt"]

    return {
        "dates": dates,
        "missing_dates": [],
        "pwr_dbm": pwr_dbm,
        "time_labels": time_labels,
        "max_noise_floor": max_noise_floor,
        "min_noise_floor": min_noise_floor,
        "mean_pwr_perday": mean_pwr_perday,
        "peak_pwr_perday": peak_pwr_perday,
        "peak_pwr_perday_times": peak_pwr_perday_times,
        "mean_pwr_perday_17h": mean_pwr_perday_17h,
        "mean_pwr_perday_20h": mean_pwr_perday_20h,
        "mean_pwr_perday_23h": mean_pwr_perday_23h,
        "mobile_band_sweep": mobile_band_sweep,
        "mobile_band_freq": mobile_band_freq,
        "mobile_band_dt": mobile_band_dt,
    }


def process_files(h5_paths, target_freq):
    """
    Process a list of .h5 file paths (one per day, date read from each file's
    own timestamps), sort them by date, and aggregate into results. Used for
    the "Upload files" mode, where there's no fixed requested date range so
    missing days aren't applicable.
    """
    day_results = [process_day_file(p, target_freq) for p in h5_paths]
    day_results.sort(key=lambda d: d["date"])
    return _aggregate_day_results(day_results)


def process_date_range(data_dir, start_date, end_date, target_freq):
    """
    Process every day between start_date and end_date (inclusive), globbing
    data_dir/YYYY/MM/DD for a sweep file the same way the original
    solar_noise_analysis.py did. Days with no matching file are NaN-filled
    placeholders (also matching the original), so every requested date
    appears in the aggregated results.
    """
    day_results = []
    missing_dates = []
    current = start_date
    while current <= end_date:
        date_str = current.strftime("%Y-%m-%d")
        h5_path = find_h5_for_date(data_dir, current)
        if h5_path:
            day_results.append(process_day_file(h5_path, target_freq, date_str=date_str))
        else:
            missing_dates.append(date_str)
            day_results.append(_missing_day_result(date_str))
        current += timedelta(days=1)

    results = _aggregate_day_results(day_results)
    results["missing_dates"] = missing_dates
    return results
