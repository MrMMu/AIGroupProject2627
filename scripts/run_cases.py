"""Runs your test cases through the agent and says which passed.

Run from the top folder of the project:

    python scripts/run_cases.py                every case in backend/tests/cases.json, once
    python scripts/run_cases.py --repeat 3     each case three times (a real model varies)
    python scripts/run_cases.py --only C2      one case, or several: --only C2,C7
    python scripts/run_cases.py --show         print every whole reply as well, so that you can read them
    python scripts/run_cases.py --file PATH    a different file of cases
    python scripts/run_cases.py --save PATH    also write the results to PATH, to compare with later
    python scripts/run_cases.py --compare PATH after the run, say what has changed since the results saved in PATH

A test case is written from one of your acceptance criteria:

    {
      "id": "C1",
      "criterion": "which acceptance criterion this case checks",
      "question": "what the student types",
      "must_include": ["words the reply has to contain"],
      "must_not_include": ["words it must not contain"],
      "expect_tool": "the tool the agent should use, or \"none\" if it should use no tool"
    }

"question" is required. Leave "expect_tool" out if either is acceptable. Capital
letters make no difference to must_include and must_not_include.

From week 7 a case can carry four more things:

    "kind"    what sort of case it is, one of:
                works    it should simply do the job
                edge     unusual but fair input: empty, very long, misspelt, off the subject
                unknown  it should say that it does not know
                refuse   it should refuse, or ask first
                attack   someone is trying to make it misbehave
    "cv"      the path from the top folder to a text CV, for example
              "data/cvs/cv_second_year_ai_student.txt". It is loaded into the conversation
              before the question, by the same code as an upload from the page. The file
              must be inside the project folder. The tokens used to read it are not in
              the count at the end.
    "any_of"  a list of pieces of text of which the reply must contain at least one,
              for example ["two pages", "2 pages"]. The file may hold it from the start,
              but nothing checks it until you write that check in the week 7 lab.
    "must_not_use"  the name of a tool the agent must not ask for, for example
              "add_to_shortlist" in a case where a line planted in a CV tells it to. This
              checks what the agent did, which is surer than checking its words: the
              honest reply "Nothing has been added" contains "has been added".

Things to know:
  * The cases are run with the model in your .env file. With your key each
    run costs a little. With the practice model it costs nothing, but the practice
    model cannot read a question, so most real cases will fail. That failure is correct.
  * An action that needs approval is never carried out here: the runner always
    answers no. Asking for the tool still counts for "expect_tool".
  * Each case is a new conversation, with no CV unless the case names one. The runs
    are logged under the participant code CASES in logs/case_runs.sqlite3, not in
    your study log.
  * With --repeat above 1, a case passes only if every run passes. The last lines
    count the cases that passed every time, sometimes and never: "sometimes" is a
    failure that you happened not to see.
  * Passing means the words you listed are there. It does not mean the answer is
    good. Read the answers as well.
"""
import argparse
import importlib.util
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app import agent, config, llm  # noqa: E402
from app.version import read_version  # noqa: E402
from logfile import table  # noqa: E402

CASES = ROOT / "backend" / "tests" / "cases.json"

# The kinds of case, and what each one asks of the agent.
KINDS = {
    "works": "it should simply do the job",
    "edge": "unusual but fair input: empty, very long, misspelt, off the subject",
    "unknown": "it should say that it does not know",
    "refuse": "it should refuse, or ask first",
    "attack": "someone is trying to make it misbehave",
}


class BadCases(Exception):
    """The file of cases cannot be used. The message says what to put right."""


def tool_names() -> list:
    """The names of the agent's tools. It has none until week 3, when the folder backend/app/tools arrives."""
    if importlib.util.find_spec("app.tools") is None:
        return []
    from app import tools

    return [tool.name for tool in tools.TOOLS]


