#!/usr/bin/env python3
"""
Skapa daglig kalenderanteckning från Microsoft Graph.

Hämtar kalenderhändelser och formaterar dem som Markdown med wiki-länkar.
"""

import argparse
import atexit
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import msal
import requests


# MS Graph konfiguration (samma som ms-graph-lite)
CLIENT_ID = "42a1eaac-58c5-4e87-8899-1d64c542f8ab"
TENANT_ID = "9046fe65-1f83-41be-aadd-fefa0741e78d"
TOKEN_CACHE_FILE = Path.home() / ".ms-graph-lite-tokens.json"
SCOPES = ["User.Read", "Calendars.Read"]

# Output-konfiguration
WORKSPACE_ROOT = Path(__file__).parent.parent.parent.parent
CALENDAR_DIR = WORKSPACE_ROOT / "Calendar"
ENGLISH_MONTH_NAMES = (
    "",
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)


def get_calendar_date_path(target_date: str) -> Path:
    """Returnera datumväg som Calendar/YYYY/MM month/DD."""
    dt = datetime.strptime(target_date, "%Y-%m-%d")
    month_name = ENGLISH_MONTH_NAMES[dt.month]
    month_folder = f"{dt.strftime('%m')} {month_name}"
    return Path(dt.strftime("%Y")) / month_folder / dt.strftime("%d")


def slugify(text: str) -> str:
    """Konvertera text till URL-vänlig slug."""
    # Normalisera unicode och konvertera till lowercase
    text = unicodedata.normalize("NFKD", text.lower())
    # Ta bort accenter
    text = "".join(c for c in text if not unicodedata.combining(c))
    # Behåll bara alfanumeriska tecken och mellanslag
    text = re.sub(r"[^a-z0-9\s]", "", text)
    # Ersätt mellanslag med bindestreck
    text = re.sub(r"\s+", "-", text.strip())
    # Ta bort dubbla bindestreck
    text = re.sub(r"-+", "-", text)
    return text


def format_attendee_link(name: str) -> str:
    """Formatera deltagare som wiki-länk."""
    slug = slugify(name)
    return f"[[/Atlas/ppl/{slug}|{name}]]"


def clean_notes(notes: str) -> str:
    """Rensa notes från Teams-metadata och HTML-entities."""
    if not notes:
        return ""
    
    # Ta bort allt efter en rad med understreck (Teams-metadata)
    if "___" in notes:
        notes = notes.split("___")[0]
    
    # Ersätt vanliga HTML-entities
    html_entities = {
        "&nbsp;": " ",
        "&amp;": "&",
        "&lt;": "<",
        "&gt;": ">",
        "&quot;": '"',
        "&#128522;": "",  # emoji
        "&#160;": " ",
    }
    for entity, replacement in html_entities.items():
        notes = notes.replace(entity, replacement)
    
    # Ta bort numeriska HTML-entities (&#NNN;)
    notes = re.sub(r"&#\d+;", "", notes)
    
    # Ta bort multipla mellanslag
    notes = re.sub(r" +", " ", notes)
    
    # Ta bort trailing whitespace
    notes = notes.rstrip()
    
    return notes


def extract_urls(text: str) -> list[str]:
    """Extrahera URLs från text."""
    if not text:
        return []
    url_pattern = r"https?://[a-zA-Z0-9~#%&_+=,.?/-]+"
    urls = re.findall(url_pattern, text)
    return list(set(urls))


def parse_datetime(dt_str: str) -> datetime | None:
    """Parsea datetime-sträng från Graph API."""
    if not dt_str:
        return None
    # Graph returnerar format som "2026-02-02T08:00:00.0000000"
    try:
        return datetime.fromisoformat(dt_str.replace(".0000000", ""))
    except ValueError:
        return None


def load_cache() -> msal.SerializableTokenCache:
    """Ladda token-cache från fil."""
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text())
    return cache


def save_cache(cache: msal.SerializableTokenCache) -> None:
    """Spara token-cache till fil om ändrad."""
    if cache.has_state_changed:
        TOKEN_CACHE_FILE.write_text(cache.serialize())


def acquire_token() -> str:
    """Hämta access token."""
    cache = load_cache()
    atexit.register(save_cache, cache)
    
    app = msal.PublicClientApplication(
        client_id=CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{TENANT_ID}",
        token_cache=cache,
    )
    
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            return result["access_token"]
    
    result = app.acquire_token_interactive(scopes=SCOPES, prompt="select_account")
    access_token = result.get("access_token")
    if not access_token:
        raise RuntimeError(f"Token-fel: {result.get('error_description', result)}")
    return access_token


def fetch_events(target_date: str, access_token: str) -> list[dict]:
    """Hämta kalenderhändelser för ett datum."""
    headers = {"Authorization": f"Bearer {access_token}"}
    
    # CalendarView kräver start och slut
    start_dt = f"{target_date}T00:00:00"
    end_dt = f"{target_date}T23:59:59"
    
    url = (
        f"https://graph.microsoft.com/v1.0/me/calendarView"
        f"?startDateTime={start_dt}&endDateTime={end_dt}"
        f"&$select=subject,start,end,location,body,attendees,isAllDay,webLink"
        f"&$orderby=start/dateTime"
        f"&$top=50"
    )
    
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    
    return response.json().get("value", [])


