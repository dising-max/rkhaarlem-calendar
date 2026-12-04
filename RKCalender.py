import json
import re
from datetime import datetime, timedelta, time, date
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from ics import Calendar, Event

URL = "https://rkhaarlem.nl/vieringen/"
CAL_API_BASE = "https://calapi.inadiutorium.cz/api/v0/en/calendars/general-en"
UNIVERSALIS_LATIN_BASE = "https://universalis.com/L"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; RKHaarlemCalendarBot/2.4)"}

DUTCH_MONTHS = {
    "januari": 1, "februari": 2, "maart": 3, "april": 4,
    "mei": 5, "juni": 6, "juli": 7, "augustus": 8,
    "september": 9, "oktober": 10, "november": 11, "december": 12
}

DUTCH_MONTHS_SHORT = [
    "", "jan", "feb", "mrt", "apr", "mei", "jun",
    "jul", "aug", "sep", "okt", "nov", "dec"
]

DUTCH_DAYS_SHORT = ["ma", "di", "wo", "do", "vr", "za", "zo"]

WEEKDAYS = {
    "maandag": 0,
    "dinsdag": 1,
    "woensdag": 2,
    "donderdag": 3,
    "vrijdag": 4,
    "zaterdag": 5,
    "zondag": 6,
}

COLOR_NAMES_NL = {
    "violet": "Paars",
    "purple": "Paars",
    "white": "Wit",
    "green": "Groen",
    "red": "Rood",
    "rose": "Roze",
}

SEASON_NAMES_NL = {
    "advent": "Advent",
    "christmas": "Kersttijd",
    "lent": "Veertigdagentijd",
    "easter": "Paastijd",
    "ordinary": "Tijd door het jaar",
}

RANK_NAMES_NL = {
    "solemnity": "Hoogfeest",
    "feast": "Feest",
    "memorial": "Verplichte gedachtenis",
    "optional memorial": "Vrije gedachtenis",
    "feria": "Feria",
}