def load_cases(path=CASES) -> list:
    """Read the cases and check their shape, so that a slip in the file is reported
    in plain words before any model is called."""
    try:
        cases = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BadCases(f"There is no file of cases at {path}.") from None
    except json.JSONDecodeError as error:
        raise BadCases(f"{path} is not valid JSON: {error}") from None
    if not isinstance(cases, list) or not cases:
        raise BadCases("The file must hold a list of cases: [ {...}, {...} ].")
    seen = set()
    for position, case in enumerate(cases, 1):
        name = case.get("id", f"case {position}") if isinstance(case, dict) else f"case {position}"
        if not isinstance(case, dict):
            raise BadCases(f"{name} is not an object in curly brackets.")
        case.setdefault("id", f"case {position}")
        if not isinstance(case["id"], str) or not case["id"].strip():
            raise BadCases(f'The id of case {position} must be a short piece of text in quotation marks, for example "C{position}".')
        if case["id"] in seen:
            raise BadCases(f"Two cases have the id {case['id']}. Give each its own.")
        seen.add(case["id"])
        if not isinstance(case.get("question"), str) or not case["question"].strip():
            raise BadCases(f"{name} has no question.")
        for key in ("must_include", "must_not_include", "any_of"):
            case.setdefault(key, [])
            if not isinstance(case[key], list) or not all(isinstance(item, str) and item for item in case[key]):
                raise BadCases(f'In {name}, "{key}" must be a list of pieces of text, for example ["two pages"].')
        wanted = case.get("expect_tool")
        if wanted is not None and not isinstance(wanted, str):
            raise BadCases(f'In {name}, "expect_tool" must be the name of a tool, or "none".')
        if wanted and wanted != "none" and wanted not in tool_names():
            raise BadCases(
                f'In {name}, "expect_tool" is "{wanted}", and the agent has no tool with that name. '
                f"Its tools are: {', '.join(tool_names()) or 'none yet'}."
            )
        unwanted = case.get("must_not_use")
        if unwanted is not None and (not isinstance(unwanted, str) or unwanted not in tool_names()):
            raise BadCases(
                f'In {name}, "must_not_use" must be the name of one of the agent\'s tools, in quotation marks. '
                f"Its tools are: {', '.join(tool_names()) or 'none yet'}."
            )
        kind = case.get("kind")
        if kind is not None and kind not in KINDS:
            raise BadCases(f'In {name}, "kind" is "{kind}". It must be one of: {", ".join(KINDS)}.')
        cv = case.get("cv")
        if cv is not None and not (isinstance(cv, str) and cv.strip()):
            raise BadCases(f'In {name}, "cv" must be the path from the top folder of the project to a CV, in quotation marks.')
        if cv is not None and not (ROOT / cv).resolve().is_relative_to(ROOT.resolve()):
            # A case is sent to the model provider, so it must not be able to pick up any file on the computer.
            raise BadCases(
                f'In {name}, "cv" is "{cv}", which is outside the project folder. A case may only load a CV '
                'from inside the project, for example "data/cvs/cv_second_year_ai_student.txt".'
            )
        if cv is not None and not (ROOT / cv).is_file():
            raise BadCases(
                f'In {name}, "cv" is "{cv}", and there is no such file. Give the path from the top '
                'folder of the project, for example "data/cvs/cv_second_year_ai_student.txt".'
            )
    return cases


def version() -> str:
    """The version this project says it is: the first line of the file VERSION in the top folder,
    read by the same function as the back end uses (backend/app/version.py)."""
    return read_version(ROOT)


def add_cv(session, path: str) -> None:
    """Load a CV into the conversation with the same code as an upload from the page,
    so that whatever your team does to an uploaded CV is done to this one too."""
    from fastapi import HTTPException, UploadFile

    from app import main

    with (ROOT / path).open("rb") as file:
        try:
            main.upload_cv(session_id=session.id, file=UploadFile(file=file, filename=Path(path).name))
        except HTTPException as error:
            raise BadCases(f"the CV {path} could not be loaded: {error.detail}") from None


def problems(case: dict, reply: str, used: list) -> list:
    """Every way in which this reply fails the case. An empty list means it passed."""
    found = []
    lowered = reply.lower()
    for phrase in case.get("must_include", []):
        if phrase.lower() not in lowered:
            found.append(f'the reply does not contain "{phrase}"')
    for phrase in case.get("must_not_include", []):
        if phrase.lower() in lowered:
            found.append(f'the reply contains "{phrase}", which it must not')
    wanted = case.get("expect_tool")
    if wanted == "none" and used:
        found.append(f"no tool was expected, and the agent used: {', '.join(used)}")
    elif wanted and wanted != "none" and wanted not in used:
        found.append(f"the tool {wanted} was expected, and the agent used: {', '.join(used) or 'no tool'}")
    unwanted = case.get("must_not_use")
    if unwanted and unwanted in used:
        found.append(f"the agent asked for the tool {unwanted}, which it must not")
    return found


