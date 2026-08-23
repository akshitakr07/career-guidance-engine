"""
sheets_integration.py
-----------------------
Sends qualified leads to a Google Sheet. If Google credentials are not
configured (e.g. during local testing), it transparently falls back to
appending the lead to a local CSV file at data/leads_local.csv, so the
whole pipeline can still be demoed/tested without any Google setup.

Duplicate handling: a lead is considered a duplicate if the same email
OR phone number already exists (checked against the Sheet / CSV before
appending).
"""

import csv
import os
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_LEADS_FILE = os.path.join(SCRIPT_DIR, "data", "leads_local.csv")

SHEET_HEADERS = [
    "Name", "Phone Number", "Email", "Current Education", "Current Course/Degree",
    "College", "Career Interest", "Preferred Degree Mode", "Counseling Required",
    "Preferred Specialization", "AI Recommended Career", "AI Recommended Degree",
    "Date/Time", "Lead Source", "Lead Type",
]


def _get_sheet():
    """Tries to connect to Google Sheets. Returns None if not configured."""
    service_account_file = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
    sheet_name = os.getenv("GOOGLE_SHEET_NAME")
    if not service_account_file or not sheet_name:
        return None

    if not os.path.isabs(service_account_file):
        service_account_file = os.path.join(SCRIPT_DIR, service_account_file)

    if not os.path.exists(service_account_file):
        return None

    try:
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_file(service_account_file, scopes=scopes)
        client = gspread.authorize(creds)
        sheet = client.open(sheet_name).sheet1
        return sheet
    except Exception as e:
        print(f"[sheets_integration] Could not connect to Google Sheets, falling back to CSV: {e}", flush=True)
        return None


def _row_exists_locally(email: str, phone: str) -> bool:
    if not os.path.exists(LOCAL_LEADS_FILE):
        return False
    with open(LOCAL_LEADS_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("Email") == email or row.get("Phone Number") == phone:
                return True
    return False


def _append_locally(row: dict):
    os.makedirs(os.path.dirname(LOCAL_LEADS_FILE), exist_ok=True)
    file_exists = os.path.exists(LOCAL_LEADS_FILE)
    with open(LOCAL_LEADS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SHEET_HEADERS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def _row_exists_in_sheet(sheet, email: str, phone: str) -> bool:
    records = sheet.get_all_records()
    for r in records:
        if r.get("Email") == email or r.get("Phone Number") == phone:
            return True
    return False


def push_lead(lead_data: dict) -> dict:
    """
    lead_data must contain keys matching SHEET_HEADERS (minus Date/Time,
    which is auto-filled here).

    Returns {"status": "added"|"duplicate"|"error", "destination": "google_sheet"|"local_csv", "message": str}
    """
    row = {h: lead_data.get(h, "") for h in SHEET_HEADERS}
    row["Date/Time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    email = row.get("Email", "")
    phone = row.get("Phone Number", "")

    sheet = _get_sheet()
    fallback_reason = "not configured"
    if sheet is not None:
        try:
            if _row_exists_in_sheet(sheet, email, phone):
                return {"status": "duplicate", "destination": "google_sheet",
                        "message": "Lead with this email/phone already exists in the sheet."}
            sheet.append_row(
                [row[h] for h in SHEET_HEADERS],
                value_input_option="USER_ENTERED",
            )
            return {"status": "added", "destination": "google_sheet",
                    "message": "Lead added to Google Sheet."}
        except Exception as e:
            fallback_reason = f"write failed: {e}"
            print(f"[sheets_integration] Google Sheets write failed, falling back to CSV: {e}", flush=True)

    if _row_exists_locally(email, phone):
        return {"status": "duplicate", "destination": "local_csv",
                "message": "Lead with this email/phone already exists locally."}
    _append_locally(row)
    if fallback_reason == "not configured":
        message = "Google Sheets not configured — lead saved to data/leads_local.csv instead."
    else:
        message = f"Google Sheets {fallback_reason} — lead saved to data/leads_local.csv instead."
    return {"status": "added", "destination": "local_csv", "message": message}
