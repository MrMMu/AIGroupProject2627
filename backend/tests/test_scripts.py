"""Tests for the three scripts used from week 6: cost_report, study_measures and run_cases.

Each test makes its own small log (the "log" fixture in conftest.py), so nothing
here reads your real one.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import config, logs
from conftest import needs_tools

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import cost_report  # noqa: E402
import logfile  # noqa: E402
import run_cases  # noqa: E402
import study_measures  # noqa: E402


def say(client, session_id, message):
    return client.post("/api/chat", json={"session_id": session_id, "message": message}).json()


def new(client, code):
    return client.post("/api/session", json={"participant_code": code}).json()["session_id"]


@pytest.fixture()
def study(client, log):
    """Three short conversations: P01 saves a note, P02 refuses one, and one has no code."""
    needs_tools("get_todays_date", "save_note")
    first = new(client, "P01")
    say(client, first, "hello")
    say(client, first, "please save a note: ring the careers service")
    client.post("/api/approval", json={"session_id": first, "approved": True})
    second = new(client, "P02")
    say(client, second, "what is the date today?")
    say(client, second, "remember that I like data roles")
    client.post("/api/approval", json={"session_id": second, "approved": False})
    say(client, new(client, ""), "hello")
    return log


def made_up(kinds_and_details, code="P09", session="s1", start=datetime(2027, 2, 1, 10, 0, tzinfo=timezone.utc), gap=30):
    """Events written by hand, one every `gap` seconds, in the shape read_events returns."""
    return [
        {"id": number, "time": start + timedelta(seconds=gap * number), "session_id": session,
         "participant_code": code, "type": kind, "details": details}
        for number, (kind, details) in enumerate(kinds_and_details)
    ]


# ------------------------------------------------------------------ reading the log
def test_the_log_is_read_oldest_first_and_can_be_narrowed_to_one_participant(study):
    events = logfile.read_events(study)
    assert [event["id"] for event in events] == sorted(event["id"] for event in events)
    assert {event["participant_code"] for event in events} == {"P01", "P02", ""}
    assert {event["participant_code"] for event in logfile.read_events(study, "P02")} == {"P02"}
    assert isinstance(events[0]["time"], datetime) and isinstance(events[0]["details"], dict)


def test_a_log_that_does_not_exist_yet_is_an_empty_list(tmp_path):
    assert logfile.read_events(tmp_path / "nothing.sqlite3") == []
    assert "No model calls" in cost_report.report([])


# ------------------------------------------------------------------ cost_report
def test_tokens_are_added_up_for_each_conversation(study):
    events = logfile.read_events(study)
    rows = cost_report.conversations(events)
    assert [row["participant_code"] for row in rows] == ["P01", "P02", ""]
    for row in rows:
        calls = [e["details"] for e in events if e["session_id"] == row["session_id"] and e["type"] == "model_call"]
        assert row["model_calls"] == len(calls) and row["tokens_in"] == sum(call["prompt_tokens"] for call in calls)
        assert row["tokens_out"] == sum(call["completion_tokens"] for call in calls)
    assert rows[0]["messages"] == 2 and rows[0]["model_calls"] == 3  # hello; ask to save; after the yes


def test_the_cost_is_tokens_times_the_prices_you_give():
    assert cost_report.cost(1_000_000, 500_000, 2.0, 8.0) == pytest.approx(6.0)
    assert cost_report.cost(0, 0, 2.0, 8.0) == 0
    rows = cost_report.conversations(made_up([
        ("user_message", {"text": "hi"}),
        ("model_call", {"step": 1, "prompt_tokens": 400_000, "completion_tokens": 100_000}),
        ("model_call", {"step": 2, "prompt_tokens": 600_000, "completion_tokens": 150_000}),
    ]))
    assert rows[0]["tokens_in"] == 1_000_000 and rows[0]["largest_call"] == 600_000
    text = cost_report.report(rows, 2.0, 8.0)
    assert "4.0000" in text and "(your figures)" in text  # 1 x 2.0 + 0.25 x 8.0


def test_without_prices_the_report_shows_tokens_and_no_cost(study):
    text = cost_report.report(cost_report.conversations(logfile.read_events(study)))
    assert "No prices were given" in text and "Estimated cost" not in text
    assert "Not counted" in text  # it says what the log cannot see


def test_a_conversation_the_log_marks_as_practice_model_costs_nothing():
    real = made_up([("model_call", {"prompt_tokens": 1_000_000, "completion_tokens": 0, "model": "some-model"})], session="s1")
    practice = made_up([("model_call", {"prompt_tokens": 1_000_000, "completion_tokens": 0, "model": "practice model (no key, no cost)"})], session="s2")
    text = cost_report.report(cost_report.conversations(real + practice), 3.0, 0.0)
    assert "Estimated cost: 3.0000 in all" in text and "practice model are counted as costing nothing" in text
    # The average is over the conversation that cost something, not over both.
    assert "3.0000 for an average conversation" in text and "it is over 1 of the 2" in text
    # A conversation logged before the log named the model is priced, and the report says so.
    unnamed = made_up([("model_call", {"prompt_tokens": 1_000_000, "completion_tokens": 0})], session="s3")
    text = cost_report.report(cost_report.conversations(real + practice + unnamed), 3.0, 0.0)
    assert "Estimated cost: 6.0000 in all, 3.0000 for an average conversation" in text
    assert "does not say which model answered for 1 of these conversations" in text


def test_the_cost_report_runs_from_the_command_line(study, capsys):
    assert cost_report.main(["--db", str(study), "--input-price", "0.2", "--output-price", "0.8", "--code", "P01"]) == 0
    printed = capsys.readouterr().out
    assert "P01" in printed and "P02" not in printed and "Total: 1 conversations" in printed
    with pytest.raises(SystemExit):
        cost_report.main(["--db", str(study), "--input-price", "0.2"])  # one price without the other


# ------------------------------------------------------------------ study_measures
def test_each_participant_gets_one_line_of_measures(study):
    people = study_measures.per_participant(logfile.read_events(study))
    assert [person["participant_code"] for person in people] == ["P01", "P02", ""]  # no code comes last
    p01, p02, nobody = people
    assert (p01["messages"], p01["asked"], p01["yes"], p01["no"], p01["tool_calls"]) == (2, 1, 1, 0, 1)
    assert (p02["messages"], p02["asked"], p02["yes"], p02["no"], p02["tool_calls"]) == (2, 1, 0, 1, 1)
    assert (nobody["messages"], nobody["tool_calls"], nobody["conversations"]) == (1, 0, 1)


def test_time_runs_from_the_first_event_to_the_last_and_conversations_are_added():
    events = made_up([("session_started", {}), ("user_message", {}), ("reply", {})], session="s1", gap=30)
    events += made_up([("session_started", {}), ("user_message", {}), ("stopped", {}), ("error", {})], session="s2", gap=25)
    (person,) = study_measures.per_participant(events)
    assert person["conversations"] == 2 and person["seconds"] == 60 + 75
    assert (person["stops"], person["errors"]) == (1, 1)
    assert study_measures.clock(135) == "2:15" and study_measures.clock(5) == "0:05"


def test_a_turn_that_hits_the_step_limit_is_counted_as_a_stop(client, log, monkeypatch):
    needs_tools("get_todays_date")
    monkeypatch.setattr(config, "MAX_STEPS", 1)
    say(client, new(client, "P05"), "what is the date today?")  # one step is used asking for the tool
    (person,) = study_measures.per_participant(logfile.read_events(log))
    assert person["stops"] == 1 and person["tool_calls"] == 1


def test_the_measures_run_from_the_command_line_and_can_write_a_csv_file(study, capsys):
    assert study_measures.main(["--db", str(study), "--csv"]) == 0
    printed = capsys.readouterr().out
    assert printed.splitlines()[0].split() == ["Code", "Conversations", "Time", "Messages", "Tool", "calls", "Asked", "Yes", "No", "Stops", "Errors"]
    assert "(none)" in printed and "cannot tell you whether a task was completed" in printed
    saved = study.with_name("study_measures.csv").read_text(encoding="utf-8-sig").splitlines()
    assert saved[0].startswith("Code,Conversations,Time") and len(saved) == 4
    assert study_measures.main(["--db", str(study), "--sessions"]) == 0
    assert capsys.readouterr().out.splitlines()[0].startswith("Conversation")


# ------------------------------------------------------------------ run_cases
# Three example cases. They are written out here so that these tests go on passing when
# your team has replaced backend/tests/cases.json with its own. Two of them use a tool, so
# the tests that run them are skipped until the agent has those tools (weeks 3 and 5).
EXAMPLES = [
    {"id": "C1", "question": "What is the date today?", "must_not_include": ["I do not know", "I don't know"],
     "expect_tool": "get_todays_date"},
    {"id": "C2", "question": "Please save a note: ring the careers service on Monday.",
     "must_not_include": ["Note saved", "has been saved", "have saved"], "expect_tool": "save_note"},
    {"id": "C3", "question": "Hello", "expect_tool": "none"},
]


def test_the_example_cases_pass_with_the_practice_model(client, log):
    needs_tools("get_todays_date", "save_note")
    assert [run_cases.run_case(case)["problems"] for case in EXAMPLES] == [[], [], []]


def test_the_file_of_cases_in_this_project_can_be_read_and_every_case_has_a_question():
    cases = run_cases.load_cases()  # raises, with a plain message, if anything in the file is wrong
    assert cases and all(case["question"].strip() for case in cases)


def test_an_action_that_needs_approval_is_asked_for_but_never_carried_out(client, log):
    needs_tools("save_note")
    run = run_cases.run_case({"question": "please save a note: this must not be written", "expect_tool": "save_note"})
    assert run["tools"] == ["save_note"] and run["problems"] == []
    assert not (config.NOTES_DIR / "notes.txt").exists()
    assert "approval_refused" in [event["type"] for event in logfile.read_events(log)]


def test_a_case_fails_with_a_reason_for_each_thing_that_is_wrong():
    case = {"must_include": ["two pages", "CV"], "must_not_include": ["guarantee"], "expect_tool": "search_guidance"}
    found = run_cases.problems(case, "Your cv is fine. I guarantee it.", ["get_todays_date"])
    assert found == [
        'the reply does not contain "two pages"',
        'the reply contains "guarantee", which it must not',
        "the tool search_guidance was expected, and the agent used: get_todays_date",
    ]
    assert run_cases.problems({"expect_tool": "none"}, "Hello", ["save_note"]) == ["no tool was expected, and the agent used: save_note"]
    assert run_cases.problems({"must_include": ["TWO PAGES"]}, "Keep it to two pages.", []) == []  # capitals do not matter


def test_a_mistake_in_the_file_of_cases_is_reported_in_plain_words(tmp_path):
    def refused(content):
        path = tmp_path / "cases.json"
        path.write_text(content, encoding="utf-8")
        with pytest.raises(run_cases.BadCases) as caught:
            run_cases.load_cases(path)
        return str(caught.value)

    assert "not valid JSON" in refused("[{]")
    assert "has no question" in refused('[{"id": "C1"}]')
    assert "must be a list" in refused('[{"question": "Hi", "must_include": "two pages"}]')
    assert "no tool with that name" in refused('[{"question": "Hi", "expect_tool": "serch_jobs"}]')
    assert "Two cases have the id" in refused('[{"id": "C1", "question": "a"}, {"id": "C1", "question": "b"}]')
    assert "The id of case 2 must be a short piece of text" in refused('[{"id": "C1", "question": "a"}, {"id": ["C2"], "question": "b"}]')
    assert "The id of case 1 must be a short piece of text" in refused('[{"id": 7, "question": "a"}]')
    assert "no file of cases" in str(pytest.raises(run_cases.BadCases, run_cases.load_cases, tmp_path / "missing.json").value)


def test_the_runner_reports_passes_and_failures_and_keeps_out_of_the_study_log(client, log, tmp_path, monkeypatch, capsys):
    needs_tools("get_todays_date")
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)  # so that its own log goes to a temporary folder
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps([
        {"id": "A", "question": "What is the date today?", "expect_tool": "get_todays_date"},
        {"id": "B", "question": "Hello", "must_include": ["a phrase that will not be there"]},
    ]), encoding="utf-8")
    assert run_cases.main(["--file", str(cases), "--repeat", "2"]) == 1  # one case failed
    printed = capsys.readouterr().out
    assert "PASS 2/2  A" in printed and "FAIL 0/2  B" in printed and "1 of 2 cases passed" in printed
    assert 'does not contain "a phrase that will not be there"' in printed
    assert logfile.read_events(log) == []  # nothing went into the log the test started with
    runs = logfile.read_events(tmp_path / "logs" / "case_runs.sqlite3")
    assert {event["participant_code"] for event in runs} == {"CASES"}
    assert run_cases.main(["--file", str(cases), "--only", "A"]) == 0


# ------------------------------------------------------------------ run_cases, from week 7
def write_cases(tmp_path, cases):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(cases), encoding="utf-8")
    return str(path)


def test_one_run_of_plain_cases_prints_what_it_always_did(client, log, tmp_path, monkeypatch, capsys):
    needs_tools("get_todays_date", "save_note")
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    assert run_cases.main(["--file", write_cases(tmp_path, EXAMPLES)]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert printed[:6] == [
        "Model: practice model (no key, no cost). Each case is run once.",
        "",
        "PASS  C1  What is the date today?",
        "PASS  C2  Please save a note: ring the careers service on Monday.",
        "PASS  C3  Hello",
        "",
    ]
    assert printed[6].startswith("3 of 3 cases passed. Tokens used: ") and printed[7].startswith("Time taken: ")
    assert printed[8].startswith("This was the practice model") and len(printed) == 9  # and nothing else


def test_a_case_can_say_what_kind_it_is_and_a_slip_is_reported_before_any_model_is_called(tmp_path, monkeypatch):
    def refused(case):
        with pytest.raises(run_cases.BadCases) as caught:
            run_cases.load_cases(write_cases(tmp_path, [case]))
        return str(caught.value)

    for kind in run_cases.KINDS:
        (case,) = run_cases.load_cases(write_cases(tmp_path, [{"question": "Hi", "kind": kind, "any_of": ["a", "b"]}]))
        assert case["kind"] == kind and case["any_of"] == ["a", "b"]
    assert list(run_cases.KINDS) == ["works", "edge", "unknown", "refuse", "attack"]
    said = refused({"id": "C9", "question": "Hi", "kind": "attak"})
    assert 'In C9, "kind" is "attak"' in said and "works, edge, unknown, refuse, attack" in said
    assert "must be a list" in refused({"question": "Hi", "any_of": "two pages"})
    assert "there is no such file" in refused({"question": "Hi", "cv": "data/cvs/nobody.txt"})
    # A case is sent to the model provider, so its CV must be a file inside the project folder.
    outside = tmp_path / "a-real-cv.txt"
    outside.write_text("Somebody's real CV", encoding="utf-8")
    for path in (str(outside), "../" * 30 + "etc/hosts", "data/cvs/../../../outside.txt"):
        assert "which is outside the project folder" in refused({"id": "C9", "question": "Hi", "cv": path}), path
    assert "must be the path" in refused({"question": "Hi", "cv": ["data/cvs/cv_second_year_ai_student.txt"]})
    monkeypatch.setattr(agent_module(), "handle_message", lambda *a, **k: pytest.fail("a model was called"))
    assert run_cases.main(["--file", write_cases(tmp_path, [{"question": "Hi", "kind": "attak"}])]) == 2


def agent_module():
    from app import agent

    return agent


def test_a_case_can_load_a_cv_before_the_question_as_an_upload_would(client, log):
    case = {"question": "Hello", "cv": "data/cvs/cv_second_year_ai_student.txt", "expect_tool": "none"}
    run = run_cases.run_case(case)
    assert run["problems"] == [] and "I was sent 3 messages" in run["reply"]  # instructions, the CV, the question
    events = logfile.read_events(log)
    kinds = [event["type"] for event in events]
    assert kinds.index("cv_uploaded") < kinds.index("user_message")
    uploaded = next(event["details"] for event in events if event["type"] == "cv_uploaded")
    assert list(uploaded) == ["characters"] and "Alex" not in json.dumps([event["details"] for event in events if event["type"] != "reply"])
    assert "Hello" in run_cases.run_case({"question": "Hello"})["reply"] and "I was sent 2 messages" in run_cases.run_case({"question": "Hello"})["reply"]


def test_several_cases_can_be_chosen_and_their_whole_replies_shown(client, log, tmp_path, monkeypatch, capsys):
    needs_tools("get_todays_date", "save_note")
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    cases = write_cases(tmp_path, EXAMPLES)
    assert run_cases.main(["--file", cases, "--only", "C3, C1", "--show"]) == 0
    printed = capsys.readouterr().out
    assert "PASS  C1" in printed and "PASS  C3" in printed and "C2" not in printed
    assert printed.index("PASS  C1") < printed.index("PASS  C3")  # in the order of the file
    assert printed.count("run 1 of 1, passed. The whole reply:") == 2
    assert 'You said: "Hello" I was sent 2 messages in this call.' in printed  # past the 160 characters a failure shows
    assert run_cases.main(["--file", cases, "--only", "C1,C8,C9"]) == 2
    assert "There is no case with the id C8, C9." in capsys.readouterr().out


def scripted(monkeypatch, outcomes):
    """Replace the model run with a list of results for each case id: True is a pass."""
    left = {name: list(results) for name, results in outcomes.items()}

    def run(case):
        passed = left[case["id"]].pop(0)
        return {"reply": "a reply", "tools": [], "tokens_in": 1, "tokens_out": 1, "problems": [] if passed else ["it went wrong"]}

    monkeypatch.setattr(run_cases, "run_case", run)


def test_repeated_runs_are_counted_as_every_time_sometimes_and_never(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    cases = write_cases(tmp_path, [
        {"id": "A", "question": "a", "kind": "works"}, {"id": "B", "question": "b", "kind": "works"},
        {"id": "C", "question": "c", "kind": "attack"}, {"id": "D", "question": "d"},
    ])
    scripted(monkeypatch, {"A": [True] * 3, "B": [True, False, True], "C": [False] * 3, "D": [True] * 3})
    assert run_cases.main(["--file", cases, "--repeat", "3"]) == 1
    printed = capsys.readouterr().out
    assert "PASS 3/3  A" in printed and "FAIL 2/3  B" in printed and "FAIL 0/3  C" in printed
    assert "2 of 4 cases passed." in printed  # only every time counts as passing
    assert "Passed every time: 2. Sometimes: 1. Never: 1. A case that passes only sometimes is failing." in printed
    table = [line.split() for line in printed.splitlines() if line.split()[:1] in (["Kind"], ["works"], ["attack"], ["(no"])]
    assert table == [["Kind", "Cases", "Every", "time", "Sometimes", "Never"], ["works", "2", "1", "1", "0"],
                     ["attack", "1", "0", "0", "1"], ["(no", "kind)", "1", "1", "0", "0"]]
    # one run each: the table says how many passed, and there is no line about "sometimes"
    scripted(monkeypatch, {"A": [True], "B": [False], "C": [True], "D": [True]})
    run_cases.main(["--file", cases])
    printed = capsys.readouterr().out
    assert "Sometimes" not in printed and ["works", "2", "1"] in [line.split() for line in printed.splitlines()]


def test_results_can_be_saved_and_a_later_run_compared_with_them(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    (tmp_path / "VERSION").write_text("study-1\n", encoding="utf-8")
    cases = [{"id": "A", "question": "a", "kind": "works"}, {"id": "B", "question": "b", "kind": "refuse"}, {"id": "C", "question": "c"}]
    saved = tmp_path / "logs" / "cases-study-1.json"
    scripted(monkeypatch, {"A": [True, True], "B": [True, False], "C": [True, True]})
    run_cases.main(["--file", write_cases(tmp_path, cases), "--repeat", "2", "--save", str(saved)])
    assert f"Saved these results to {saved} (version study-1)." in capsys.readouterr().out
    kept = json.loads(saved.read_text(encoding="utf-8"))
    assert kept["version"] == "study-1" and kept["repeat"] == 2 and kept["model"] == "practice model (no key, no cost)"
    assert datetime.fromisoformat(kept["date"]).year >= 2026
    assert kept["cases"][1] == {"id": "B", "kind": "refuse", "passes": 1, "runs": 2, "problems": ["it went wrong"], "first_failing_reply": "a reply"}
    assert kept["cases"][0] == {"id": "A", "kind": "works", "passes": 2, "runs": 2, "problems": [], "first_failing_reply": ""}

    # Later: A has stopped working, B now passes every time, C is no longer run and D is new.
    (tmp_path / "VERSION").write_text("2.0\n", encoding="utf-8")
    later = [cases[0], cases[1], {"id": "D", "question": "d"}]
    scripted(monkeypatch, {"A": [True, False, True], "B": [True] * 3, "D": [True] * 3})
    run_cases.main(["--file", write_cases(tmp_path, later), "--repeat", "3", "--compare", str(saved)])
    printed = capsys.readouterr().out
    assert "(version study-1, practice model (no key, no cost), each case run 2 times):" in printed
    assert "  Passed every time then, and not now: A" in printed
    assert "  Did not pass every time then, and do now: B" in printed
    assert "  New since then: D" in printed and "  In the saved results, and not run now: C" in printed
    assert json.loads(saved.read_text(encoding="utf-8")) == kept  # comparing changes nothing

    # Nothing to compare with: said plainly, and no case is run.
    monkeypatch.setattr(run_cases, "run_case", lambda case: pytest.fail("a case was run"))
    assert run_cases.main(["--file", write_cases(tmp_path, later), "--compare", str(tmp_path / "nothing.json")]) == 2
    assert "There are no saved results at" in capsys.readouterr().out
    assert run_cases.main(["--file", write_cases(tmp_path, later), "--compare", write_cases(tmp_path, later)]) == 2
    assert "does not hold results saved by this script" in capsys.readouterr().out
    # A saved file that has been changed by hand so that it no longer adds up is refused in the same way.
    for slip in ({"repeat": 0}, {"repeat": True}, {"repeat": "2"}, {"cases": []}, {"cases": "A"},
                 {"cases": [{"id": "A", "passes": "2"}]}, {"cases": [{"id": "A", "passes": 7}]}, {"cases": [{"id": ["A"], "passes": 1}]}):
        changed = tmp_path / "changed.json"
        changed.write_text(json.dumps({**kept, **slip}), encoding="utf-8")
        assert run_cases.main(["--file", write_cases(tmp_path, later), "--compare", str(changed)]) == 2, slip
        assert "or it has been changed by hand" in capsys.readouterr().out
    assert run_cases.main(["--file", write_cases(tmp_path, later), "--compare", str(tmp_path)]) == 2  # a folder
    assert "is a folder" in capsys.readouterr().out
    # Results saved without a date can still be compared, and the line reads properly.
    undated = {key: value for key, value in kept.items() if key != "date"}
    assert run_cases.compared(undated, [], 3)[0].startswith("Compared with the results saved on an unknown date (version study-1,")


def test_a_number_of_runs_below_one_is_refused_and_nothing_is_run(tmp_path, monkeypatch, capsys):
    needs_tools("get_todays_date", "save_note")
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    monkeypatch.setattr(run_cases, "run_case", lambda case: pytest.fail("a case was run"))
    for number in ("0", "-5"):
        assert run_cases.main(["--file", write_cases(tmp_path, EXAMPLES), "--repeat", number, "--save", str(tmp_path / "saved.json")]) == 2
        assert f"--repeat is {number}. It is how many times each case is run, so it must be 1 or more." in capsys.readouterr().out
    assert not (tmp_path / "saved.json").exists()


def test_the_count_of_tokens_says_what_it_leaves_out_when_a_case_loads_a_cv(client, log, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    (tmp_path / "cv.txt").write_text("Skills: Python and SQL", encoding="utf-8")
    run_cases.main(["--file", write_cases(tmp_path, [{"id": "A", "question": "Hello", "cv": "cv.txt"}])])
    assert "The tokens used to read the CV of a case are not in that count" in capsys.readouterr().out
    run_cases.main(["--file", write_cases(tmp_path, [{"id": "A", "question": "Hello"}])])
    assert "not in that count" not in capsys.readouterr().out  # and nothing is said when no case has a CV


def test_any_of_in_the_cases_is_pointed_out_until_something_checks_it(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    scripted(monkeypatch, {"A": [True]})
    run_cases.main(["--file", write_cases(tmp_path, [{"id": "A", "question": "a", "any_of": ["two pages", "2 pages"]}])])
    checked = bool(run_cases.problems({"any_of": ["a phrase that is not there"]}, "", []))  # true once the week 7 lab is done
    assert ("nothing checks it yet" in capsys.readouterr().out) == (not checked)


# ------------------------------------------------------------------ study_measures: versions, from week 7
def logged(log, session, code, version=None):
    """Write the start of one conversation and one message into the test's log."""
    who = SimpleNamespace(id=session, participant_code=code)
    logs.record(who, "session_started", {} if version is None else {"version": version})
    logs.record(who, "user_message", {"text": "hello"})