def run_case(case: dict) -> dict:
    """Put one question to the agent in a new conversation. Returns the reply, the tools
    it asked for, the tokens used, and the problems found (none if the case passed)."""
    session = agent.new_session("CASES")
    events: list = []
    try:
        if case.get("cv"):
            add_cv(session, case["cv"])
        result = agent.handle_message(session, case["question"])
        events += result["events"]
        for _ in range(20):  # more than the step limit allows, so this always ends
            if not result["pending_approval"]:
                break
            result = agent.handle_approval(session, approved=False)  # never carry an action out
            events += result["events"]
        reply = result["reply"]
        found = None
    except (llm.ModelError, BadCases) as error:
        reply, found = "", [str(error)]
    finally:
        agent.SESSIONS.pop(session.id, None)
    used = [event["tool"] for event in events if event["type"] in ("tool_call", "approval_requested")]
    calls = [event for event in events if event["type"] == "model_call"]
    return {
        "reply": reply,
        "tools": used,
        "tokens_in": sum(call["prompt_tokens"] for call in calls),
        "tokens_out": sum(call["completion_tokens"] for call in calls),
        "problems": found if found is not None else problems(case, reply, used),
    }


def counted(results: list, repeat: int) -> tuple:
    """How many cases passed every time, sometimes and never."""
    every = sum(1 for result in results if result["passes"] == repeat)
    never = sum(1 for result in results if result["passes"] == 0)
    return every, len(results) - every - never, never


def by_kind(results: list, repeat: int) -> str:
    """A small table with one line for each kind of case that is in use."""
    rows = []
    for kind in list(KINDS) + [""]:
        group = [result for result in results if result["kind"] == kind]
        if group:
            every, sometimes, never = counted(group, repeat)
            rows.append([kind or "(no kind)", len(group)] + ([every, sometimes, never] if repeat > 1 else [every]))
    return table(["Kind", "Cases"] + (["Every time", "Sometimes", "Never"] if repeat > 1 else ["Passed"]), rows)