# Nederlandse heiligen- en diocesane kalender (Bisdom Haarlem-Amsterdam)
FIXED_FEASTS_NL = {
    "01-01": ("H. Maria Moeder van God", "Wit", "Hoogfeest"),
    "01-06": ("Openbaring des Heren – Driekoningen", "Wit", "Hoogfeest"),
    "02-05": ("H. Agatha, maagd en martelares", "Rood", "Verplichte gedachtenis"),
    "03-19": ("H. Jozef, bruidegom van de H. Maagd Maria", "Wit", "Hoogfeest"),
    "03-25": ("Aankondiging van de Heer (Maria Boodschap)", "Wit", "Hoogfeest"),
    "04-29": ("H. Catharina van Siena, maagd en kerklerares", "Wit", "Feest"),
    "05-14": ("H. Matthias, apostel", "Rood", "Feest"),
    "06-05": ("H. Bonifatius, bisschop en martelaar", "Rood", "Feest"),
    "06-13": ("H. Antonius van Padua, priester en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "06-24": ("Geboorte van de H. Johannes de Doper", "Wit", "Hoogfeest"),
    "06-29": ("HH. Petrus en Paulus, apostelen", "Rood", "Hoogfeest"),
    "07-09": ("HH. Martelaren van Gorcum", "Rood", "Feest"),
    "07-22": ("H. Maria Magdalena", "Wit", "Feest"),
    "08-15": ("Maria Tenhemelopneming", "Wit", "Hoogfeest"),
    "09-29": ("HH. Michaël, Gabriël en Rafaël, aartsengelen", "Wit", "Feest"),
    "10-01": ("H. Bavo, patroon van het Bisdom Haarlem-Amsterdam", "Wit", "Hoogfeest"),
    "10-04": ("H. Franciscus van Assisi, kloosterstichter", "Wit", "Verplichte gedachtenis"),
    "11-01": ("Allerheiligen", "Wit", "Hoogfeest"),
    "11-07": ("H. Willibrord, bisschop, geloofsverkondiger van onze streken", "Wit", "Feest"),
    "11-11": ("H. Martinus (Sint-Maarten), bisschop", "Wit", "Verplichte gedachtenis"),
    "11-17": ("H. Elisabeth van Hongarije, kloosterlinge", "Wit", "Verplichte gedachtenis"),
    "11-30": ("H. Andreas, apostel", "Rood", "Feest"),
    "12-03": ("H. Franciscus Xaverius, priester", "Wit", "Verplichte gedachtenis"),
    "12-04": ("H. Johannes van Damascus, priester en kerkleraar", "Paars", "Vrije gedachtenis"),
    "12-06": ("H. Nicolaas, bisschop", "Paars", "Vrije gedachtenis"),
    "12-07": ("H. Ambrosius, bisschop en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "12-08": ("Onbevlekte Ontvangenis van de H. Maagd Maria", "Wit", "Hoogfeest"),
    "12-13": ("H. Lucia, maagd en martelares", "Rood", "Verplichte gedachtenis"),
    "12-14": ("H. Johannes van het Kruis, priester en kerkleraar", "Wit", "Verplichte gedachtenis"),
    "12-25": ("Geboorte van de Heer – Kerstmis", "Wit", "Hoogfeest"),
    "12-26": ("H. Stefanus, eerste martelaar", "Rood", "Feest"),
    "12-27": ("H. Johannes, apostel en evangelist", "Wit", "Feest"),
    "12-28": ("HH. Onnozele Kinderen, martelaren", "Rood", "Feest"),
}

# Officiële kerken, volledige navigatie-adressen en zoekwoorden
CHURCH_FEEDS = {
    "st-bavo-kathedraal.ics": (
        "Kathedrale Basiliek St. Bavo, Leidsevaart 146, 2014 HE Haarlem",
        ["st. bavo", "bavo"]
    ),
    "st-joseph.ics": (
        "St. Josephkerk, Jansstraat 43, 2011 RT Haarlem",
        ["st. joseph", "josephkerk"]
    ),
    "moeder-van-de-verlosser.ics": (
        "Moeder van de Verlosser, Professor Eijkmanlaan 48, 2035 XB Haarlem",
        ["moeder van de verlosser"]
    ),
    "antonius-groenmarkt.ics": (
        "H. Antonius, Groenmarkt 13, 2011 ED Haarlem",
        ["groenmarkt"]
    ),
    "drie-eenheid-bloemendaal.ics": (
        "H. Drie-Eenheid, Zomerzorgerlaan 32, 2061 CX Bloemendaal",
        ["bloemendaal"]
    ),
    "olv-overveen.ics": (
        "O.L.V. Onbevlekt Ontvangen, Korte Zijlweg 7, 2051 BD Overveen",
        ["overveen"]
    ),
    "antonius-aerdenhout.ics": (
        "H. Antonius, Sparrenlaan 9, 2111 AE Aerdenhout",
        ["aerdenhout"]
    ),
    "st-agatha-zandvoort.ics": (
        "St. Agatha, Grote Krocht 45, 2042 LV Zandvoort",
        ["zandvoort"]
    ),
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


def is_english_celebration(title: str, description: str = "") -> bool:
    combined = f"{title} {description}".lower()
    return any(kw in combined for kw in ["english", "engels", "international mass"])


def format_dutch_dt(dt: datetime) -> str:
    day_name = DUTCH_DAYS_SHORT[dt.weekday()]
    month_name = DUTCH_MONTHS_SHORT[dt.month]
    return f"{day_name} {dt.day} {month_name}, {dt.strftime('%H:%M')} uur"


def save_calendar(events: list, filename: str):
    cal = Calendar(events=sorted(events, key=lambda e: e.begin))
    with open(filename, "w", encoding="utf-8") as f:
        f.writelines(cal.serialize_iter())
    print(f"Saved {len(events)} events to {filename}")


def fetch_daily_liturgical_prayers(start_date: date, days_back: int = 3, days_ahead: int = 14) -> dict:
    """Haalt voor elke dag het officiële Romeinse Openingsgebed (Collecta) op via Universalis (Latijn)."""
    prayers_by_date = {}
    for offset in range(-days_back, days_ahead + 1):
        target = start_date + timedelta(days=offset)
        date_str = target.strftime("%Y%m%d")
        iso_key = target.strftime("%Y-%m-%d")
        url = f"{UNIVERSALIS_LATIN_BASE}/{date_str}/jsonpmass.js"
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            if not r.ok:
                continue
            raw = r.text.strip()
            json_str = re.sub(r"^[^(]+\(|\);?\s*$", "", raw)
            data = json.loads(json_str)

            collect_html = data.get("Mass_C", "")
            collect_text = BeautifulSoup(collect_html, "html.parser").get_text("\n", strip=True)

            if collect_text:
                prayers_by_date[iso_key] = {
                    "title": data.get("day", "Oratio Collecta"),
                    "collect_la": collect_text,
                    "source": "Missale Romanum / Universalis"
                }
        except Exception:
            continue
    print(f"Fetched {len(prayers_by_date)} daily liturgical prayers")
    return prayers_by_date


def generate_liturgical_calendar(today: date, daily_prayers: dict, filename: str = "liturgische-kalender.ics"):
    """Genereert 365 dagen aan liturgische dagen (.ics) én verzamelt het heiligenoverzicht voor het hele jaar."""
    liturgical_events = []
    upcoming_saints = []

    for offset in range(365):
        target = today + timedelta(days=offset)
        mmdd = f"{target.month:02d}-{target.day:02d}"
        iso_key = target.strftime("%Y-%m-%d")
        date_label = f"{target.day} {DUTCH_MONTHS_SHORT[target.month]}"

        title = None
        color_key = "green"
        color_nl = "Groen"
        season_nl = "Romeinse kalender"
        rank_nl = ""
        secondary_list = []

        # Check eerst eigen Nederlandse/diocesane feesten
        if mmdd in FIXED_FEASTS_NL and not (target.weekday() == 6 and target.month in (3, 12)):
            title, color_nl, rank_nl = FIXED_FEASTS_NL[mmdd]
            color_key = {"Paars": "violet", "Wit": "white", "Rood": "red", "Groen": "green"}.get(color_nl, "green")

        # Haal de rest op uit de officiële Romeinse kalender API
        try:
            api_url = f"{CAL_API_BASE}/{target.year}/{target.month}/{target.day}"
            r = requests.get(api_url, headers=HEADERS, timeout=8)
            if r.ok:
                data = r.json()
                cels = data.get("celebrations") or []
                if cels:
                    main_cel = cels[0]
                    if not title:
                        title = main_cel.get("title", "Feria")
                    raw_col = (main_cel.get("colour") or data.get("season") or color_key).lower()
                    color_key = raw_col
                    color_nl = COLOR_NAMES_NL.get(raw_col, color_nl)
                    raw_season = (data.get("season") or "").lower()
                    season_nl = SEASON_NAMES_NL.get(raw_season, season_nl)
                    if data.get("season_week"):
                        season_nl += f" (week {data['season_week']})"
                    raw_rank = (main_cel.get("rank") or "").lower()
                    rank_nl = RANK_NAMES_NL.get(raw_rank, main_cel.get("rank", rank_nl))
                    if len(cels) > 1:
                        secondary_list = [c.get("title", "") for c in cels[1:] if c.get("title")]
        except Exception:
            pass

        if not title:
            if (target.month == 11 and target.day >= 27) or (target.month == 12 and target.day <= 24):
                title = "Zondag van de Advent" if target.weekday() == 6 else "Feria van de Advent"
                color_key = "violet"
                color_nl = "Paars"
                season_nl = "Advent"
            elif (target.month == 12 and target.day >= 25) or (target.month == 1 and target.day <= 12):
                title = "Kersttijd"
                color_key = "white"
                color_nl = "Wit"
                season_nl = "Kersttijd"
            else:
                title = "Zondag door het jaar" if target.weekday() == 6 else "Feria door het jaar"
                color_key = "green"
                color_nl = "Groen"
                season_nl = "Tijd door het jaar"

        # Verzamel alle heiligen/gedachtenissen van het hele jaar (365 dagen) voor events.json
        if offset < 365:
            if not title.lower().startswith(("feria", "zondag")):
                upcoming_saints.append({
                    "date": date_label,
                    "mmdd": mmdd,
                    "name": title,
                    "rank": rank_nl or "Gedachtenis",
                    "color": color_key,
                    "color_nl": color_nl,
                })
            for sec_name in secondary_list:
                upcoming_saints.append({
                    "date": date_label,
                    "mmdd": mmdd,
                    "name": sec_name,
                    "rank": "Vrije gedachtenis",
                    "color": color_key,
                    "color_nl": color_nl,
                })

        desc_lines = [
            f"Liturgische dag: {title}",
            f"Kerkelijke tijd: {season_nl}",
            f"Liturgische kleur: {color_nl}",
        ]
        if rank_nl:
            desc_lines.append(f"Rang: {rank_nl}")
        if secondary_list:
            desc_lines.append("Tevens gedachtenis: " + ", ".join(secondary_list))

        if iso_key in daily_prayers and daily_prayers[iso_key].get("collect_la"):
            desc_lines.append("")
            desc_lines.append("Oratio Collecta (Latijn):")
            desc_lines.append(daily_prayers[iso_key]["collect_la"])

        desc_lines.append("")
        desc_lines.append("Bron: Romeinse kalender • Bisdom Haarlem-Amsterdam")

        ev = Event()
        ev.uid = f"liturgy-{target.strftime('%Y%m%d')}@rkhaarlem.nl"
        ev.name = f"{title} ({color_nl})"
        ev.begin = target.isoformat()
        ev.make_all_day()
        ev.description = "\n".join(desc_lines)
        liturgical_events.append(ev)

    save_calendar(liturgical_events, filename)
    return liturgical_events, upcoming_saints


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

        if low.startswith("20 minuten voorafgaand") or low.startswith("wilt u op de hoogte"):
            break

        if current_day is not None and current_day <= 5:
            m = re.match(r"^(\d{1,2})[:.](\d{2})\s*uur\s*:?\s*(.*)$", line, re.IGNORECASE)
            if m:
                hour, minute, rest = int(m.group(1)), int(m.group(2)), m.group(3).strip()
                if not rest and i + 1 < len(lines):
                    i += 1
                    rest = lines[i].strip()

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

        days_ahead = (weekday - today.weekday()) % 7
        first_date = today + timedelta(days=days_ahead)
        duration = timedelta(minutes=15) if "angelus" in title.lower() else timedelta(minutes=45)

        for week in range(12):
            target_date = first_date + timedelta(weeks=week)
            start_dt = datetime.combine(target_date, time(hour, minute), tzinfo=tz)

            if start_dt < now:
                continue

            if (target_date, feed_file) in existing_slots and "angelus" not in title.lower():
                continue

            clean_title = f"{title} ({extra_note})" if extra_note else title
            desc_lines = [clean_title, f"Adres: {full_location}"]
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
    english_events = []
    church_events = {filename: [] for filename in CHURCH_FEEDS}
    existing_slots = set()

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

        day_str, month_str, hour_str, minute_str, raw_location = match.groups()
        day, month = int(day_str), DUTCH_MONTHS[month_str.lower()]
        hour, minute = int(hour_str), int(minute_str)

        year = now.year + 1 if (month < now.month and now.month >= 11) else now.year
        start_dt = datetime(year, month, day, hour, minute, tzinfo=tz)

        feed_file, full_location = match_church_feed(raw_location)
        resolved_location = full_location if full_location else raw_location.strip()
        display_title = title_text if title_text else f"Viering ({raw_location.strip()})"

        event = Event()
        event.uid = make_stable_uid(start_dt, resolved_location, display_title)
        event.name = display_title
        event.begin = start_dt
        event.end = start_dt + timedelta(hours=1, minutes=15)
        event.location = resolved_location
        event.description = f"{meta_text}\n{display_title}\nAdres: {resolved_location}\nBron: {URL}".strip()

        all_events.append(event)

        if is_english_celebration(display_title, meta_text):
            english_events.append(event)

        if feed_file:
            church_events[feed_file].append(event)
            existing_slots.add((start_dt.date(), feed_file))

    # 2. Voeg de vaste doordeweekse vieringen & Angelusgebed toe (komende 12 weken)
    weekly_events = parse_weekly_schedule(soup, tz, now, existing_slots)
    for feed_file, event in weekly_events:
        all_events.append(event)
        church_events[feed_file].append(event)
        if is_english_celebration(event.name, event.description):
            english_events.append(event)

    # 3. Schrijf alle parochie .ics bestanden weg
    save_calendar(all_events, "rkhaarlem.ics")
    save_calendar(english_events, "english-mass.ics")
    for filename, events in church_events.items():
        save_calendar(events, filename)

    # 4. Haal het daggebed op en genereer de liturgische jaarkalender + heiligenoverzicht (365 dagen)
    daily_prayers = fetch_daily_liturgical_prayers(now.date(), days_back=3, days_ahead=14)
    liturgical_events, upcoming_saints = generate_liturgical_calendar(now.date(), daily_prayers, "liturgische-kalender.ics")

    # 5. Schrijf events.json weg voor de live weergave, status-badge, gebeden en heiligen op index.html
    upcoming_all = sorted(
        [e for e in all_events if e.begin.datetime >= now],
        key=lambda e: e.begin
    )

    feed_summaries = {}
    all_feeds_map = {
        "rkhaarlem.ics": all_events,
        "english-mass.ics": english_events,
        **church_events
    }

    for fname, ev_list in all_feeds_map.items():
        future_evs = sorted([e for e in ev_list if e.begin.datetime >= now], key=lambda e: e.begin)
        next_ev = future_evs[0] if future_evs else None
        feed_summaries[fname] = {
            "count": len(future_evs),
            "next_title": next_ev.name if next_ev else None,
            "next_time": format_dutch_dt(next_ev.begin.datetime) if next_ev else None,
        }

    if liturgical_events:
        today_lit = liturgical_events[0]
        feed_summaries["liturgische-kalender.ics"] = {
            "count": len(liturgical_events),
            "next_title": today_lit.name,
            "next_time": "Vandaag (hele jaar)",
        }

    status_payload = {
        "updated_at": now.strftime("%d-%m-%Y om %H:%M uur"),
        "upcoming": [
            {
                "title": e.name,
                "time": format_dutch_dt(e.begin.datetime),
                "location": e.location.split(",")[0],
            }
            for e in upcoming_all[:12]
        ],
        "feeds": feed_summaries,
        "daily_prayers": daily_prayers,
        "upcoming_saints": upcoming_saints,
    }

    with open("events.json", "w", encoding="utf-8") as jf:
        json.dump(status_payload, jf, ensure_ascii=False, indent=2)
    print(f"Saved live summary, daily prayers and {len(upcoming_saints)} saints to events.json")


if __name__ == "__main__":
    scrape_celebrations()
