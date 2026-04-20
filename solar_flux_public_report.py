from bs4 import BeautifulSoup

def get_canada_values(days_list):

    with open("solar_flux_data/solar_flux_2026.html", "r", encoding="utf-8") as f:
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

        observed_flux_values.extend(float(row[4]) for row in matches)
        #observed_flux_values.append(float(matches[0][4]))

    print(observed_flux_values)

    return observed_flux_values