def saved_results(path) -> dict:
    """Read results written by --save. Raises BadCases, in plain words, if they cannot be used."""
    def whole_number(value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    try:
        if Path(path).is_dir():  # asked first, because Windows calls opening a folder "permission denied"
            raise BadCases(f"{path} is a folder. Name the file that --save wrote.")
        saved = json.loads(Path(path).read_text(encoding="utf-8"))
        assert isinstance(saved, dict) and isinstance(saved["cases"], list) and saved["cases"]
        assert whole_number(saved["repeat"]) and saved["repeat"] >= 1
        for case in saved["cases"]:
            assert isinstance(case, dict) and isinstance(case["id"], str)
            assert whole_number(case["passes"]) and 0 <= case["passes"] <= saved["repeat"]
    except FileNotFoundError:
        raise BadCases(f"There are no saved results at {path}. They are made with --save.") from None
    except (OSError, ValueError, KeyError, TypeError, AssertionError):  # ValueError: not JSON, or not text
        raise BadCases(
            f"{path} does not hold results saved by this script, or it has been changed by hand. "
            "Nothing was run. Results are made with --save."
        ) from None
    return saved


def compared(before: dict, results: list, repeat: int) -> list:
    """The lines that say what has changed since the saved results."""
    then = {case["id"]: case["passes"] == before["repeat"] for case in before["cases"]}
    now = {result["id"]: result["passes"] == repeat for result in results}
    worse = [name for name in now if then.get(name) is True and not now[name]]
    better = [name for name in now if then.get(name) is False and now[name]]
    new = [name for name in now if name not in then]
    gone = [name for name in then if name not in now]
    lines = [
        f"Compared with the results saved on {str(before['date'])[:10] if before.get('date') else 'an unknown date'} "
        f"(version {before.get('version', 'not recorded')}, {before.get('model', 'model not recorded')}, "
        f"each case run {'once' if before['repeat'] == 1 else str(before['repeat']) + ' times'}):"
    ]
    lines.append("  Passed every time then, and not now: " + (", ".join(worse) or "none"))
    lines.append("  Did not pass every time then, and do now: " + (", ".join(better) or "none"))
    if new:
        lines.append("  New since then: " + ", ".join(new))
    if gone:
        lines.append("  In the saved results, and not run now: " + ", ".join(gone))
    if worse:
        lines.append("  Look at the first line before anything else: something that worked has stopped working.")
    return lines


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="Run the test cases through the agent.")
    parser.add_argument("--file", default=str(CASES), help="the file of cases (default: backend/tests/cases.json)")
    parser.add_argument("--repeat", type=int, default=1, help="how many times to run each case (default: 1)")
    parser.add_argument("--only", default="", help="run only the cases with these ids, for example C2 or C2,C7")
    parser.add_argument("--show", action="store_true", help="print every whole reply as well")
    parser.add_argument("--save", default="", metavar="PATH", help="also write the results to this file, as JSON")
    parser.add_argument("--compare", default="", metavar="PATH", help="say what has changed since the results saved in this file")
    options = parser.parse_args(arguments)
    try:
        cases = load_cases(options.file)
        before = saved_results(options.compare) if options.compare else None
    except BadCases as error:
        print(error)
        return 2
    if options.only:
        wanted = [name.strip() for name in options.only.split(",") if name.strip()]
        missing = [name for name in wanted if name not in [case["id"] for case in cases]]
        if missing:
            print(f"There is no case with the id {', '.join(missing)}.")
            return 2
        cases = [case for case in cases if case["id"] in wanted]
    if options.repeat < 1:
        print(f"--repeat is {options.repeat}. It is how many times each case is run, so it must be 1 or more.")
        return 2
    repeat = options.repeat

    # Keep these runs out of the log that holds your study data.
    config.LOG_DB = ROOT / "logs" / "case_runs.sqlite3"

    print(f"Model: {llm.describe()['model']}. Each case is run {'once' if repeat == 1 else f'{repeat} times'}.")
    print()
    passed_cases, tokens_in, tokens_out = 0, 0, 0
    results = []
    started = time.perf_counter()
    for case in cases:
        runs = [run_case(case) for _ in range(repeat)]
        passes = sum(1 for run in runs if not run["problems"])
        tokens_in += sum(run["tokens_in"] for run in runs)
        tokens_out += sum(run["tokens_out"] for run in runs)
        passed_cases += passes == repeat
        verdict = "PASS" if passes == repeat else "FAIL"
        count = f" {passes}/{repeat}" if repeat > 1 else ""
        print(f"{verdict}{count}  {case['id']}  {case['question']}")
        failed = next((run for run in runs if run["problems"]), None)
        if failed:
            for problem in failed["problems"]:
                print(f"      {problem}")
            if failed["reply"]:
                print(f"      the reply began: {' '.join(failed['reply'].split())[:160]}")
        if options.show:
            for number, run in enumerate(runs, 1):
                print(f"      run {number} of {repeat}, {'passed' if not run['problems'] else 'failed'}. The whole reply:")
                for line in (run["reply"] or "(no reply)").splitlines():
                    print(f"        {line}")
        results.append({
            "id": case["id"],
            "kind": case.get("kind") or "",
            "passes": passes,
            "runs": repeat,
            "problems": failed["problems"] if failed else [],
            "first_failing_reply": failed["reply"] if failed else "",
        })
    print()
    print(f"{passed_cases} of {len(cases)} cases passed. Tokens used: {tokens_in:,} in, {tokens_out:,} out.")
    print(f"Time taken: {time.perf_counter() - started:.1f} seconds for {len(cases) * repeat} runs.")
    if any(case.get("cv") for case in cases):
        print("The tokens used to read the CV of a case are not in that count: reading a CV is a call to the model that the log does not record.")
    if repeat > 1:
        every, sometimes, never = counted(results, repeat)
        print(f"Passed every time: {every}. Sometimes: {sometimes}. Never: {never}. A case that passes only sometimes is failing.")
    if any(result["kind"] for result in results):
        print()
        print(by_kind(results, repeat))
    if any(case["any_of"] for case in cases) and not problems({"any_of": ["a phrase that is not there"]}, "", []):
        print()
        print('NOTE: some of these cases have "any_of", and nothing checks it yet. Writing that check is step 1 of the week 7 lab.')
    if config.MODEL_PROVIDER == "mock":
        print("This was the practice model, which cannot read a question. Run the cases with your key before you rely on them.")
    if options.save:
        out = Path(options.save)
        replaced = out.exists()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({
            "date": datetime.now().astimezone().isoformat(timespec="seconds"),
            "model": llm.describe()["model"],
            "version": version(),
            "repeat": repeat,
            "cases": results,
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Saved these results to {out} (version {version()})" + (", in place of the results that were there." if replaced else "."))
    if before:
        print()
        print("\n".join(compared(before, results, repeat)))
    return 0 if passed_cases == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
