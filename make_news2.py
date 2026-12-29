"""Home Sweet Home News, edition 2 - builds news2.txt once a day.
Every part of the world on the news map gets its OWN complete paper: its own front page, news, sport,
life & culture, weather, date, jokes, facts and puzzles. Nothing is shared between areas except the stars.
Headlines + one-line summaries only, from each area's own news services (RSS). Weather from Open-Meteo.
The older news.txt (made by make_news.py) is left alone - the published world still reads it."""
import urllib.request, xml.etree.ElementTree as ET, json, datetime, re, html, random
from zoneinfo import ZoneInfo

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept": "application/rss+xml, application/xml, text/xml, */*"}
BBC = "https://feeds.bbci.co.uk/"
GDN = "https://www.theguardian.com/"

# Family home: leave out the upsetting stories
AVOID = re.compile(r"\b(kill|kills|killed|killing|murder|murdered|dead|death|deaths|dies|died|die|war|wars|attack|attacks|attacked|abuse|abused|stab|stabbed|stabbing|shoot|shot|shooting|"
                   r"gun|gunman|crash|crashes|rape|raped|terror|terrorist|bomb|bombs|bombing|missile|missiles|jailed|jail|prison|sentenced|court|trial|assault|assaulted|missing|"
                   r"injured|injury|injuries|fatal|victim|victims|police|arrest|arrested|charged|guilty|sex|sexual|drug|drugs|suicide|self-harm|"
                   r"cancer|disease|outbreak|hostage|hostages|strike|strikes|airstrike|airstrikes|riot|riots|violence|violent|knife|crime|fraud|scam|body|bodies|funeral|grief|tragedy|"
                   r"troops|militants|militant|massacre|genocide|famine|kidnap|kidnapped|abducted|execution|executed|shelling|drone|drones|ceasefire|invasion|"
                   r"earthquake|wildfire|flood|floods|cyclone|hurricane|tornado|ebola|cholera|virus|lawsuit|sues|sued|convicted|trafficking)\b", re.I)
PROMO = re.compile(r"\b(horoscope|astrology|sponsored|partner|subscribe|newsletter|deal|deals|discount|giveaway|podcast|quiz|live blog|as it happened|watch live|crossword|sudoku|wordle)\b", re.I)

WMO = {0: "Clear and sunny", 1: "Mostly sunny", 2: "Partly cloudy", 3: "Cloudy", 45: "Foggy", 48: "Frosty fog",
       51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 56: "Freezing drizzle", 57: "Freezing drizzle",
       61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
       71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains", 80: "Light showers", 81: "Showers",
       82: "Heavy showers", 85: "Snow showers", 86: "Heavy snow showers", 95: "Thunderstorms", 96: "Thunderstorms", 99: "Thunderstorms"}

LATAM = r"\b(brazil|brazilian|argentin\w*|mexic\w*|colombia\w*|chile\w*|peru\w*|uruguay\w*|paraguay\w*|ecuador\w*|bolivia\w*|venezuela\w*|libertadores|sudamericana|copa america|boca|river plate|flamengo|palmeiras|santos|corinthians|liga mx|messi|neymar|vinicius|sao paulo|buenos aires|rio)\b"
EASIA = r"\b(japan\w*|tokyo|osaka|korea\w*|seoul|china|chinese|beijing|shanghai|hong kong|taiwan\w*|taipei|mongolia\w*|k-pop|anime|sumo|ohtani)\b"
ANZ = r"\b(australia\w*|aussie\w*|sydney|melbourne|brisbane|perth|adelaide|new zealand|kiwi\w*|auckland|wellington|queensland|victoria|tasmania\w*|all blacks|wallabies|matildas|socceroos|afl|nrl|big bash|ashes)\b"
INDIA = r"\b(india\w*|delhi|mumbai|bengaluru|bangalore|chennai|kolkata|hyderabad|ipl|bcci|kohli|rohit|bollywood|kerala|punjab|gujarat|tamil)\b"
AFRICA = r"\b(africa\w*|nigeria\w*|kenya\w*|ghana\w*|egypt\w*|morocc\w*|senegal\w*|ethiopia\w*|uganda\w*|tanzania\w*|cameroon\w*|ivory coast|zambia\w*|zimbabwe\w*|springboks|afcon|caf|lagos|nairobi|johannesburg|cape town|accra)\b"
MIDEAST = r"\b(saudi\w*|riyadh|jeddah|dubai|abu dhabi|uae|emirat\w*|qatar\w*|doha|kuwait\w*|bahrain\w*|oman\w*|jordan\w*|egypt\w*|turk\w*|istanbul|al hilal|al nassr|al ittihad|gulf|arab\w*|middle east)\b"
EUROPE = r"\b(franc\w*|french|paris|german\w*|berlin|spain|spanish|madrid|barcelona|ital\w*|rome|milan|netherlands|dutch|belgi\w*|portug\w*|lisbon|swed\w*|norw\w*|denmark|danish|finland|finnish|poland|polish|austria\w*|swiss|switzerland|greece|greek|ireland|irish|europe\w*|eu|uefa|champions league|bundesliga|la liga|serie a|ligue 1|psg|bayern|juventus|tour de france)\b"
CANADA = r"\b(canad\w*|toronto|montreal|vancouver|ottawa|calgary|edmonton|winnipeg|quebec|ontario|alberta|maple leafs|canadiens|oilers|canucks|raptors|blue jays|cfl|nhl)\b"
USONLY = r"^(?!.*\b(canad\w*|toronto|montreal|vancouver|ottawa)\b)"

# id, name, weather town, lat, lon, time zone, US-style date?, Fahrenheit?  - ids must match the map buttons in Unity (0-9)
AREAS = [
    dict(id=0, name="UK", town="London", lat=51.5072, lon=-0.1276, tz="Europe/London",
         news=[BBC + "news/uk/rss.xml", BBC + "news/england/rss.xml", GDN + "uk-news/rss"],
         sport=[BBC + "sport/rss.xml", GDN + "uk/sport/rss"],
         life=[BBC + "news/entertainment_and_arts/rss.xml", GDN + "uk/culture/rss", BBC + "news/science_and_environment/rss.xml"],
         odd=[GDN + "uk-news/rss"]),
    dict(id=1, name="Europe", town="Paris", lat=48.8566, lon=2.3522, tz="Europe/Paris",
         news=[BBC + "news/world/europe/rss.xml", "https://rss.dw.com/rdf/rss-en-eu", "https://www.euronews.com/rss?level=theme&name=news", GDN + "world/europe-news/rss"],
         sport=[("https://rss.dw.com/rdf/rss-en-sports", None), ("https://www.euronews.com/rss?level=theme&name=sport", None), (BBC + "sport/football/rss.xml", EUROPE), (GDN + "football/rss", EUROPE)],
         life=["https://www.euronews.com/rss?level=vertical&name=culture", "https://rss.dw.com/rdf/rss-en-cul", "https://www.euronews.com/rss?level=vertical&name=travel"],
         odd=[]),
    dict(id=2, name="USA", town="New York", lat=40.7128, lon=-74.0060, tz="America/New_York", us_date=True, fahrenheit=True,
         news=[("https://feeds.npr.org/1003/rss.xml", USONLY), ("https://www.cbsnews.com/latest/rss/us", USONLY), ("https://abcnews.go.com/abcnews/usheadlines", USONLY), (GDN + "us-news/rss", USONLY)],
         sport=[("https://www.espn.com/espn/rss/news", USONLY), ("https://www.cbssports.com/rss/headlines/", USONLY), (GDN + "us/sport/rss", USONLY)],
         life=["https://feeds.npr.org/1008/rss.xml", "https://www.cbsnews.com/latest/rss/entertainment", GDN + "us/culture/rss"],
         odd=["https://rss.upi.com/news/odd_news.rss"]),
    dict(id=3, name="Canada", town="Toronto", lat=43.6532, lon=-79.3832, tz="America/Toronto", us_date=True,
         news=["https://www.cbc.ca/webfeed/rss/rss-canada", "https://globalnews.ca/canada/feed/", "https://www.ctvnews.ca/rss/ctvnews-ca-canada-public-rss-1.822284"],
         sport=["https://www.cbc.ca/webfeed/rss/rss-sports", "https://www.sportsnet.ca/feed/", ("https://www.espn.com/espn/rss/nhl/news", None)],
         life=["https://www.cbc.ca/webfeed/rss/rss-arts", "https://globalnews.ca/entertainment/feed/", "https://www.cbc.ca/webfeed/rss/rss-technology"],
         odd=[]),
    dict(id=4, name="Latin America", town="Mexico City", lat=19.4326, lon=-99.1332, tz="America/Mexico_City",
         news=[BBC + "news/world/latin_america/rss.xml", "https://en.mercopress.com/rss/", "https://mexiconewsdaily.com/feed/", (GDN + "world/americas/rss", LATAM)],
         sport=[("https://www.espn.com/espn/rss/soccer/news", LATAM), (BBC + "sport/football/rss.xml", LATAM), (GDN + "football/rss", LATAM), ("https://en.mercopress.com/rss/", r"\b(football|soccer|cup|copa|league|olympic\w*|tennis|rugby|race|racing|champion\w*|match|team|coach)\b")],
         life=["https://mexiconewsdaily.com/category/culture/feed/", "https://mexiconewsdaily.com/category/food/feed/", (GDN + "world/americas/rss", LATAM)],
         odd=[]),
    dict(id=5, name="Africa", town="Nairobi", lat=-1.2921, lon=36.8219, tz="Africa/Nairobi",
         news=[BBC + "news/world/africa/rss.xml", GDN + "world/africa/rss", "https://allafrica.com/tools/headlines/rdf/latest/headlines.rdf", "https://feeds.news24.com/articles/news24/TopStories/rss"],
         sport=[BBC + "sport/africa/rss.xml", "https://allafrica.com/tools/headlines/rdf/sport/headlines.rdf", "https://feeds.news24.com/articles/sport/TopStories/rss", (BBC + "sport/football/rss.xml", AFRICA)],
         life=["https://allafrica.com/tools/headlines/rdf/entertainment/headlines.rdf", "https://allafrica.com/tools/headlines/rdf/travel/headlines.rdf", "https://allafrica.com/tools/headlines/rdf/environment/headlines.rdf"],
         odd=[]),
    dict(id=6, name="Middle East", town="Dubai", lat=25.2048, lon=55.2708, tz="Asia/Dubai",
         news=["https://www.arabnews.com/rss.xml", "https://www.thenationalnews.com/arc/outboundfeeds/rss/?outputType=xml", BBC + "news/world/middle_east/rss.xml", "https://gulfnews.com/feed", GDN + "world/middleeast/rss"],
         sport=["https://www.arabnews.com/cat/5/rss.xml", "https://www.thenationalnews.com/arc/outboundfeeds/rss/category/sport/?outputType=xml", (BBC + "sport/football/rss.xml", MIDEAST), ("https://www.espn.com/espn/rss/soccer/news", MIDEAST)],
         life=["https://www.arabnews.com/cat/4/rss.xml", "https://www.thenationalnews.com/arc/outboundfeeds/rss/category/arts-culture/?outputType=xml", "https://www.thenationalnews.com/arc/outboundfeeds/rss/category/lifestyle/?outputType=xml"],
         odd=[]),
    dict(id=7, name="India", town="Delhi", lat=28.6139, lon=77.2090, tz="Asia/Kolkata",
         news=["https://www.thehindu.com/news/national/feeder/default.rss", "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms", BBC + "news/world/asia/india/rss.xml", "https://indianexpress.com/section/india/feed/"],
         sport=["https://www.thehindu.com/sport/feeder/default.rss", "https://timesofindia.indiatimes.com/rssfeeds/4719148.cms", ("https://www.espncricinfo.com/rss/content/story/feeds/0.xml", INDIA), (BBC + "sport/cricket/rss.xml", INDIA)],
         life=["https://www.thehindu.com/entertainment/feeder/default.rss", "https://www.thehindu.com/life-and-style/feeder/default.rss", "https://www.thehindu.com/sci-tech/feeder/default.rss"],
         odd=[]),
    dict(id=8, name="East Asia", town="Tokyo", lat=35.6762, lon=139.6503, tz="Asia/Tokyo",
         news=["https://www.japantimes.co.jp/feed/", "https://www.scmp.com/rss/91/feed", "https://www3.nhk.or.jp/nhkworld/en/news/list.xml", (BBC + "news/world/asia/rss.xml", EASIA), (GDN + "world/asia-pacific/rss", EASIA), "https://en.yna.co.kr/RSS/news.xml"],
         sport=["https://www.scmp.com/rss/95/feed", ("https://www.japantimes.co.jp/feed/", r"\b(sumo|baseball|soccer|football|j\.?league|olympic\w*|tennis|golf|rugby|marathon|basketball|ohtani|grand prix|world cup|champion\w*)\b"), "https://en.yna.co.kr/RSS/sports.xml", ("https://www.espn.com/espn/rss/news", EASIA)],
         life=["https://www.scmp.com/rss/94/feed", "https://en.yna.co.kr/RSS/culture.xml", ("https://www.japantimes.co.jp/feed/", r"\b(food|travel|film|art|music|festival|culture|anime|manga|fashion|garden|museum)\b"), "https://www.scmp.com/rss/322296/feed"],
         odd=[]),
    dict(id=9, name="Australia & NZ", town="Sydney", lat=-33.8688, lon=151.2093, tz="Australia/Sydney",
         news=["https://www.abc.net.au/news/feed/51120/rss.xml", "https://www.rnz.co.nz/rss/national.xml", GDN + "australia-news/rss", BBC + "news/world/australia/rss.xml", "https://www.sbs.com.au/news/feed"],
         sport=["https://www.abc.net.au/news/feed/45924/rss.xml", "https://www.rnz.co.nz/rss/sport.xml", GDN + "au/sport/rss"],
         life=[GDN + "au/culture/rss", "https://www.abc.net.au/news/feed/1534/rss.xml", "https://www.rnz.co.nz/rss/lifestyle.xml", GDN + "au/lifeandstyle/rss"],
         odd=[]),
]

# ---------------------------------------------------------------- jokes: each area has its own (cheeky but clean - kids visit too)
JOKES = {
 "UK": ["Why did the Englishman bring a ladder to the pub? He heard the drinks were on the house.",
        "I asked for a cup of tea in space. They said they only had gravi-tea.",
        "What do you call a queue of rabbits hopping backwards? A receding hare line.",
        "British summer: three hot days and a thunderstorm.",
        "Why don't the Tube trains tell jokes? There are always delays in the delivery.",
        "I told my mate a joke about a roundabout. He's still going on about it.",
        "What's a Yorkshireman's favourite kind of music? Owt but nowt too loud.",
        "My dog ate the Sunday roast. Now he's a pure bred.",
        "Why did the scone go to the doctor? It was feeling crumby - and nobody could agree how to say its name.",
        "I've started a business selling umbrellas in Manchester. It's the only job with guaranteed overtime.",
        "What do you call a seagull at the seaside with chips? A thief with wings.",
        "Why was the biscuit sad? Because its mum had been a wafer so long.",
        "The weather forecast said 'sunny spells'. It was spelt R-A-I-N.",
        "I went to a chippy in Scotland and asked for something healthy. They battered a salad."],
 "Europe": ["Why did the French chef stop at one egg? Because one egg is un oeuf.",
        "What do you call a Dutchman with a great sense of balance? Clog-footed and proud.",
        "I tried to learn German but the words were too long. I'm still reading the first one.",
        "Why don't Italians tell pasta jokes to strangers? They prefer it al dente - firm but friendly.",
        "What's the most relaxed country in Europe? Slow-vakia.",
        "A Spaniard, a nap and a sunny afternoon walk into a bar. Nobody comes out until five.",
        "Why did the croissant go to the gym? It wanted to be a little less flaky.",
        "What do you call a Belgian who doesn't like chips? Lost.",
        "Swiss trains are so punctual the passengers apologise for being early.",
        "Why was the Greek salad so calm? It had feta things to worry about.",
        "I ordered a small coffee in Italy. It was so small the cup looked embarrassed.",
        "How do you know you're in Scandinavia? The furniture arrives flat and the sun doesn't.",
        "What did the baguette say to the cheese? You make me feel grate.",
        "Why did the tourist bring string to Venice? In case he got canal-lost."],
 "USA": ["Why did the American football coach go to the bank? To get his quarterback.",
        "What's the smartest state? Alabama - it has four A's and a B.",
        "Why don't New Yorkers play hide and seek? Good luck finding parking, let alone a hiding spot.",
        "What did Delaware? Her New Jersey.",
        "Why is baseball the coolest sport? All those fans.",
        "How do you organize a party in Texas? You make it bigger.",
        "What do you call a Californian who's cold? Anybody when it drops below 65.",
        "Why did the cowboy adopt a dachshund? He wanted to get a long little doggie.",
        "I ordered a small soda at the drive-thru. They handed me a bucket with a straw.",
        "Why did the turkey join the band on Thanksgiving? It had the drumsticks.",
        "What's a Floridian's favorite season? Air conditioning.",
        "Why couldn't the pony sing at the rodeo? It was a little hoarse.",
        "My Fitbit thinks walking from the parking lot to the mall counts as a hike. In America, it does.",
        "Why are pancakes like the Fourth of July? Both are better stacked and with a little syrup-rise."],
 "Canada": ["Why did the Canadian cross the road? To say sorry to the other side.",
        "How do you get 50 Canadians out of a pool? You say, 'Please get out of the pool.'",
        "What do you call a moose with no name? Anony-moose.",
        "Why don't Canadians play hide and seek in winter? Their breath gives them away, eh.",
        "What's a hockey player's favourite drink? Penal-tea.",
        "Canada has two seasons: winter and road construction.",
        "Why did the maple tree go to the doctor? It was feeling sappy.",
        "What do you call a polite beaver? A dam good neighbour.",
        "I spilled poutine on my toque. Most Canadian sentence I've ever said.",
        "Why was the goose so popular in Toronto? Nobody dared to tell it otherwise.",
        "How cold is it in Winnipeg? The snowmen are asking to come inside.",
        "What did the Zamboni say to the ice? I've got you covered.",
        "A double-double and a box of doughnut holes: the breakfast of champions and commuters.",
        "Why are Canadian bills so cheerful? They've got a little colour in their cheeks."],
 "Latin America": ["Why did the taco go to the party alone? It didn't want to get wrapped up in drama.",
        "What do you call a llama who tells jokes? A real spit-take.",
        "In Brazil, football isn't a matter of life and death. It's more important than that - and louder.",
        "Why was the avocado so calm? It was in a good place - on toast.",
        "What do you call a sleepy salsa dancer? A cha-cha-chair.",
        "Why did the Argentine bring a spoon to the barbecue? Just in case the steak was so tender it didn't need a knife.",
        "My abuela says dinner is at eight. That means the food arrives at ten and the cousins at eleven.",
        "Why don't jalapenos gossip? They can't keep things mild.",
        "What's a sloth's favourite dance? Whatever was playing an hour ago.",
        "Why did the coffee bean stay in Colombia? It had grounds to.",
        "A siesta is not laziness. It's a strategic recharge between lunch and second lunch.",
        "What did the nacho say to the cheese? Without you I'm just a chip off the old block.",
        "Why are pinatas so brave? They always go out with a bang.",
        "The bus said 'five minutes away'. That was a philosophical statement, not a timetable."],
 "Africa": ["Why don't elephants use computers? They're afraid of the mouse.",
        "What do you call a lion who's a good golfer? Roarin' McIlroy.",
        "Why was the giraffe late? It got stuck in a neck-and-neck traffic jam.",
        "African time: the party starts at six, so we'll leave the house at eight.",
        "Why did the zebra refuse the photo? It didn't want to be seen in black and white only.",
        "My auntie's jollof is the best. Every auntie's jollof is the best. Do not start that argument.",
        "What's a cheetah's least favourite game? Hide and seek - nobody believes it's playing fair.",
        "Why did the hippo stay in the pool? It was having a wallow of a time.",
        "The rain came early this year. So did everyone's opinions about it.",
        "What do you call a meerkat on guard duty? A stand-up guy.",
        "Why did the footballer bring string to the match? To tie the score.",
        "A minibus taxi has room for fourteen. And always, somehow, one more.",
        "Why don't ostriches tell secrets? They can't keep their heads down - despite the rumours.",
        "Grandmother's stories have no end. They just pause for tea."],
 "Middle East": ["Why did the camel get the job? It had the right hump-anity.",
        "What do you call a date that never arrives? A palm-is.",
        "The coffee here is so strong it files its own paperwork.",
        "Why did the hummus break up with the pitta? It felt it was being dipped for granted.",
        "How hot was it today? The shade asked for shade.",
        "Why are falafels great at parties? They're always on a roll.",
        "My uncle says, 'One more cup of tea.' That was four cups ago.",
        "What's a camel's favourite day? Hump day, obviously.",
        "Why did the tourist bring a ladder to Dubai? He heard the buildings were on another level.",
        "Dinner invitation: 'Come hungry.' Translation: you will leave carrying leftovers for a week.",
        "Why don't carpets ever get lost? They always know their way around the room.",
        "What did the baklava say to the diet? It's not you, it's honey.",
        "Bargaining at the souk is a sport. Both sides win and both sides pretend they lost.",
        "Why was the falcon so confident? It always looks down on its problems."],
 "India": ["Why did the cricketer go to the bank? To check his run rate.",
        "Chai is not a drink. It is a meeting, a break and a solution.",
        "Why did the samosa go to school? To get a little more filling.",
        "How do you know a wedding is small? Only five hundred guests.",
        "Why was the auto-rickshaw so confident? It always finds a gap.",
        "My mother asked what I want for dinner. That was a rhetorical question.",
        "What's a batsman's favourite season? Spring - plenty of bounce.",
        "'Five minutes' in Delhi traffic is a unit of hope, not time.",
        "Why did the mango refuse to share? It was too sweet to split.",
        "Indian relatives have one question: 'So, what's next?'",
        "Why don't spices ever feel lonely? They always come in a masala.",
        "The match is in the last over. No one in the country is breathing.",
        "What did the roti say to the curry? I'm nothing without you - scoop me up.",
        "Why did the peacock skip the monsoon party? Kidding. It was the first one dancing."],
 "East Asia": ["Why did the sushi chef get promoted? He was on a roll.",
        "What do you call a panda with no bamboo? Hangry.",
        "Tokyo trains are so on time that a 20-second delay comes with an apology.",
        "Why was the noodle so relaxed? It had no bones to pick.",
        "What's a karaoke singer's favourite vegetable? The mic-rowave... no wait, the beet.",
        "Why did the tea go to school in Kyoto? To become a little more steeped in tradition.",
        "My bubble tea order has more options than my career.",
        "Why don't ninjas make good comedians? You never see the punchline coming.",
        "What did the dumpling say at the party? I'm stuffed.",
        "Convenience stores here are so good that the fridge at home is jealous.",
        "Why was the bullet train good at school? It was always on the right track.",
        "A vending machine on every corner: because walking thirty metres without a drink is too risky.",
        "What do you call a K-pop fan with no tickets? Still refreshing the page.",
        "Why did the cat cafe hire a new manager? The old one kept taking naps on the job."],
 "Australia & NZ": ["Why did the kangaroo stop drinking coffee? It got too jumpy.",
        "What do you call a lazy baby kangaroo? A pouch potato.",
        "How does a Kiwi find a sheep in tall grass? Very satisfying.",
        "Why don't koalas count as bears? They don't have the koala-fications.",
        "What's an Aussie's favourite kind of music? Barbie-shop quartet.",
        "Why did the emu cross the road? To prove it wasn't chicken.",
        "It's so hot in the outback the trees are whistling for the dogs.",
        "What do you call a boomerang that doesn't come back? A stick.",
        "A New Zealander's weather forecast: four seasons, all before lunch.",
        "Why did the wombat get the job? It really dug the work.",
        "Aussie directions: 'Just down the road, mate.' That's four hours.",
        "What did the magpie say to the cyclist? Nothing. It let its beak do the talking.",
        "Why was the kiwi bird embarrassed? Everyone kept mistaking it for fruit.",
        "'No worries' can mean yes, no, maybe, thank you or goodbye. Context is everything."],
}

FACTS = {
 "UK": ["Big Ben is the name of the bell, not the clock tower.", "The UK drinks around 100 million cups of tea every day.", "Scotland's national animal is the unicorn.",
        "The London Underground is the oldest underground railway in the world.", "There is a village in Wales with 58 letters in its name.", "The King's Guard bearskin hats stand about 45 cm tall.",
        "Britain has more than 6,000 islands.", "Fish and chips was never rationed during the Second World War."],
 "Europe": ["The Eiffel Tower grows around 15 cm taller on hot summer days.", "Vatican City is the smallest country in the world.", "Norway has a town called Hell, and it freezes over every winter.",
        "Italy has more UNESCO World Heritage Sites than any other country.", "The Netherlands has more bicycles than people.", "Finland has about two million saunas for 5.5 million people.",
        "Switzerland has four national languages.", "Belgium produces more than 200,000 tonnes of chocolate a year."],
 "USA": ["Alaska has more coastline than all the other states put together.", "The Statue of Liberty was a gift from France.", "There are more than 4,000 hot springs and geysers in Yellowstone.",
        "The Library of Congress holds more than 170 million items.", "Hawaii is the only U.S. state made up entirely of islands.", "The United States has 63 national parks.",
        "The Grand Canyon is about 277 miles long.", "Americans eat around 100 acres of pizza a day."],
 "Canada": ["Canada has more lakes than the rest of the world combined.", "Canada has the longest coastline of any country.", "The town of Churchill, Manitoba is known as the polar bear capital of the world.",
        "Canada produces about 70 percent of the world's maple syrup.", "Basketball was invented by a Canadian, James Naismith.", "The Trans-Canada Highway is one of the longest national roads on Earth.",
        "Canada has six time zones.", "There are more than 100,000 moose in Newfoundland alone."],
 "Latin America": ["The Amazon rainforest makes about a fifth of the world's river water flow.", "Mexico City is slowly sinking by several centimetres a year.", "Chile's Atacama Desert is the driest non-polar desert on Earth.",
        "Brazil is home to more kinds of plants than any other country.", "Lake Titicaca is the highest lake in the world that big ships can sail on.", "Chocolate was first made in Mexico and Central America thousands of years ago.",
        "Argentina's Iguazu Falls has around 275 separate waterfalls.", "Costa Rica has no army and about five percent of the world's wildlife species."],
 "Africa": ["Africa has 54 countries - more than any other continent.", "The Sahara is roughly the size of the United States.", "Lake Victoria is the largest lake in Africa and the largest tropical lake in the world.",
        "More than 2,000 languages are spoken across Africa.", "Mount Kilimanjaro is the tallest free-standing mountain on Earth.", "The Nile flows north through eleven countries.",
        "Ethiopia has its own calendar with thirteen months.", "Elephants in Africa can drink up to 200 litres of water a day."],
 "Middle East": ["The Burj Khalifa in Dubai is the tallest building in the world.", "Coffee drinking began in Yemen more than 500 years ago.", "The Dead Sea is so salty that people float without trying.",
        "Petra in Jordan was carved straight into rose-red rock.", "Dates have been farmed in the region for more than 6,000 years.", "Oman is one of the world's main sources of frankincense.",
        "Qatar is flat - its highest point is only about 100 metres.", "Falcons can have their own passports in the UAE."],
 "India": ["India has more than 20 official languages.", "Chess is believed to have begun in India around 1,500 years ago.", "The Indian railway carries more than 20 million passengers a day.",
        "India is the world's largest producer of milk and of mangoes.", "The game of snakes and ladders started in India.", "The Kumbh Mela is the largest gathering of people on Earth.",
        "Shampoo comes from a Hindi word, champo.", "India has a floating post office on Dal Lake in Srinagar."],
 "East Asia": ["Japan has more than 5 million vending machines.", "The Great Wall of China is more than 21,000 km long.", "South Korea has some of the fastest home internet in the world.",
        "Tokyo is the most populous metropolitan area on Earth.", "Mongolia has more horses than people.", "Japan's bullet trains have run since 1964.",
        "Tea was first drunk in China thousands of years ago.", "Taiwan's Taipei 101 has a 660-tonne ball inside to steady it in the wind."],
 "Australia & NZ": ["Australia is wider than the Moon.", "New Zealand was the first country to give women the vote, in 1893.", "Wombat poo is cube-shaped.",
        "The Great Barrier Reef is the largest living structure on Earth.", "New Zealand has more sheep than people.", "Australia has more than 10,000 beaches.",
        "Kangaroos can't walk backwards.", "The kiwi lays one of the biggest eggs for its body size of any bird."],
}

# puzzle words so the puzzles sound local too
PUZZLE = {
 "UK": ("The tea tray", "plates", "biscuits"), "Europe": ("The bakery", "trays", "croissants"), "USA": ("The cookie jar", "plates", "cookies"),
 "Canada": ("The doughnut run", "boxes", "doughnuts"), "Latin America": ("The taco stand", "plates", "tacos"), "Africa": ("The market stall", "baskets", "mangoes"),
 "Middle East": ("The sweet shop", "trays", "pieces of baklava"), "India": ("The sweet box", "boxes", "laddoos"), "East Asia": ("The dumpling house", "baskets", "dumplings"),
 "Australia & NZ": ("The bake sale", "trays", "lamingtons"),
}

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
H_START = ["A friendly face brings good news", "Today is perfect for a cosy catch-up", "Your kind words make someone's day",
           "A small surprise is on its way", "Take things slowly and enjoy a warm drink", "A creative idea sparks",
           "Someone notices how helpful you are", "Good luck follows a smile today", "An old friend may get in touch",
           "It's a great day to try something new", "Patience pays off this week", "Laughter is on the cards",
           "A tidy-up leaves you feeling lighter", "Your sense of humour wins the day", "A quiet moment brings a big idea",
           "Sharing a meal brings everyone closer"]
H_END = ["say yes to the invite.", "treat yourself to something sweet.", "the evening looks especially bright.", "trust your instincts.",
         "share it with the people you love.", "a short walk will clear your head.", "keep your plans simple.", "music lifts your mood.",
         "a warm drink helps.", "plan something fun for the weekend.", "listen before you decide.", "a game night is a winner."]

LOG = []

def clean(s):
    s = html.unescape(html.unescape(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("|", "-").replace("<", "").replace(">", "").replace("\n", " ").replace("\r", " ").strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*(Continue reading\.\.\.|Read more\.?|\[\u2026\]|\[\.\.\.\]|The post .* appeared first on .*)$", "", s).strip()
    return s

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return r.read()

_cache = {}
def items(url):
    """(title, summary) pairs from an RSS / RDF / Atom feed."""
    if url in _cache: return _cache[url]
    out = []
    try:
        root = ET.fromstring(fetch(url))
        for it in root.iter():
            tag = it.tag.rsplit("}", 1)[-1]
            if tag not in ("item", "entry"): continue
            t = d = ""
            for ch in it:
                ct = ch.tag.rsplit("}", 1)[-1]
                if ct == "title" and not t: t = clean(ch.text)
                elif ct in ("description", "summary") and not d: d = clean(ch.text)
            if t: out.append((t, d))
        LOG.append(f"ok   {len(out):3d}  {url}")
    except Exception as e:
        LOG.append(f"FAIL      {url}  ({type(e).__name__}: {str(e)[:80]})")
    _cache[url] = out
    return out

def tidy(t, d):
    t = re.sub(r"\s+[-|\u2013]\s+(BBC|CBC|NPR|ESPN|ABC News|CBS News|The Guardian|Reuters).*$", "", t).strip()
    if d.lower().startswith(t.lower()[:40]): d = ""          # some feeds repeat the headline as the summary
    if len(d) > 190:
        cut = d[:190]
        stop = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        d = cut[:stop + 1] if stop > 90 else cut.rsplit(" ", 1)[0] + "..."
    return t, d

def pick(feeds, n, seen, need_summary=False):
    out = []
    for f in feeds:
        url, must = (f, None) if isinstance(f, str) else f
        rx = re.compile(must, re.I) if must else None
        for t, d in items(url):
            if len(out) >= n: return out
            t, d = tidy(t, d)
            key = re.sub(r"[^a-z0-9]", "", t.lower())[:60]
            if len(t) < 18 or len(t) > 130 or key in seen: continue
            both = t + " " + d
            if AVOID.search(both) or PROMO.search(both): continue
            if rx and not rx.search(both): continue
            if need_summary and len(d) < 40: continue
            seen.add(key); out.append((t, d))
    return out

def weather(a):
    f = a.get("fahrenheit", False)
    try:
        url = (f"https://api.open-meteo.com/v1/forecast?latitude={a['lat']}&longitude={a['lon']}"
               "&daily=weathercode,temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=2"
               + ("&temperature_unit=fahrenheit" if f else ""))
        d = json.loads(fetch(url))["daily"]
        u = "\u00b0F" if f else "\u00b0C"
        def day(i, name):
            return f"{name}: {WMO.get(d['weathercode'][i], 'Mixed')}, high {round(d['temperature_2m_max'][i])}{u}, low {round(d['temperature_2m_min'][i])}{u}"
        return day(0, "Today"), day(1, "Tomorrow")
    except Exception as e:
        LOG.append(f"FAIL weather {a['name']} {e}")
        return "Today: have a lovely day", "Tomorrow: check the window!"

def local_date(a):
    now = datetime.datetime.now(ZoneInfo(a["tz"]))
    if a.get("us_date"): return now.strftime("%A, %B %d, %Y").replace(" 0", " "), now
    return now.strftime("%A %d %B %Y").replace(" 0", " "), now

def main():
    lines = ["V|2"]
    for a in AREAS:
        nm, i = a["name"], a["id"]
        date, now = local_date(a)
        day = now.timetuple().tm_yday
        seen = set()
        lines.append(f"A|{i}|{nm}|{a['town']}|{date}")
        news = pick(a["news"], 7, seen, need_summary=True)
        if len(news) < 7: news += pick(a["news"], 7 - len(news), seen)
        sport = pick(a["sport"], 6, seen, need_summary=True)
        if len(sport) < 6: sport += pick(a["sport"], 6 - len(sport), seen)
        life = pick(a["life"], 5, seen, need_summary=True)
        if len(life) < 5: life += pick(a["life"], 5 - len(life), seen)
        odd = pick(a["odd"], 1, seen, need_summary=True) if a["odd"] and nm == "USA" else []
        for t, d in news: lines.append(f"N|{i}|{t}|{d}")
        for t, d in sport: lines.append(f"P|{i}|{t}|{d}")
        for t, d in life: lines.append(f"F|{i}|{t}|{d}")
        for t, d in odd: lines.append(f"O|{i}|{t}|{d}")
        LOG.append(f"== {nm}: news {len(news)} sport {len(sport)} life {len(life)} odd {len(odd)}")
        w0, w1 = weather(a)
        lines.append(f"W|{i}|{w0}|{w1}")
        jk = JOKES[nm]
        lines.append(f"J|{i}|{jk[day % len(jk)]}")
        lines.append(f"J|{i}|{jk[(day + 7) % len(jk)]}")
        fx = FACTS[nm]
        lines.append(f"K|{i}|{fx[day % len(fx)]}")
        # two little puzzles with local words; numbers change every day
        r = random.Random(f"{now:%Y-%m-%d}-{nm}")
        title, cont, thing = PUZZLE[nm]
        p, q, e = r.randint(3, 9), r.randint(3, 9), r.randint(1, 5)
        lines.append(f"Z|{i}|{title}|There are {p} {cont} with {q} {thing} on each. You eat {e}. How many {thing} are left?|{p} x {q} = {p*q}. Take away {e} and there are {p*q-e} {thing} left.")
        s, st = r.randint(2, 9), r.randint(3, 8)
        seq = [s + st * k for k in range(4)]
        lines.append(f"Z|{i}|What comes next?|{seq[0]}, {seq[1]}, {seq[2]}, {seq[3]}, ...|Each number is {st} more than the last, so the next one is {seq[3] + st}.")
    today = datetime.datetime.now(ZoneInfo("Europe/London")).strftime("%Y-%m-%d")
    for sign in SIGNS:
        r = random.Random(f"{today}-{sign}")
        lines.append(f"H|{sign}|{r.choice(H_START)} - {r.choice(H_END)} Lucky number: {r.randint(1, 49)}.")
    with open("news2.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open("news2_log.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(LOG) + "\n")
    print("\n".join(LOG))

if __name__ == "__main__":
    main()
