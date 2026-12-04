import re
from datetime import datetime, timedelta, time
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

WEEKDAYS = {
    "maandag": 0,
    "dinsdag": 1,
    "woensdag": 2,
    "donderdag": 3,
    "vrijdag": 4,
    "zaterdag": 5,
    "zondag": 6,
}

# Koppel kerk-trefwoorden aan de juiste .ics bestandsnaam en volledige locatie
CHURCH_FEEDS = {
    "st-bavo-kathedraal.ics": ("St. Bavo Kathedraal Haarlem", ["st. bavo", "bavo"]),
    "st-joseph.ics": ("St. Joseph Haarlem", ["st. joseph", "josephkerk"]),
    "moeder-van-de-verlosser.ics": ("Moeder van de Verlosser Haarlem Schalkwijk", ["moeder van de verlosser"]),
    "antonius-groenmarkt.ics": ("H. Antonius Groenmarkt Haarlem", ["groenmarkt"]),
    "drie-eenheid-bloemendaal.ics": ("H. Drie-Eenheid Bloemendaal", ["bloemendaal"]),
    "olv-overveen.ics": ("O.L.V. Onbevlekt Ontvangen Overveen", ["overveen"]),
    "antonius-aerdenhout.ics": ("H. Antonius Aerdenhout", ["aerdenhout"]),
    "st-agatha-zandvoort.ics": ("St. Agatha Zandvoort", ["zandvoort"]),
}

def make_stable_uid(start_dt: datetime, location: str, title: str) -> str:
    loc_slug = re.sub(r"[^a-z0-9]+", "", location.lower())[:25]
    title_slug = re.sub(r"[^a-z0-9]+", "", title.lower())[:20]
    return f"{start_dt.strftime('%Y%m%d-%H%M')}-{loc_slug}-{title_slug}@rkhaarlem.nl"

def match_church_feed(text: str):
    t = text.lower()
    for filename, (full_location, keywords) in CHURCH_FEEDS.items():
        if any(kw in t for kw in keywords):
            return filename, full_location
    return None, None

def save_calendar(events: list, filename: str):
    cal = Calendar(events=sorted(events, key=lambda e: e.begin))
    with open(filename, "w", encoding="utf-8") as f:
        f.writelines(cal.serialize_iter())
    print(f"Saved {len(events)} events to {filename}")

def parse_weekly_schedule(soup: BeautifulSoup, tz: ZoneInfo, now: datetime, existing_slots: set):
    """Leest het vaste weekrooster onderaan /vieringen/ (Maandag t/m Zaterdag) en genereert 12 weken vooruit."""
    lines = [l.strip() for l in soup.get_text("\n").splitlines() if l.strip()]
    weekly_items = []
    current_day = None

    i = 0
    while i < len(lines):
        line = lines[i]
        low = line.lower()

        if low in WEEKDAYS:
            current_day = WEEKDAYS[low]
            i += 1
            continue

        # Stop zodra we bij de voettekst aankomen
        if low.startswith("20 minuten voorafgaand") or low.startswith("wilt u op de hoogte"):
            break

        # Alleen Maandag (0) t/m Zaterdag (5) meenemen (Zondag staat al in het datumrooster)
        if current_day is not None and current_day <= 5:
            # Herken tijdstip zoals "9:00 uur:" of "19.00 uur:"
            m = re.match(r"^(\d{1,2})[:.](\d{2})\s*uur\s*:?\s*(.*)$", line, re.IGNORECASE)
            if m:
                hour, minute, rest = int(m.group(1)), int(m.group(2)), m.group(3).strip()
                # Als de titel op de volgende regel staat (zoals bij "12:00 uur:\nAngelusgebed in Mariakapel St. Bavo")
                if not rest and i + 1 < len(lines):
                    i += 1
                    rest = lines[i].strip()

                # Check of de regel erna een extra toelichting is (bijv. "aansluitend Aanbidding tot 20.30 uur")
                extra_note = ""
                if i + 1 < len(lines):
                    next_low = lines[i + 1].lower()
                    if next_low.startswith("aansluitend") or next_low.startswith("("):
                        i += 1
                        extra_note = lines[i].strip()

                weekly_items.append((current_day, hour, minute, rest, extra_note))
        i += 1

    generated = []
    today = now.date()

    for weekday, hour, minute, title, extra_note in weekly_items:
        feed_file, full_location = match_church_feed(title)
        if not feed_file:
            continue

        # Bereken de eerstvolgende datum voor deze weekdag
        days_ahead = (weekday - today.weekday()) % 7
        first_date = today + timedelta(days=days_ahead)

        # Angelusgebed duurt ca. 15 min; een H. Mis ca. 45-60 min
        duration = timedelta(minutes=15) if "angelus" in title.lower() else timedelta(minutes=45)

        for week in range(12):
            target_date = first_date + timedelta(weeks=week)
            start_dt = datetime.combine(target_date, time(hour, minute), tzinfo=tz)

            if start_dt < now:
                continue

            # Voorkom dubbele afspraken als er op dezelfde datum & kerk al een speciale viering is
            if (target_date, feed_file) in existing_slots and "angelus" not in title.lower():
                continue

            clean_title = f"{title} ({extra_note})" if extra_note else title
            desc_lines = [clean_title, f"Locatie: {full_location}"]
            if "angelus" not in title.lower():
                desc_lines.append("20 minuten voorafgaand aan de doordeweekse vieringen wordt de Rozenkrans gebeden.")
            desc_lines.append(f"Bron: {URL}")

            event = Event()
            event.uid = make_stable_uid(start_dt, full_location, title)
            event.name = clean_title
            event.begin = start_dt
            event.end = start_dt + duration
            event.location = full_location
            event.description = "\n".join(desc_lines)
            generated.append((feed_file, event))

    return generated

def scrape_celebrations():
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    tz = ZoneInfo("Europe/Amsterdam")
    now = datetime.now(tz)

    all_events = []
    church_events = {filename: [] for filename in CHURCH_FEEDS}
    existing_slots = set()  # Houdt (datum, kerkbestand) bij voor ontdubbeling

    # 1. Parse alle specifieke datumkaartjes bovenaan /vieringen/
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

        feed_file, _ = match_church_feed(location)
        if feed_file:
            church_events[feed_file].append(event)
            existing_slots.add((start_dt.date(), feed_file))

    # 2. Voeg de vaste doordeweekse vieringen & Angelusgebed toe (komende 12 weken)
    weekly_events = parse_weekly_schedule(soup, tz, now, existing_slots)
    for feed_file, event in weekly_events:
        all_events.append(event)
        church_events[feed_file].append(event)

    # 3. Schrijf alle .ics bestanden weg
    save_calendar(all_events, "rkhaarlem.ics")
    for filename, events in church_events.items():
        save_calendar(events, filename)

if __name__ == "__main__":
    scrape_celebrations()
