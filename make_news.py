"""Home Sweet Home News - builds news.txt once a day for the newspaper in the
Home Sweet Home VRChat world. Friendly mix: headlines + one-line summaries only.
Headlines from BBC News RSS feeds; weather from Open-Meteo (no key needed)."""
import urllib.request, xml.etree.ElementTree as ET, json, datetime, re, html
from zoneinfo import ZoneInfo

UA = {"User-Agent": "Mozilla/5.0 (compatible; HomeSweetHomeNews/1.0)"}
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

# not news: adverts, promos and partner columns
PROMO = re.compile(r"\b(horoscope|astrology|sponsored|partner|subscribe|newsletter|deal|deals|discount|giveaway|podcast|quiz)\b", re.I)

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
    print("feed ok", key)
    for it in root.iter("item"):
        t, d = clean(it.findtext("title")), clean(it.findtext("description"))
        if not t or t.lower() in seen or AVOID.search(t + " " + d) or PROMO.search(t + " " + d): continue
        if len(d) > 170: d = d[:167].rsplit(" ", 1)[0] + "..."
        seen.add(t.lower()); out.append((t, d))
        if len(out) >= n: break
    return out

def weather(LAT, LON, fahrenheit=False):
    try:
        url = (f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
               "&daily=weathercode,temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=2"
               + ("&temperature_unit=fahrenheit" if fahrenheit else ""))
        d = json.loads(fetch(url))["daily"]
        def day(i, name):
            u = "F" if fahrenheit else "C"
            return f"{name}: {WMO.get(d['weathercode'][i], 'Mixed')}, {round(d['temperature_2m_max'][i])}{u} / {round(d['temperature_2m_min'][i])}{u}"
        return day(0, "Today"), day(1, "Tomorrow")
    except Exception as e:
        print("weather failed", e); return "Today: have a lovely day", "Tomorrow: check the window!"

# Funny news (page 2): odd, light-hearted real stories. Same family filter as everything else.
FUNNY_FEEDS = ["https://rss.upi.com/news/odd_news.rss", "https://www.goodnewsnetwork.org/feed/"]   # odd news first, uplifting news if that fails

# Joke of the day (page 2) - clean family jokes, a different one each day.
JOKES = [
    "Why did the scarecrow win an award? He was outstanding in his field.",
    "What do you call a snowman with a six-pack? An abdominal snowman.",
    "Why don't eggs tell jokes? They'd crack each other up.",
    "What do you call a fake noodle? An impasta.",
    "Why did the bicycle fall over? It was two-tyred.",
    "What do you call a bear with no teeth? A gummy bear.",
    "Why can't you trust stairs? They're always up to something.",
    "What did the ocean say to the beach? Nothing - it just waved.",
    "Why did the cookie go to the doctor? It was feeling crummy.",
    "What do you call cheese that isn't yours? Nacho cheese.",
    "How does a penguin build its house? Igloos it together.",
    "Why did the maths book look sad? It had too many problems.",
    "What do you get when you cross a snowman and a vampire? Frostbite.",
    "Why are ghosts bad at lying? You can see right through them.",
    "What did one wall say to the other? I'll meet you at the corner.",
    "Why did the golfer bring two pairs of trousers? In case he got a hole in one.",
    "What do you call a sleeping dinosaur? A dino-snore.",
    "Why did the tomato blush? It saw the salad dressing.",
    "What's orange and sounds like a parrot? A carrot.",
    "Why do cows wear bells? Because their horns don't work.",
    "What do you call a dog magician? A labracadabrador.",
    "Why was the broom late? It over-swept.",
    "What did the grape do when it got stepped on? It let out a little wine.",
    "Why don't skeletons fight each other? They don't have the guts.",
    "What do you call a fish wearing a bowtie? Sofishticated.",
    "How do you organise a space party? You planet.",
    "Why did the teddy bear say no to pudding? He was stuffed.",
    "What do elves learn at school? The elf-abet.",
    "Why was the calendar so popular? It had a lot of dates.",
    "What's brown and sticky? A stick.",
    "Why did the computer go to the doctor? It had a virus.",
    "What do you call a cow with no legs? Ground beef.",
    "Why did the banana go to the doctor? It wasn't peeling well.",
    "What's a snowman's favourite breakfast? Frosted flakes.",
    "Why did the kid bring a ladder to school? To go to high school.",
    "What did the left eye say to the right eye? Between us, something smells.",
    "Why do bees have sticky hair? Because they use honeycombs.",
    "What do you call a pig that does karate? A pork chop.",
    "Why can't a nose be 12 inches long? Because then it would be a foot.",
    "What did the big flower say to the little flower? Hi, bud!",
    "Why was the music teacher locked out? The keys were on the piano.",
    "What do you call an alligator in a vest? An investigator.",
    "Why do seagulls fly over the sea? Because if they flew over the bay they'd be bagels.",
    "What has ears but can't hear? A cornfield.",
    "Why did the lamp go to school? To get brighter.",
    "What do you call a reindeer with no eyes? No idea.",
    "Why did the sofa go to the gym? To work on its cushions.",
    "What do clouds wear under their clothes? Thunderwear.",
]