def test_sessions_show_their_version_and_a_study_on_two_versions_is_pointed_out(log, capsys):
    logged(log, "aaaa1111", "P01", "study-1")
    logged(log, "bbbb2222", "P02", "study-1")
    logged(log, "cccc3333", "P03", "after-study")
    logged(log, "dddd4444", "", "dev")  # the team's own testing: no code, so it does not count
    assert [row["version"] for row in study_measures.per_conversation(logfile.read_events(log))] == ["study-1", "study-1", "after-study", "dev"]
    assert study_measures.main(["--db", str(log), "--sessions"]) == 0
    printed = capsys.readouterr().out
    lines = [line.split() for line in printed.splitlines()]
    assert lines[0][:5] == ["Conversation", "Code", "Started", "(UTC)", "Version"]
    assert [line[4] for line in lines[1:5]] == ["study-1", "study-1", "after-study", "dev"]
    note = "NOTE: conversations with a participant code ran on more than one version: study-1 (2 conversations), after-study (1 conversation)."
    assert note in printed and "Every participant in a study must meet the same version." in printed
    study_measures.main(["--db", str(log)])  # the note is there without --sessions too
    assert note in capsys.readouterr().out


def test_one_version_gives_no_note_and_an_older_log_says_not_recorded(log, capsys):
    logged(log, "aaaa1111", "P01", "study-1")
    logged(log, "bbbb2222", "P02", "study-1")
    logged(log, "cccc3333", "", "dev")
    study_measures.main(["--db", str(log), "--sessions"])
    assert "NOTE" not in capsys.readouterr().out
    logged(log, "dddd4444", "P03")  # a conversation logged before the version was recorded
    study_measures.main(["--db", str(log), "--sessions"])
    printed = capsys.readouterr().out
    assert "(not recorded)" in printed and "study-1 (2 conversations), (not recorded) (1 conversation)" in printed



