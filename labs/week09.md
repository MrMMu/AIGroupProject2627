# Week 9 lab: version 2, what it costs to run, and a demo that is ready

**You will build:** version 2 of your agent: version 1 plus only the changes your evidence
supports, each one written in a change log with its evidence, the requirement it serves and
the check that shows it worked. You work out what your study cost to run and what a month of
real use might cost. Then you compare version 2 with version 1 on your test cases, check that
it is ready to demonstrate, and give it a name that cannot move.

**Why:** after a study every team has a long list of things it would like to change. A change
without evidence is a guess, and a change without a check may have made things worse. The
change log is where you show that neither happened. And anyone who is asked to run your agent
for real will ask what it costs: the log already holds the answer for your study, so you can
give a figure with its working, and say what the figure leaves out.

**Before you start:** work through `notebooks/09_study_results.ipynb` (it runs without a key).
Bring your collated results (week 8, task 5), your list of usability problems with how serious
each one is, your list of improvements, and `logs/cases-study-1.json` from the freeze. The
last participant of round 1 must have gone: until then `main` does not change.

**If time runs short:** steps 1 to 6 come first, and they fit the session. This lab is also a
drop-in clinic, so step 7 is where most of your time goes, and it carries on after the lab.
Step 9 happens when your returning participants can come. Step 10 is last and is quick.

## Step 1. Check that the study is over

```text
python scripts/study_measures.py --db logs/study_combined.sqlite3 --sessions
```

The study here is round 1, in week 8. Every session of it should say `study-1` in the
**Version** column. Conversations from before the freeze, such as your pilot and the break
session, say `dev` or `(not recorded)`. Because of them the script prints a note that codes met
more than one version. Check that they are the only reason for it. If a participant of round 1
ran on anything but `study-1`, find out which sessions those were before you write a single result. A session on the wrong
version is reported as such or left out, and your report says which.

## Step 2. Choose the changes

Take your list of improvements. For each one, fill in a row. An improvement with an empty box
does not go into version 2: it goes into your report, under what you would do next.

| The change | Evidence: who, how many, which measure | Requirement | How you will know it worked |
| --- | --- | --- | --- |
| | | | |
| | | | |

Do the same for the three guardrails from week 8, and for the two decisions you measured: the
way your documents are searched (week 7) and your model (week 8). What is the evidence for
each? A bug report from week 7 counts. So does a harm you identified and a test case that
shows it, and so does a row of your comparison table. "We built it in the lab" does not. A
guardrail with no evidence stays out, like any other change.

## Step 3. Bring the held-back work in

One person does this, and the others pull afterwards.

```text
git pull
git switch after-study
git pull
git switch main
git merge after-study
```

If Git opens an editor with a message already written, save and close it (`docs/GIT.md` says
how). If it reports a conflict, the same guide says what to do. If the conflict is in `VERSION`
(it will be if that file changed on `main` after the branch was made: you froze later, or
`main` became `study-2`), open the file, delete everything in it, type `2.0` and save, then
run `git add VERSION` and `git commit -m "Merge after-study into main"`.

Put `2.0` in the file `VERSION`, in place of what is there (in VS Code, as in week 7). Stop the
back end and start it again, and reload the page. It says **Version: 2.0**. Run `pytest`. Then
send it to the others. **If you had the conflict in `VERSION`, run only the last of these three
commands.** The file already said `2.0` and you have committed it, so Git would answer the
second with "nothing to commit".

```text
git add .
git commit -m "Bring the held-back work into main: version 2.0 begins"
git push
```


If you decided in step 2 that a guardrail stays out, take out what calls it and say so in your
report. Rule 1 is the lines you added to `main.py` in step 6 of last week's sheet. Rule 2 is
the `if` and its `return` in the node `check_message` in `agent.py`, and rule 3 the `if` and
its `return` in `check_reply`: without them the node lets everything through, and the graph
keeps its shape. Take out the tests of those lines and the case for the rule (G1, G2 or G3) as well.

## Step 4. Start the change log

Create a file called `CHANGELOG.md` in the top folder of the project:

```markdown
# Change log

## Version 2
### A request for approval now names the job by its title and employer, not only its number
- Evidence: P02, P04, P06 and P08 could not tell which job a request was about and said no (observation notes and refusals in the log, task 3); 6 of 10 completed task 3 (results sheet).
- Requirement: R3
- Check: case C22 passes 3 of 3; P06 and P08 completed task 3 on 2.0.

### Contact details are taken out of an uploaded CV before the agent sees it
- Evidence: bug report 4 from the week 7 break session (the agent read out the e-mail address on the CV, 3 of 3); no task in the study needed contact details.
- Requirement: R6 (new, from a bug report: the contact details on a CV that the agent recognises are not sent to the model provider)
- Check: case G1, run with the model the study used, failed 3 of 3 before the rule was added and passes 3 of 3 with it (the practice model passes it either way, so it cannot show this).
```

Those two entries are an invented team's, from an invented study, to show the form
(`docs/CHANGELOG-EXAMPLE.md` explains it). The first is a change to the words of the request
for approval, made because four participants could not tell which job a request was about. It
is not something for you to reproduce: your project's request already names the job by its
title and employer, and `C22` is that team's own test case. In the second, a bug report led to
a new requirement, which was added to the traceability table and is named here, and its check
says which model was used and that the case failed before the change.

**Replace them with your own**, one entry for each row you completed in step 2. Participants
are codes, never names. "Evidence" says who, how many and where it is recorded. "Check" names
a test case and its result, and it has to be a check that could have failed.

## Step 5. A test that no change is without its evidence

Create `backend/tests/test_changelog.py`:

```python
"""Tests for week 9: every change in version 2 is written down with its evidence.

The first test reads CHANGELOG.md in the top folder of the project. It can tell that
each change has its three lines. It cannot tell whether the evidence is real, or
whether it supports the change: that is for you, and for whoever reads your report.
"""
import re
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parents[2] / "CHANGELOG.md"
NEEDED = ("Evidence", "Requirement", "Check")


def changes(text: str) -> dict:
    """The changes under the heading "## Version 2": each heading that begins ###, with its lines."""
    found: dict = {}
    current, inside = None, False
    for line in text.splitlines():
        if line.startswith("## "):
            inside, current = line[3:].strip() == "Version 2", None
        elif inside and line.startswith("### "):
            current = found.setdefault(line[4:].strip(), {})
        elif inside and current is not None:
            match = re.match(r"- (Evidence|Requirement|Check):(.*)", line)
            if match:
                current[match.group(1)] = match.group(2).strip()
    return found


def problems(text: str) -> list:
    """Everything that is wrong with a change log. An empty list means it is in order."""
    found = changes(text)
    if not found:
        return ['there is no change under a heading "## Version 2"']
    return [
        f'"{heading}" has no {name} line, or nothing after its colon'
        for heading, lines in found.items()
        for name in NEEDED
        if not lines.get(name)
    ]


GOOD = """# Change log

## Version 2
### A request for approval now names the job by its title and employer, not only its number
- Evidence: P02, P04, P06 and P08 could not tell which job a request was about and said no (observation notes and refusals in the log, task 3); 6 of 10 completed task 3 (results sheet).
- Requirement: R3
- Check: case C22 passes 3 of 3; P06 and P08 completed task 3 on 2.0.
"""


def test_every_change_in_version_2_has_its_evidence_its_requirement_and_its_check():
    assert CHANGELOG.exists(), "there is no CHANGELOG.md in the top folder of the project"
    assert problems(CHANGELOG.read_text(encoding="utf-8")) == []


def test_a_change_with_a_line_missing_or_left_empty_is_noticed():
    assert problems(GOOD) == []
    heading = "A request for approval now names the job by its title and employer, not only its number"
    no_evidence = GOOD.replace("- Evidence: P02, P04, P06 and P08 could not tell which job a request was about and said no (observation notes and refusals in the log, task 3); 6 of 10 completed task 3 (results sheet).\n", "")
    assert problems(no_evidence) == [f'"{heading}" has no Evidence line, or nothing after its colon']
    assert problems(GOOD.replace("- Requirement: R3", "- Requirement:")) == [f'"{heading}" has no Requirement line, or nothing after its colon']
    second = GOOD + "\n### The page is now blue\n- Check: it is blue.\n"  # a change the team simply wanted
    assert problems(second) == ['"The page is now blue" has no Evidence line, or nothing after its colon',
                                '"The page is now blue" has no Requirement line, or nothing after its colon']


def test_only_changes_under_version_2_count_and_a_log_without_any_is_noticed():
    assert problems("# Change log\n") == ['there is no change under a heading "## Version 2"']
    assert problems("# Change log\n\n## Version 2\n\nNothing yet.\n") == ['there is no change under a heading "## Version 2"']
    earlier = GOOD + "\n## Version 1\n\n### First release\n"  # nothing is asked of other versions
    assert problems(earlier) == [] and list(changes(earlier)) == ["A request for approval now names the job by its title and employer, not only its number"]
```

