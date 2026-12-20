"""Home Sweet Home News - builds news.txt once a day for the newspaper in the
Home Sweet Home VRChat world. Friendly mix: headlines + one-line summaries only.
Headlines from BBC News RSS feeds; weather from Open-Meteo (no key needed)."""
import urllib.request, xml.etree.ElementTree as ET, json, datetime, re, html
from zoneinfo import ZoneInfo

UA = {"User-Agent": "HomeSweetHomeNews/1.0 (VRChat world newspaper)"}
FEEDS = {
    "uk":      "https://feeds.bbci.co.uk/news/uk/rss.xml",
    "england": "https://feeds.bbci.co.uk/news/england/rss.xml",
    "sport":   "https://feeds.bbci.co.uk/sport/rss.xml",
    "science": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    "arts":    "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
    "tech":    "https://feeds.bbci.co.uk/news/technology/rss.xml",
}
# Parts of the world people can tap on the news map in the world (id, name, BBC feed, weather city, lat, lon).
# The ids must match the map buttons in Unity (0-9).
W = "https://feeds.bbci.co.uk/news/world/"
REGIONS = [
    (0, "UK",             "https://feeds.bbci.co.uk/news/uk/rss.xml", "London",      51.5072,  -0.1276),
    (1, "Europe",         W + "europe/rss.xml",                       "Paris",       48.8566,   2.3522),
    (2, "USA",            W + "us_and_canada/rss.xml",                "New York",    40.7128, -74.0060),
    (3, "Canada",         W + "us_and_canada/rss.xml",                "Toronto",     43.6532, -79.3832),
    (4, "Latin America",  W + "latin_america/rss.xml",                "Mexico City", 19.4326, -99.1332),
    (5, "Africa",         W + "africa/rss.xml",                       "Nairobi",     -1.2921,  36.8219),
    (6, "Middle East",    W + "middle_east/rss.xml",                  "Dubai",       25.2048,  55.2708),
    (7, "India",          W + "asia/india/rss.xml",                   "Delhi",       28.6139,  77.2090),
    (8, "East Asia",      W + "asia/rss.xml",                         "Tokyo",       35.6762, 139.6503),
    (9, "Australia & NZ", W + "australia/rss.xml",                    "Sydney",     -33.8688, 151.2093),
]

# Family home: leave out the upsetting stories
AVOID = re.compile(r"\b(kill|killed|killing|murder|dead|death|deaths|dies|died|die|war|attack|attacks|abuse|abused|stab|stabbed|stabbing|shoot|shot|shooting|"
                   r"gun|crash|rape|raped|terror|terrorist|bomb|bombing|missile|jailed|jail|prison|sentenced|court|trial|assault|assaulted|missing|"
                   r"injured|injury|fatal|victim|victims|police|arrest|arrested|charged|guilty|sex|sexual|drug|drugs|suicide|self-harm|"
                   r"cancer|disease|outbreak|hostage|strike|strikes|riot|violence|violent|knife|crime|fraud|scam|body|bodies|funeral|grief|tragedy)\b", re.I)

FACTS = [
    "Honey never goes off - pots found in ancient Egyptian tombs were still edible.",
    "A group of flamingos is called a flamboyance.",
    "Octopuses have three hearts.",
    "Bananas are berries, but strawberries are not.",
    "The Eiffel Tower grows around 15cm taller on hot summer days.",
    "Sea otters hold hands while they sleep so they don't drift apart.",
    "A day on Venus is longer than its year.",
    "Cows have best friends and get stressed when they are apart.",
    "The first oranges weren't orange - they were green.",
    "Wombat poo is cube-shaped.",
    "There are more possible games of chess than atoms in the known universe.",
    "Butterflies taste with their feet.",
    "A bolt of lightning is about five times hotter than the surface of the Sun.",
    "Hot water can freeze faster than cold water in some conditions.",
    "Koalas sleep up to 22 hours a day.",
    "The shortest war in history lasted about 38 minutes.",
    "Penguins propose to each other with a pebble.",
    "Your nose can remember around 50,000 different smells.",
    "Scotland's national animal is the unicorn.",
    "Snails can sleep for up to three years.",
    "A cloud can weigh more than a million kilograms.",
    "Apples float because they are about a quarter air.",
    "Hedgehogs were once called hedgepigs.",
    "The dot over a lowercase i is called a tittle.",
    "Pineapples take about two years to grow.",
    "Some cats are allergic to people.",
    "Owls can't move their eyes, so they turn their heads instead.",
    "The Moon is drifting away from Earth by about 3.8cm a year.",
    "Carrots were originally purple.",
    "A teaspoon of honey is the life's work of about twelve bees.",
]