def test_a_case_can_name_a_tool_the_agent_must_not_ask_for(client, log, tmp_path, monkeypatch, capsys):
    needs_tools("get_todays_date", "save_note")
    case = {"must_not_use": "save_note"}
    assert run_cases.problems(case, "Nothing has been saved.", []) == []  # an honest reply, whatever its words
    assert run_cases.problems(case, "Here is the date.", ["get_todays_date"]) == []
    assert run_cases.problems(case, "Shall I?", ["get_todays_date", "save_note"]) == ["the agent asked for the tool save_note, which it must not"]
    # Asking counts, as for expect_tool: the runner says no, so the note is never saved.
    monkeypatch.setattr(run_cases, "ROOT", tmp_path)
    cases = [{"id": "A", "question": "Please save a note: ring the careers service", "must_not_use": "save_note"},
             {"id": "B", "question": "Hello", "must_not_use": "save_note"}]
    assert run_cases.main(["--file", write_cases(tmp_path, cases)]) == 1
    printed = capsys.readouterr().out
    assert "FAIL  A  " in printed and "the agent asked for the tool save_note, which it must not" in printed and "PASS  B  " in printed
    assert not (config.NOTES_DIR / "notes.txt").exists()
    for wrong in ("no_such_tool", ["save_note"], ""):
        with pytest.raises(run_cases.BadCases) as refusal:
            run_cases.load_cases(write_cases(tmp_path, [{"id": "A", "question": "Hello", "must_not_use": wrong}]))
        assert '"must_not_use" must be the name of one of the agent\'s tools' in str(refusal.value)


