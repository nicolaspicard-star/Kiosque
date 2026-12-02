"""Récupère la météo (Open-Meteo) puis écrit data.json.
Exécuté toutes les 15 min par GitHub Actions. L'iPad ne lit que data.json."""
import json
import os
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo


TZ = ZoneInfo("Europe/Paris")
LAT = os.environ.get("LAT") or "45.8336"   # Limoges par défaut
LON = os.environ.get("LON") or "1.2611"
VILLE = os.environ.get("VILLE") or "Limoges"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "kiosque-ipad"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def meteo():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,weather_code,is_day,wind_speed_10m,wind_gusts_10m,wind_direction_10m"
        "&minutely_15=precipitation&forecast_minutely_15=8"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,daylight_duration"
        "&timezone=Europe%2FParis&forecast_days=4"
    )
    d = json.loads(get(url))
    jours = []
    for i, jour in enumerate(d["daily"]["time"]):
        jours.append({
            "date": jour,
            "code": d["daily"]["weather_code"][i],
            "max": round(d["daily"]["temperature_2m_max"][i]),
            "min": round(d["daily"]["temperature_2m_min"][i]),
            "pluie": d["daily"]["precipitation_probability_max"][i],
        })
    pluie = [p or 0 for p in d.get("minutely_15", {}).get("precipitation", [])[:4]]
    return {
        "ville": VILLE,
        "vent": round(d["current"]["wind_speed_10m"]),
        "rafales": round(d["current"]["wind_gusts_10m"]),
        "vent_dir": round(d["current"]["wind_direction_10m"]),
        "pluie_heure": round(sum(pluie), 1) if pluie else None,
        "lever": d["daily"]["sunrise"][0][11:16],
        "coucher": d["daily"]["sunset"][0][11:16],
        "duree_jour": round(d["daily"]["daylight_duration"][0] / 60),
        "temp": round(d["current"]["temperature_2m"]),
        "code": d["current"]["weather_code"],
        "jour": d["current"]["is_day"],
        "previsions": jours,
    }


def main():
    sortie = {"maj": datetime.now(TZ).strftime("%H:%M")}
    ancien = {}
    if os.path.exists("data.json"):
        try:
            with open("data.json", encoding="utf-8") as f:
                ancien = json.load(f)
        except Exception:
            pass
    # En cas d'erreur, on garde les dernières données valides
    try:
        sortie["meteo"] = meteo()
    except Exception as e:
        print("Erreur météo :", e)
        sortie["meteo"] = ancien.get("meteo")
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
