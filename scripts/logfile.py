"""Reads the agent's log for cost_report.py and study_measures.py.

    from logfile import DB, read_events

The log is the file logs/agent_log.sqlite3, unless LOG_DB in your .env file says
otherwise. It is only read here, never changed.
"""
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:  # use the same settings file as the back end, in case LOG_DB is set there
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass
DB = Path(os.getenv("LOG_DB", str(ROOT / "logs" / "agent_log.sqlite3")))


def read_events(db=None, code: str = "") -> list:
    """Every event in the log, oldest first. Each one is a dictionary:

        id, time (a datetime, in UTC), session_id, participant_code, type, details (a dictionary)

    code: only the events recorded under this participant code.
    An empty list if there is no log yet.
    """
    db = Path(db or DB)
    if not db.exists():
        return []
    query = "SELECT id, time, session_id, participant_code, type, details FROM events"
    arguments: tuple = ()
    if code:
        query += " WHERE participant_code = ?"
        arguments = (code,)
    connection = sqlite3.connect(db)
    try:
        rows = connection.execute(query + " ORDER BY id", arguments).fetchall()
    finally:
        connection.close()
    events = []
    for number, time, session_id, participant_code, kind, details in rows:
        try:
            details = json.loads(details)
        except json.JSONDecodeError:
            details = {}
        events.append(
            {
                "id": number,
                "time": datetime.fromisoformat(time),
                "session_id": session_id,
                "participant_code": participant_code,
                "type": kind,
                "details": details if isinstance(details, dict) else {},
            }
        )
    return events


def by_conversation(events: list) -> dict:
    """The events grouped by conversation, in the order the conversations began."""
    groups: dict = {}
    for event in events:
        groups.setdefault(event["session_id"], []).append(event)
    return groups


def table(headings: list, rows: list) -> str:
    """A plain table for the terminal. Numbers are set to the right."""
    rows = [[f"{cell:,}" if isinstance(cell, int) else str(cell) for cell in row] for row in rows]
    widths = [max(len(str(line[column])) for line in [headings] + rows) for column in range(len(headings))]
    numeric = [bool(rows) and all(row[column].replace(",", "").replace(".", "").replace(":", "").isdigit() for row in rows) for column in range(len(headings))]
    lines = []
    for line in [headings] + rows:
        cells = [str(cell).rjust(width) if right else str(cell).ljust(width) for cell, width, right in zip(line, widths, numeric)]
        lines.append("  ".join(cells).rstrip())
    return "\n".join(lines)
