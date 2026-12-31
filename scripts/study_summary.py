"""The results table for your report, worked out from your results sheet.

Run from the top folder of the project:

    python scripts/study_summary.py --results study/results.csv
    python scripts/study_summary.py --results study/results.csv --db logs/study_combined.sqlite3
    python scripts/study_summary.py --results data/study-example/results.csv     the invented example

This is for round 1 of your study (week 8), with three tasks. The public showcase of week 11
has one task and a sheet of its own: scripts/compare_rounds.py, which you write in week 10,
reads that one.

The sheet has one row for each participant. Copy study/results-template.csv to
study/results.csv and fill it in from your observation notes and questionnaires.
Its columns:

    code            the participant code, for example P03: never a name
    user_group      yes or no: is this person from your team's user group?
    task1, task2, task3
                    done, partly or no
    task1_seconds, task2_seconds, task3_seconds
                    the time taken in seconds, only where the task was done
    ease1, ease2, ease3
                    the ease question after each task, 1 very difficult to 7 very easy
    sus1 to sus10   the System Usability Scale, 1 strongly disagree to 5 strongly agree

What it prints:

    * how many participants there are, and how many are from the user group
    * for each task: "k of n completed", the interval that count leaves (the Wilson
      interval of week 2), the median and the range of the times of those who
      completed it, and the median ease
    * every participant on a line, with their SUS score (scored as in week 6), then
      the median and the range of the scores
    * with --db: for each participant code that is in the sheet and in the log, the
      messages they sent and the approvals they gave and refused

Read the numbers with care:
  * With fewer than 20 participants no percentage is printed. "9 of 10" is what you
    saw. A percentage would make ten people look like more than they are. The
    interval is then given as so many in every 10, to the nearest whole person
    (for 9 of 10: "6 to 10 in every 10"). From 20 participants on, the count and
    the interval are given as percentages too, as in week 2.
  * A row it cannot use is reported before any sum is done, and nothing else is
    printed. It does not guess what you meant. Put the row right and run it again.
  * A blank ease or SUS answer is allowed (somebody skipped a question). It is
    counted as not answered, and a participant with a blank SUS answer gets no score.
  * It does not say why a task was not completed, or what anybody said. That is in
    your observation notes. It reads only the columns listed above and never prints
    anything else from the sheet.
  * Codes are compared exactly as they were typed: p03 and P03 are two participants.
"""
import argparse
import csv
import io
import re
import sqlite3
import statistics
import sys
from pathlib import Path

import study_measures
from logfile import read_events, table

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "study" / "results.csv"
TASKS = (1, 2, 3)
COLUMNS = (
    ["code", "user_group"]
    + [name for task in TASKS for name in (f"task{task}", f"task{task}_seconds")]
    + [f"ease{task}" for task in TASKS]
    + [f"sus{number}" for number in range(1, 11)]
)
OUTCOMES = ("done", "partly", "no")
PERCENT_FROM = 20  # no percentage is printed for fewer participants than this
A_CODE = re.compile(r"[A-Za-z0-9._-]{1,20}")


class BadSheet(Exception):
    """The results sheet cannot be used. Each line of the message says what to put right."""


# ---------------------------------------------------------------- the sums

def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple:
    """The 95% Wilson interval for a share of k out of n, as taught in week 2.
    Returns (low, high), each between 0 and 1."""
    if n <= 0:
        return (0.0, 1.0)
    p, z2 = k / n, z * z
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = (z / (1 + z2 / n)) * ((p * (1 - p) / n + z2 / (4 * n * n)) ** 0.5)
    return (max(0.0, centre - half), min(1.0, centre + half))


def sus_score(answers: list):
    """The System Usability Scale score, 0 to 100, from ten answers of 1 to 5, as in week 6.
    Statements 1, 3, 5, 7 and 9 score the answer minus 1. Statements 2, 4, 6, 8 and 10
    score 5 minus the answer. The ten are added and multiplied by 2.5.
    None if there are not ten answers, or if one of them is missing."""
    if len(answers) != 10 or any(answer is None for answer in answers):
        return None
    return 2.5 * sum(answer - 1 if position % 2 == 0 else 5 - answer for position, answer in enumerate(answers))


