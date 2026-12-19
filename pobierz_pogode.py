#!/usr/bin/env python3
"""Pobiera pogodę z Open-Meteo i zapisuje pogoda.json obok strony.

Dzięki temu iPad 2 łączy się tylko z GitHub Pages (ten sam adres co strona),
a nie bezpośrednio z api.open-meteo.com, którego certyfikat stary iOS 9
może odrzucać.
"""
import json
import re
import time
import urllib.request
from datetime import datetime, timezone

LOCATIONS = {
    "warszawa": (52.2084, 21.0557),
    "krakow": (50.0647, 19.945),
    "lodz": (51.7592, 19.456),
    "wroclaw": (51.1079, 17.0385),
    "poznan": (52.4064, 16.9252),
    "gdansk": (54.352, 18.6466),
    "szczecin": (53.4285, 14.5528),
    "bydgoszcz": (53.1235, 18.0084),
    "lublin": (51.2465, 22.5684),
    "bialystok": (53.1325, 23.1688),
    "katowice": (50.2649, 19.0238),
    "gdynia": (54.5189, 18.5305),
    "czestochowa": (50.8118, 19.1203),
    "radom": (51.4027, 21.1471),
    "torun": (53.0138, 18.5984),
    "kielce": (50.8661, 20.6286),
    "rzeszow": (50.0412, 21.9991),
    "olsztyn": (53.7784, 20.4801),
    "opole": (50.6751, 17.9213),
    "zielona-gora": (51.9356, 15.5062),
    "gorzow": (52.7368, 15.2288),
    "plock": (52.5463, 19.7065),
    "elblag": (54.1522, 19.4088),
    "walbrzych": (50.7714, 16.2843),
    "wloclawek": (52.6483, 19.0677),
    "tarnow": (50.0121, 20.9858),
    "kalisz": (51.7611, 18.091),
    "koszalin": (54.1944, 16.1722),
    "legnica": (51.207, 16.1553),
    "slupsk": (54.4641, 17.0287),
    "nowy-sacz": (49.6216, 20.697),
    "konin": (52.223, 18.2511),
    "siedlce": (52.1677, 22.2902),
    "suwalki": (54.1115, 22.9308),
    "wyszkow": (52.594, 21.459),
    "zakopane": (49.2992, 19.9496),
}

WEATHER = (
    "https://api.open-meteo.com/v1/forecast?latitude={lats}&longitude={lons}"
    "&current=temperature_2m,relative_humidity_2m,apparent_temperature,is_day,"
    "precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,"
    "wind_direction_10m,wind_gusts_10m"
    "&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,is_day"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,"
    "precipitation_sum,precipitation_probability_max,wind_speed_10m_max"
    "&timezone=Europe%2FWarsaw&forecast_days=7"
)
AIR = (
    "https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lats}"
    "&longitude={lons}&current=european_aqi,pm2_5,pm10&timezone=Europe%2FWarsaw"
)


def get_json(url):
    # Jedno zapytanie dla wszystkich miejscowości naraz (współrzędne po przecinku)
    # zamiast 72 osobnych — te przekraczały limity Open-Meteo i workflow padał.
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "stacja-pogodowa-ipad2"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last = exc
            time.sleep(5 * (attempt + 1))
    raise last


def main():
    out = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "locations": {},
    }
    keys = list(LOCATIONS)
    lats = ",".join(str(LOCATIONS[k][0]) for k in keys)
    lons = ",".join(str(LOCATIONS[k][1]) for k in keys)
    weather = get_json(WEATHER.format(lats=lats, lons=lons))
    if not isinstance(weather, list):
        weather = [weather]
    try:
        air = get_json(AIR.format(lats=lats, lons=lons))
        if not isinstance(air, list):
            air = [air]
    except Exception:
        air = [None] * len(keys)
    for i, key in enumerate(keys):
        out["locations"][key] = {
            "weather": weather[i],
            "air": air[i] if i < len(air) else None,
        }
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open("pogoda.json", "w", encoding="utf-8") as f:
        f.write(payload)
    # Ta sama treść jako skrypt — zapasowa droga pobrania dla starego Safari,
    # który potrafi cache'ować XHR mimo parametru w adresie.
    with open("pogoda.js", "w", encoding="utf-8") as f:
        f.write("window.POGODA=" + payload + ";")
    # Małe pliki per miejscowość — główna droga pobrania na iPadzie 2.
    import os
    os.makedirs("dane", exist_ok=True)
    for key, entry in out["locations"].items():
        one = json.dumps({"generated_utc": out["generated_utc"], "entry": entry},
                         ensure_ascii=False, separators=(",", ":"))
        with open(os.path.join("dane", key + ".js"), "w", encoding="utf-8") as f:
            f.write("window.POGODA_LOC=" + one + ";")
    # Osadź te same dane w index.html, żeby strona pokazywała pogodę
    # nawet wtedy, gdy iPad chwilowo nie pobierze pogoda.json.
    try:
        with open("index.html", encoding="utf-8") as f:
            page = f.read()
        embedded = {"generated_utc": out["generated_utc"],
                    "locations": {"warszawa": out["locations"]["warszawa"]}}
        block = ('<script type="application/json" id="embedded-data">' +
                 json.dumps(embedded, ensure_ascii=False, separators=(",", ":")) + "</script>")
        page2 = re.sub(
            r'<script type="application/json" id="embedded-data">.*?</script>',
            lambda m: block, page, flags=re.S)
        if page2 != page:
            with open("index.html", "w", encoding="utf-8") as f:
                f.write(page2)
    except OSError:
        pass
    print("Zapisano pogoda.json:", out["generated_utc"])


if __name__ == "__main__":
    main()
