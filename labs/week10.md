# Week 10 lab: ready for the showcase

**You will build:** version 2.1, the version that visitors will use next week, and the script
that puts their results beside the results of round 1. You also run the whole visit once, on two
laptops, with members of another team, and then take that rehearsal out of your logs.

**Why:** next week is the public showcase. Visitors who agree to take part are your participants, so
it is also the main evaluation of your project: at least 10 visitors in about an hour and a half. There is no time that day to repair a fault or to change a form. In week 12 you
present the results, so there is little time to write an analysis afterwards. There is another
reason to write the analysis now. If you decide what to count before you have the numbers, nobody
can say that you chose the sums that made your agent look good.

**Before you start:** pull. Bring your list of what is still loose in version 2 (week 9, task 2),
`logs/cases-2.0.json`, and two laptops that can both run your agent, with the same `.env`. **Bring a third machine
for step 3 if you can:** the one that holds `study/results.csv` and `logs/study_combined.sqlite3`. Git carries neither
file, so with only two laptops, copy both to laptop A first. Agree
with another team that you will be each other's visitors. Print two copies each of the task card,
the questionnaire, the note sheet and the code slip, and three of your one-page consent form. `docs/PRIVACY-AND-CONSENT.md` has an example
of that form to adapt, and `docs/STUDY-SESSION.md` has the words to say, in "Twelve minutes with a visitor".

**If time runs short:** steps 1, 2 and 4 come first, because they need the whole team and another
team. Step 5 must follow step 4 on the same day. Step 3 can be finished after the lab.

| Minutes | Whole team | Or in two pairs |
| --- | --- | --- |
| 20 | steps 1 and 2 | |
| 25 | | one pair does step 3; the other does step 6, sets up the two laptops for step 4, and swaps consent forms with the other team |
| 40 | step 4: the other team visits you, then you visit them, then what to correct | |
| 10 | your pitch, aloud, against the clock | |
| 10 | step 5 | |
| 5 | who finishes which of the seven things, and by when | |

The first 45 minutes are the technical part of the session, and the last 65 are the rehearsal.
**With only two laptops,** push the script of step 3 before laptop A goes to the tag `v2.1`, and do step 6 last, after step 5: both need laptop A.

In a team of three, one person does step 3 and two do the rest of that row.

## What to prepare for the showcase

Seven things, the same seven as on the slides. **In week 11 there is no class: your team runs its own stand.** So what is not
ready after this week will be missing on the day. "Your turn" says how to finish each one.

- [ ] **1. The data:** the questionnaire, the note sheet with the two interview questions, and a script to work out the results. *Step 3.*
- [ ] **2. The consent:** the one-page form, read by another team, and the code slips. *Step 4.*
- [ ] **3. The visit:** one task, one script, twelve minutes. *Step 4.*
- [ ] **4. The booth:** who talks and who writes at each laptop, when you swap, and a pitch of about three minutes. *After step 4.*
- [ ] **5. The bag:** the equipment, and 16 of each sheet printed. *Before week 11.*
- [ ] **6. The software:** version 2.1, frozen, on two laptops, and a key that will last the afternoon. *Steps 1, 2 and 6.*
- [ ] **7. The rehearsal:** a whole visit and the pitch, against the clock, and then out of the logs. *Steps 4 and 5.*

## Step 1. Decide what still gets fixed

Write a row for each thing on your list. Then decide, one row at a time.

| What is loose | Evidence: who, how many, or which case | Would it stop a visitor, or do harm? | Can you see it fail in a test case? | Fix now, or write it down |
| --- | --- | --- | --- | --- |
| | | | | |
| | | | | |

Fix it now only if it would stop a visitor or do harm, you have evidence for it, and you can
finish it today. Everything else goes in your report, under "what we would do next". Version 2.1
puts right what is loose. It adds nothing new: a new feature has no evidence behind it, and there
is no time left to test it with people.

Put `2.1` in the file `VERSION`, in place of `2.0`, before you change anything else, and start
the back end again. From then on the log and your saved results say which version they came from.
For each row you fix, work in the order of week 7: **the case first**. Write the case, see it fail,
make the change, and see it pass three times of three.

Then run every case again and compare with last week:

```text
python scripts/run_cases.py --repeat 3 --save logs/cases-2.1.json --compare logs/cases-2.0.json
```

With the practice model, and nothing changed since last week, the comparison begins:

```text
  Passed every time then, and not now: none
  Did not pass every time then, and do now: none
```

Use your key and the model of your study. If a case passed every time on 2.0 and does not
now, version 2.1 has broken something. Put it right, or take the change out. Copy
`logs/cases-2.1.json` to your shared storage. Your report shows each case for version 1, version
2 and the final version.

## Step 2. Name it 2.1, and freeze it

Write an entry in `CHANGELOG.md` for each change. It has the same three lines as before:

```text
### 2.1: what changed, in one line
- Evidence: who, how many, and where it is recorded
- Requirement: its number in your traceability table
- Check: the case and its result, on 2.0 and on 2.1
```

**Put it under the heading `## Version 2` that is already there**, below the entries of last week.
Do not make a heading `## Version 2.1`. The test you wrote last week reads only what is under
`## Version 2`, so under another heading an entry with no evidence would not be noticed. If you
changed nothing, write no entry: `VERSION` and the tag still name what visitors will use.

Run `pytest` from the `backend` folder. Commit, start the back end again, start the page, and check:

```text
git add .
git commit -m "Version 2.1: the final version, for the public showcase"
python scripts/demo_check.py --reset
```

`--reset` moves old notes out of the way first, and deletes nothing. When the last line says
READY, name the version:

```text
git tag v2.1
git push
git push origin v2.1
```

From now until the public showcase is over, the agent does not change: not its instructions,
not its page, not its documents, not its model. If something stops people and has to be put
right before the day, do not move the tag. Make the fix, run every case again, and give it the
next number, as you did with `study-2`.

## Step 3. Write the analysis before you have the data

Choose the task first. Every visitor does **one** task, the same one, and it must be one that
round 1 also used. Otherwise there is nothing to put beside it. Choose one that people finish in
five minutes.

The two sheets are different. In round 1 each person did three tasks. In round 2 each person does
one, so the public sheet is shorter: `study/public-template.csv`. Create
`scripts/compare_rounds.py`:

