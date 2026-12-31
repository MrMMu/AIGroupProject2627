"""Tests for the two scripts that collate a study: study_summary and combine_logs.

The sums are checked against values worked out by hand for the invented example in
data/study-example/results.csv. Every log here is made in a temporary folder, so
nothing reads or changes your real one.
"""
import hashlib
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import config, logs

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import combine_logs  # noqa: E402
import logfile  # noqa: E402
import study_measures  # noqa: E402
import study_summary  # noqa: E402

EXAMPLE = ROOT / "data" / "study-example" / "results.csv"
TEMPLATE = ROOT / "study" / "results-template.csv"
HEADER = ",".join(study_summary.COLUMNS)
GOOD_ROW = "P01,yes,done,95,done,140,done,180,6,6,5,4,2,4,1,4,2,4,2,4,2"


def sheet(tmp_path, *rows, header=HEADER, name="results.csv"):
    """A results sheet with these rows, in a temporary folder."""
    path = tmp_path / name
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def printed_by(capsys, script, arguments):
    """Run a script's main() and return (what it returned, what it printed)."""
    returned = script.main([str(argument) for argument in arguments])
    return returned, capsys.readouterr().out


# ---------------------------------------------------------------- the Wilson interval of week 2

# (k, n, low, high): reference values for the interval the week 2 page shows. They were worked
# out apart from this code, and the page's own checks use the same list.
WILSON_REFERENCE = [
    (0, 5, 0.0, 0.43448246478317487),
    (3, 5, 0.2307242812760129, 0.8823792257673522),
    (5, 5, 0.5655175352168252, 1.0),
    (4, 6, 0.29999331513839184, 0.9032285888942195),
    (0, 7, 0.0, 0.3543304350666875),
    (7, 12, 0.31951131254954973, 0.8067396863412435),
    (11, 12, 0.646120088858883, 0.9851349055950829),
    (12, 20, 0.3865815007622531, 0.781193467627183),
    (20, 20, 0.8388748419471804, 1.0),
    (22, 37, 0.43485964730229365, 0.7365348180798572),
    (1, 50, 0.003539259271646236, 0.10495443589637815),
    (30, 50, 0.4618143774758935, 0.7239161026974344),
]


@pytest.mark.parametrize("k, n, low, high", WILSON_REFERENCE)
def test_the_wilson_interval_is_the_one_week_2_teaches(k, n, low, high):
    assert study_summary.wilson(k, n) == pytest.approx((low, high), abs=1e-12)


def test_the_wilson_interval_stays_between_0_and_1_and_contains_the_share():
    for n in range(1, 41):
        for k in range(n + 1):
            low, high = study_summary.wilson(k, n)
            assert 0 <= low <= k / n + 1e-12 and k / n - 1e-12 <= high <= 1
    assert study_summary.wilson(0, 0) == (0.0, 1.0)  # nobody asked: nothing is known


# ---------------------------------------------------------------- SUS, scored as in week 6

@pytest.mark.parametrize("answers, score", [
    ([5, 1, 5, 1, 5, 1, 5, 1, 5, 1], 100),      # the best possible
    ([1, 5, 1, 5, 1, 5, 1, 5, 1, 5], 0),        # the worst possible
    ([3, 3, 3, 3, 3, 3, 3, 3, 3, 3], 50),       # the same answer ten times always gives 50
    ([5, 5, 5, 5, 5, 5, 5, 5, 5, 5], 50),
    ([4, 2, 5, 1, 4, 2, 5, 1, 4, 3], 82.5),     # odd: 3+4+3+4+3 = 17, even: 3+4+3+4+2 = 16, 33 x 2.5
    ([5, 2, 4, 2, 4, 2, 4, 2, 5, 2], 80),       # P04 in the example: 17 + 15 = 32, x 2.5
])
def test_sus_is_scored_as_in_week_6(answers, score):
    assert study_summary.sus_score(answers) == score


def test_sus_needs_all_ten_answers():
    assert study_summary.sus_score([4, 2, 5, 1, 4, 2, 5, 1, 4, None]) is None
    assert study_summary.sus_score([4, 2, 5, 1, 4, 2, 5, 1, 4]) is None


# ---------------------------------------------------------------- the invented example

