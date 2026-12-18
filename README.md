# Home Sweet Home News

The daily paper for the **Home Sweet Home** VRChat world (by loren38).

Every morning a GitHub Action runs `make_news.py`, which picks a friendly mix of headlines
(UK, around the country, sport, arts, science) from BBC News RSS feeds, skips upsetting stories,
adds the weather and a fun fact, and saves them to `news.txt`.
The newspaper in the world downloads `https://ellisloren66-hash.github.io/home-sweet-home-news/news.txt`.

Headlines and one-line summaries only; full stories stay on the BBC website.
