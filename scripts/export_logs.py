"""Export the log to a CSV file you can open in Excel.

Run from the top folder of the project:

    python scripts/export_logs.py                 writes logs/agent_log.csv
    python scripts/export_logs.py P03             only the participant with code P03
"""
import csv
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
try:  # use the same settings file as the back end, in case LOG_DB is set there
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass
DB = Path(os.getenv("LOG_DB", str(ROOT / "logs" / "agent_log.sqlite3")))
OUT = DB.with_suffix(".csv")
SPARE = DB.with_name("failed_events.jsonl")


def main() -> None:
    if not DB.exists():
        print("There is no log yet. Use the agent first, then run this again.")
        return
    code = sys.argv[1] if len(sys.argv) > 1 else None
    connection = sqlite3.connect(DB)
    query = "SELECT id, time, session_id, participant_code, type, details FROM events"
    arguments: tuple = ()
    if code:
        query += " WHERE participant_code = ?"
        arguments = (code,)
    rows = connection.execute(query + " ORDER BY id", arguments).fetchall()
    connection.close()
    with OUT.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "time_utc", "session_id", "participant_code", "type", "details"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")
    if SPARE.exists():
        print(
            f"NOTE: some events could not be written to the database and are in {SPARE} "
            "(one per line). Include that file when you copy the log."
        )


if __name__ == "__main__":
    main()
