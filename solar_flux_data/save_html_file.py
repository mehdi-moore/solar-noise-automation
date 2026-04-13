import requests

url = "https://spaceweather.gc.ca/forecast-prevision/solar-solaire/solarflux/sx-5-flux-en.php?year=2026"

response = requests.get(url)

with open("solar_flux_2026.html", "w", encoding="utf-8") as f:
    f.write(response.text)

print("Page saved to solar_flux_2026.html")