WMO = {0: "Clear and sunny", 1: "Mostly sunny", 2: "Partly cloudy", 3: "Cloudy", 45: "Foggy", 48: "Frosty fog",
       51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 56: "Freezing drizzle", 57: "Freezing drizzle",
       61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
       71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains", 80: "Light showers", 81: "Showers",
       82: "Heavy showers", 85: "Snow showers", 86: "Heavy snow showers", 95: "Thunderstorms", 96: "Thunderstorms", 99: "Thunderstorms"}

def clean(s):
    s = html.unescape(s or "")
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("|", "-").replace("<", "").replace(">", "").replace("\n", " ").strip()
    return re.sub(r"\s+", " ", s)

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()

def stories(key, n, seen):
    out = []
    try:
        root = ET.fromstring(fetch(FEEDS.get(key, key)))
    except Exception as e:
        print("feed failed", key, e); return out
    for it in root.iter("item"):
        t, d = clean(it.findtext("title")), clean(it.findtext("description"))
        if not t or t.lower() in seen or AVOID.search(t + " " + d): continue
        if len(d) > 170: d = d[:167].rsplit(" ", 1)[0] + "..."
        seen.add(t.lower()); out.append((t, d))
        if len(out) >= n: break
    return out

def weather(LAT, LON):
    try:
        url = (f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
               "&daily=weathercode,temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=2")
        d = json.loads(fetch(url))["daily"]
        def day(i, name):
            return f"{name}: {WMO.get(d['weathercode'][i], 'Mixed')}, {round(d['temperature_2m_max'][i])}C / {round(d['temperature_2m_min'][i])}C"
        return day(0, "Today"), day(1, "Tomorrow")
    except Exception as e:
        print("weather failed", e); return "Today: have a lovely day", "Tomorrow: check the window!"

# Daily horoscopes (page 2) - just for fun, friendly and family-safe, made fresh each day.
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
H_START = ["A friendly face brings good news", "Today is perfect for a cosy catch-up", "Your kind words make someone's day",
           "A small surprise is on its way", "Take things slowly and enjoy a warm drink", "A creative idea sparks",
           "Someone notices how helpful you are", "Good luck follows a smile today", "An old friend may get in touch",
           "It's a great day to try something new", "Patience pays off this week", "Laughter is on the cards",
           "A tidy-up leaves you feeling lighter", "Your sense of humour wins the day", "A quiet moment brings a big idea",
           "Sharing a meal brings everyone closer"]
H_END = ["say yes to the invite.", "treat yourself to something sweet.", "the evening looks especially bright.", "trust your instincts.",
         "share it with the people you love.", "a short walk will clear your head.", "keep your plans simple.", "music lifts your mood.",
         "a cup of hot chocolate helps.", "plan something fun for the weekend.", "listen before you decide.", "a game night is a winner."]
COLOURS = ["blue", "green", "gold", "red", "silver", "purple", "orange", "pink", "teal", "white"]

def horoscopes(day):
    import random
    out = []
    for sign in SIGNS:
        r = random.Random(f"{day}-{sign}")
        out.append((sign, f"{r.choice(H_START)} - {r.choice(H_END)} Lucky colour: {r.choice(COLOURS)}."))
    return out

def main():
    try:
        now = datetime.datetime.now(ZoneInfo("Europe/London"))
    except Exception:
        now = datetime.datetime.now(datetime.timezone.utc)   # Windows without time-zone data
    seen, lines = set(), []
    lines.append("DATE|" + now.strftime("%A %d %B %Y").replace(" 0", " "))
    for page, picks in ((1, [("uk", 3)]), (2, []), (3, [("sport", 4)]), (4, [("arts", 2), ("science", 1), ("tech", 1)])):
        for key, n in picks:
            for t, d in stories(key, n, seen):
                lines.append(f"S|{page}|{t}|{d}")
    # your area (page 2): 3 local stories + weather for each area on the map
    for rid, name, feed, town, lat, lon in REGIONS:
        lines.append(f"AREA|{rid}|{name}|{town}")
        for t, d in stories(feed, 3, set(seen)):
            lines.append(f"R|{rid}|{t}|{d}")
        today, tomorrow = weather(lat, lon)
        lines.append(f"W|{rid}|{today}|{tomorrow}")
    for sign, text in horoscopes(now.strftime("%Y-%m-%d")):
        lines.append(f"HORO|{sign}|{text}")
    lines.append("FACT|" + FACTS[now.timetuple().tm_yday % len(FACTS)])
    lines.append("CREDIT|Headlines from BBC News. Weather from Open-Meteo.")
    with open("news.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
