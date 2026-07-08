import pandas as pd
import requests
from io import StringIO
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HIST_URL = "https://www.sidc.be/SILSO/DATA/SN_d_tot_V2.0.csv"
CURRENT_URL = "https://www.sidc.be/SILSO/DATA/EISN/EISN_current.csv"

HIST_COLS = ['year', 'month', 'day', 'decimal_year', 'sn_value',
             'sn_error', 'nb_obs', 'definitive']
CUR_COLS = ['year', 'month', 'day', 'decimal_date', 'sn_value',
            'sn_error', 'nb_stations_calc', 'nb_stations_avail', 'extra']


def _fetch_csv(url, cols, sep):
    resp = requests.get(url, verify=False)  # verify=False needed on university network (SSL inspection)
    resp.raise_for_status()
    df = pd.read_csv(StringIO(resp.text), sep=sep, header=None,
                      names=cols, skipinitialspace=True)
    return df


def get_sunspot_numbers(start_date, end_date):
    """
    Extract daily sunspot numbers between start_date and end_date (inclusive),
    fetched live from SILSO (historical + current-month EISN).
    Returns (dates, values) as pandas Series, sorted by date.
    """
    start_dt = pd.Timestamp(start_date)
    end_dt = pd.Timestamp(end_date)

    df_hist = _fetch_csv(HIST_URL, HIST_COLS, sep=';')
    df_hist['date'] = pd.to_datetime(df_hist[['year', 'month', 'day']])

    df_cur = _fetch_csv(CURRENT_URL, CUR_COLS, sep=',')
    df_cur['date'] = pd.to_datetime(df_cur[['year', 'month', 'day']])

    combined = pd.concat([
        df_hist[['date', 'sn_value']],
        df_cur[['date', 'sn_value']]
    ], ignore_index=True)

    # If both files cover the same date, keep the current-file value
    combined = combined.drop_duplicates(subset='date', keep='last')

    mask = (combined['date'] >= start_dt) & (combined['date'] <= end_dt)
    selected = combined.loc[mask].sort_values('date').reset_index(drop=True)

    return selected['date'], selected['sn_value']