def test_the_figures_for_the_example_match_the_hand_check():
    figures = study_summary.summary(study_summary.read_sheet(EXAMPLE))
    assert (figures["participants"], figures["from_user_group"]) == (10, 7)
    tasks = figures["tasks"]
    assert [(tasks[t]["done"], tasks[t]["partly"], tasks[t]["no"]) for t in (1, 2, 3)] == [(9, 1, 0), (7, 1, 2), (6, 2, 2)]
    assert [tasks[t]["median_time"] for t in (1, 2, 3)] == [110, 155, 200]
    assert [(tasks[t]["fastest"], tasks[t]["slowest"]) for t in (1, 2, 3)] == [(88, 612), (131, 180), (180, 220)]
    assert [tasks[t]["median_ease"] for t in (1, 2, 3)] == [6, 5, 5]
    assert tasks[1]["interval"] == pytest.approx((0.5958, 0.9821), abs=0.0001)
    assert figures["sus"] == {
        "P01": 77.5, "P02": 70, "P03": 90, "P04": 80, "P05": 72.5,
        "P06": 52.5, "P07": 60, "P08": 77.5, "P09": 57.5, "P10": 87.5,
    }
    assert (figures["sus_median"], figures["sus_lowest"], figures["sus_highest"]) == (75, 52.5, 90)


def test_the_script_prints_the_hand_checked_figures_and_no_percentage(capsys):
    returned, printed = printed_by(capsys, study_summary, ["--results", EXAMPLE])
    assert returned == 0
    assert "Participants: 10. From the user group: 7. Not from the user group: 3." in printed
    lines = {line.split("  ")[0]: " ".join(line.split()) for line in printed.splitlines() if line.startswith(("Task ", "P"))}
    assert lines["Task 1"] == "Task 1 9 of 10 6 to 10 in every 10 1 0 110 s 88 to 612 s 6"
    assert lines["Task 2"] == "Task 2 7 of 10 4 to 9 in every 10 1 2 155 s 131 to 180 s 5"
    assert lines["Task 3"] == "Task 3 6 of 10 3 to 8 in every 10 2 2 200 s 180 to 220 s 5"
    assert lines["P04"] == "P04 yes partly no no 80"
    assert lines["P07"] == "P07 yes done done done 60"
    assert "SUS: median 75, range 52.5 to 90, from 10 of 10 participants." in printed
    assert "%" not in printed and "per cent" not in printed


def test_a_percentage_appears_only_from_20_participants(tmp_path, capsys):
    rows = EXAMPLE.read_text(encoding="utf-8").splitlines()[1:]
    again = [row.replace("P", "Q", 1) for row in rows]
    nineteen = sheet(tmp_path, *rows, *again[:9], name="nineteen.csv")
    twenty = sheet(tmp_path, *rows, *again, name="twenty.csv")
    _, printed = printed_by(capsys, study_summary, ["--results", nineteen])
    assert "17 of 19" in printed and "%" not in printed
    _, printed = printed_by(capsys, study_summary, ["--results", twenty])
    assert "18 of 20 (90%)" in printed and "70% to 97%" in printed  # the interval for 18 of 20
    assert "No percentage is printed" not in printed


# ---------------------------------------------------------------- a file as a spreadsheet saves it

def test_a_file_saved_by_a_spreadsheet_reads_the_same(tmp_path):
    expected = study_summary.lines_for(study_summary.read_sheet(EXAMPLE))
    lines = EXAMPLE.read_text(encoding="utf-8").splitlines()
    empty_row = "," * (len(study_summary.COLUMNS) + 2)
    # a byte order mark first, CRLF line ends, three empty columns at the right, empty rows at the end
    excel = tmp_path / "excel.csv"
    excel.write_bytes(b"\xef\xbb\xbf" + "".join(line + ",,,\r\n" for line in lines + [empty_row, empty_row]).encode("utf-8"))
    assert study_summary.lines_for(study_summary.read_sheet(excel)) == expected
    # semicolons between the cells, as some settings of Excel write them
    semicolons = tmp_path / "semicolons.csv"
    semicolons.write_text("\r\n".join(line.replace(",", ";") for line in lines), encoding="utf-8-sig")
    assert study_summary.lines_for(study_summary.read_sheet(semicolons)) == expected
    # the older "CSV" of Excel on Windows (a pound sign in a column of notes is one byte, not UTF-8)
    windows = tmp_path / "windows.csv"
    windows.write_bytes("\r\n".join([lines[0] + ",notes"] + [line + ",cost \u00a35" for line in lines[1:]]).encode("cp1252"))
    assert study_summary.lines_for(study_summary.read_sheet(windows)) == expected
    # "Unicode text": two bytes for each character, and tabs between the cells
    unicode_text = tmp_path / "unicode.txt"
    unicode_text.write_bytes("\r\n".join(line.replace(",", "\t") for line in lines).encode("utf-16"))
    assert study_summary.lines_for(study_summary.read_sheet(unicode_text)) == expected
    # capital letters and spaces around a value are not a different value
    spaced = sheet(tmp_path, GOOD_ROW.replace("yes", " Yes ").replace("done", "Done "), header=HEADER.upper(), name="spaced.csv")
    assert study_summary.read_sheet(spaced)[0]["task1"] == "done"


