# Solar Noise Automation — Streamlit App

Interactive dashboard version of the `solar-noise-automation` analysis scripts.

## Setup

```bash
pip install -r requirements.txt
python3 -m streamlit run app.py
```

## How it works

1. In the sidebar, pick a **Data source**:
   - **Local data folder** (default) — reads directly from the network share
     hardcoded as `DATA_DIR` in `app.py`:
     `\\10.255.252.27\SpectrumData\Data\Mission-Manager-Server\Default_sweep_mission\continuous_data\Bristol-HH-Wills-Physics-Laboratory`.
     Pick a **Start date** and **End date**; the app globs
     `DATA_DIR/YYYY/MM/DD` for a sweep `.h5` file per day, using the same
     filename patterns (and first-match priority) as the original
     `solar_noise_analysis.py`. Days with no matching file are NaN-filled
     placeholders — same behavior as the original script — and are called
     out with a "Spectrum data for some days doesn't exist" warning.
   - **Upload files** — upload `.h5` sweep files directly (one per day). The
     date for each file is read from its own timestamps, so filenames don't
     matter.
2. Set the target frequency (MHz).
3. Optionally leave "Fetch solar flux and sunspot numbers" checked — this calls
   out to `spaceweather.gc.ca` and `sidc.be` and requires internet access from
   wherever the app is running. Uncheck it to run fully offline (you'll still
   get the power/noise/mobile-band plots, just not the flux comparison, sunspot
   chart, or Word report, since those need the external data).
4. Click **Run analysis**. Plots render inline in the same order as the Word
   report (Sunspot numbers → Daily mean flux comparison → Power levels →
   Noise floors → UK mobile spectrum allocation), each with the original
   report's figure caption underneath. A "Generate Word report" button
   appears once all data is available, producing the same `.docx` report as
   the original `write_report.py`.

## Files

- `app.py` — Streamlit UI and orchestration
- `analysis.py` — core `.h5` parsing/aggregation:
  - `process_files()` — upload mode, driven by a list of file paths
  - `process_date_range()` — local/server folder mode, driven by a
    `data_dir` + start/end date; mirrors the original script's filename
    matching and missing-day NaN-fill behavior
- `plots.py` — matplotlib figure builders (same plots as the original
  script, scaled to 70% of the original figure size with proportionally
  scaled fonts)
- `write_report.py`, `sunspot_data.py` — unchanged from the original repo
- `solar_flux_public_report.py` — unchanged except for one fix: it now
  creates its `solar_flux_data/` cache folder if missing, instead of
  assuming it already exists (which only held in the original repo's
  working directory)

## Notes

- `DATA_DIR` in `app.py` currently points at the network server share, not
  the original OneDrive-synced `data/` folder. Update that constant if the
  location changes.
- Large `.h5` files are read fully into memory (`h5f["arrays/values"][:]`,
  etc.), same as the original script. The live/current day's file can be
  10+ GB, so parsing a day that's still being actively recorded can take
  several minutes over the network — this is inherent to the current
  parsing approach, not a bug.
- Most historical day-folders on the server only contain `.json.gz`/`.csv`
  archives, not `.h5` — only the current/live day reliably has an `.h5`
  file on the server itself. Fully processed historical days may need a
  different source (e.g. a separately-converted local mirror) until/unless
  a conversion pipeline populates `.h5` files on the server too.