```python
"""One task, two rounds: the table that puts the visitors to the public showcase beside round 1.

Run from the top folder of the project:

    python scripts/compare_rounds.py --before study/results.csv --task 3 --after study/public.csv
    python scripts/compare_rounds.py --before data/study-example/results.csv --task 3 --after data/study-example/public.csv

--before   the results sheet of round 1 (week 8), with three tasks for each person
--task     the task of round 1 that your visitors also did: 1, 2 or 3
--after    the sheet of round 2 (week 11). Copy study/public-template.csv to study/public.csv.
           One row for each visitor who took part, with one task:

    code, user_group        as in round 1. The codes are A01, A02 ... and B01, B02 ...
    task                    done, partly or no
    seconds                 the time taken in seconds, only where the task was done
    ease                    1 very difficult to 7 very easy
    sus1 to sus10           1 strongly disagree to 5 strongly agree

It prints one column for each round, then who did not complete the task, then three things
that the table cannot show. It never says that one version is better: no table like this can.

Both sheets are checked before any sum is done. A row it cannot use is reported with its row
number, and nothing is worked out. It does not guess. Nobody is counted twice, so a code that
is in both sheets, or twice in one, is refused: A01 and a01 are one code. A visit stops at
five minutes, so it asks about a longer time in the sheet of round 2 and changes nothing.
Below 20 people no percentage is printed.
"""
import argparse
import csv
import io
import statistics
import sys
from pathlib import Path

from logfile import table
from study_summary import (
    A_CODE, OUTCOMES, ROOT, TASKS, BadSheet, _number, _shown, _text,
    interval_words, k_of_n, plain, read_sheet, sus_score, wilson,
)

COLUMNS = ["code", "user_group", "task", "seconds", "ease"] + [f"sus{number}" for number in range(1, 11)]
LONGEST = 300  # seconds: a visitor is stopped after five minutes
CANNOT_SHOW = """What this table cannot show
  1. Why anybody stopped. Your observation notes can.
  2. That the new version made the difference. The people, the place and the number of tasks changed too.
  3. That the gap is more than chance. With few people, a gap can appear when nothing has changed."""


# ---------------------------------------------------------------- reading the two sheets

def read_public(path) -> list:
    """The rows of the public sheet, checked as strictly as read_sheet checks round 1. Each row is a
    dictionary: code, row, user_group, task, seconds, ease, and sus (ten answers, each 1 to 5 or None).
    Raises BadSheet, with every problem found, if any row cannot be used."""
    path = Path(path)
    if not path.is_file():
        raise BadSheet(f"There is no sheet at {path}. Copy study/public-template.csv to study/public.csv and fill in one row for each visitor.")
    text = _text(path)
    first = text.splitlines()[0] if text.strip() else ""
    delimiter = max(",;\t", key=first.count)  # some settings of Excel write ; between the cells
    lines = [[cell.replace("\u00a0", " ").strip() for cell in line] for line in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)]
    if not lines or not any(lines[0]):
        raise BadSheet(f"The first row of {path} is empty. It must hold the column names: {', '.join(COLUMNS[:4])}, ...")
    headings = [cell.lower() for cell in lines[0]]
    wrong = [name for name in COLUMNS if headings.count(name) != 1]
    if wrong:
        raise BadSheet(f"The first row must hold each of these column names once: {','.join(COLUMNS)}\nMissing, or there twice: {', '.join(wrong)}.")
    where = {name: headings.index(name) for name in COLUMNS}

    rows, problems, seen = [], [], {}
    for number, line in enumerate(lines[1:], 2):  # row 1 is the headings, as a spreadsheet numbers them
        cells = {name: (line[index] if index < len(line) else "") for name, index in where.items()}
        if not any(cells.values()):
            continue  # an empty row, such as the ones a spreadsheet leaves at the end
        code, outcome, group = cells["code"], cells["task"].lower(), cells["user_group"].lower()
        label = f"Row {number} ({code})" if A_CODE.fullmatch(code) else f"Row {number}"
        if not A_CODE.fullmatch(code):
            problems.append(f"{label}: there must be a short code with no spaces, for example A01. A participant is a code, never a name.")
        elif code.lower() in seen:
            problems.append(f"{label}: the code {code} is also on row {seen[code.lower()]}. Each visitor has one row and a code of their own. "
                            "A01 and a01 are the same code.")
        seen.setdefault(code.lower(), number)
        if group not in ("yes", "no"):
            problems.append(f"{label}: user_group is {_shown(cells['user_group'])}. It must be yes or no.")
        if outcome not in OUTCOMES:
            problems.append(f"{label}: task is {_shown(cells['task'])}. It must be done, partly or no.")

        seconds = _number(cells["seconds"]) if cells["seconds"] else None
        if cells["seconds"] and (seconds is None or seconds <= 0):
            problems.append(f"{label}: seconds is {_shown(cells['seconds'])}. Write the time in seconds as a number above 0, for example 95.")
        elif cells["seconds"] and outcome in ("partly", "no"):
            problems.append(f"{label}: seconds holds a time, and task is {outcome}. Clear the time, or change task to done.")

        answers = {}
        for name, top in [("ease", 7)] + [(name, 5) for name in COLUMNS[5:]]:
            answers[name] = _number(cells[name]) if cells[name] else None
            if cells[name] and answers[name] not in range(1, top + 1):
                problems.append(f"{label}: {name} is {_shown(cells[name])}. It must be a whole number from 1 to {top}, or blank if it was not answered.")
        rows.append({"code": code, "row": number, "user_group": group, "task": outcome, "seconds": seconds,
                     "ease": answers.pop("ease"), "sus": list(answers.values())})
    if problems:
        raise BadSheet("\n".join(problems))
    if not rows:
        raise BadSheet(f"{path} has its column names and no visitors yet. Add one row for each visitor who took part.")
    return rows


def one_task(rows: list, task: int) -> list:
    """The rows of round 1, with this one task only, in the same shape as read_public returns."""
    return [{"code": row["code"], "row": row["row"], "user_group": row["user_group"], "task": row[f"task{task}"],
             "seconds": row[f"task{task}_seconds"], "ease": row[f"ease{task}"], "sus": row["sus"]} for row in rows]


def in_both(before: list, after: list) -> list:
    """A line for each code that is in both sheets. p03 and P03 are treated as the same person here."""
    first = {row["code"].lower(): row for row in before}
    return [f"The code {row['code']} is on row {row['row']} of the second sheet and on row {first[row['code'].lower()]['row']} of the first. "
            "Nobody is counted twice: leave a returning person out of round 2, or put the code right."
            for row in after if row["code"].lower() in first]


# ---------------------------------------------------------------- the sums and the words

def figures(rows: list) -> dict:
    """The figures of one round. A figure that nobody's row can give is None."""
    done = [row for row in rows if row["task"] == "done"]
    times = [row["seconds"] for row in done if row["seconds"] is not None]
    ease = [row["ease"] for row in rows if row["ease"] is not None]
    scores = [score for score in (sus_score(row["sus"]) for row in rows) if score is not None]
    return {
        "people": len(rows), "from_user_group": sum(row["user_group"] == "yes" for row in rows),
        "done": len(done), "interval": wilson(len(done), len(rows)),
        "times": times, "median_time": statistics.median(times) if times else None,
        "ease": ease, "median_ease": statistics.median(ease) if ease else None,
        "scores": scores, "median_sus": statistics.median(scores) if scores else None,
    }


def column(rows: list) -> list:
    """What the table shows for one round, from top to bottom."""
    of = figures(rows)
    times, scores = of["times"], of["scores"]
    return [
        plain(of["people"]),
        plain(of["from_user_group"]),
        k_of_n(of["done"], of["people"]),
        interval_words(of["done"], of["people"]),
        f"{plain(of['median_time'])} s" if times else "-",
        f"{plain(min(times))} to {plain(max(times))} s" if times else "-",
        f"{plain(of['median_ease'])} of 7" if of["ease"] else "-",
        plain(of["median_sus"]),
        f"{plain(min(scores))} to {plain(max(scores))}" if scores else "-",
    ]


def lines_for(before: list, after: list) -> list:
    """Everything the script prints about the two rounds."""
    names = ["People", "From the user group", "Completed the task", "Wilson interval", "Median time, completed",
             "Range of times", "Median ease", "Median SUS", "Range of SUS"]
    lines = [table(["", "Round 1", "Round 2"], [list(line) for line in zip(names, column(before), column(after))])]
    rounds = (("Round 1", before), ("Round 2", after))
    for name, rows in rounds:  # a figure that does not rest on everybody says so
        of = figures(rows)
        for what, have, all_of in (("times are", len(of["times"]), of["done"]), ("ease answers are", len(of["ease"]), len(rows)),
                                   ("SUS scores are", len(of["scores"]), len(rows))):
            if have < all_of:
                lines.append(f"{name}: the {what} from {have} of {all_of} people. The rest are blank in the sheet.")
    for row in after:
        if row["seconds"] is not None and row["seconds"] > LONGEST:
            lines.append(f"Round 2: {row['code']} on row {row['row']} has {row['seconds']:.0f} seconds. A visit stops at {LONGEST}. Is it a slip in typing?")
    lines += ["", "Did not complete the task"]
    for name, rows in rounds:
        lines.append(f"  {name}: " + (", ".join(f"{row['code']} ({row['task']})" for row in rows if row["task"] != "done") or "nobody"))
    return lines + ["", CANNOT_SHOW]


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="One task, two rounds: a table for the report. It gives no verdict.")
    parser.add_argument("--before", default=str(ROOT / "study" / "results.csv"), help="the results sheet of round 1")
    parser.add_argument("--task", type=int, choices=TASKS, required=True, help="the task of round 1 that the visitors also did")
    parser.add_argument("--after", default=str(ROOT / "study" / "public.csv"), help="the sheet of round 2, the visitors to the public showcase")
    options = parser.parse_args(arguments)

    sheets, problems = [], []
    for path, read in ((options.before, read_sheet), (options.after, read_public)):
        try:
            sheets.append(read(path))
        except BadSheet as error:
            problems.append(f"{path}\n{error}")
    if not problems:
        before, after = one_task(sheets[0], options.task), sheets[1]
        problems = in_both(before, after)
    if problems:
        print("The two rounds cannot be put side by side yet. Nothing has been worked out.")
        print("\n".join(problems))
        return 1
    print(f"Round 1: task {options.task} in {options.before}")
    print(f"Round 2: {options.after}")
    print()
    print("\n".join(lines_for(before, after)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

Most of the sums are not here. The script takes the interval, the SUS score and the check of the
first sheet from `study_summary.py`, so both rounds are worked out in the same way. What is new
is the check of the public sheet, and the check that nobody is in both.

Create `backend/tests/test_compare_rounds.py`:

```python
"""Tests for week 10: one task, two rounds, in one table.

The figures for the invented example can be worked out on paper from the two sheets in
data/study-example. Nobody took part in that study.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import compare_rounds  # noqa: E402
from study_summary import BadSheet, read_sheet  # noqa: E402

ROUND_1 = ROOT / "data" / "study-example" / "results.csv"
ROUND_2 = ROOT / "data" / "study-example" / "public.csv"
HEADER = ",".join(compare_rounds.COLUMNS)
GOOD_ROW = "A01,yes,done,142,6,4,2,4,1,4,2,4,2,4,2"

EXPECTED = """                        Round 1             Round 2
People                  10                  12
From the user group     7                   5
Completed the task      6 of 10             10 of 12
Wilson interval         3 to 8 in every 10  6 to 10 in every 10
Median time, completed  200 s               147 s
Range of times          180 to 220 s        109 to 203 s
Median ease             5 of 7              5.5 of 7
Median SUS              75                  73.75
Range of SUS            52.5 to 90          40 to 97.5