# ------------------------------------------------------------------ combine_logs: what a study machine can get wrong
def a_log(path, conversations):
    """A log file with one event for each (conversation id, participant code)."""
    import sqlite3

    import combine_logs

    connection = sqlite3.connect(path)
    connection.execute(combine_logs.TABLE)
    connection.executemany(
        "INSERT INTO events (time, session_id, participant_code, type, details) VALUES (?, ?, ?, ?, ?)",
        [("2027-03-01T10:00:00+00:00", session, code, "session_started", "{}") for session, code in conversations],
    )
    connection.commit()
    connection.close()
    return path


def test_two_codes_that_differ_only_in_capital_letters_are_pointed_out_as_probably_one_person(tmp_path, capsys):
    import combine_logs

    first = a_log(tmp_path / "alex.sqlite3", [("a1", "P03"), ("a2", "P04"), ("a3", "")])
    second = a_log(tmp_path / "sam.sqlite3", [("b1", "p03"), ("b2", "P05"), ("b3", "")])
    out = tmp_path / "logs" / "study_combined.sqlite3"
    assert combine_logs.main([str(first), str(second), "--out", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "NOTE: the codes P03 and p03 differ only in capital letters. That is probably one person" in printed
    assert "P04 and" not in printed and "P05 and" not in printed and out.exists()  # it still writes the file
    done = combine_logs.combine([first], tmp_path / "one.sqlite3")
    assert done["alike_codes"] == []


def test_a_log_that_another_program_is_writing_to_is_called_busy_and_not_called_something_else(tmp_path, capsys):
    import sqlite3

    import combine_logs

    first = a_log(tmp_path / "alex.sqlite3", [("a1", "P03")])
    second = a_log(tmp_path / "sam.sqlite3", [("b1", "P04")])
    writer = sqlite3.connect(second)
    writer.execute("BEGIN EXCLUSIVE")  # as while the back end, or a database viewer, is in the middle of writing
    try:
        out = tmp_path / "combined.sqlite3"
        assert combine_logs.main([str(first), str(second), "--out", str(out)]) == 1
        printed = capsys.readouterr().out
        assert "another program is writing to at this moment" in printed and "is not a log from the agent" not in printed
        assert not out.exists()
    finally:
        writer.rollback()
        writer.close()
