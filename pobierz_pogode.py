#!/usr/bin/env python3
"""Pobiera pogodę z Open-Meteo i zapisuje pogoda.json obok strony.

Dzięki temu iPad 2 łączy się tylko z GitHub Pages (ten sam adres co strona),
a nie bezpośrednio z api.open-meteo.com, którego certyfikat stary iOS 9
może odrzucać.
"""
import json
import re
import urllib.request
from datetime import datetime, timezone

LOCATIONS = {
    "warszawa": (52.2084, 21.0557),
    "kamienczyk": (52.6025, 21.5396),
}

WEATHER = (
    "https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
    "&current=temperature_2m,relative_humidity_2m,apparent_temperature,is_day,"
    "precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,"
    "wind_direction_10m,wind_gusts_10m"
    "&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,is_day"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,"
    "precipitation_sum,precipitation_probability_max,wind_speed_10m_max"
    "&timezone=Europe%2FWarsaw&forecast_days=7"
)
AIR = (
    "https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}"
    "&longitude={lon}&current=european_aqi,pm2_5,pm10&timezone=Europe%2FWarsaw"
)


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "stacja-pogodowa-ipad2"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    out = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "locations": {},
    }
    for key, (lat, lon) in LOCATIONS.items():
        entry = {"weather": get_json(WEATHER.format(lat=lat, lon=lon))}
        try:
            entry["air"] = get_json(AIR.format(lat=lat, lon=lon))
        except Exception:
            entry["air"] = None
        out["locations"][key] = entry
    payload = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    with open("pogoda.json", "w", encoding="utf-8") as f:
        f.write(payload)
    # Osadź te same dane w index.html, żeby strona pokazywała pogodę
    # nawet wtedy, gdy iPad chwilowo nie pobierze pogoda.json.
    try:
        with open("index.html", encoding="utf-8") as f:
            page = f.read()
        block = '<script type="application/json" id="embedded-data">' + payload + "</script>"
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