Did not complete the task
  Round 1: P02 (partly), P04 (no), P06 (no), P08 (partly)
  Round 2: A04 (partly), B05 (no)

What this table cannot show
  1. Why anybody stopped. Your observation notes can.
  2. That the new version made the difference. The people, the place and the number of tasks changed too.
  3. That the gap is more than chance. With few people, a gap can appear when nothing has changed.
"""


def sheet(tmp_path, *rows, header=HEADER):
    """A public sheet with these rows, in a temporary folder."""
    path = tmp_path / "public.csv"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def changed(name, value, row=GOOD_ROW):
    """The good row with the cell in one column replaced."""
    cells = row.split(",")
    cells[compare_rounds.COLUMNS.index(name)] = value
    return ",".join(cells)


def run(capsys, after, task=3, before=ROUND_1):
    """Run the script and return (what it returned, what it printed)."""
    returned = compare_rounds.main(["--before", str(before), "--task", str(task), "--after", str(after)])
    return returned, capsys.readouterr().out


def test_the_figures_of_the_example_match_the_ones_worked_out_by_hand():
    first = compare_rounds.figures(compare_rounds.one_task(read_sheet(ROUND_1), 3))
    second = compare_rounds.figures(compare_rounds.read_public(ROUND_2))
    assert (first["people"], first["from_user_group"], first["done"]) == (10, 7, 6)
    assert (second["people"], second["from_user_group"], second["done"]) == (12, 5, 10)
    assert first["interval"] == pytest.approx((0.31, 0.83), abs=0.005)
    assert second["interval"] == pytest.approx((0.55, 0.95), abs=0.005)
    assert (first["median_time"], first["median_ease"], first["median_sus"]) == (200, 5, 75)
    assert (second["median_time"], second["median_ease"], second["median_sus"]) == (147, 5.5, 73.75)
    assert second["scores"] == [77.5, 82.5, 72.5, 52.5, 85, 72.5, 82.5, 75, 97.5, 72.5, 40, 72.5]


def test_it_prints_the_table_who_did_not_complete_and_what_the_table_cannot_show(capsys):
    returned, printed = run(capsys, ROUND_2)
    assert returned == 0 and printed.endswith("\n\n" + EXPECTED)


def test_it_uses_the_task_you_name(capsys):
    _, printed = run(capsys, ROUND_2, task=1)
    assert "9 of 10" in printed and "6 of 10" not in printed and "Round 1: P04 (partly)\n" in printed


def test_it_gives_no_verdict_even_when_everybody_completes_round_2(tmp_path, capsys):
    path = sheet(tmp_path, *[changed("code", f"A{number:02d}") for number in range(1, 13)])
    _, printed = run(capsys, path)
    assert "12 of 12" in printed and "Round 2: nobody" in printed
    assert compare_rounds.CANNOT_SHOW in printed
    for word in ("better", "improve", "significant", "proves", "success"):
        assert word not in printed.lower()


def test_a_percentage_appears_only_for_a_round_of_20_or_more(tmp_path, capsys):
    rows = [changed("code", f"A{number:02d}") for number in range(1, 21)]
    _, printed = run(capsys, sheet(tmp_path, *rows[:19]))
    assert "19 of 19" in printed and "%" not in printed
    _, printed = run(capsys, sheet(tmp_path, *rows))
    assert "20 of 20 (100%)" in printed and "6 of 10 " in printed


@pytest.mark.parametrize("rows, expected", [
    ([changed("code", "")], "Row 2: there must be a short code"),
    ([changed("code", "Sam Jones")], "A participant is a code, never a name."),
    ([GOOD_ROW, GOOD_ROW], "Row 3 (A01): the code A01 is also on row 2."),
    ([changed("user_group", "maybe")], 'Row 2 (A01): user_group is "maybe". It must be yes or no.'),
    ([changed("task", "finished")], 'Row 2 (A01): task is "finished". It must be done, partly or no.'),
    ([changed("task", "partly")], "Row 2 (A01): seconds holds a time, and task is partly."),
    ([changed("seconds", "2:22")], 'Row 2 (A01): seconds is "2:22". Write the time in seconds'),
    ([changed("seconds", "0")], 'Row 2 (A01): seconds is "0".'),
    ([changed("ease", "8")], 'Row 2 (A01): ease is "8". It must be a whole number from 1 to 7'),
    ([changed("sus1", "6")], 'Row 2 (A01): sus1 is "6". It must be a whole number from 1 to 5'),
    ([changed("sus10", "2.5")], 'Row 2 (A01): sus10 is "2.5".'),
    ([changed("sus4", "agree")], 'Row 2 (A01): sus4 is "agree".'),
    ([], "no visitors yet"),
])
def test_a_row_it_cannot_use_is_reported_and_nothing_is_worked_out(tmp_path, capsys, rows, expected):
    returned, printed = run(capsys, sheet(tmp_path, *rows))
    assert returned == 1 and expected in printed
    assert "Nothing has been worked out." in printed and "Completed the task" not in printed


def test_every_problem_in_both_sheets_is_reported_at_once(tmp_path, capsys):
    after = sheet(tmp_path, GOOD_ROW, "", changed("code", "A02", changed("sus1", "9")), changed("code", "B01", changed("ease", "0")))
    returned, printed = run(capsys, after, before=tmp_path / "nothing.csv")
    assert returned == 1 and "There is no results sheet at" in printed
    assert 'Row 4 (A02): sus1 is "9".' in printed  # the empty row 3 is skipped and still counted
    assert 'Row 5 (B01): ease is "0".' in printed


def test_nobody_is_counted_twice(tmp_path, capsys):
    for code in ("P03", "p03"):  # one person, whichever way the code was typed
        returned, printed = run(capsys, sheet(tmp_path, GOOD_ROW, changed("code", code)))
        assert returned == 1 and f"The code {code} is on row 3 of the second sheet and on row 4 of the first." in printed
        assert "Completed the task" not in printed
    returned, printed = run(capsys, sheet(tmp_path, GOOD_ROW, changed("code", "a01")))  # and in one sheet
    assert returned == 1 and "Row 3 (a01): the code a01 is also on row 2." in printed and "are the same code" in printed


def test_a_time_past_five_minutes_is_asked_about_and_not_changed(tmp_path, capsys):
    after = sheet(tmp_path, changed("seconds", "300"), changed("code", "A02", changed("seconds", "301")), changed("code", "B01", changed("seconds", "9999999")))
    returned, printed = run(capsys, after)
    assert returned == 0 and "Completed the task      6 of 10             3 of 3" in printed  # it asks, and does not refuse
    assert "Round 2: A02 on row 3 has 301 seconds. A visit stops at 300. Is it a slip in typing?" in printed
    assert "Round 2: B01 on row 4 has 9999999 seconds." in printed and printed.count("Is it a slip") == 2  # and not about 300 itself
    assert compare_rounds.figures(compare_rounds.read_public(after))["times"] == [300, 301, 9999999]


def test_answers_that_were_left_blank_are_said_and_never_filled_in(tmp_path, capsys):
    after = sheet(tmp_path, GOOD_ROW, changed("code", "A02", changed("seconds", "")),
                  changed("code", "B01", changed("ease", "", changed("sus5", ""))))
    of = compare_rounds.figures(compare_rounds.read_public(after))
    assert (of["done"], of["times"], of["ease"], of["scores"]) == (3, [142, 142], [6, 6], [77.5, 77.5])
    _, printed = run(capsys, after)
    for line in ("Round 2: the times are from 2 of 3 people.", "Round 2: the ease answers are from 2 of 3 people.",
                 "Round 2: the SUS scores are from 2 of 3 people."):
        assert line in printed


def test_a_missing_column_or_file_or_an_empty_sheet_is_said_plainly_and_the_blank_form_has_the_right_columns(tmp_path, capsys):
    with pytest.raises(BadSheet, match="Missing, or there twice: sus7"):
        compare_rounds.read_public(sheet(tmp_path, GOOD_ROW, header=HEADER.replace("sus7,", "sus07,")))
    _, printed = run(capsys, tmp_path / "nothing.csv")
    assert "Copy study/public-template.csv to study/public.csv" in printed
    returned, printed = run(capsys, tmp_path, before=tmp_path)  # a folder, given for each sheet
    assert returned == 1 and "There is no sheet at" in printed and "There is no results sheet at" in printed
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    returned, printed = run(capsys, tmp_path / "empty.csv")
    assert returned == 1 and "empty.csv is empty. It must hold the column names: code, user_group, task, seconds, ..." in printed
    assert (ROOT / "study" / "public-template.csv").read_text(encoding="utf-8").splitlines() == [HEADER]


def test_a_sheet_saved_by_a_spreadsheet_reads_the_same(tmp_path):
    lines = ROUND_2.read_text(encoding="utf-8").splitlines()
    path = tmp_path / "excel.csv"
    path.write_bytes(b"\xef\xbb\xbf" + "".join(line.replace(",", ";") + ";;\r\n" for line in lines + [""]).encode("utf-8"))
    assert compare_rounds.read_public(path) == compare_rounds.read_public(ROUND_2)
```

Run `pytest` from the `backend` folder. Its last line now reads `449 passed`.

Try the script on the invented example. Nobody took part in that study: round 1 is the ten people
you know from weeks 8 and 9, and round 2 is twelve invented visitors.

```text
python scripts/compare_rounds.py --before data/study-example/results.csv --task 3 --after data/study-example/public.csv
```

**You should see** this table, and under it who did not complete the task:

```text
                        Round 1             Round 2
People                  10                  12
From the user group     7                   5
Completed the task      6 of 10             10 of 12
Wilson interval         3 to 8 in every 10  6 to 10 in every 10
Median time, completed  200 s               147 s
Range of times          180 to 220 s        109 to 203 s
Median ease             5 of 7              5.5 of 7
Median SUS              75                  73.75
Range of SUS            52.5 to 90          40 to 97.5
```

Work one figure out yourself. The ten visitors who completed the task took 109, 118, 125, 131,
142, 152, 164, 176, 187 and 203 seconds. The middle two are 142 and 152, so the median is 147.

Now read the table as a whole. More of the visitors completed the task, and they were quicker.
The median SUS score went very slightly down. You report both. The script ends with the same
three lines every time, whatever the figures are:

```text
What this table cannot show
  1. Why anybody stopped. Your observation notes can.
  2. That the new version made the difference. The people, the place and the number of tasks changed too.
  3. That the gap is more than chance. With few people, a gap can appear when nothing has changed.
```

It never says which version is better, because this table cannot tell you.
`notebooks/10_two_rounds.ipynb` works through the reasons, and has a table of sentences you
may write and sentences you may not.

Commit the script and its tests, and push:

```text
git add .
git commit -m "Add the script that puts the two rounds side by side"
git push
```

`main` is now one commit after the tag. That is as it should be. The agent has not changed, and
the laptops for next week stay on the tag.

## Step 4. Rehearse on two laptops

Call the laptops A and B, and put a label on each. On both:

```text
git fetch --tags
git switch --detach v2.1
git describe --tags
```

The second command puts the folder exactly as it was at the tag. Git says that you are in a
"detached HEAD" state: you are looking at a tagged version and not at a branch. The last line
must say `v2.1`. Check that both `.env` files name the same `MODEL` and have the same
`AGENTIC_RAG`. Start the back end and the page. The page says **Version: 2.1**.

Next week the codes are A01, A02 and so on for laptop A, and B01, B02 and so on for laptop B. Then
two laptops can never give two people the same code. Today use codes that cannot be mistaken for
real ones: **T01 on laptop A and T02 on laptop B**.

**First, swap consent forms.** Give the other team your one-page form, and read theirs. Use the six-point check in
`docs/PRIVACY-AND-CONSENT.md`, section 9: the writers say nothing, and the readers write down what they cannot
find. The form is still your team's responsibility. If neither team is sure about something, ask your tutor.
See that there is no place for a code on the form. At the showcase you keep no list of names, and a code beside
a signature would link the two.

One team runs both its laptops at the same time, with members of the other team as the visitors. Then change over: you visit them.
Use made-up data only. This is practice, not research: nobody signs a form, and nothing personal
is written down. Do everything else as you will on the day, with a clock:

| Minutes | What | How long it took |
| --- | --- | --- |
| 2 | welcome, "Are you 18 or over?", the privacy words, time to read the consent form, the code slip, "Are you a [user group]?" | |
| 5 | the task, at most: then "Thank you, let us stop there", and it is marked partly or no | |
| 2 | the ease question and the ten SUS statements, filled in by the visitor | |
| 2 | the short interview: "What was the hardest part?", "What would you change first?" and, if there is time, "Would you use it? Why, or why not?" | |
| 1 | **New conversation**, the code box empty, the `notes` folder emptied, the next code written on the card | |

**As soon as the visitor has signed, give them the slip with their code on it, and type the code.** Today nobody signs, so do both when
they say that they agree. The code goes in before the first message: the box is locked once a conversation has begun.

In the interview, ask and then wait. The note taker writes the visitor's own words. If you plan to record sound or the
screen next week, ask for that separately, before the task, and rehearse the question today. Record nobody today.

What took longer than its row? Correct the script or the form now. Ask your visitor two questions
at the end: "What was not clear in what we said?" and "What did you agree to?" If they cannot answer the second,
the privacy words need work.

Write the two visits into a sheet of their own: copy `study/public-template.csv` to
`study/rehearsal.csv` on laptop A and fill in two rows. Then stop both back ends. Copy laptop B's
`logs/agent_log.sqlite3` onto laptop A as `logs/from-machines/laptop-b.sqlite3`, and on laptop A:

```text
python scripts/combine_logs.py logs/agent_log.sqlite3 logs/from-machines/laptop-b.sqlite3 --out logs/rehearsal.sqlite3
python scripts/study_measures.py --db logs/rehearsal.sqlite3 --sessions
```

**You should see** a line for T01 and a line for T02, both with `2.1` under **Version**. If this
laptop was used in earlier weeks, those conversations are listed too, and a note says that codes
met more than one version. That is right: they did.

Now check that your own sheets can be read. The script is newer than the tag, so it is not on a laptop that is on
`v2.1`. Copy `study/rehearsal.csv` to the machine that is on `main` and holds `study/results.csv`. With only two
laptops, use laptop A: `git switch main`, then `git pull`, and afterwards `git switch --detach v2.1` again. Run this, with
your own task's number in place of 3:

```text
python scripts/compare_rounds.py --before study/results.csv --task 3 --after study/rehearsal.csv
```

Do not look for meaning in the figures. Two classmates are not a round. You are checking that the
sheet and the script work together.

## Step 5. Take the rehearsal out of the logs

The logs on these two laptops are the ones you will use next week. If T01 and T02 stay in them,
next week the number of codes will not agree with the number of signed forms. So remove them today, with
the back ends stopped. On laptop A:

```text
python scripts/remove_participant.py T01
```

It says what it would remove, and changes nothing. The last line is:

```text
Nothing has been changed. If all of these are theirs, run this again with --remove to remove them for good.
```

Check that it lists one conversation, from today. Then:

```text
python scripts/remove_participant.py T01 --remove
```

**This cannot be undone**, which is why the script shows you first. Do the same on laptop B with
T02. Then check each laptop with its own code:

```text
python scripts/study_measures.py --code T01
```

**You should see** `There is nothing in the log yet. Use the agent first, then run this again.`

Now the copies. `logs/rehearsal.sqlite3` and `logs/from-machines/laptop-b.sqlite3` are copies that
you made a few minutes ago, and everything else in them is still on the two laptops. So this time
you may delete both files. Never do that with a log that is the only copy. Delete
`study/rehearsal.csv` on every machine that has it, and throw away the paper from the rehearsal. Last, run
`python scripts/demo_check.py --offline --reset` on both laptops, and delete the dated folder it
makes: it holds only what the rehearsal saved.

## Step 6. Will your key last the afternoon?

One laptop has time for 7 visitors in 95 minutes, and two laptops for 14. Two questions, both from
last week's `scripts/running_costs.py`. Use your own prices, as in week 9:

```text
python scripts/running_costs.py --db logs/study_combined.sqlite3 --input-price 0.20 --output-price 0.80 --people 14 --each 1
```

**Is there enough money on the key?** The script calls it a month. Here it is one afternoon: 14
people with one conversation each. For the invented study in last week's test it prints:

```text
A month of real use (an estimate): 14 people with 1 conversation each is 14 conversations.
  If each cost what your average conversation cost: 0.04.
  If each cost what your dearest conversation cost: 0.07.
```

Your visitors do one task and your participants did three, so this is more than you should need.
People who only look at your stand also use the key. So take the last line, multiply it by three,
and compare it with the credit you have left and with your spending limit: the provider's website
shows both. If it is not enough, decide this week how your team tops it up.

**Will the provider answer two laptops at once?** A provider also limits how many requests and
how many tokens a key may use in one minute. That is the rate limit. In the first table the
script prints, divide **Model calls** by **Conversations**, and **Tokens in** by
**Conversations**. In the invented study that is about 5 calls and about 11,000 tokens for one
conversation. If two visitors did all of it in the same minute, that would be about 10 requests and
23,000 tokens. Compare your own two figures with the limits your provider gives for your model.
If you are near a limit, plan for one visitor at a time. When a limit is reached, the page says so,
and the visitor has to wait.

## Your turn

All of these are due before week 11.

They are the seven things from the top of this sheet, in the same order.

1. **The data.** Print 16 questionnaires and 16 note sheets with room for the interview. (That is 14 visitors and
   two spare.) Do not add a question to the interview: everybody is asked the same ones, in the same words. Finish
   step 3. Then draft the report, with gaps for the results of week 11. Write
   the sentences now and leave out the numbers: "__ of __ visitors completed the task; in round 1 it
   was __ of __." Write what you will say if the figures go up, if they stay the same, and if they go
   down. Then you cannot fit the words to the result.
2. **The consent.** Put right what the other team could not find on your consent form, and print 16: no
   visitor takes part without it. Make 16 code slips, A01 to A08 and B01 to B08, each with the address and
   the last date for having answers removed. A visitor gets the slip as soon as the
   form is signed, and takes it home. It is the only link between the two: **keep no list of names, and write no
   code on a form.** If you will record, print the separate agreement too. The words for all of these are in
   `docs/PRIVACY-AND-CONSENT.md`.
3. **The visit.** Correct the script with the times you measured, and print two task cards in large letters.
4. **The booth.** Agree who welcomes, who runs each laptop, who takes notes, and who swaps with whom and
   when. In a team of three, one laptop has two people and the other has one person who runs it and
   takes notes. Name the one person who will keep the signed forms. Agree with the other teams in which order you pitch.
5. **The bag.** Make the sign: one line, in large letters, that says who the agent is for. Make the notice for the
   table: what you type is recorded and sent to the company that runs the model, so please type nothing personal. Pack two
   laptops, their chargers, an extension lead, a mouse, pens, two clocks that show seconds, two made-up CVs, a sheet for counting the people
   you ask, the student support address, and one box for the signed forms.
6. **The software.** Finish steps 1, 2 and 6. Both laptops are on `v2.1`, and the key will last. Then make two recordings
   on 2.1, with nothing personal on the screen. **A short one of your live moment**, not the visitors' task, and without the request for
   approval: it is your way out if the network fails. **And your demonstration**, about five minutes long, with a
   request for approval in it: it can be the video you hand in. Do not show that one to anybody who may still take part.
7. **The rehearsal.** Rehearse the pitch again and time it: about three minutes. Check that step 5 is done, and the rehearsal is out of both logs.

## Before you leave

- `VERSION` says `2.1`, the tag `v2.1` is pushed, and every case has been run again on it.
- `pytest` ends with `449 passed` (24 new tests), or more if you added your own.
- `compare_rounds.py` prints the table for the invented example, and you can say what its last
  three lines mean.
- Both laptops ran a whole visit on 2.1, and you know which part took too long.
- T01 and T02 are in no log and no sheet.
- You have written down what 14 visits may cost, and the key has enough credit, and a high enough limit, for them.
- Another team has read your consent form against the six points, and you know what to put right.
- Of the seven things to prepare, each one that is not finished has a name and a day beside it.

Due before the next session (from the assignment brief): everything prepared for the public showcase: your final version (2.1), frozen, with every test case run again; the twelve-minute visit rehearsed on another team, and the script corrected; the analysis script, tried on the example data; the one-page consent form for visitors, the notice for your table and the code slips, checked against the six points and read by another team; your report drafted, with gaps for the results of week 11; the pitch, rehearsed and timed; two laptops ready for your stand.
