import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from ics import Calendar, Event

URL = "https://rkhaarlem.nl/vieringen/"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; RKHaarlemCalendarBot/1.0)"}

DUTCH_MONTHS = {
    "januari": 1, "februari": 2, "maart": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "augustus": 8,
    "september": 9, "oktober": 10, "november": 11, "december": 12
}

# Map church substrings from the website to clean output filenames and display names
CHURCH_FEEDS = {
    "st-bavo-kathedraal.ics": ("St. Bavo Kathedraal", ["st. bavo kathedraal"]),
    "st-joseph.ics": ("St. Joseph Haarlem", ["st. joseph"]),
    "moeder-van-de-verlosser.ics": ("Moeder van de Verlosser (Schalkwijk)", ["moeder van de verlosser"]),
    "antonius-groenmarkt.ics": ("H. Antonius Groenmarkt", ["groenmarkt"]),
    "drie-eenheid-bloemendaal.ics": ("H. Drie-Eenheid Bloemendaal", ["bloemendaal"]),
    "olv-overveen.ics": ("O.L.V. Onbevlekt Ontvangen Overveen", ["overveen"]),
    "antonius-aerdenhout.ics": ("H. Antonius Aerdenhout", ["aerdenhout"]),
    "st-agatha-zandvoort.ics": ("St. Agatha Zandvoort", ["zandvoort"]),
}

def make_stable_uid(start_dt: datetime, location: str, title: str) -> str:
    loc_slug = re.sub(r"[^a-z0-9]+", "", location.lower())[:25]
    title_slug = re.sub(r"[^a-z0-9]+", "", title.lower())[:20]
    return f"{start_dt.strftime('%Y%m%d-%H%M')}-{loc_slug}-{title_slug}@rkhaarlem.nl"

def save_calendar(events: list, filename: str):
    cal = Calendar(events=sorted(events, key=lambda e: e.begin))
    with open(filename, "w", encoding="utf-8") as f:
        f.writelines(cal.serialize_iter())
    print(f"Saved {len(events)} events to {filename}")

def scrape_celebrations():
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    tz = ZoneInfo("Europe/Amsterdam")
    now = datetime.now(tz)

    all_events = []
    church_events = {filename: [] for filename in CHURCH_FEEDS}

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

        year = now.year + 1 if (month < now.month and now.month >= 11) else now.year
        start_dt = datetime(year, month, day, hour, minute, tzinfo=tz)

        display_title = title_text if title_text else f"Viering ({location.strip()})"

        event = Event()
        event.uid = make_stable_uid(start_dt, location, display_title)
        event.name = display_title
        event.begin = start_dt
        event.end = start_dt + timedelta(hours=1, minutes=15)
        event.location = location.strip()
        event.description = f"{meta_text}\n{display_title}\nBron: {URL}".strip()

        all_events.append(event)

        loc_lower = location.lower()
        for filename, (_, keywords) in CHURCH_FEEDS.items():
            if any(kw in loc_lower for kw in keywords):
                church_events[filename].append(event)

    # Write combined calendar + individual church calendars
    save_calendar(all_events, "rkhaarlem.ics")
    for filename, events in church_events.items():
        save_calendar(events, filename)

if __name__ == "__main__":
    scrape_celebrations()
