import json
import os
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

# Načtení konfigurace
load_dotenv()

def parse_czech_date(date_str):
    """Parse Czech date format like '20.8.2026 17:00 - 18:00' or '20.8.2026'"""
    if not date_str:
        return None, None
    
    # Robustnější regex, který zachytí datum na začátku a volitelně časy (od - do)
    match = re.match(r'(\d+)\.(\d+)\.(\d+)(?:\s+(\d+:\d+)(?:\s*-\s*(\d+:\d+))?)?', date_str.strip())
    if match:
        day, month, year, start_time, end_time = match.groups()
        base_date = f"{int(year)}-{int(month):02d}-{int(day):02d}"
        
        # Určení času začátku
        if start_time:
            shour, sminute = start_time.split(':')
            start_iso = f"{base_date}T{int(shour):02d}:{sminute}:00"
        else:
            start_iso = f"{base_date}T09:00:00"  # Výchozí čas, pokud chybí
            
        # Určení času konce
        if end_time:
            ehour, eminute = end_time.split(':')
            end_iso = f"{base_date}T{int(ehour):02d}:{eminute}:00"
        else:
            # Pokud je definován začátek, ale ne konec, přidáme 2 hodiny
            start_dt = datetime.fromisoformat(start_iso)
            end_iso = (start_dt + timedelta(hours=2)).isoformat()
            
        return start_iso, end_iso
    return None, None

def get_calendar_service():
    """Handles authentication using a Google Service Account"""
    credentials_path = os.getenv("GOOGLE_CREDENTIALS_JSON")
    if not credentials_path:
        print("❌ Error: GOOGLE_CREDENTIALS_JSON not set in .env")
        return None

    credentials_path = os.path.expanduser(credentials_path)
    if not os.path.exists(credentials_path):
        print(f"❌ Error: Credentials file not found at {credentials_path}")
        return None

    scopes = ['https://www.googleapis.com/auth/calendar']
    
    try:
        creds = Credentials.from_service_account_file(credentials_path, scopes=scopes)
        print("🔒 Service Account credentials loaded successfully!")
        return build('calendar', 'v3', credentials=creds)
    except Exception as e:
        print(f"❌ Error loading service account: {e}")
        return None

def add_events_to_calendar(json_file):
    """Add events from JSON to Google Calendar"""
    service = get_calendar_service()
    if not service:
        return

    calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
    
    if not os.path.exists(json_file):
        print(f"❌ Error: {json_file} not found")
        return
    
    with open(json_file, 'r', encoding='utf-8') as f:
        events = json.load(f)
    
    print(f"📅 Syncing {len(events)} events to Google Calendar...")
    
    for event_data in events:
        title = event_data.get('title', 'Event')
        date_location = event_data.get('date_location', '')
        description = event_data.get('description', '')
        event_type = event_data.get('event_type', '')
        link = event_data.get('link', '')
        
        start_time, end_time = parse_czech_date(date_location)
        if not start_time:
            print(f"⚠️  Skipped (no date): {title}")
            continue
        
        event = {
            'summary': title,
            'description': f"{description}\n\nTyp: {event_type}\n\nZdroj: {link}",
            'start': {
                'dateTime': start_time,
                'timeZone': 'Europe/Prague'
            },
            'end': {
                'dateTime': end_time,
                'timeZone': 'Europe/Prague'
            }
        }
        
        try:
            service.events().insert(calendarId=calendar_id, body=event).execute()
            print(f"✓ Added: {title}")
        except Exception as e:
            print(f"✗ Failed to add {title}: {str(e)}")

if __name__ == "__main__":
    add_events_to_calendar('events.json')
    print("✅ Sync complete!")