def test_columns_the_script_does_not_know_are_ignored_and_never_printed(tmp_path, capsys):
    path = sheet(tmp_path, GOOD_ROW + ",she said the search was confusing", header=HEADER + ",notes")
    returned, printed = printed_by(capsys, study_summary, ["--results", path])
    assert returned == 0 and "1 of 1" in printed
    assert "confusing" not in printed


# ---------------------------------------------------------------- rows it cannot use

def changed(position, value, row=GOOD_ROW):
    """The good row with one cell replaced. Position 0 is the code."""
    cells = row.split(",")
    cells[position] = value
    return ",".join(cells)


@pytest.mark.parametrize("rows, expected", [
    ([changed(0, "")], "Row 2: there is no participant code."),
    ([GOOD_ROW, changed(1, "no")], "Row 3 (P01): the code P01 is also on row 2."),
    ([changed(0, "Sam Jones")], "A participant is a code, never a name."),
    ([changed(1, "maybe")], 'Row 2 (P01): user_group is "maybe". It must be yes or no.'),
    ([changed(1, "")], 'Row 2 (P01): user_group is "". It must be yes or no.'),
    ([changed(2, "finished")], 'Row 2 (P01): task1 is "finished". It must be done, partly or no.'),
    ([changed(4, "")], 'Row 2 (P01): task2 is "". It must be done, partly or no.'),
    ([changed(2, "partly")], "Row 2 (P01): task1_seconds holds a time, and task1 is partly."),
    ([changed(6, "no")], "Row 2 (P01): task3_seconds holds a time, and task3 is no."),
    ([changed(3, "1:35")], 'Row 2 (P01): task1_seconds is "1:35". Write the time in seconds'),
    ([changed(3, "-5")], 'Row 2 (P01): task1_seconds is "-5".'),
    ([changed(8, "8")], 'Row 2 (P01): ease1 is "8". It must be a whole number from 1 to 7'),
    ([changed(9, "0")], 'Row 2 (P01): ease2 is "0". It must be a whole number from 1 to 7'),
    ([changed(11, "6")], 'Row 2 (P01): sus1 is "6". It must be a whole number from 1 to 5'),
    ([changed(20, "2.5")], 'Row 2 (P01): sus10 is "2.5". It must be a whole number from 1 to 5'),
    ([changed(14, "agree")], 'Row 2 (P01): sus4 is "agree".'),
])
def test_a_row_it_cannot_use_is_reported_and_nothing_is_worked_out(tmp_path, capsys, rows, expected):
    returned, printed = printed_by(capsys, study_summary, ["--results", sheet(tmp_path, *rows)])
    assert returned == 1
    assert expected in printed
    assert printed.startswith("The results sheet cannot be used yet. Nothing has been worked out.")
    assert "Participants:" not in printed and " of 1" not in printed and "SUS:" not in printed


def test_every_problem_is_reported_at_once_with_its_row(tmp_path, capsys):
    path = sheet(tmp_path, GOOD_ROW, "", changed(0, "P02", changed(11, "9")), changed(0, "", changed(2, "partly")))
    _, printed = printed_by(capsys, study_summary, ["--results", path])
    assert 'Row 4 (P02): sus1 is "9".' in printed  # the empty row 3 is skipped and still counted
    assert "Row 5: there is no participant code." in printed
    assert "Row 5: task1_seconds holds a time, and task1 is partly." in printed