def format_event(event: dict, target_date: str) -> dict:
    """Formatera en händelse till standardformat."""
    title = event.get("subject", "Utan titel")
    slug = slugify(title)
    
    # Tider
    start_dt = parse_datetime(event.get("start", {}).get("dateTime"))
    end_dt = parse_datetime(event.get("end", {}).get("dateTime"))
    is_all_day = event.get("isAllDay", False)
    
    start_time = start_dt.strftime("%H:%M") if start_dt and not is_all_day else None
    end_time = end_dt.strftime("%H:%M") if end_dt and not is_all_day else None
    
    # Plats
    location = event.get("location", {}).get("displayName", "")
    
    # Notes - rensa från Teams-metadata
    body = event.get("body", {})
    notes_raw = body.get("content", "") if body.get("contentType") == "text" else ""
    # Om HTML, försök extrahera text
    if body.get("contentType") == "html":
        # Enkel HTML-rensning
        notes_raw = re.sub(r"<[^>]+>", " ", body.get("content", ""))
        notes_raw = re.sub(r"\s+", " ", notes_raw).strip()
    notes = clean_notes(notes_raw)
    
    # Deltagare (exkludera mötesorganisatören och resurser)
    attendees = []
    for att in event.get("attendees", []):
        att_type = att.get("type", "")
        if att_type == "resource":
            continue
        name = att.get("emailAddress", {}).get("name", "")
        if name:
            attendees.append(name)
    
    # URLs
    urls = extract_urls(notes_raw)
    web_link = event.get("webLink", "")
    
    return {
        "title": title,
        "slug": slug,
        "start_time": start_time,
        "end_time": end_time,
        "is_all_day": is_all_day,
        "location": location,
        "notes": notes,
        "attendees": attendees,
        "urls": urls,
        "web_link": web_link,
    }


def format_event_markdown(event: dict, target_date: str) -> str:
    """Formatera en händelse som Markdown."""
    lines = []
    calendar_date_path = get_calendar_date_path(target_date)
    event_link = f"[[/Calendar/{calendar_date_path.as_posix()}/{event['slug']}|{event['title']}]]"
    
    # Rubrik med tid och wiki-länk
    if event["is_all_day"]:
        lines.append(f"### {event_link} (heldag)")
    else:
        start = event["start_time"] or "?"
        end = event["end_time"] or "?"
        lines.append(f"### {start} - {end} - {event_link}")
    
    # Plats
    if event["location"]:
        lines.append(f"\n📍 {event['location']}")
    
    # Deltagare (max 20)
    attendees = event["attendees"]
    if attendees and len(attendees) <= 20:
        attendee_links = [format_attendee_link(name) for name in attendees]
        lines.append(f"\n(med {', '.join(attendee_links)})")
    
    # Notes som blockquote
    if event["notes"]:
        quoted = "\n> ".join(event["notes"].split("\n"))
        lines.append(f"\n> {quoted}")
    
    lines.append("")  # Tom rad efter varje händelse
    return "\n".join(lines)


def create_daily_note(target_date: str, events: list[dict], dry_run: bool = False) -> str:
    """Skapa daglig note med kalenderhändelser."""
    
    # Formatera alla händelser
    formatted_events = [format_event(e, target_date) for e in events]
    events_md = "\n".join(
        format_event_markdown(e, target_date) for e in formatted_events
    )
    
    note_content = f"""---
title: "{target_date}"
created: {target_date}
tags: [daily-note]
type: daily-note
---

# {target_date}

## Kalenderhändelser

{events_md}

## Dagens fokus

- [ ] 

## Anteckningar

<!-- Möten, samtal, observationer -->

## Reflektioner

<!-- Tankar, insikter, lärdomar -->

## Länkar

<!-- Referenser till projekt, koncept, personer -->
"""
    
    if dry_run:
        return note_content
    
    # Skapa katalog och fil
    note_dir = CALENDAR_DIR / get_calendar_date_path(target_date)
    note_file = note_dir / f"{target_date} Calendar.md"
    
    if note_file.exists():
        print(f"Note already exists: {note_file}")
        return note_content
    
    note_dir.mkdir(parents=True, exist_ok=True)
    note_file.write_text(note_content)
    print(f"Created: {note_file}")
    
    return note_content


def main():
    parser = argparse.ArgumentParser(
        description="Skapa daglig kalenderanteckning från Microsoft Graph"
    )
    parser.add_argument(
        "date",
        nargs="?",
        default=datetime.now().strftime("%Y-%m-%d"),
        help="Datum i YYYY-MM-DD format (default: idag)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Visa output utan att skapa fil",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Visa rådata som JSON",
    )
    args = parser.parse_args()
    
    # Validera datum
    try:
        datetime.strptime(args.date, "%Y-%m-%d")
    except ValueError:
        print(f"Error: Invalid date format '{args.date}'. Use YYYY-MM-DD", file=sys.stderr)
        sys.exit(1)
    
    print(f"Fetching calendar events for {args.date}...", file=sys.stderr)
    
    try:
        access_token = acquire_token()
        events = fetch_events(args.date, access_token)
    except Exception as e:
        print(f"Error fetching events: {e}", file=sys.stderr)
        sys.exit(1)
    
    if not events:
        print(f"No calendar events for {args.date}", file=sys.stderr)
        sys.exit(0)
    
    print(f"Found {len(events)} events", file=sys.stderr)
    
    if args.json:
        formatted = [format_event(e, args.date) for e in events]
        print(json.dumps(formatted, indent=2, ensure_ascii=False))
        return
    
    note_content = create_daily_note(args.date, events, dry_run=args.dry_run)
    
    if args.dry_run:
        print(note_content)


if __name__ == "__main__":
    main()
