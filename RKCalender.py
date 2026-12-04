import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from ics import Calendar, Event

URL = "https://rkhaarlem.nl/vieringen/"
OUTPUT_PATH = "rkhaarlem.ics"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; RKHaarlemCalendarBot/1.0)"}

IMPORTANT_KEYWORDS = [
    "hoogfeest", "feest", "kerst", "pasen", "pinksteren",
    "hemelvaart", "aswoensdag", "goede vrijdag", "witte donderdag",
    "allerheiligen", "allerzielen", "wijding", "nachtmis", "stefanus",
    "gezinsviering", "nieuwjaar", "maria"
]

SPECIAL_DATES = {(24, 12), (25, 12), (26, 12), (31, 12), (1, 1)}
CHURCH_FILTER = []  # Leave empty so the community feed includes all 8 churches

DUTCH_MONTHS = {
    "januari": 1, "februari": 2, "maart": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "augustus": 8,
    "september": 9, "oktober": 10, "november": 11, "december": 12
}

def make_stable_uid(start_dt: datetime, location: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "", location.lower())
    return f"{start_dt.strftime('%Y%m%d-%H%M')}-{slug}@rkhaarlem.nl"

def scrape_celebrations():
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    cal = Calendar()
    tz = ZoneInfo("Europe/Amsterdam")
    now = datetime.now(tz)

    for card in soup.select("div.theme-portfolio-title-heading"):
        meta_el = card.select_one("div.ffb-html-1-2")
        title_el = card.select_one("h4.theme-portfolio-title")
        if not meta_el:
            continue

        meta_text = " ".join(meta_el.get_text(" ", strip=True).split())
        title_text = " ".join(title_el.get_text(" ", strip=True).split()) if title_el else ""

        match = re.search(
            r"(\d{1,2})\s+(" + "|".join(DUTCH_MONTHS.keys()) + r"),?\s+(\d{1,2}):(\d{2})\s*uur\s*-\s*(.+)$",
            meta_text,
            re.IGNORECASE
        )
        if not match:
            continue

        day_str, month_str, hour_str, minute_str, location = match.groups()
        day, month = int(day_str), DUTCH_MONTHS[month_str.lower()]
        hour, minute = int(hour_str), int(minute_str)

        if CHURCH_FILTER and not any(c.lower() in location.lower() for c in CHURCH_FILTER):
            continue

        is_important = any(kw in title_text.lower() for kw in IMPORTANT_KEYWORDS) or (day, month) in SPECIAL_DATES
        if not is_important:
            continue

        year = now.year + 1 if (month < now.month and now.month >= 11) else now.year
        start_dt = datetime(year, month, day, hour, minute, tzinfo=tz)

        event = Event()
        event.uid = make_stable_uid(start_dt, location)
        event.name = title_text if title_text else f"Viering ({location.strip()})"
        event.begin = start_dt
        event.end = start_dt + timedelta(hours=1, minutes=15)
        event.location = location.strip()
        event.description = f"{meta_text}\n{title_text}\nBron: {URL}".strip()
        cal.events.add(event)

    # Sort events chronologically so the .ics diff stays clean in Git
    sorted_cal = Calendar(events=sorted(cal.events, key=lambda e: e.begin))
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.writelines(sorted_cal.serialize_iter())

    print(f"Saved {len(sorted_cal.events)} events to {OUTPUT_PATH}")

if __name__ == "__main__":
    scrape_celebrations()
