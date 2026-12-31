"""Joins the logs of several machines into one file, so that the other scripts can read them together.

Run from the top folder of the project, naming every log you collected:

    python scripts/combine_logs.py logs/from-machines/alex.sqlite3 logs/from-machines/sam.sqlite3 --out logs/study_combined.sqlite3

Keep the copies you collect inside the logs folder, as in that example (logs/from-machines
is a folder you make). That keeps your study data in one place, and it is a place that is
never committed and never packed: Git leaves the logs folder alone, and so does
scripts/package_submission.py.

Then point the other scripts at the new file:

    python scripts/study_measures.py --db logs/study_combined.sqlite3
    python scripts/study_summary.py --results study/results.csv --db logs/study_combined.sqlite3

What it does:
  * It reads each log and writes every event into one new file, in the order you
    named the files, each event with its conversation id, participant code, time
    and details as they were. Only the row numbers are new.
  * It says how many conversations and events came from each file.
  * It says so when a participant code is in more than one file: two people may
    have been given the same code. (Two laptops in the same room can avoid that:
    A01, A02 ... on one and B01, B02 ... on the other.) It also says so when two codes differ only in
    capital letters, such as p03 and P03: that is probably one person, and the
    other scripts would count two. It still writes the file. Look at your session
    sheet before you trust the numbers for those codes.

What it will not do:
  * It never changes the files you give it. They are opened for reading only.
  * It never writes over a file that is already there. Choose another name with
    --out, or move the old file away yourself.
  * It refuses a file that is not a log, a log that another program is writing to
    at that moment, and a conversation that is in two of the files (two copies of
    the same machine's log would count everything twice). When it refuses, it
    writes nothing at all.
  * It leaves out events that could not be written to a database at the time
    (logs/failed_events.jsonl on that machine). Keep that file with your study data.
  * It prints counts and codes only, never the words anybody typed. The combined
    file does hold those words, as every log does: treat it as study data.
"""
import argparse
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "logs" / "study_combined.sqlite3"
COLUMNS = ["time", "session_id", "participant_code", "type", "details"]
# The same table as backend/app/logs.py makes, so that every script reads the combined file.
TABLE = """CREATE TABLE events (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               time TEXT NOT NULL,
               session_id TEXT NOT NULL,
               participant_code TEXT NOT NULL,
               type TEXT NOT NULL,
               details TEXT NOT NULL
           )"""


class CannotCombine(Exception):
    """The logs cannot be combined. The message says why, in plain words."""


def read_log(path) -> list:
    """Every event in one log, oldest first, as rows of (time, session_id, participant_code, type, details).
    The file is opened for reading only. Raises CannotCombine if it is not a log."""
    path = Path(path)
    if not path.is_file():
        raise CannotCombine(f"There is no file at {path}.")
    try:
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)  # ro: read only
        try:
            rows = connection.execute(f"SELECT {', '.join(COLUMNS)} FROM events ORDER BY id").fetchall()
        finally:
            connection.close()
    except sqlite3.Error as error:
        if "locked" in str(error).lower() or "busy" in str(error).lower():
            raise CannotCombine(
                f"{path} is a log that another program is writing to at this moment, so nothing was written.\n"
                "Stop the back end on that machine, or close the program that has the file open, and run this again."
            ) from None
        raise CannotCombine(
            f"{path} is not a log from the agent, so nothing was written.\n"
            "A log is the file logs/agent_log.sqlite3 from a machine that ran the agent (not the .csv export)."
        ) from None
    if any(not isinstance(cell, str) for row in rows for cell in row):
        raise CannotCombine(f"{path} holds events this script cannot read, so nothing was written.")
    return rows


def combine(paths: list, out) -> dict:
    """Write the events of every log in `paths` to the new file `out`.

    Returns what was done: {"files": [{"path", "sessions", "events", "codes"}], "sessions", "events",
    "shared_codes": {code: [paths]}, "alike_codes": [[codes that differ only in capital letters]]}.
    Raises CannotCombine, having written nothing, if it must refuse.
    """
    out = Path(out)
    if out.exists():
        raise CannotCombine(
            f"{out} is already there, and this script never writes over a file.\n"
            "Give another name with --out, or move the old file away first."
        )
    if not paths:
        raise CannotCombine("Name at least one log file to read.")
    seen_paths: set = set()
    for path in paths:
        if Path(path).resolve() in seen_paths:
            raise CannotCombine(f"{path} is named twice. Name each log once.")
        seen_paths.add(Path(path).resolve())

    files, everything = [], []
    owner: dict = {}  # conversation id -> the file it was first seen in
    for path in paths:
        rows = read_log(path)
        sessions = list(dict.fromkeys(row[1] for row in rows))
        for session_id in sessions:
            if session_id in owner:
                raise CannotCombine(
                    f"The conversation {session_id[:8]} is in {owner[session_id]} and in {path}.\n"
                    "These look like two copies of one machine's log, taken at different times. "
                    "Name only the later copy, or every event in the earlier one would be counted twice.\n"
                    "Nothing was written."
                )
            owner[session_id] = str(path)
        codes = list(dict.fromkeys(row[2] for row in rows))
        files.append({"path": str(path), "sessions": len(sessions), "events": len(rows), "codes": codes})
        everything += rows

    shared = {}
    for code in dict.fromkeys(code for file in files for code in file["codes"]):
        holders = [file["path"] for file in files if code in file["codes"]]
        if code and len(holders) > 1:  # "" is the team's own testing, on every machine
            shared[code] = holders

    spellings: dict = {}  # a code in small letters -> every way it is written in these logs
    for code in dict.fromkeys(code for file in files for code in file["codes"] if code):
        spellings.setdefault(code.casefold(), []).append(code)
    alike = [codes for codes in spellings.values() if len(codes) > 1]

    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        connection = sqlite3.connect(out)
        try:
            connection.execute(TABLE)
            connection.executemany(f"INSERT INTO events ({', '.join(COLUMNS)}) VALUES (?, ?, ?, ?, ?)", everything)
            connection.commit()
        finally:
            connection.close()
    except sqlite3.Error as error:
        out.unlink(missing_ok=True)  # only ever the file this run began: it was not there before
        raise CannotCombine(f"{out} could not be written ({error}).") from None
    return {"files": files, "sessions": len(owner), "events": len(everything), "shared_codes": shared, "alike_codes": alike}


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="Join the logs of several machines into one new file.")
    parser.add_argument("files", nargs="+", metavar="FILE", help="a log to read, for example logs/from-machines/alex.sqlite3")
    parser.add_argument("--out", default=str(OUT), help="the new file to write (default: logs/study_combined.sqlite3)")
    options = parser.parse_args(arguments)

    try:
        done = combine(options.files, options.out)
    except CannotCombine as error:
        print(error)
        return 1
    width = max(len(file["path"]) for file in done["files"])
    for file in done["files"]:
        codes = ", ".join(code or "(none)" for code in file["codes"]) or "no events"
        print(f"{file['path']:{width}}  {file['sessions']:4} conversations  {file['events']:6} events  codes: {codes}")
    print(f"Wrote {done['sessions']} conversations and {done['events']} events to {options.out}")
    print("The files you named were only read. They have not been changed.")
    for code, holders in done["shared_codes"].items():
        print(
            f"NOTE: the code {code} is in more than one file: {', '.join(holders)}. "
            "Were two people given the same code? Check your session sheet before you use the numbers for that code."
        )
    for codes in done["alike_codes"]:
        print(
            f"NOTE: the codes {' and '.join(codes)} differ only in capital letters. That is probably one person, and "
            "the other scripts count them as different people. Check your session sheet before you use the numbers for them."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