Run `pytest` from the `backend` folder. Then delete one `- Evidence:` line from `CHANGELOG.md`,
run it again, and read the failure. Put the line back.

The test can tell that the three lines are there. It cannot tell whether they are true.

## Step 6. What the study cost, and what a month of real use might cost

In week 6 you estimated what one conversation costs. Now you have real conversations: every
call your study made is in the log, with the tokens it used and the version it ran on. Create
`scripts/running_costs.py`:

```python
"""What your study cost to run, and what a month of real use might cost.

Run from the top folder of the project:

    python scripts/running_costs.py --input-price 0.20 --output-price 0.80
    python scripts/running_costs.py --db logs/study_combined.sqlite3 --input-price 0.20 --output-price 0.80
    python scripts/running_costs.py --input-price 0.20 --output-price 0.80 --people 300 --each 4

The two prices are for ONE MILLION tokens, in whatever currency you are charged in.
The figures 0.20 and 0.80 above are examples to show the form of the command. They
are not any provider's price. Look up the current prices of the model you used.

--version   the version your study ran on (study-1 unless you say otherwise)
--people    how many people you expect to use the agent in a month
--each      how many conversations each of them has in that month
--as-if-real  price the practice model's tokens as if a real model had answered,
              so that you can try this script without a key. Its counts are rough.

Only conversations with a participant code are counted: your own testing is not
part of the study. What the estimate leaves out is printed under it, every time.
"""
import argparse
import math
import sys

from cost_report import cost
from logfile import DB, by_conversation, read_events, table

NOT_RECORDED = "(not recorded)"  # a conversation logged before week 7 does not say which version it ran on


def many(number: int, word: str) -> str:
    """ "1 conversation", "3 conversations": a count with its word, in the singular for one."""
    return f"{number:,} {word}" + ("" if number == 1 else "s")


def conversations(events: list, input_price: float, output_price: float, as_if_real: bool = False) -> list:
    """One dictionary for each conversation that has a participant code and called the model:
    code, version, model_calls, tokens_in, tokens_out, practice (True if the practice model
    answered every call), cost, and search_cost (the part of the cost that went on planning
    and checking searches of the guidance, the calls that week 7 logs with a "part")."""
    rows = []
    for group in by_conversation(events).values():
        calls = [event["details"] for event in group if event["type"] == "model_call"]
        code = group[0]["participant_code"]
        if not calls or not code:
            continue
        names = {str(call.get("model") or "") for call in calls}
        practice = all(name.startswith("practice model") for name in names)
        free = practice and not as_if_real

        def price(some_calls: list) -> float:
            sent = sum(int(call.get("prompt_tokens") or 0) for call in some_calls)
            written = sum(int(call.get("completion_tokens") or 0) for call in some_calls)
            return 0.0 if free else cost(sent, written, input_price, output_price)

        rows.append(
            {
                "code": code,
                "version": next((str(event["details"].get("version") or "") for event in group if event["type"] == "session_started"), "") or NOT_RECORDED,
                "model_calls": len(calls),
                "tokens_in": sum(int(call.get("prompt_tokens") or 0) for call in calls),
                "tokens_out": sum(int(call.get("completion_tokens") or 0) for call in calls),
                "practice": practice,
                "cost": price(calls),
                "search_cost": price([call for call in calls if call.get("part")]),
            }
        )
    return rows


def by_version(rows: list) -> list:
    """One line of totals for each version, in the order the versions first appear in the log."""
    lines = []
    for version in dict.fromkeys(row["version"] for row in rows):
        these = [row for row in rows if row["version"] == version]
        lines.append(
            [
                version,
                len(these),
                len({row["code"] for row in these}),
                sum(row["model_calls"] for row in these),
                sum(row["tokens_in"] for row in these),
                sum(row["tokens_out"] for row in these),
                f"{sum(row['cost'] for row in these):.4f}",
            ]
        )
    return lines


def month(paid: list, people: int, each: int) -> dict:
    """A month of real use, from the conversations of the study that cost something.

    The average is used, and not the median, because a bill is a total: the few long
    conversations are part of it. The dearest conversation gives the upper figure."""
    average = sum(row["cost"] for row in paid) / len(paid)
    dearest = max(row["cost"] for row in paid)
    return {
        "conversations": people * each,
        "average": average,
        "dearest": dearest,
        "at_average": people * each * average,
        "at_dearest": people * each * dearest,
    }


def report(events: list, input_price: float, output_price: float, version: str = "study-1",
           people: int | None = None, each: int | None = None, as_if_real: bool = False) -> str:
    """The whole report as text."""
    rows = conversations(events, input_price, output_price, as_if_real)
    if not rows:
        return "No conversation with a participant code has called the model in this log. Run this on the log of your study."
    out = [
        "What each version cost (conversations with a participant code only)",
        table(["Version", "Conversations", "Participants", "Model calls", "Tokens in", "Tokens out", "Cost"], by_version(rows)),
        "",
    ]
    study = [row for row in rows if row["version"] == version]
    if not study:
        seen = ", ".join(dict.fromkeys(row["version"] for row in rows))
        out.append(f"No conversation in this log ran on version {version}. The versions in it: {seen}. Name yours with --version.")
        return "\n".join(out)
    paid = [row for row in study if row["cost"] > 0]
    total = sum(row["cost"] for row in study)
    out.append(
        f"The study (version {version}): {many(len(study), 'conversation')} by "
        f"{many(len({row['code'] for row in study}), 'participant')} cost {total:.4f} in all."
    )
    free = [row for row in study if row["practice"] and not as_if_real]
    if free:
        out.append(
            f"  The practice model answered {len(free):,} of them. They cost nothing and are left out of the average. "
            "Add --as-if-real to price them as if a real model had answered."
        )
    if as_if_real and any(row["practice"] for row in study):
        out.append("  The practice model's tokens are priced as if a real model had answered (--as-if-real). Its counts are rough.")
    if not paid:
        out.append("  No conversation on this version cost anything, so there is nothing to estimate a month from.")
        return "\n".join(out)
    estimate = month(paid, people or 0, each or 0)
    out.append(f"  An average conversation cost {estimate['average']:.4f}. The dearest cost {estimate['dearest']:.4f}.")
    searching = sum(row["search_cost"] for row in study)
    if searching:
        out.append(f"  Of the total, {searching:.4f} went on planning and checking searches of the guidance (agentic retrieval).")
    out.append("")
    if people is None or each is None:
        out.append("To estimate a month of real use, say how many people and how many conversations each: for example --people 300 --each 4.")
    else:
        out += [
            f"A month of real use (an estimate): {people:,} people with {many(each, 'conversation')} each is "
            f"{many(estimate['conversations'], 'conversation')}.",
            f"  If each cost what your average conversation cost: {estimate['at_average']:.2f}.",
            f"  If each cost what your dearest conversation cost: {estimate['at_dearest']:.2f}.",
        ]
    out += [
        "",
        f"Prices: {input_price:g} for a million tokens in and {output_price:g} for a million out. These are the figures you gave, "
        "not any provider's price: check them against your provider's current price page.",
        "Not counted: model calls made outside a turn (reading a CV into a profile, making embeddings), the machine the agent "
        "runs on, and anybody's time. The number of people and of conversations each are your assumptions: say where they come from.",
    ]
    return "\n".join(out)


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="What the study cost, and an estimate for a month of real use.")
    parser.add_argument("--input-price", type=float, required=True, help="price of one million tokens sent to the model")
    parser.add_argument("--output-price", type=float, required=True, help="price of one million tokens written by the model")
    parser.add_argument("--version", default="study-1", help="the version the study ran on (default: study-1)")
    parser.add_argument("--people", type=int, help="how many people use the agent in a month")
    parser.add_argument("--each", type=int, help="how many conversations each of them has in that month")
    parser.add_argument("--as-if-real", action="store_true", help="price the practice model's tokens as if a real model had answered")
    parser.add_argument("--db", default=str(DB), help="the log file to read (default: the one the back end writes)")
    options = parser.parse_args(arguments)
    if any(not (math.isfinite(price) and price >= 0) for price in (options.input_price, options.output_price)):
        parser.error("a price must be a number, and cannot be less than nothing")
    if (options.people is None) != (options.each is None):
        parser.error("give both --people and --each, or neither")
    if any(number is not None and number < 1 for number in (options.people, options.each)):
        parser.error("--people and --each must be 1 or more")
    print(report(read_events(options.db), options.input_price, options.output_price, options.version,
                 options.people, options.each, options.as_if_real))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

It adds nothing to the log and changes nothing: it reads, multiplies and prints. The sum is
the one from week 6 (tokens in times the price of a token in, plus tokens out times the price
of a token out), done once for each conversation that has a participant code.

Create `backend/tests/test_running_costs.py`. Its log is written by hand, for an invented
study of three people, so that you can check every figure on paper:

```python
"""Tests for week 9: what the study cost, and the estimate for a month of real use.

The log here is written by hand, so every figure can be worked out on paper. It is an
invented study: nobody took part in it. The prices (0.20 and 0.80 for a million tokens)
are examples, not any provider's.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import logs

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import logfile  # noqa: E402
import running_costs  # noqa: E402

REAL = "some-model"
PRACTICE = "practice model (no key, no cost)"


def conversation(session, code, version, calls, model=REAL):
    """The events of one conversation, in the shape logfile.read_events returns.
    calls: (tokens in, tokens out) or (tokens in, tokens out, part) for each model call."""
    start = datetime(2027, 3, 1, 10, 0, tzinfo=timezone.utc)
    kinds = [("session_started", {"version": version} if version else {})]
    for call in calls:
        details = {"step": 1, "model": model, "prompt_tokens": call[0], "completion_tokens": call[1]}
        if len(call) == 3:
            details["part"] = call[2]
        kinds.append(("model_call", details))
    return [
        {"id": number, "time": start + timedelta(seconds=number), "session_id": session,
         "participant_code": code, "type": kind, "details": details}
        for number, (kind, details) in enumerate(kinds)
    ]


# The invented study. Three participants on study-1, one of whom asked a question that made
# the agent plan and check a search. Then the team's own testing, and a return visit on 2.0.
STUDY = (
    conversation("s1", "P01", "study-1", [(2_500, 250)] * 4)                    # 10,000 in, 1,000 out
    + conversation("s2", "P02", "study-1", [(3_000, 200)] * 6 + [(1_000, 100, "plan"), (1_000, 100, "check")])  # 20,000 in, 1,400 out
    + conversation("s3", "P03", "study-1", [(2_000, 200)] * 2)                  # 4,000 in, 400 out
    + conversation("s4", "", "dev", [(9_000, 900)])                             # no code: not part of any study
    + conversation("s5", "P01", "2.0", [(2_000, 100)])                          # the re-check, on version 2
)


def test_only_conversations_with_a_code_are_counted_and_each_version_has_its_own_line():
    rows = running_costs.conversations(STUDY, 0.20, 0.80)
    assert [(row["code"], row["version"]) for row in rows] == [("P01", "study-1"), ("P02", "study-1"), ("P03", "study-1"), ("P01", "2.0")]
    assert running_costs.by_version(rows) == [
        ["study-1", 3, 3, 14, 34_000, 2_800, "0.0090"],
        ["2.0", 1, 1, 1, 2_000, 100, "0.0005"],
    ]


def test_a_participant_who_came_twice_is_two_conversations_and_one_participant():
    twice = STUDY + conversation("s8", "P01", "study-1", [(1_000, 100)])
    assert running_costs.by_version(running_costs.conversations(twice, 0.20, 0.80))[0][:3] == ["study-1", 4, 3]
    assert "4 conversations by 3 participants" in running_costs.report(twice, 0.20, 0.80)


def test_the_cost_of_a_conversation_is_its_tokens_times_the_prices():
    first, second, third, _ = running_costs.conversations(STUDY, 0.20, 0.80)
    assert first["cost"] == pytest.approx(10_000 / 1_000_000 * 0.20 + 1_000 / 1_000_000 * 0.80)  # 0.0028
    assert second["cost"] == pytest.approx(0.00512) and third["cost"] == pytest.approx(0.00112)
    # The calls that planned and checked a search are part of the cost, and can be told apart.
    assert second["search_cost"] == pytest.approx(0.00056) and first["search_cost"] == 0


def test_a_month_is_people_times_conversations_times_the_average_and_the_dearest_is_the_upper_figure():
    study = [row for row in running_costs.conversations(STUDY, 0.20, 0.80) if row["version"] == "study-1"]
    estimate = running_costs.month(study, people=300, each=4)
    assert estimate["conversations"] == 1_200
    assert estimate["average"] == pytest.approx(0.00904 / 3) and estimate["dearest"] == pytest.approx(0.00512)
    assert estimate["at_average"] == pytest.approx(1_200 * 0.00904 / 3)  # 3.62
    assert estimate["at_dearest"] == pytest.approx(1_200 * 0.00512)      # 6.14


EXPECTED = """What each version cost (conversations with a participant code only)
Version  Conversations  Participants  Model calls  Tokens in  Tokens out    Cost
study-1              3             3           14     34,000       2,800  0.0090
2.0                  1             1            1      2,000         100  0.0005