def test_a_long_entry_in_the_wrong_cell_is_not_repeated_in_full(tmp_path, capsys):
    path = sheet(tmp_path, changed(2, "done but she needed a lot of help from the facilitator"))
    _, printed = printed_by(capsys, study_summary, ["--results", path])
    assert 'task1 is "done but she needed..."' in printed and "facilitator" not in printed


def test_a_missing_column_a_missing_file_and_an_empty_sheet_are_said_plainly(tmp_path, capsys):
    returned, printed = printed_by(capsys, study_summary, ["--results", sheet(tmp_path, GOOD_ROW, header=HEADER.replace("sus7,", "sus07,"))])
    assert returned == 1 and 'There is no column called "sus7".' in printed
    returned, printed = printed_by(capsys, study_summary, ["--results", tmp_path / "nothing.csv"])
    assert returned == 1 and "There is no results sheet at" in printed and "results-template.csv" in printed
    returned, printed = printed_by(capsys, study_summary, ["--results", tmp_path])  # a folder is not a sheet
    assert returned == 1 and "There is no results sheet at" in printed
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    returned, printed = printed_by(capsys, study_summary, ["--results", tmp_path / "empty.csv"])
    assert returned == 1 and "is empty" in printed


def test_the_blank_form_has_the_column_names_and_nobody_to_analyse(capsys):
    assert TEMPLATE.read_text(encoding="utf-8").splitlines() == [HEADER]
    returned, printed = printed_by(capsys, study_summary, ["--results", TEMPLATE])
    assert returned == 1 and "no participants yet" in printed


def test_a_question_that_was_not_answered_is_counted_as_not_answered(tmp_path, capsys):
    skipped = changed(0, "P02", changed(8, "", changed(15, "")))  # no ease1, no sus5
    untimed = changed(0, "P03", changed(3, ""))                   # task 1 done, and nobody wrote the time
    rows = study_summary.read_sheet(sheet(tmp_path, GOOD_ROW, skipped, untimed))
    figures = study_summary.summary(rows)
    assert figures["sus"] == {"P01": 77.5, "P02": None, "P03": 77.5}
    assert figures["tasks"][1]["done"] == 3 and figures["tasks"][1]["times"] == [95, 95]
    _, printed = printed_by(capsys, study_summary, ["--results", sheet(tmp_path, GOOD_ROW, skipped, untimed)])
    assert "Task 1: no time was written for 1 of the 3 who completed it, so the times are from 2." in printed
    assert "Task 1: the ease question was answered by 2 of 3." in printed
    assert "from 2 of 3 participants." in printed and "No SUS score for 1 of 3: a score needs all ten answers." in printed


# ---------------------------------------------------------------- logs made for these tests

def write_log(monkeypatch, path, conversations):
    """A log written by the back end's own logs.record. conversations is a list of
    (conversation id, participant code, [event types])."""
    monkeypatch.setattr(config, "LOG_DB", path)
    for session_id, code, kinds in conversations:
        who = SimpleNamespace(id=session_id, participant_code=code)
        for kind in kinds:
            details = {"text": "words somebody typed about their own life"} if kind == "user_message" else {"tool": "save_note"}
            logs.record(who, kind, details)
    return path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stored(path):
    """Every event in a log, without its row number."""
    connection = sqlite3.connect(path)
    try:
        return connection.execute("SELECT time, session_id, participant_code, type, details FROM events ORDER BY id").fetchall()
    finally:
        connection.close()


TURN = ["user_message", "model_call", "reply"]
SAID_YES = ["user_message", "model_call", "approval_requested", "approval_given", "tool_call", "tool_result", "model_call", "reply"]
SAID_NO = ["user_message", "model_call", "approval_requested", "approval_refused", "tool_result", "model_call", "reply"]


@pytest.fixture()
def two_machines(tmp_path, monkeypatch):
    """The logs of two study machines. P02 was used on both, and each has some of the team's own testing."""
    first = write_log(monkeypatch, tmp_path / "machine-a.sqlite3", [
        ("a1", "P01", ["session_started"] + TURN + SAID_YES),
        ("a2", "P02", ["session_started"] + SAID_NO),
        ("a3", "", ["session_started"] + TURN),
    ])
    second = write_log(monkeypatch, tmp_path / "machine-b.sqlite3", [
        ("b1", "P03", ["session_started"] + TURN + TURN + SAID_YES + SAID_NO),
        ("b2", "P02", ["session_started"] + TURN),
        ("b3", "", ["session_started"] + TURN),
        ("b4", "P11", ["session_started"] + TURN),
    ])
    return first, second


