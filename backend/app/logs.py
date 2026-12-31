"""Logging to a small database file on this machine.

Every event in every conversation is written to logs/agent_log.sqlite3. Your
user study and your evaluation both depend on this record, so check in week 6
that it captures what you need.

The log does not ask for names: a conversation is identified by a random id
and, if you give one, a participant code such as P03. But it stores the WORDS:
everything a person types, everything the agent answers, and every tool
request and result. If someone types personal details, or the agent quotes
them from a CV, they are in the log. So tell study participants not to enter
personal details, use made-up CVs, and treat the log file as study data.

Do not open the database in another program while the agent is running: that
can lock it. Events that cannot be written go to logs/failed_events.jsonl.

Export the log to a spreadsheet file with:  python scripts/export_logs.py
"""
import json
import sqlite3
import threading
from datetime import datetime, timezone

from . import config

_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    """Open the database file, creating it and its one table if they are not there yet."""
    config.LOG_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(config.LOG_DB, timeout=1)  # wait at most a second if the file is locked
    connection.execute(
        """CREATE TABLE IF NOT EXISTS events (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               time TEXT NOT NULL,
               session_id TEXT NOT NULL,
               participant_code TEXT NOT NULL,
               type TEXT NOT NULL,
               details TEXT NOT NULL
           )"""
    )
    return connection


def record(session, kind: str, details: dict) -> None:
    """Write one event. A logging failure must never stop the agent: an event that
    cannot go into the database is kept in a plain file beside it."""
    row = (
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
        session.id,
        session.participant_code,
        kind,
        json.dumps(details, ensure_ascii=False, default=str),
    )
    with _lock:
        try:
            connection = _connect()
            try:
                connection.execute(
                    "INSERT INTO events (time, session_id, participant_code, type, details) VALUES (?, ?, ?, ?, ?)",
                    row,
                )
                connection.commit()
            finally:
                connection.close()
        except Exception as error:  # the file is locked by another program, or the disk is full
            spare = config.LOG_DB.with_name("failed_events.jsonl")
            print(f"[logs] could not write to the database ({error}). Keeping the event in {spare.name}.")
            try:
                with spare.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(row, ensure_ascii=False) + "\n")
            except Exception as second_error:
                print(f"[logs] THE EVENT IS LOST: {second_error}")