# Grown-up jokes (cheeky but clean - kids visit too). Family and grown-up jokes take turns each day.
ADULT_JOKES = [
    "I told my wife she was drawing her eyebrows too high. She looked surprised.",
    "My diet plan: if you can't see the biscuits, they don't count. I've hidden them in my mouth.",
    "I'm on a seafood diet. I see food and I eat it.",
    "Monday is a terrible way to spend one-seventh of your life.",
    "My bank sent me a letter saying I'm overdrawn. I told them so are my nerves.",
    "I've reached the age where my back goes out more than I do.",
    "My wife says I never listen to her. At least, I think that's what she said.",
    "Coffee: because adulting is hard and naps are frowned upon at work.",
    "I finally got eight hours of sleep. It took me three days, but I did it.",
    "My mother-in-law fell down a wishing well. I didn't know they actually worked.",
    "I don't need a hair stylist. My pillow gives me a new style every morning.",
    "My bed is a magical place where I suddenly remember everything I forgot to do.",
    "Wine is just fancy grape juice for grown-ups who have had a day.",
    "I went to the gym once. Never again - too many people sweating on the biscuits.",
    "My husband and I laugh about how competitive we are. But I laugh more.",
    "I'm not saying I'm old, but my birthday cake is now a fire hazard.",
    "They say money talks. Mine just waves goodbye.",
    "I asked my boss for a raise. He said, 'Sure - stand up.'",
    "My wallet is like an onion. Opening it makes me cry.",
    "The best part of a work meeting is when it gets cancelled.",
    "I'm reading a book about anti-gravity. I can't put it down.",
    "I used to be indecisive. Now I'm not so sure.",
    "Marriage is just texting each other 'Do we need anything from the shop?' until one of you dies.",
    "I'm great at multitasking. I can waste time, be unproductive and procrastinate all at once.",
    "Running late is my cardio.",
    "My fitness tracker says I'm mostly sleeping. Finally, something I'm good at.",
    "I told the doctor I broke my arm in two places. He told me to stop going to those places.",
    "The early bird can have the worm. I'll have a lie-in and a bacon sandwich.",
    "My plants and I have one thing in common: we both need more sunlight and less drama.",
    "Nothing says 'I'm an adult' like getting excited about a new sponge.",
]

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
        today, tomorrow = weather(lat, lon, fahrenheit=(name == "USA"))   # the USA reads its weather in Fahrenheit
        lines.append(f"W|{rid}|{today}|{tomorrow}")
    funny = []
    for feed in FUNNY_FEEDS:
        if len(funny) < 2:
            funny += stories(feed, 2 - len(funny), seen)
    for t, d in funny:
        lines.append(f"FUNNY|{t}|{d}")
    day = now.timetuple().tm_yday
    if day % 2 == 0: lines.append("JOKE|" + JOKES[(day // 2) % len(JOKES)])           # family joke
    else: lines.append("JOKE|" + ADULT_JOKES[(day // 2) % len(ADULT_JOKES)])           # grown-up joke
    for sign, text in horoscopes(now.strftime("%Y-%m-%d")):
        lines.append(f"HORO|{sign}|{text}")
    lines.append("FACT|" + FACTS[now.timetuple().tm_yday % len(FACTS)])
    lines.append("CREDIT|Headlines from BBC News. Weather from Open-Meteo.")
    with open("news.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