def summary(rows: list) -> dict:
    """Every figure the table needs, from the rows read_sheet returns.

        participants, from_user_group
        tasks: for each task, a dictionary with done, partly, no, interval (low, high),
               times (those who completed it, in the order of the sheet), median_time,
               fastest, slowest, ease_answers, median_ease
        sus: {code: score or None}, sus_median, sus_lowest, sus_highest
    """
    n = len(rows)
    out = {"participants": n, "from_user_group": sum(1 for row in rows if row["user_group"] == "yes"), "tasks": {}}
    for task in TASKS:
        outcomes = [row[f"task{task}"] for row in rows]
        times = [row[f"task{task}_seconds"] for row in rows if row[f"task{task}"] == "done" and row[f"task{task}_seconds"] is not None]
        ease = [row[f"ease{task}"] for row in rows if row[f"ease{task}"] is not None]
        done = outcomes.count("done")
        out["tasks"][task] = {
            "done": done,
            "partly": outcomes.count("partly"),
            "no": outcomes.count("no"),
            "interval": wilson(done, n),
            "times": times,
            "median_time": statistics.median(times) if times else None,
            "fastest": min(times) if times else None,
            "slowest": max(times) if times else None,
            "ease_answers": len(ease),
            "median_ease": statistics.median(ease) if ease else None,
        }
    out["sus"] = {row["code"]: sus_score(row["sus"]) for row in rows}
    scores = [score for score in out["sus"].values() if score is not None]
    out["sus_median"] = statistics.median(scores) if scores else None
    out["sus_lowest"] = min(scores) if scores else None
    out["sus_highest"] = max(scores) if scores else None
    return out


# ---------------------------------------------------------------- reading the sheet

def _text(path: Path) -> str:
    """The file as text, however a spreadsheet program saved it."""
    data = path.read_bytes()
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):  # "Unicode text" from Excel
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")  # drops the byte order mark that Excel puts first
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")  # an older "CSV" from Excel on Windows


def _number(value: str):
    """The cell as a number, or None if it is not one."""
    try:
        number = float(value)
    except ValueError:
        return None
    return number if number == number and abs(number) != float("inf") else None


def _shown(value: str) -> str:
    """A cell's value for an error message, cut short so that a long entry is not repeated."""
    return f'"{value[:20].rstrip()}..."' if len(value) > 20 else f'"{value}"'