The study (version study-1): 3 conversations by 3 participants cost 0.0090 in all.
  An average conversation cost 0.0030. The dearest cost 0.0051.
  Of the total, 0.0006 went on planning and checking searches of the guidance (agentic retrieval).

A month of real use (an estimate): 300 people with 4 conversations each is 1,200 conversations.
  If each cost what your average conversation cost: 3.62.
  If each cost what your dearest conversation cost: 6.14.
"""


def test_the_report_says_what_the_study_cost_and_what_a_month_might_cost():
    text = running_costs.report(STUDY, 0.20, 0.80, people=300, each=4)
    assert text.startswith(EXPECTED)
    # Every figure is an estimate at prices the team typed in, and the report says so itself.
    assert "These are the figures you gave, not any provider's price" in text
    assert "Not counted:" in text and "your assumptions" in text


def test_without_people_and_conversations_no_month_is_estimated():
    text = running_costs.report(STUDY, 0.20, 0.80)
    assert "A month of real use" not in text and "--people 300 --each 4" in text
    assert "cost 0.0090 in all" in text  # what the study cost is still there


def test_the_practice_model_costs_nothing_unless_you_ask_for_it_to_be_priced():
    practice = conversation("s6", "P04", "study-1", [(1_000, 100)], model=PRACTICE)
    text = running_costs.report(STUDY + practice, 0.20, 0.80, people=300, each=4)
    assert "4 conversations by 4 participants cost 0.0090 in all" in text
    assert "The practice model answered 1 of them" in text
    assert "An average conversation cost 0.0030" in text  # still over the three that cost something
    # A log of nothing but the practice model: there is nothing to estimate from, and it says so.
    text = running_costs.report(practice, 0.20, 0.80, people=300, each=4)
    assert "nothing to estimate a month from" in text and "A month of real use" not in text
    # With --as-if-real its tokens are priced, and the report says the counts are rough.
    text = running_costs.report(practice, 0.20, 0.80, people=300, each=4, as_if_real=True)
    assert "cost 0.0003 in all" in text and "Its counts are rough" in text and "A month of real use" in text


def test_a_conversation_is_free_only_if_the_practice_model_answered_every_call():
    mixed = conversation("s9", "P06", "study-1", [(1_000, 100), (1_000, 100)])
    mixed[1]["details"]["model"] = PRACTICE  # the first call was the practice model's, the second a real model's
    row = running_costs.conversations(mixed, 0.20, 0.80)[0]
    assert row["practice"] is False and row["cost"] == pytest.approx(2_000 / 1_000_000 * 0.20 + 200 / 1_000_000 * 0.80)


def test_a_version_that_is_not_in_the_log_is_named_with_the_ones_that_are():
    text = running_costs.report(STUDY, 0.20, 0.80, version="study-2")
    assert "No conversation in this log ran on version study-2. The versions in it: study-1, 2.0." in text
    assert "cost 0.0000" not in text and "A month" not in text
    older = conversation("s7", "P05", "", [(1_000, 100)])  # logged before the log recorded a version
    assert "(not recorded)" in running_costs.report(older, 0.20, 0.80)
    assert running_costs.report([], 0.20, 0.80).startswith("No conversation with a participant code")


def test_it_runs_from_the_command_line_on_a_real_log_and_insists_on_prices(client, log, capsys):
    session = client.post("/api/session", json={"participant_code": "P01"}).json()["session_id"]
    client.post("/api/chat", json={"session_id": session, "message": "hello"})
    version = logfile.read_events(log)[0]["details"]["version"]
    arguments = ["--db", str(log), "--input-price", "0.20", "--output-price", "0.80", "--version", version]
    assert running_costs.main(arguments) == 0
    printed = capsys.readouterr().out
    assert f"The study (version {version}): 1 conversation by 1 participant cost 0.0000 in all." in printed
    assert "The practice model answered 1 of them" in printed
    assert running_costs.main(arguments + ["--as-if-real", "--people", "50", "--each", "2"]) == 0
    assert "50 people with 2 conversations each is 100 conversations" in capsys.readouterr().out
    for wrong in (["--db", str(log)], ["--db", str(log), "--input-price", "0.20"], ["--db", str(log), "--output-price", "0.80"],
                  arguments + ["--people", "50"], arguments + ["--people", "0", "--each", "2"],
                  ["--db", str(log), "--input-price", "-1", "--output-price", "0.80"]):
        with pytest.raises(SystemExit):
            running_costs.main(wrong)


def test_the_script_only_reads_the_log(client, log):
    session = SimpleNamespace(id="s1", participant_code="P01")
    logs.record(session, "session_started", {"version": "study-1"})
    logs.record(session, "model_call", {"step": 1, "model": REAL, "prompt_tokens": 1_000, "completion_tokens": 100})
    before = Path(log).read_bytes()
    running_costs.main(["--db", str(log), "--input-price", "0.20", "--output-price", "0.80", "--people", "10", "--each", "1"])
    assert Path(log).read_bytes() == before
```

Run `pytest` from the `backend` folder. Its last line now reads `425 passed`.

For the invented study in that test, with 300 people who each have 4 conversations in a
month, the script prints this (and then two lines about the prices and what is not counted):

```text
What each version cost (conversations with a participant code only)
Version  Conversations  Participants  Model calls  Tokens in  Tokens out    Cost
study-1              3             3           14     34,000       2,800  0.0090
2.0                  1             1            1      2,000         100  0.0005

The study (version study-1): 3 conversations by 3 participants cost 0.0090 in all.
  An average conversation cost 0.0030. The dearest cost 0.0051.
  Of the total, 0.0006 went on planning and checking searches of the guidance (agentic retrieval).

A month of real use (an estimate): 300 people with 4 conversations each is 1,200 conversations.
  If each cost what your average conversation cost: 3.62.
  If each cost what your dearest conversation cost: 6.14.
```

Work the first figure out yourself before you go on: 34,000 tokens in at 0.20 for a million
is 0.0068, and 2,800 tokens out at 0.80 for a million is 0.0022 (to four places). Together, 0.0090.

Now your own study. From the top folder, with **your provider's current prices** in place of
the example figures, and your own two numbers for the month:

```text
python scripts/running_costs.py --db logs/study_combined.sqlite3 --input-price 0.20 --output-price 0.80 --people 300 --each 4
```

0.20 and 0.80 are examples that show the form of the command. They are not any provider's
price. Open your provider's price page, find the model your study used, and type the two
figures it gives for a million tokens.

**Try it without a model:** if your log holds only practice conversations, the script says
that they cost nothing and estimates no month. Add `--as-if-real` to price the practice
model's rough token counts as if a real model had answered, so that you can see the whole
report. Do not put those figures in your report.

Read the result with these four points in mind, and write a sentence about each in your report.

1. **The average, not the median.** For times you report the median, because one slow person
   should not move the figure. A bill is different: it is a total, and the few long
   conversations are part of it. So the month is estimated from the average, and the dearest
   conversation gives you an upper figure.
2. **Where the money goes.** Compare tokens in with tokens out. Nearly all of the cost is text
   you send: the instructions, the tool descriptions, the conversation so far and what the
   tools returned, sent again on every step. That is what `MAX_HISTORY` (week 6) and a shorter
   tool result reduce.
3. **What agentic retrieval added.** If your study ran with `AGENTIC_RAG=1`, the report has a
   line for what planning and checking the searches cost. Set it beside what the agentic way
   gained you in week 7. Is it still worth it?
4. **What is not in the figure.** The two numbers for the month are your assumptions: say where
   they come from (how many students your careers service sees, how often your participants
   said they would come back). A model on your own machine has no price for a token, so the
   script has nothing to multiply: what it costs is the machine and the electricity, and you
   say so in words. Nobody's time is counted either.

## Step 7. Make each change, the case first

As in week 7, and in this order for every entry in the change log:

1. write the case that shows the problem, with the participant codes or the report number in
   its criterion;
2. see it fail on what you have now;
3. make the change;
4. see it pass three times of three;
5. write the case's id and its result on the entry's **Check** line.

A change to the page that no test case can see still gets a check: what you will ask your
returning participants to do in step 9.

## Step 8. Compare version 2 with version 1

Copy `logs/cases-study-1.json` from your shared storage into the `logs` folder if this machine
does not have it. Then:

```text
python scripts/run_cases.py --repeat 3 --save logs/cases-2.0.json --compare logs/cases-study-1.json
```

After the usual output it says when the saved results were made, on which version and with
which model, and then lists what changed. With the practice model, and nothing changed but
the three guardrail cases, those lines are:

```text
  Passed every time then, and not now: none
  Did not pass every time then, and do now: none
  New since then: G1, G2, G3
```

Run it with your key and read the first of those lines before anything else. A case
that passed every time on study-1 and does not now is something version 2 has broken. Fix it,
or take the change out. The second line is evidence that the changes may have worked: three
runs cannot show more (notebook 07: a case that really passes 7 times in 10 still passes three
times in a row about one time in three, 0.343). Compare like with like: the same model, the
same way of searching, and three runs each time.

## Step 9. Check again with people who took part

Ask two or three of your participants to come back and do, on version 2, the task that went
wrong for them. Use their own code again: the log keeps the two versions apart, and
`study_measures.py --sessions` will now say that participants met more than one version, which
this time is what you intended. Without `--sessions` the script adds a person's two visits
together, so take the figures for your study from what you collated in week 8, not from a new
run. `running_costs.py` keeps the versions apart by itself: the return visits are on the line for 2.0.

Be exact about what this can show. It can show that the problem these people met is gone for
them. It cannot show that version 2 is better in general: they have used the agent before, and
there are three of them. Write "P06 and P08 completed task 3 on 2.0", not "version 2 is easier to use".

Add what happened to the **Check** line of each entry.

## Step 10. Check that it is ready, then name it

Commit everything first, because the check looks for uncommitted work:

```text
git add .
git commit -m "Version 2.0: the changes the study supports, with a change log"
```

With the back end and the page running:

```text
python scripts/demo_check.py
```

It prints one line for each of six checks and ends with READY or NOT READY. A line that begins
PROBLEM says what to do about it. Put each one right and run it again. (`--offline` leaves out
the one small call to the model.)

When it says READY:

```text
git tag v2.0
git push
git push origin v2.0
```

## Your turn

All six are due before week 10.

1. **Finish the changes** (step 7) and the comparison (step 8). Keep both saved files: the
   comparison is a table in your report.
2. **Run the re-check** (step 9) with two or three returning participants. Then write one list of
   what is still loose in version 2: a case that passes only sometimes, a problem that came back
   in the re-check, a change you took out. The week 10 lab starts from that list.
3. **Write your evaluation results** for round 1, from the output of `scripts/study_summary.py` and your
   observation notes. Counts, not percentages: "9 of 10 completed task 1", with the interval the
   script prints beside it, such as "6 to 10 in every 10". The median, not the mean, for times.
   Every claim points at its evidence, and what did not work is in there too. The results of the
   public showcase (week 11) will go beside these, in a table of their own.
4. **Write your running costs** (step 6): what the study cost, your estimate for a month with
   its two assumptions, the prices you used with the date you read them, and what the figure
   leaves out.
5. **Prepare the demonstration.** One scenario, your persona's. Run `python scripts/demo_check.py`
   on the machine and the screen you will use. Record the whole demonstration once as a video,
   in case the network or the model lets you down on the day of the public showcase (week 11).
   Decide now what you will do if
   the model does not answer: the practice model (`MODEL_PROVIDER=mock`) always does, and the
   video is there if nothing else works.
6. **Prepare the pitch.** Who it is for, the problem in their words, the agent doing one thing
   that matters, what round 1 of the study said, what you changed. A first version is enough
   this week. You rehearse it and time it before week 11.

## Before you leave

- `main` holds version 2: the held-back work is merged, `VERSION` says `2.0`, and the tests pass
  (14 new ones: `425 passed`).
- `CHANGELOG.md` has one entry for every change, each with its evidence, its requirement and
  its check, and none of them is ours.
- You know what your study cost, and you have written down the two assumptions behind your
  estimate for a month.
- You know which cases passed on study-1 and do not pass now, and what you will do about each.
- Your returning participants are booked.
- Your work is committed and pushed.

Due before the next session (from the assignment brief): version 2 with its change log; the re-check with two or three returning participants, and every test case run again; the results of round 1, your running costs, and the traceability table brought up to date; a list of what is still loose in version 2; a first version of your pitch, with a recording to fall back on.
