"""Remove one person's conversations from the log, when they ask you to.

Your consent form gives a date up to which a participant can change their mind.
Run from the top folder of the project, with the back end stopped, on every
machine that holds a log and on every copy of it:

    python scripts/remove_participant.py P03            says what it would remove, and changes nothing
    python scripts/remove_participant.py P03 --remove   removes it. THIS CANNOT BE UNDONE
    python scripts/remove_participant.py P03 --db logs/study_combined.sqlite3 --remove

It removes every event recorded under the code, and events with no code from the
same conversations, from the log and from failed_events.jsonl beside it. It does
not touch anything else. The end of what it prints lists what is left for you to
do by hand: copies of the log, exported files, notes, the sheets and any recording.

It goes by the code and nothing else. If two people were ever given the same
code, it cannot tell them apart: read the list of conversations it prints first.

What was typed into the agent has already gone to the model provider. No script
can call that back, and your consent form must say so.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

from logfile import DB

THEIRS = """participant_code = ? OR (participant_code = '' AND session_id IN
            (SELECT session_id FROM events WHERE participant_code = ?))"""


def spare_lines(path: Path, code: str, sessions: set) -> tuple:
    """The lines of failed_events.jsonl, in two lists: those to keep, and this person's."""
    keep, theirs = [], []
    if path.exists():
        # split at line ends only: splitlines() would also cut at other marks that people can paste into a message
        for line in path.read_text(encoding="utf-8").split("\n"):
            if not line:
                continue
            try:
                _, session_id, whose, *_ = json.loads(line)
            except (ValueError, TypeError):
                keep.append(line)
                continue
            (theirs if whose == code or (not whose and session_id in sessions) else keep).append(line)
    return keep, theirs


def describe(connection, code: str) -> None:
    """The conversations under the code, and what is near it and will be left alone."""
    for start, events in connection.execute(
        "SELECT MIN(time), COUNT(*) FROM events WHERE participant_code = ? GROUP BY session_id ORDER BY 1", (code,)
    ):
        print(f"  a conversation that began {start}, {events} events")
    codes = [row[0] for row in connection.execute("SELECT DISTINCT participant_code FROM events WHERE participant_code != '' ORDER BY 1")]
    near = [other for other in codes if other != code and other.strip().lower() == code.lower()]
    if near:
        print(f"  Left alone, but look: this log also has {', '.join(repr(other) for other in near)}. If that is the same person, run this again with that code.")
    nobody = connection.execute(
        "SELECT COUNT(DISTINCT session_id) FROM events WHERE participant_code = '' AND session_id NOT IN (SELECT session_id FROM events WHERE participant_code != '')"
    ).fetchone()[0]
    if nobody:
        print(f"  Left alone, but look: {nobody} conversations have no code. If one of them is theirs, this script cannot know it.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Remove one participant's events from the log.")
    parser.add_argument("code", help="the participant code, for example P03")
    parser.add_argument("--db", type=Path, default=DB, help="another log file, for example a joined one")
    parser.add_argument("--remove", action="store_true", help="remove the events. This cannot be undone")
    chosen = parser.parse_args()
    code = chosen.code.strip()
    if not code:
        print("Give a participant code, for example P03.")
        return 1
    if not chosen.db.is_file():
        print(f"There is no log at {chosen.db}.")
        return 1

    spare = chosen.db.with_name("failed_events.jsonl")
    connection = sqlite3.connect(chosen.db, timeout=2)
    try:
        try:
            sessions = {row[0] for row in connection.execute("SELECT DISTINCT session_id FROM events WHERE participant_code = ?", (code,))}
            count = connection.execute(f"SELECT COUNT(*) FROM events WHERE {THEIRS}", (code, code)).fetchone()[0]
            keep, theirs = spare_lines(spare, code, sessions)
            if not count and not theirs:
                codes = [row[0] for row in connection.execute("SELECT DISTINCT participant_code FROM events WHERE participant_code != '' ORDER BY 1")]
                print(f"Nothing in {chosen.db.name} is recorded under {code}. Codes in this log: {', '.join(codes) or 'none'}.")
                return 1
            print(f"{chosen.db}: {count} events from {len(sessions)} conversations under {code}.")
            describe(connection, code)
        except (sqlite3.Error, OSError, ValueError) as error:
            print(f"{chosen.db} could not be read as a log ({error}). Nothing has been changed. If the back end is running, stop it. If this is not a log, give the log with --db.")
            return 1
        if theirs:
            print(f"{spare}: {len(theirs)} events.")
        if not chosen.remove:
            print("Nothing has been changed. If all of these are theirs, run this again with --remove to remove them for good.")
            return 0

        # Both files or neither: the plain file is written while the change to the log can still be taken back.
        try:
            connection.execute("PRAGMA secure_delete = ON")  # the words are overwritten, not only unlisted
            connection.execute(f"DELETE FROM events WHERE {THEIRS}", (code, code))
            if theirs:
                spare.write_text("".join(line + "\n" for line in keep), encoding="utf-8")
            connection.commit()
        except (sqlite3.Error, OSError) as error:
            connection.rollback()
            print(f"NOT REMOVED ({error}). Stop the back end, close any program that has the log open, and run this again.")
            return 1
        try:
            connection.execute("VACUUM")  # gives back the empty space
        except sqlite3.Error as error:
            print(f"The events are gone, but the file could not be tidied ({error}). That does no harm.")
    finally:
        connection.close()
    print("Removed.")
    print("Still to do by hand:")
    print("- run this on every other copy of the log (--db): each machine, logs/from-machines, joined logs, the university storage.")
    print("  Do not delete a whole copy: it holds the other participants too")
    print("- delete .csv files made from the log, and make them again")
    print("- delete anything of theirs that the agent saved: look in notes and in the notes-before folders")
    print("- delete their row in every sheet in study, their questionnaire and note sheet, any recording of them, and their line in the list of codes if you keep one")
    print("- delete the message in which they asked, once you have answered it: it puts an address beside a code")
    return 0


if __name__ == "__main__":
    sys.exit(main())
