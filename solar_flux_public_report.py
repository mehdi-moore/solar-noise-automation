from bs4 import BeautifulSoup
import math
import os
import datetime
import requests

def save_html_file(html_path):
    url = "https://spaceweather.gc.ca/forecast-prevision/solar-solaire/solarflux/sx-5-flux-en.php?year=2026"
    response = requests.get(url)
    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(response.text)
    print("Page saved to solar_flux_2026.html")

def get_canada_values(days_list):
    html_path = "solar_flux_data/solar_flux_2026.html"
    # Check if file needs regenerating
    if os.path.exists(html_path):
        modified_date = datetime.date.fromtimestamp(os.path.getmtime(html_path))
        if modified_date < datetime.date.today():
            save_html_file(html_path)
    else:
        save_html_file(html_path)

    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    dates = [th.text.strip() for th in soup.select('th[headers="fluxdate"]')]
    rows = table.find_all("tr")
    data = []
    for r in range(len(rows[1:])):
        current_date = dates[r]
        cols = [c.text.strip() for c in rows[r].find_all("td")]
        cols.insert(0, current_date)
        if cols:
            data.append(cols)

    observed_flux_values = []
    for target_date in days_list:
        matches = [row for row in data if row[0] == target_date]
        matches = sorted(matches, key=lambda x: x[1])
        if len(matches) == 0:
            observed_flux_values.extend([math.nan, math.nan, math.nan])

        if len(matches) == 1:
            matches.append(matches[0])

        if len(matches) == 2:
            matches.append(matches[1])
        observed_flux_values.extend(float(row[4]) for row in matches)

    return observed_flux_values