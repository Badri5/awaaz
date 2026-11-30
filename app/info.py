"""Live local information Gemini can ask for while talking: today's weather and the latest news.
Weather comes from Open-Meteo and news headlines from Google News. Neither needs a key."""
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from .locations import CITY_COORDS, CITY_NAMES

TIMEOUT = 8
_cache = {}

# WMO weather codes in plain words
SKY = {0: "clear sky", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "foggy", 48: "foggy",
       51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
       66: "freezing rain", 67: "freezing rain", 71: "light snow", 73: "snow", 75: "heavy snow", 80: "rain showers",
       81: "rain showers", 82: "heavy rain showers", 95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with hail"}
NEWS_LANG = {"te": ("te", "IN:te"), "hi": ("hi", "IN:hi"), "en": ("en-IN", "IN:en")}


def _get(url):
    """Fetch a URL, keeping the answer for ten minutes so repeated questions are instant."""
    hit = _cache.get(url)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    req = urllib.request.Request(url, headers={"User-Agent": "Awaaz/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        body = resp.read()
    _cache[url] = (time.time(), body)
    return body


def place(city, home_city_id):
    """Coordinates and a name for the city asked about; the resident's own city when none is named."""
    wanted = (city or "").strip().lower()
    for cid, names in CITY_NAMES.items():
        if not wanted or wanted in {n.lower() for n in names.values()} or wanted == cid:
            if wanted or cid == home_city_id:
                return CITY_NAMES[cid]["en"], CITY_COORDS[cid]
    if not wanted:
        return CITY_NAMES.get(home_city_id, {}).get("en", "Vijayawada"), CITY_COORDS.get(home_city_id, CITY_COORDS["vijayawada"])
    found = json.loads(_get("https://geocoding-api.open-meteo.com/v1/search?count=1&name=" + urllib.parse.quote(city)))
    if not found.get("results"):
        raise LookupError(f"I couldn't find a place called {city}.")
    r = found["results"][0]
    return r["name"], (r["latitude"], r["longitude"])


def weather(city, home_city_id):
    name, (lat, lon) = place(city, home_city_id)
    data = json.loads(_get(
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&timezone=Asia%2FKolkata&forecast_days=2"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"))
    now, day = data["current"], data["daily"]
    sky = lambda code: SKY.get(code, "mixed weather")
    return {"place": name,
            "now": f"{round(now['temperature_2m'])}°C, feels like {round(now['apparent_temperature'])}°C, "
                   f"{sky(now['weather_code'])}, humidity {now['relative_humidity_2m']}%, wind {round(now['wind_speed_10m'])} km/h",
            "today": f"{sky(day['weather_code'][0])}, {round(day['temperature_2m_min'][0])} to {round(day['temperature_2m_max'][0])}°C, "
                     f"{day['precipitation_probability_max'][0]}% chance of rain",
            "tomorrow": f"{sky(day['weather_code'][1])}, {round(day['temperature_2m_min'][1])} to {round(day['temperature_2m_max'][1])}°C, "
                        f"{day['precipitation_probability_max'][1]}% chance of rain"}


def news(topic, city, home_city_id, language="en"):
    name = place(city, home_city_id)[0] if (city or not topic) else ""
    query = " ".join(x for x in [topic, name] if x) or name
    hl, ceid = NEWS_LANG.get(language, NEWS_LANG["en"])
    feed = _get(f"https://news.google.com/rss/search?q={urllib.parse.quote(query + ' when:2d')}&hl={hl}&gl=IN&ceid={ceid}")
    items = ET.fromstring(feed).findall("./channel/item")[:6]
    headlines = []
    for item in items:
        title = (item.findtext("title") or "").strip()
        source = (item.findtext("source") or "").strip()
        if source and title.endswith(f" - {source}"):
            title = title[: -len(source) - 3]
        if title:
            headlines.append(f"{title} ({source})" if source else title)
    return {"about": query, "headlines": headlines or ["No recent news found."]}