def read_sheet(path) -> list:
    """The rows of the results sheet, checked. Each row is a dictionary:

        code, user_group ("yes" or "no"), task1..task3 ("done", "partly" or "no"),
        task1_seconds..task3_seconds (a number, or None), ease1..ease3 (1 to 7, or None),
        sus (a list of ten answers, each 1 to 5 or None)

    Raises BadSheet, with every problem found, if any row cannot be used.
    """
    path = Path(path)
    if not path.is_file():
        raise BadSheet(
            f"There is no results sheet at {path}.\n"
            "Copy study/results-template.csv to study/results.csv and fill in one row for each participant.\n"
            "To see what this script prints: python scripts/study_summary.py --results data/study-example/results.csv"
        )
    text = _text(path)
    first = text.splitlines()[0] if text.strip() else ""
    delimiter = max(",;\t", key=first.count)  # some settings of Excel write ; between the cells
    lines = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
    lines = [[cell.replace("\u00a0", " ").strip() for cell in line] for line in lines]
    if not lines or not any(lines[0]):
        raise BadSheet(f"The first row of {path} is empty. It must hold the column names: {', '.join(COLUMNS[:4])}, ...")

    headings = [cell.lower() for cell in lines[0]]
    problems = []
    for name in COLUMNS:
        if headings.count(name) == 0:
            problems.append(f'There is no column called "{name}".')
        elif headings.count(name) > 1:
            problems.append(f'Two columns are called "{name}". Keep one.')
    if problems:
        raise BadSheet("\n".join(problems + ["The first row must hold these column names: " + ",".join(COLUMNS)]))
    where = {name: headings.index(name) for name in COLUMNS}

    rows, seen = [], {}
    for number, line in enumerate(lines[1:], 2):  # row 1 is the headings, as a spreadsheet numbers them
        cells = {name: (line[index] if index < len(line) else "") for name, index in where.items()}
        if not any(cells.values()):
            continue  # an empty row, such as the ones a spreadsheet leaves at the end
        code = cells["code"]
        label = f"Row {number} ({code})" if A_CODE.fullmatch(code) else f"Row {number}"
        found = []
        if not code:
            found.append(f"{label}: there is no participant code.")
        elif not A_CODE.fullmatch(code):
            found.append(
                f"{label}: the code must be short, with no spaces, for example P03 (letters, digits, - _ . only). "
                "A participant is a code, never a name."
            )
        elif code.upper() in seen:  # P01 and p01 are one code
            found.append(f"{label}: the code {code} is also on row {seen[code.upper()]}. Each participant has one row and a code of their own.")
        else:
            seen[code.upper()] = number
        row = {"code": code, "row": number}

        group = cells["user_group"].lower()
        if group not in ("yes", "no"):
            found.append(f"{label}: user_group is {_shown(cells['user_group'])}. It must be yes or no.")
        row["user_group"] = group

        for task in TASKS:
            name = f"task{task}"
            outcome, seconds = cells[name].lower(), cells[f"{name}_seconds"]
            if outcome not in OUTCOMES:
                found.append(f"{label}: {name} is {_shown(cells[name])}. It must be done, partly or no.")
            row[name] = outcome
            row[f"{name}_seconds"] = None
            if seconds:
                value = _number(seconds)
                if value is None or value <= 0:
                    found.append(f"{label}: {name}_seconds is {_shown(seconds)}. Write the time in seconds as a number above 0, for example 95.")
                elif outcome in ("partly", "no"):
                    found.append(
                        f"{label}: {name}_seconds holds a time, and {name} is {outcome}. "
                        f"A time is written only where the task was done. Clear the time, or change {name} to done."
                    )
                else:
                    row[f"{name}_seconds"] = int(value) if value == int(value) else value

        answers = [(f"ease{task}", 7) for task in TASKS] + [(f"sus{item}", 5) for item in range(1, 11)]
        for name, top in answers:
            row[name] = None
            if cells[name]:
                value = _number(cells[name])
                if value is None or value != int(value) or not 1 <= value <= top:
                    found.append(f"{label}: {name} is {_shown(cells[name])}. It must be a whole number from 1 to {top}, or blank if it was not answered.")
                else:
                    row[name] = int(value)
        row["sus"] = [row.pop(f"sus{item}") for item in range(1, 11)]
        problems += found
        rows.append(row)

    if problems:
        raise BadSheet("\n".join(problems))
    if not rows:
        raise BadSheet(
            f"{path} has its column names and no participants yet.\n"
            "Add one row for each participant. The invented example is data/study-example/results.csv."
        )
    return rows


# ---------------------------------------------------------------- the words

def plain(number) -> str:
    """A number without a needless .0: 75.0 -> 75, 52.5 -> 52.5."""
    return "-" if number is None else f"{number:g}" if number != int(number) else str(int(number))


def k_of_n(k: int, n: int) -> str:
    """"9 of 10", with the percentage only when there are enough people for one."""
    return f"{k} of {n}" + (f" ({_nearest(100 * k / n)}%)" if n >= PERCENT_FROM else "")


def interval_words(k: int, n: int) -> str:
    """The Wilson interval in words. Below 20 people it is given as so many in every 10."""
    low, high = wilson(k, n)
    if n >= PERCENT_FROM:
        return f"{_nearest(100 * low)}% to {_nearest(100 * high)}%"
    return f"{_nearest(10 * low)} to {_nearest(10 * high)} in every 10"


def _nearest(value: float) -> int:
    return int(value + 0.5)