# ---------------------------------------------------------------- study_summary --db

def test_with_a_log_it_adds_messages_and_approvals_for_codes_in_both(tmp_path, capsys, two_machines):
    rows = [GOOD_ROW, changed(0, "P02"), changed(0, "P03"), changed(0, "P04")]
    returned, printed = printed_by(capsys, study_summary, ["--results", sheet(tmp_path, *rows), "--db", two_machines[1]])
    assert returned == 0
    table = {line.split()[0]: line.split()[1:] for line in printed.split("From the log")[1].splitlines()[1:] if line.startswith("P")}
    assert table == {"P02": ["1", "0", "0"], "P03": ["4", "1", "1"]}  # messages, approved, refused
    assert "In the sheet and not in the log: P01, P04." in printed
    assert "In the log and not in the sheet: P11." in printed
    assert "(none)" not in printed  # the team's own testing is left out
    assert "words somebody typed" not in printed


def test_with_a_log_that_is_missing_or_is_not_a_log_it_says_so_and_still_prints_the_table(tmp_path, capsys):
    path = sheet(tmp_path, GOOD_ROW)
    returned, printed = printed_by(capsys, study_summary, ["--results", path, "--db", tmp_path / "no_such_log.sqlite3"])
    assert returned == 0 and "1 of 1" in printed and "There is no log at" in printed
    returned, printed = printed_by(capsys, study_summary, ["--results", path, "--db", path])
    assert returned == 0 and "is not a log this script can read" in printed


def test_codes_that_differ_only_in_capitals_are_pointed_out(tmp_path, capsys, monkeypatch):
    log = write_log(monkeypatch, tmp_path / "log.sqlite3", [("s1", "p01", TURN)])
    _, printed = printed_by(capsys, study_summary, ["--results", sheet(tmp_path, GOOD_ROW), "--db", log])
    assert "In the sheet and not in the log: P01." in printed and "In the log and not in the sheet: p01." in printed
    assert "differ only in capital letters" in printed


# ---------------------------------------------------------------- combine_logs

def test_combining_keeps_every_event_and_leaves_the_inputs_as_they_were(tmp_path, capsys, two_machines):
    first, second = two_machines
    before = (sha(first), sha(second))
    out = tmp_path / "logs" / "study_combined.sqlite3"  # the folder is made if it is not there
    returned, printed = printed_by(capsys, combine_logs, [first, second, "--out", out])
    assert returned == 0
    assert (sha(first), sha(second)) == before  # byte for byte
    assert stored(out) == stored(first) + stored(second)  # every event, with its conversation id, in order
    assert len(stored(first)) == 24 and len(stored(second)) == 34
    lines = printed.splitlines()
    assert lines[0].startswith(str(first)) and "3 conversations" in lines[0] and "24 events" in lines[0]
    assert lines[1].startswith(str(second)) and "4 conversations" in lines[1] and "34 events" in lines[1]
    assert f"Wrote 7 conversations and 58 events to {out}" in printed
    assert "words somebody typed" not in printed  # counts and codes only


def test_the_other_scripts_read_the_combined_file(tmp_path, two_machines):
    out = tmp_path / "combined.sqlite3"
    combine_logs.combine(list(two_machines), out)
    people = {person["participant_code"]: person for person in study_measures.per_participant(logfile.read_events(out))}
    assert {code: (person["conversations"], person["messages"], person["yes"], person["no"]) for code, person in people.items()} == {
        "P01": (1, 2, 1, 0), "P02": (2, 2, 0, 1), "P03": (1, 4, 1, 1), "P11": (1, 1, 0, 0), "": (2, 2, 0, 0),
    }


def test_a_code_in_more_than_one_file_is_reported(tmp_path, capsys, two_machines):
    first, second = two_machines
    returned, printed = printed_by(capsys, combine_logs, [first, second, "--out", tmp_path / "combined.sqlite3"])
    notes = [line for line in printed.splitlines() if line.startswith("NOTE")]
    assert returned == 0 and len(notes) == 1  # P02 only: no code at all is not a shared code
    assert "the code P02 is in more than one file" in notes[0] and str(first) in notes[0] and str(second) in notes[0]
    done = combine_logs.combine([first], tmp_path / "one.sqlite3")
    assert done["shared_codes"] == {}


