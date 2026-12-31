"""What the log can tell you about each participant in your user study.

Run from the top folder of the project:

    python scripts/study_measures.py              one line for each participant code
    python scripts/study_measures.py --sessions   one line for each conversation, with the version it ran on
    python scripts/study_measures.py --csv        also writes the table to logs/study_measures.csv

The measures, for each participant code:

    Conversations   how many conversations were started under that code
    Time            from the first event to the last event of each conversation, added up (minutes:seconds)
    Messages        messages the person sent
    Tool calls      tools the agent ran
    Asked           times the agent stopped to ask before acting
    Yes / No        how often the person approved or refused
    Stops           turns that ended because the agent reached its step limit
    Errors          times the model could not be reached

Read the numbers with care:
  * Time includes reading and thinking, and stops at the last thing the log saw.
    It is recorded to the nearest second.
  * The log knows what was typed and what the agent did. It does not know whether
    the person finished the task, what they felt, or why they hesitated. Those
    come from your observation notes and your questionnaire.
  * A participant is a code such as P03, never a name. Conversations with no code
    are shown last, as "(none)": they are your own testing, not study data.
  * Codes are compared exactly as they were typed: p03 and P03 are two participants.
  * Version is the line in the file VERSION when the conversation began. The log holds
    it once you have done the week 7 lab: a conversation from before then is shown as
    "(not recorded)". Every participant in a study must meet the same version, so the
    script says so, with or without --sessions, when conversations that have a
    participant code ran on more than one.
"""
import argparse
import csv
import re
import sys

from logfile import DB, by_conversation, read_events, table

COUNTED = {
    "messages": "user_message",
    "tool_calls": "tool_call",
    "asked": "approval_requested",
    "yes": "approval_given",
    "no": "approval_refused",
    "stops": "stopped",
    "errors": "error",
}
HEADINGS = ["Code", "Conversations", "Time", "Messages", "Tool calls", "Asked", "Yes", "No", "Stops", "Errors"]
NOT_RECORDED = "(not recorded)"  # shown for a conversation whose log does not say which version it ran on


def per_conversation(events: list) -> list:
    """One dictionary for each conversation: session_id, participant_code, started,
    seconds (first event to last) and a count for each measure."""
    rows = []
    for session_id, group in by_conversation(events).items():
        row = {
            "session_id": session_id,
            "participant_code": group[0]["participant_code"],
            "started": group[0]["time"],
            "version": next((str(event["details"].get("version") or "") for event in group if event["type"] == "session_started"), ""),
            "seconds": max(0, int((group[-1]["time"] - group[0]["time"]).total_seconds())),
        }
        for measure, kind in COUNTED.items():
            row[measure] = sum(1 for event in group if event["type"] == kind)
        rows.append(row)
    return rows


def per_participant(events: list) -> list:
    """One dictionary for each participant code, in order of code, with "" (no code) last."""
    people: dict = {}
    for row in per_conversation(events):
        person = people.setdefault(
            row["participant_code"],
            {"participant_code": row["participant_code"], "conversations": 0, "seconds": 0, **{measure: 0 for measure in COUNTED}},
        )
        person["conversations"] += 1
        person["seconds"] += row["seconds"]
        for measure in COUNTED:
            person[measure] += row[measure]
    return sorted(people.values(), key=lambda person: (person["participant_code"] == "", _in_order(person["participant_code"])))


def _in_order(code: str) -> list:
    """A key that sorts P2 before P10: the numbers in a code are compared as numbers."""
    return [(0, int(part), "") if part.isdigit() else (1, 0, part) for part in re.split(r"(\d+)", code) if part]


def clock(seconds: int) -> str:
    """Seconds as minutes:seconds, for example 125 -> 2:05."""
    return f"{seconds // 60}:{seconds % 60:02d}"


def lines_for(rows: list, sessions: bool) -> tuple:
    """The headings and the lines of the table, for the terminal and for the CSV file."""
    headings = (["Conversation", "Code", "Started (UTC)", "Version"] + HEADINGS[2:]) if sessions else HEADINGS
    lines = []
    for row in rows:
        start = (
            [row["session_id"][:8], row["participant_code"] or "(none)", row["started"].strftime("%Y-%m-%d %H:%M"),
             row["version"] or NOT_RECORDED]
            if sessions
            else [row["participant_code"] or "(none)", row["conversations"]]
        )
        lines.append(start + [clock(row["seconds"])] + [row[measure] for measure in COUNTED])
    return headings, lines


def versions_note(conversations: list) -> str:
    """Two lines that say so when conversations with a participant code ran on more than
    one version, and nothing when they all ran on the same one."""
    counts: dict = {}
    for row in conversations:
        if row["participant_code"]:
            name = row["version"] or NOT_RECORDED
            counts[name] = counts.get(name, 0) + 1
    if len(counts) < 2:
        return ""
    listed = ", ".join(f"{name} ({count} conversation{'' if count == 1 else 's'})" for name, count in counts.items())
    return (
        f"NOTE: conversations with a participant code ran on more than one version: {listed}.\n"
        "Every participant in a study must meet the same version. Run this with --sessions to see which ran on which."
    )


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="Measures for each participant, taken from the log.")
    parser.add_argument("--sessions", action="store_true", help="one line for each conversation, not each participant")
    parser.add_argument("--csv", action="store_true", help="also write the table to a CSV file beside the log")
    parser.add_argument("--code", default="", help="only this participant code, for example P03")
    parser.add_argument("--db", default=str(DB), help="the log file to read (default: the one the back end writes)")
    options = parser.parse_args(arguments)

    events = read_events(options.db, options.code)
    if not events:
        print("There is nothing in the log yet. Use the agent first, then run this again.")
        return 0
    rows = per_conversation(events) if options.sessions else per_participant(events)
    headings, lines = lines_for(rows, options.sessions)
    print(table(headings, lines))
    print()
    print("Time runs from the first event to the last event of each conversation, in minutes:seconds.")
    print("The log cannot tell you whether a task was completed, or what the person thought of it.")
    note = versions_note(per_conversation(events))
    if note:
        print()
        print(note)
    if options.csv:
        from pathlib import Path

        out = Path(options.db).with_name("study_measures.csv")
        with out.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(headings)
            writer.writerows(lines)
        print(f"Wrote {len(lines)} rows to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