def lines_for(rows: list) -> list:
    """The lines of the results table, ready to print."""
    figures = summary(rows)
    n, inside = figures["participants"], figures["from_user_group"]
    lines = [f"Participants: {n}. From the user group: {inside}. Not from the user group: {n - inside}.", "", "Tasks"]

    body, notes = [], []
    for task, row in figures["tasks"].items():
        timed = len(row["times"])
        body.append([
            f"Task {task}",
            k_of_n(row["done"], n),
            interval_words(row["done"], n),
            row["partly"],
            row["no"],
            f"{plain(row['median_time'])} s" if timed else "-",
            f"{plain(row['fastest'])} to {plain(row['slowest'])} s" if timed else "-",
            plain(row["median_ease"]),
        ])
        if timed < row["done"]:
            notes.append(f"Task {task}: no time was written for {row['done'] - timed} of the {row['done']} who completed it, so the times are from {timed}.")
        if row["ease_answers"] < n:
            notes.append(f"Task {task}: the ease question was answered by {row['ease_answers']} of {n}.")
    lines.append(table(["Task", "Completed", "Interval", "Partly", "Not done", "Median time", "Range of times", "Median ease"], body))
    lines += notes
    lines += [
        "",
        "Completed: the task was marked done. Partly and not done are counted beside it.",
        "Interval: the Wilson interval of week 2. Among people like your participants, the number who",
        "  would complete the task could plausibly lie anywhere in that range. It assumes your participants are",
        "  a fair sample of them, so the real doubt is larger.",
        "Times: in seconds, for those who completed the task. The median, then the fastest and the slowest.",
        "Ease: the median answer, from 1 (very difficult) to 7 (very easy).",
    ]
    if n < PERCENT_FROM:
        lines.append(f'No percentage is printed for fewer than {PERCENT_FROM} participants. Write "{k_of_n(figures["tasks"][1]["done"], n)}", as it is here.')

    lines += ["", "Every participant (SUS: the System Usability Scale, 0 to 100, scored as in week 6)"]
    lines.append(table(
        ["Code", "User group", "Task 1", "Task 2", "Task 3", "SUS"],
        [[row["code"], row["user_group"]] + [row[f"task{task}"] for task in TASKS] + [plain(figures["sus"][row["code"]])] for row in rows],
    ))
    scored = sum(1 for score in figures["sus"].values() if score is not None)
    if scored:
        lines.append(f"SUS: median {plain(figures['sus_median'])}, range {plain(figures['sus_lowest'])} to {plain(figures['sus_highest'])}, from {scored} of {n} participants.")
    if scored < n:
        lines.append(f"No SUS score for {n - scored} of {n}: a score needs all ten answers.")
    lines += [
        "A SUS score is a number on a scale, not a share of anything. Do not put a percent sign after it.",
        "",
        "This table cannot say why a task was not completed. Your observation notes can.",
    ]
    return lines


def log_lines(rows: list, db) -> list:
    """What the log adds for the participants in the sheet, ready to print."""
    db = Path(db)
    if not db.exists():
        return [f"There is no log at {db}, so nothing was added from it."]
    try:
        people = {person["participant_code"]: person for person in study_measures.per_participant(read_events(db))}
    except (sqlite3.Error, ValueError, TypeError):
        return [f"{db} is not a log this script can read, so nothing was added from it."]
    people.pop("", None)  # conversations with no code are the team's own testing
    in_sheet = [row["code"] for row in rows]
    both = [code for code in in_sheet if code in people]
    lines = [f"From the log {db}"]
    if both:
        lines.append(table(
            ["Code", "Messages", "Approved", "Refused"],
            [[code, people[code]["messages"], people[code]["yes"], people[code]["no"]] for code in both],
        ))
        lines.append("Messages: how many the participant sent. Approved and Refused: their answers when the agent asked first.")
    else:
        lines.append("No participant code is both in the sheet and in the log.")
    only_sheet = [code for code in in_sheet if code not in people]
    only_log = [code for code in people if code not in in_sheet]
    if only_sheet:
        lines.append(f"In the sheet and not in the log: {', '.join(only_sheet)}.")
    if only_log:
        lines.append(f"In the log and not in the sheet: {', '.join(only_log)}.")
    lowered = {code.lower() for code in only_log}
    if any(code.lower() in lowered for code in only_sheet):
        lines.append("Some of these differ only in capital letters. Codes are compared exactly as they were typed.")
    if not only_sheet and not only_log:
        lines.append("Every code in the sheet is in the log, and every code in the log is in the sheet.")
    lines.append("Conversations with no participant code are your own testing and are left out.")
    return lines


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="The results table for the report, from the results sheet.")
    parser.add_argument("--results", default=str(RESULTS), help="the results sheet (default: study/results.csv)")
    parser.add_argument("--db", default="", help="a log file: adds what the log recorded for each participant in the sheet")
    options = parser.parse_args(arguments)

    try:
        rows = read_sheet(options.results)
    except BadSheet as error:
        print("The results sheet cannot be used yet. Nothing has been worked out.")
        print(error)
        return 1
    print(f"Results sheet: {options.results}")
    print()
    print("\n".join(lines_for(rows)))
    if options.db:
        print()
        print("\n".join(log_lines(rows, options.db)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