def test_it_refuses_to_write_over_a_file_that_is_there(tmp_path, capsys, two_machines):
    out = tmp_path / "combined.sqlite3"
    out.write_bytes(b"last week's work")
    before = (sha(two_machines[0]), sha(two_machines[1]))
    returned, printed = printed_by(capsys, combine_logs, [*two_machines, "--out", out])
    assert returned == 1 and "is already there" in printed and "never writes over a file" in printed
    assert out.read_bytes() == b"last week's work"
    assert (sha(two_machines[0]), sha(two_machines[1])) == before


@pytest.mark.parametrize("kind", ["words", "csv", "other database", "empty", "missing"])
def test_it_refuses_a_file_that_is_not_a_log_and_writes_nothing(tmp_path, capsys, two_machines, kind):
    wrong = tmp_path / "wrong.sqlite3"
    if kind == "words":
        wrong.write_text("these are my notes from Tuesday, not a log\n" * 200, encoding="utf-8")
    elif kind == "csv":
        wrong.write_text("id,time_utc,session_id,participant_code,type,details\n1,2027-02-01,s1,P01,reply,{}\n", encoding="utf-8")
    elif kind == "other database":
        connection = sqlite3.connect(wrong)
        connection.execute("CREATE TABLE shopping (item TEXT)")
        connection.commit()
        connection.close()
    elif kind == "empty":
        wrong.write_bytes(b"")
    before = wrong.read_bytes() if wrong.exists() else None
    out = tmp_path / "combined.sqlite3"
    returned, printed = printed_by(capsys, combine_logs, [two_machines[0], wrong, "--out", out])
    assert returned == 1 and not out.exists()
    assert ("There is no file at" if kind == "missing" else "is not a log from the agent") in printed
    assert "Traceback" not in printed and "Error" not in printed
    assert (wrong.read_bytes() if wrong.exists() else None) == before  # not created, not changed
    assert not list(tmp_path.glob("wrong.sqlite3-*"))  # and nothing left beside it


def test_it_refuses_the_same_conversation_twice(tmp_path, capsys, two_machines):
    first, second = two_machines
    copy = tmp_path / "copy-of-a.sqlite3"
    copy.write_bytes(first.read_bytes())
    out = tmp_path / "combined.sqlite3"
    returned, printed = printed_by(capsys, combine_logs, [first, second, copy, "--out", out])
    assert returned == 1 and not out.exists()
    assert "The conversation a1 is in" in printed and "counted twice" in printed
    returned, printed = printed_by(capsys, combine_logs, [first, first, "--out", out])
    assert returned == 1 and not out.exists() and "is named twice" in printed


def test_the_inputs_are_opened_for_reading_only(tmp_path, monkeypatch, two_machines):
    first, second = two_machines
    out = tmp_path / "combined.sqlite3"
    opened = []
    real_connect = sqlite3.connect

    def watched(database, *arguments, **options):
        opened.append((str(database), options.get("uri", False)))
        return real_connect(database, *arguments, **options)

    monkeypatch.setattr(combine_logs.sqlite3, "connect", watched)
    first.chmod(0o444)  # a file that may not be written to can still be combined
    try:
        done = combine_logs.combine([first, second], out)
    finally:
        first.chmod(0o644)
    assert done["events"] == 58
    # each input is opened once, as a read-only address; only the new file is opened for writing
    assert opened == [
        (first.resolve().as_uri() + "?mode=ro", True),
        (second.resolve().as_uri() + "?mode=ro", True),
        (str(out), False),
    ]
    connection = real_connect(opened[0][0], uri=True)  # and a file opened that way cannot be changed
    with pytest.raises(sqlite3.OperationalError):
        connection.execute("DELETE FROM events")
    connection.close()
    assert not list(tmp_path.glob("machine-*.sqlite3-*"))  # no journal file was left beside an input


def test_an_empty_log_is_a_log(tmp_path, monkeypatch, capsys, two_machines):
    unused = tmp_path / "unused.sqlite3"
    monkeypatch.setattr(config, "LOG_DB", unused)
    logs._connect().close()  # the back end was started on this machine and nobody used it
    returned, printed = printed_by(capsys, combine_logs, [two_machines[0], unused, "--out", tmp_path / "combined.sqlite3"])
    assert returned == 0 and "0 conversations" in printed and "Wrote 3 conversations and 24 events" in printed
