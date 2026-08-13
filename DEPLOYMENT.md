# Deploying the Solar Noise Automation dashboard

Same pattern as the other JOINER Spectrum Utilities tools (Licence
Explorer, Spectrum Monitoring Data Browser): a Streamlit app run as a
systemd service, reverse-proxied/ported alongside the others on
`10.203.99.10`, and linked from the portal landing page.

## 1. Get the code onto the server

```bash
cd /home/simon/SpectrumUtils/
git clone git@github.com:mehdi-moore/solar-noise-automation.git solar-noise
cd solar-noise
```

## 2. Check the data path

`app.py` defaults `BASE_DIR` to the Windows UNC path used when running
locally on Windows:
```python
BASE_DIR = os.environ.get(
    "SPECTRUM_BASE_DATA_DIR",
    r"\\10.255.252.27\SpectrumData\Data\Mission-Manager-Server\Default_sweep_mission\continuous_data",
)
```
On the Linux server, this needs to point at wherever that share is
mounted locally instead - e.g. the Spectrum Monitoring Data Browser
uses `/mnt/Storageserver/Data/Mission-Manager-Server/Default_sweep_mission/continuous_data`.
Set `SPECTRUM_BASE_DATA_DIR` to that same path (either as a shell
export for a manual test, or via `Environment=` in
`solar-noise-automation.service` - see the commented-out line in that
file) rather than editing `app.py`, so it stays in sync with whatever
the Monitoring Browser is already using.

Confirm read access first:
```bash
ls /mnt/Storageserver/Data/Mission-Manager-Server/Default_sweep_mission/continuous_data/
```

## 3. Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 4. Install the service

```bash
sudo cp solar-noise-automation.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now solar-noise-automation
sudo systemctl status solar-noise-automation
sudo ufw allow 8503
```

Visit `http://10.203.99.10:8503/` to confirm it loads and can find
sweep files for a known date/site.

## 5. Link it from the portal

In the `spectrum-utilities` repo, `portal/index.html` already has a
"Solar Noise Automation" card, currently marked "Coming soon". Once
step 4 is confirmed working:
- Change its badge from `badge soon` / "Coming soon" to `badge live` /
  "Live" (see the Monitoring Browser card for the exact markup).
- Change its `<a class="button" href="#">` to
  `href="http://10.203.99.10:8503/"`.
- Move the card's `<div class="card coming-soon">` wrapper to
  `<div class="card available">` (again, mirror the Monitoring
  Browser card).

## Notes

- External calls: with "Fetch solar flux and sunspot numbers" enabled
  in the sidebar, the app calls out to `spaceweather.gc.ca` and
  `sidc.be` at request time - the server needs outbound internet
  access for that, not just access to the internal spectrum-data
  share. If the server is otherwise locked down, this feature will
  need firewall exceptions for those two hosts, or should stay
  unchecked/disabled for this deployment.
- Large `.h5` files (10+ GB for a currently-recording day) are read
  fully into memory for the target-frequency columns - parsing a
  live day over the network can take several minutes. This is
  inherent to the current parsing approach.
- `solar_flux_data/` is a local on-disk cache (regenerated daily) for
  the scraped Canada spaceweather page - it'll be created automatically
  under the app's working directory on first run.
