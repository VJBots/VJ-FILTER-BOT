"""Read language, season, episode, quality and year from a file name."""
import re

NAMES = ("hindi english tamil telugu malayalam kannada bengali marathi punjabi gujarati urdu bhojpuri "
         "odia assamese korean japanese chinese spanish french german russian italian thai turkish arabic portuguese").split()
# every spelling from 3 letters up to the full name: hin, hind, hindi ...
WORDS = {n[:i]: n.title() for n in NAMES for i in range(3, len(n) + 1)}
WORDS.update({"mal": "Malayalam", "jpn": "Japanese", "kor": "Korean", "chn": "Chinese", "esp": "Spanish"})
# also ordinary words or names, so they only count after the year / quality / season
WEAK = {"ben", "mar", "pun", "spa", "ara", "por", "chi", "ger", "tur", "rus", "tha", "fre", "ita", "ass", "ind"}
TWO = dict(hi="Hindi", en="English", ta="Tamil", te="Telugu", ml="Malayalam", kn="Kannada", bn="Bengali", mr="Marathi")

MARK = re.compile(r"\b(?:(?:19|20)\d\d|\d{3,4}p|4k|s\d{1,2}(?:e\d+)?|season|web|hdrip|bluray|hdtv|dvdrip)\b")
SE = re.compile(r"\bs(\d{1,2}) ?(?:e|ep|episode) ?(\d{1,3})\b|\b(\d{1,2})x(\d{2,3})\b")
SEASON = re.compile(r"\b(?:seasons? ?|s)(\d{1,2})(?!\d)(?: (?:to )?(?:season |s)(\d{1,2})\b)?|\b(\d{1,2})(?:st|nd|rd|th) season\b")
EPISODE = re.compile(r"\b(?:episodes?|eps?|e) ?(\d{1,3})\b(?: to (\d{1,3})\b| ?(?:episodes?|ep|e) ?(\d{1,3})\b| (\d\d)\b)?")
PACK = re.compile(r"\b(?:complete[d]?|combined?|all episodes|full season|season pack|batch)\b")


def normal(name):
    name = re.sub(r"[\[\](){}_.+&,|/\-]+", " ", name.lower())
    return " ".join(name.split())


def parse(name, query=""):
    text = normal(name)
    seasons, episodes = set(), set()
    for m in SE.finditer(text):
        seasons.add(int(m[1] or m[3]))
        episodes.add(int(m[2] or m[4]))
    for m in SEASON.finditer(text):
        first = int(m[1] or m[3])
        seasons.update(range(first, int(m[2] or first) + 1))
    # "s01e01 e10" means 1 to 10
    rest = SE.sub(lambda m: " e%s " % (m[2] or m[4]), text)
    for m in EPISODE.finditer(" ".join(rest.split())):
        first, last = int(m[1]), int(m[2] or m[3] or m[4] or m[1])
        episodes.update(range(first, last + 1) if first <= last else (first, last))

    title = set(normal(query).split())   # "English Vinglish" is a title, not a language
    mark = MARK.search(text)
    tags = text[mark.start():] if mark else ""
    audio = re.sub(r"\b(?:e ?subs?|(?:eng|english) ?sub(?:title)?s?|msubs?)\b", " ", text).split()
    tagged = set(tags.split())
    langs = {WORDS[w] for w in audio if w in WORDS and w not in title and (w not in WEAK or w in tagged)}
    run = []
    for word in audio + [""]:   # two letters (hi en ta)
        if word in tagged and word not in title and (word in TWO or word in WORDS):
            run.append(word)
            continue
        langs.update(TWO[w] for w in run if w in TWO)
        run = []
    if re.search(r"\bdual\b", text):
        langs.add("Dual Audio")
    if re.search(r"\bmulti\b", text):
        langs.add("Multi Audio")

    quality = re.search(r"\b(144|240|360|480|540|576|720|1080|1440|2160)p\b|\b4k\b", text)
    years = [y for y in re.findall(r"\b(?:19|20)\d\d\b", text) if y not in title]
    pack = bool(PACK.search(text)) or len(episodes) > 1 or bool(seasons and not episodes)
    return {
        "lang": langs,
        "season": seasons,
        "episode": set() if pack else episodes,
        "pack": pack and bool(seasons or episodes),
        "covers": episodes,
        "quality": {(quality[1] + "p" if quality[1] else "2160p")} if quality else set(),
        "year": {years[-1]} if years else set(),
    }


def split_query(query):
    """'loki season 1 ep 2' -> ('loki', {'season': 1, 'episode': 2})"""
    text = " ".join(query.split())
    found = {}
    tags = parse(text)
    if tags["season"]:
        found["season"] = min(tags["season"])
    if tags["covers"]:
        found["episode"] = min(tags["covers"])
    if not found:
        return query, found
    title = re.sub(r"(?i)\b(?:s\d{1,2} ?(?:e|ep)? ?\d{0,3}|seasons? ?\d{1,2}|(?:episodes?|ep|e) ?\d{1,3}|\d{1,2}x\d{2,3})\b", " ", text)
    title = " ".join(title.split())
    return (title, found) if title else (query, {})


def matches(tags, chosen):
    for dim, value in chosen.items():
        if dim == "episode":
            if value == "pack":
                if not tags["pack"]:
                    return False
            elif value not in tags["covers"]:
                return False
        elif value not in tags[dim]:
            return False
    return True
