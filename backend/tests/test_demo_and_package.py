"""Tests for the two scripts used in weeks 9 and 10: demo_check and package_submission.

Everything is done in a throwaway folder. Nothing here reads your .env file, moves
your notes or makes a zip of your project.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from app import llm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import demo_check  # noqa: E402
import package_submission  # noqa: E402

A_KEY = "sk-made-up-for-this-test-0123456789"  # not a real key: it only has the shape of one


def put(path: Path, text: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# ------------------------------------------------------------------ demo_check
def test_notes_left_from_earlier_use_are_a_problem_and_reset_moves_them_without_deleting(tmp_path):
    notes = tmp_path / "notes"
    assert demo_check.check_notes(notes)[0] == demo_check.OK  # no folder at all is as good as an empty one
    put(notes / "notes.txt", "ring the careers service")
    put(notes / "shortlist.json", "[]")
    state, text, advice = demo_check.check_notes(notes)
    assert state == demo_check.PROBLEM and "2 files" in text and "notes.txt, shortlist.json" in text and "--reset" in advice

    said = demo_check.reset_notes(notes, now=datetime(2027, 4, 19, 9, 30, 5))
    kept = tmp_path / "notes-before-2027-04-19-093005"
    assert (kept / "notes.txt").read_text(encoding="utf-8") == "ring the careers service" and (kept / "shortlist.json").exists()
    assert notes.exists() and list(notes.iterdir()) == []
    assert "moved 2 items from notes to notes-before-2027-04-19-093005. Nothing was deleted." in said
    assert "New conversation" in said
    assert demo_check.check_notes(notes)[0] == demo_check.OK
    assert "already empty" in demo_check.reset_notes(notes)

    # A second reset in the same second goes to a folder of its own: nothing is ever written over.
    put(notes / "notes.txt", "a later note")
    demo_check.reset_notes(notes, now=datetime(2027, 4, 19, 9, 30, 5))
    assert (tmp_path / "notes-before-2027-04-19-093005-2" / "notes.txt").read_text(encoding="utf-8") == "a later note"
    assert (kept / "notes.txt").read_text(encoding="utf-8") == "ring the careers service"


def test_notes_that_cannot_be_moved_are_left_where_they_are_with_a_plain_message(tmp_path, monkeypatch, capsys):
    # The system refuses to move anything out of the notes folder: it is read-only, or a file in it is open in another program.
    notes = tmp_path / "notes"
    put(notes / "notes.txt", "ring the careers service")

    def refused(*_):
        raise PermissionError("the system said no")

    with monkeypatch.context() as system:
        system.setattr(demo_check.os, "rename", refused)
        with pytest.raises(demo_check.CannotReset) as caught:
            demo_check.reset_notes(notes, now=datetime(2027, 4, 19, 9, 30, 5))
        assert "could not be moved" in str(caught.value) and "Nothing was deleted" in str(caught.value)
        # The note is in one place only, and no empty folder is left behind.
        assert (notes / "notes.txt").read_text(encoding="utf-8") == "ring the careers service"
        assert [path.name for path in tmp_path.iterdir()] == ["notes"]

        system.setattr(demo_check, "ROOT", tmp_path)
        system.setattr(demo_check, "check_tests", lambda: (demo_check.OK, "63 passed", ""))
        system.setattr(demo_check, "check_git", lambda: (demo_check.SKIPPED, "not a Git repository", ""))
        system.setattr(demo_check, "check_page", lambda page: (demo_check.OK, "the page is answering", ""))
        assert demo_check.main(["--offline", "--reset"]) == 1  # a message and NOT READY, not a Python error
        printed = capsys.readouterr().out
        assert printed.startswith("Reset: 1 of the 1 item in notes could not be moved") and "NOT READY: 2 problems" in printed


def test_a_file_called_notes_is_reported_and_never_touched(tmp_path):
    put(tmp_path / "notes", "this is a file, where a folder was expected")
    state, text, advice = demo_check.check_notes(tmp_path / "notes")
    assert state == demo_check.PROBLEM and "is a file" in text and "will not touch it" in advice
    with pytest.raises(demo_check.CannotReset) as caught:
        demo_check.reset_notes(tmp_path / "notes")
    assert "is a file, not a folder" in str(caught.value)
    assert (tmp_path / "notes").read_text(encoding="utf-8") == "this is a file, where a folder was expected"


def test_the_version_is_read_from_the_file_and_dev_is_pointed_out(tmp_path):
    assert demo_check.version(tmp_path) == "dev" and demo_check.check_version(tmp_path)[0] == demo_check.NOTE
    put(tmp_path / "VERSION", "2.0\n")
    assert demo_check.check_version(tmp_path)[:2] == (demo_check.OK, "2.0")


def test_the_version_file_is_read_the_same_way_whatever_shape_it_is_in(tmp_path, monkeypatch):
    """One function reads VERSION for the back end, for run_cases and for demo_check (backend/app/version.py)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_cases
    from app.version import read_version

    def all_three() -> str:
        monkeypatch.setattr(run_cases, "ROOT", tmp_path)
        said = {read_version(tmp_path), run_cases.version(), demo_check.version(tmp_path)}
        assert len(said) == 1, said
        return said.pop()

    assert all_three() == "dev"  # no file
    for content, expected in ((b"study-1\n", "study-1"), (b"  study-1  \r\n", "study-1"), (b"\xef\xbb\xbfstudy-1\n", "study-1"),
                              (b"", "dev"), (b" \n\n", "dev"), (b"study-1\nfrozen on Tuesday\n", "study-1"), (b"\n\nstudy-1\n", "study-1"),
                              (b"study-1  \nfrozen on Tuesday\n", "study-1"), (b"\n \n  study-1 \n\nnotes\n", "study-1")):
        (tmp_path / "VERSION").write_bytes(content)
        assert all_three() == expected, content
    # Windows PowerShell's echo writes UTF-16. Nothing guesses: each of the three stops with the same plain message.
    # UTF-16 without the mark at its start can be read as UTF-8, as text with a NUL character after every letter:
    # that is not a version either, in either byte order.
    for content in ("study-1\n".encode("utf-16"), "study-1\r\n".encode("utf-16-le"), "study-1\n".encode("utf-16-be"), b"study-1\x00\n"):
        (tmp_path / "VERSION").write_bytes(content)
        for read in (lambda: read_version(tmp_path), run_cases.version, lambda: demo_check.version(tmp_path)):
            with pytest.raises(SystemExit) as stopped:
                read()
            assert "not saved as UTF-8 text" in str(stopped.value) and "VS Code" in str(stopped.value), content
        state, text, advice = demo_check.check_version(tmp_path)
        assert state == demo_check.PROBLEM and "cannot be read" in text and "VS Code" in advice
        assert "\0" not in text and "\0" not in advice


@pytest.mark.skipif(shutil.which("git") is None, reason="Git is not installed")
def test_uncommitted_work_is_a_problem_and_a_folder_without_git_is_skipped(tmp_path):
    # A throwaway repository. The author is given for these commands only: no Git setting is changed.
    env = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}

    def git(*arguments):
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *arguments],
                       cwd=tmp_path, env=env, check=True, capture_output=True)

    if demo_check._git(tmp_path, "rev-parse", "--show-toplevel") is None:  # true unless your temporary folder is inside a repository
        assert demo_check.check_git(tmp_path)[0] == demo_check.SKIPPED
    git("init")
    put(tmp_path / "README.md")
    state, text, advice = demo_check.check_git(tmp_path)
    assert state == demo_check.PROBLEM and "1 file changed or new" in text and "README.md" in text
    git("add", ".")
    git("commit", "-m", "First commit")
    assert demo_check.check_git(tmp_path)[:2] == (demo_check.OK, "nothing uncommitted; this commit has no tag")
    git("tag", "v2.0")
    assert demo_check.check_git(tmp_path)[:2] == (demo_check.OK, "nothing uncommitted; this commit is tagged v2.0")


def test_the_model_check_names_the_practice_model_and_reports_a_model_that_does_not_answer(scripted):
    state, text, advice = demo_check.check_model()
    assert state == demo_check.NOTE and "practice model" in text and "say so" in advice

    scripted(llm.ModelError("The model did not answer in time."))
    state, text, advice = demo_check.check_model()
    assert state == demo_check.PROBLEM and "The model did not answer in time." in text and "recording" in advice


class _Page(BaseHTTPRequestHandler):
    """Stands in for the page's dev server: it answers / and passes on what the back end would say."""

    health = {"status": "ok", "version": "2.0"}

    def do_GET(self):
        if self.path == "/api/health" and self.health is None:
            self.send_response(500)
            self.end_headers()
            return
        body = json.dumps(self.health).encode() if self.path == "/api/health" else b"<html></html>"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *arguments):
        pass


def test_the_page_must_be_answering_with_its_back_end_or_have_been_built(tmp_path, monkeypatch):
    put(tmp_path / "VERSION", "2.0\n")
    put(tmp_path / "frontend" / "src" / "App.jsx")
    nowhere = "http://127.0.0.1:9"  # nothing listens there
    state, text, advice = demo_check.check_page(tmp_path, nowhere)
    assert state == demo_check.PROBLEM and "has not been built" in text and "npm run dev" in advice
    built = put(tmp_path / "frontend" / "dist" / "index.html")
    os.utime(built, (time.time() + 60, time.time() + 60))  # built after the last change
    # A built page with nothing running is a NOTE: the last line can say READY, so the line says that nothing is running.
    state, text, advice = demo_check.check_page(tmp_path, nowhere)
    assert state == demo_check.NOTE and "has been built" in text and "nothing is answering" in text and "Start the back end and the page" in advice
    os.utime(built, (time.time() - 600, time.time() - 600))  # the sources changed after it was built
    assert "have changed since" in demo_check.check_page(tmp_path, nowhere)[1]

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        state, text, advice = demo_check.check_page(tmp_path, page)
        assert state == demo_check.OK and "and so is the back end behind it" in text
        # A back end that was started before VERSION was changed still says the old version.
        monkeypatch.setattr(_Page, "health", {"status": "ok", "version": "study-1"})
        state, text, advice = demo_check.check_page(tmp_path, page)
        assert state == demo_check.PROBLEM and "says it is version study-1, and the file VERSION says 2.0" in text
        # Before the week 7 lab the back end does not say its version: that is not a problem.
        monkeypatch.setattr(_Page, "health", {"status": "ok"})
        assert demo_check.check_page(tmp_path, page)[0] == demo_check.OK
        monkeypatch.setattr(_Page, "health", None)
        state, text, advice = demo_check.check_page(tmp_path, page)
        assert state == demo_check.PROBLEM and "the back end behind it is not" in text
    finally:
        server.shutdown()
        server.server_close()


def test_the_last_line_says_ready_only_when_nothing_is_a_problem(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(demo_check, "ROOT", tmp_path)
    monkeypatch.setattr(demo_check, "check_tests", lambda: (demo_check.OK, "63 passed", ""))
    monkeypatch.setattr(demo_check, "check_git", lambda: (demo_check.SKIPPED, "this folder is not a Git repository", ""))
    monkeypatch.setattr(demo_check, "check_model", lambda: pytest.fail("the model was called"))
    monkeypatch.setattr(demo_check, "check_page", lambda page: (demo_check.OK, f"the page is answering at {page}", ""))
    put(tmp_path / "VERSION", "2.0\n")
    assert demo_check.main(["--offline", "--page", "http://localhost:5199"]) == 0
    printed = capsys.readouterr().out
    lines = [line.split()[:2] for line in printed.splitlines() if line.startswith("  ") and "->" not in line]
    assert lines == [["OK", "Tests"], ["OK", "Version"], ["SKIPPED", "Git"], ["SKIPPED", "Model"], ["OK", "Notes"], ["OK", "Page"]]
    assert printed.splitlines()[-1].startswith("READY") and "http://localhost:5199" in printed

    put(tmp_path / "notes" / "notes.txt", "left over")
    assert demo_check.main(["--offline"]) == 1
    printed = capsys.readouterr().out
    assert printed.splitlines()[-1].startswith("NOT READY: 1 problem") and "PROBLEM  Notes" in printed

    assert demo_check.main(["--offline", "--reset"]) == 0  # the notes are moved, and it is ready again
    printed = capsys.readouterr().out
    assert printed.startswith("Reset: moved 1 item from notes to notes-before-") and printed.splitlines()[-1].startswith("READY")
    (moved,) = [path for path in tmp_path.iterdir() if path.name.startswith("notes-before-")]
    assert (moved / "notes.txt").read_text(encoding="utf-8") == "left over"


def test_failing_tests_are_reported_with_the_numbers(tmp_path):
    put(tmp_path / "backend" / "test_one.py", "def test_passes():\n    assert True\n")
    assert demo_check.check_tests(tmp_path)[:2] == (demo_check.OK, "1 passed")
    put(tmp_path / "backend" / "test_two.py", "def test_fails():\n    assert False\n")
    state, text, advice = demo_check.check_tests(tmp_path)
    assert state == demo_check.PROBLEM and text == "1 failed, 1 passed" and "pytest" in advice


# ------------------------------------------------------------------ package_submission
def a_project(tmp_path) -> Path:
    root = tmp_path / "our-agent"
    for name in ("README.md", "VERSION", ".env.example", "backend/app/agent.py", "backend/tests/cases.json",
                 "frontend/src/App.jsx", "study/results-template.csv", "study/public-template.csv", "study/interview-template.csv",
                 "data/study-example/results.csv", "data/study-example/public.csv", "data/study-example/interviews.csv", "docs/ideas/idea.md"):
        put(root / name, f"contents of {name}")
    for name in (".env", ".env.backup", ".git/config", ".venv/pyvenv.cfg", "frontend/node_modules/react/index.js",
                 "frontend/dist/index.html", "backend/app/__pycache__/agent.cpython-312.pyc", "backend/.pytest_cache/README.md",
                 "logs/agent_log.sqlite3", "notes/notes.txt", "notes-before-2027-04-19-093005/notes.txt",
                 "study/results.csv", "study/public.csv", "study/interviews.csv", "study/notes-P03.md", ".DS_Store", "csy2088-submission-2027-04-01-1200.zip"):
        put(root / name, f"contents of {name}")
    return root


# Study data and secrets saved where they do not belong. Every one of these is left out.
MISPLACED = (
    ".envrc", ".env~", "backend/.env.local",                       # names that begin .env
    "backend/logs/agent_log.sqlite3", "docs/notes/P03.md", "data/study/results.csv",  # logs, notes, study at any depth
    "study_combined.sqlite3", "from-alex.sqlite", "old.db", "docs/failed_events.jsonl",  # databases and events
    "backup.zip", "docs/everything.tar.gz", "old/project.7z",       # archives: one may hold a copy of .env
)


def test_the_package_leaves_out_secrets_study_data_and_what_can_be_made_again(tmp_path):
    root = a_project(tmp_path)
    links = True
    try:
        os.symlink(tmp_path, root / "shortcut")
    except OSError:  # Windows lets only some accounts make a link: then the rest is checked without one
        links = False
    going_in, left_out = package_submission.plan(root)
    assert sorted(path.relative_to(root).as_posix() for path in going_in) == [
        ".env.example", "README.md", "VERSION", "backend/app/agent.py", "backend/tests/cases.json",
        "data/study-example/interviews.csv", "data/study-example/public.csv", "data/study-example/results.csv", "docs/ideas/idea.md",
        "frontend/src/App.jsx", "study/interview-template.csv", "study/public-template.csv", "study/results-template.csv",
    ]
    reasons = dict(left_out)
    assert set(reasons) == {
        ".env", ".env.backup", ".git/", ".venv/", "frontend/node_modules/", "frontend/dist/", "backend/app/__pycache__/",
        "backend/.pytest_cache/", "logs/", "notes/", "notes-before-2027-04-19-093005/", "study/results.csv", "study/public.csv",
        "study/interviews.csv", "study/notes-P03.md", ".DS_Store", "csy2088-submission-2027-04-01-1200.zip",
    } | ({"shortcut"} if links else set())
    assert reasons[".env"] == "it holds your key" and "participants typed" in reasons["logs/"]
    assert all("one row for each participant" in reasons[name] for name in ("study/results.csv", "study/public.csv", "study/interviews.csv")) and (not links or "link" in reasons["shortcut"])


def test_study_data_and_secrets_saved_in_the_wrong_place_are_left_out_too(tmp_path):
    root = a_project(tmp_path)
    before = sorted(path.relative_to(root).as_posix() for path in package_submission.plan(root)[0])
    for name in MISPLACED:
        put(root / name, f"contents of {name}")
    with zipfile.ZipFile(root / "backup.zip", "w") as nested:  # a real zip, with a copy of the .env file in it
        nested.writestr("project-backup/.env", f"OPENAI_API_KEY={A_KEY}\n")
    going_in, left_out = package_submission.plan(root)
    assert sorted(path.relative_to(root).as_posix() for path in going_in) == before  # not one of them goes in
    reasons = dict(left_out)
    for name, word in ((".envrc", "begins .env"), ("backend/logs/", "participants typed"), ("docs/notes/", "saved"),
                       ("data/study/", "called study"), ("study_combined.sqlite3", "database"), ("old.db", "database"),
                       ("docs/failed_events.jsonl", "events"), ("backup.zip", "archive"), ("docs/everything.tar.gz", "archive")):
        assert word in reasons[name], (name, reasons[name])
    assert {"study/results-template.csv", "study/public-template.csv", "study/interview-template.csv", ".env.example"} <= set(before)  # the blank forms and the example stay
    kept = {line for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines() if "study" in line and not line.startswith("#")}
    assert kept == {"study/*", "!study/results-template.csv", "!study/public-template.csv", "!study/interview-template.csv"}  # Git keeps the same three
    # Git leaves out every kind of recording that the script asks about, but not the page's own clips.
    rules = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert {f"*{ending}" for ending in package_submission.RECORDINGS} | {"/recordings/", "!/frontend/public/**", "!/frontend/src/**"} <= set(rules)
    assert rules.index("!/frontend/src/**") < rules.index(".env")  # the last rule that fits wins: a key is left out there too
    # The same names in capitals. Windows and macOS treat Logs and logs as one name, and Git there ignores both.
    for name in ("scripts/Logs/a.txt", "scripts/NOTES/n.txt", "frontend/Study/r.csv", "frontend/Notes/P03.md", "frontend/.ENV.local"):
        put(root / name, f"contents of {name}")
    going_in, left_out = package_submission.plan(root)
    assert sorted(path.relative_to(root).as_posix() for path in going_in) == before  # not one of them goes in
    reasons = dict(left_out)
    for name, word in (("scripts/Logs/", "participants typed"), ("scripts/NOTES/", "saved"), ("frontend/Study/", "called study"),
                       ("frontend/Notes/", "saved"), ("frontend/.ENV.local", "begins .env")):
        assert word in reasons[name], (name, reasons[name])


def test_files_that_look_like_data_and_are_not_the_templates_own_are_listed_to_be_checked(tmp_path, monkeypatch, capsys):
    root = a_project(tmp_path)
    monkeypatch.setattr(package_submission, "ROOT", root)
    for name in ("consent-forms/P01-consent.pdf", "results.csv", "docs/interviews.docx", "data/extra.json", "docs/plan.md"):
        put(root / name, f"contents of {name}")
    # Text and Markdown files: a note taker's sheet is often one of these, and the script cannot know.
    for name in ("notes.txt", "P03 notes.md", "docs/session notes.RTF"):
        put(root / name, f"contents of {name}")
    # Sound and video: a recording of a participant looks the same as the team's own demonstration, so both are listed, and neither is refused.
    for name in ("recordings/A04.m4a", "A04.MOV", "docs/our-demo.mp4"):
        put(root / name, f"contents of {name}")
    # The template's own text files, and the change log of week 9, are not listed.
    own = ("CHANGELOG.md", "requirements.txt", "requirements-tested.txt", "labs/week07.md", "labs/week12.md", "docs/GIT.md", "docs/PRIVACY-AND-CONSENT.md", "data/guidance/writing-a-cv.md",
           "data/cvs/cv_second_year_ai_student.txt", "data/cvs/test-cases/cv_other_name.txt")
    for name in own:
        put(root / name, f"contents of {name}")
    going_in, _ = package_submission.plan(root)
    assert sorted(package_submission.to_check(going_in, root)) == [  # sorted here: Windows lists names without regard to capitals
        "A04.MOV", "P03 notes.md", "consent-forms/P01-consent.pdf", "data/extra.json", "docs/ideas/idea.md", "docs/interviews.docx",
        "docs/our-demo.mp4", "docs/plan.md", "docs/session notes.RTF", "notes.txt", "recordings/A04.m4a", "results.csv",
    ]
    assert package_submission.main(["--list"]) == 0
    printed = capsys.readouterr().out
    assert "Check these before you hand in." in printed and "  consent-forms/P01-consent.pdf" in printed and "cannot tell. You can." in printed
    listed = printed.split("Check these")[1].split("Key check")[0]
    assert "  notes.txt\n" in listed and "  P03 notes.md\n" in listed and "a note taker's notes" in listed
    assert "  recordings/A04.m4a\n" in listed and "a recording of a person" in listed
    assert "study-example" not in listed and "template.csv" not in listed
    assert "backend/tests/cases.json" not in listed and "README.md" not in listed  # the template's own files are not listed
    assert not any(name in listed for name in own)
    assert "including files that Git does not track" in printed


def test_no_zip_is_made_if_the_key_is_in_any_file_that_would_go_in(tmp_path, monkeypatch, capsys):
    root = a_project(tmp_path)
    monkeypatch.setattr(package_submission, "ROOT", root)
    put(root / ".env", f"MODEL=some-model\nOPENAI_API_KEY={A_KEY}\n")
    put(root / "backend" / "app" / "llm.py", f'import os\n\nKEY = "{A_KEY}"  # pasted in to save time\n')
    assert package_submission.key_values(root, {}) == [A_KEY]
    assert package_submission.main([]) == 1
    printed = capsys.readouterr().out
    assert "STOPPED: the key in your .env file is written in 1 file" in printed and "backend/app/llm.py, line 3" in printed
    assert "No zip was made." in printed and A_KEY not in printed  # the key itself is never printed
    assert [path.name for path in root.glob("*.zip")] == ["csy2088-submission-2027-04-01-1200.zip"]  # only the one from before

    put(root / "backend" / "app" / "llm.py", "import os\n")
    assert package_submission.main(["--list"]) == 0  # --list looks and makes nothing
    assert "Nothing was made" in capsys.readouterr().out and len(list(root.glob("*.zip"))) == 1
    out = tmp_path / "handed-in.zip"
    assert package_submission.main(["--out", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "Key check: the key in .env is in none of the 14 files, written plainly, in UTF-16 or in base64." in printed
    assert "a net, not a guarantee" in printed and A_KEY not in printed
    assert f"Made {out}" in printed and "version contents of VERSION" in printed
    with zipfile.ZipFile(out) as packed:
        names = packed.namelist()
        assert "our-agent/backend/app/agent.py" in names and "our-agent/.env.example" in names and len(names) == 14
        for left_out in ("our-agent/.env", "our-agent/logs/agent_log.sqlite3", "our-agent/study/results.csv", "our-agent/notes/notes.txt"):
            assert left_out not in names
        assert not any(A_KEY.encode() in packed.read(name) for name in names)

    # It does not write over a zip that is already there.
    before = out.read_bytes()
    assert package_submission.main(["--out", str(out)]) == 1
    assert "already a file" in capsys.readouterr().out and out.read_bytes() == before
    # Nothing in the project was changed or deleted along the way.
    assert (root / ".env").exists() and (root / "logs" / "agent_log.sqlite3").exists() and (root / "notes" / "notes.txt").exists()


def test_the_key_is_read_as_the_back_end_reads_it(tmp_path):
    root = a_project(tmp_path)
    other = "sk-an-older-made-up-key-9876543210"
    for content, expected in (
        (f"OPENAI_API_KEY={A_KEY} # the team's key\n", [A_KEY]),                 # a comment on the same line
        (f'OPENAI_API_KEY="{A_KEY}"\n', [A_KEY]),                                # quotation marks
        (f"export OPENAI_API_KEY='{A_KEY}'\n", [A_KEY]),
        (f"\ufeffOPENAI_API_KEY={A_KEY}\n", [A_KEY]),                            # a byte order mark first
        (f"OPENAI_API_KEY=\nMODEL=some-model\nOPENAI_API_KEY={A_KEY}\n", [A_KEY]),  # an empty line for it, then the key
        (f"OPENAI_API_KEY={other}\nOPENAI_API_KEY={A_KEY}\n", [A_KEY, other]),    # an old key and a new one: both are looked for
        ("MODEL=some-model\n", []),
    ):
        put(root / ".env", content)
        assert package_submission.key_values(root, {}) == expected, content
    # The key the back end would use from the environment is looked for as well.
    assert package_submission.key_values(root, {"OPENAI_API_KEY": A_KEY}) == [A_KEY]


@pytest.mark.parametrize("name, content, where", [
    ("docs/todo.txt", f"ask about the key {A_KEY}\n".encode(), "line 1"),                          # a text file
    ("data/settings.json", json.dumps({"key": A_KEY}, indent=1).encode(), "line 2"),               # a JSON file
    ("notebooks/try.ipynb", json.dumps({"cells": [{"outputs": [{"text": [A_KEY]}]}]}).encode(), "line 1"),  # a notebook's output
    ("docs/from-powershell.txt", f"KEY={A_KEY}\n".encode("utf-16"), "written in UTF-16"),          # as Windows PowerShell saves text
    ("docs/big-endian.txt", f"KEY={A_KEY}\n".encode("utf-16-be"), "written in UTF-16"),
    ("docs/key-alone-1.txt", A_KEY.encode("utf-16-le"), "written in UTF-16"),                      # nothing before or after it,
    ("docs/key-alone-2.txt", A_KEY.encode("utf-16-be"), "written in UTF-16"),                      # in each of the two byte orders
    ("docs/coded.txt", base64.b64encode(A_KEY.encode()), "written in base64"),
    ("docs/coded-env.txt", base64.b64encode(f"MODEL=x\nOPENAI_API_KEY={A_KEY}\n".encode()), "written in base64"),
    ("docs/coded-env-2.txt", base64.b64encode(f"OPENAI_API_KEY={A_KEY}\nMODEL=some\n".encode()), "written in base64"),
    (f"docs/{A_KEY}.txt", b"nothing in here", "in the name of the file"),
])
def test_the_key_is_found_in_any_kind_of_file_however_it_is_written(tmp_path, monkeypatch, capsys, name, content, where):
    root = a_project(tmp_path)
    monkeypatch.setattr(package_submission, "ROOT", root)
    put(root / ".env", f"OPENAI_API_KEY={A_KEY} # the team's key\n")
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    out = tmp_path / "handed-in.zip"
    assert package_submission.main(["--out", str(out)]) == 1 and not out.exists()
    printed = capsys.readouterr().out
    assert "STOPPED: the key in your .env file is written in 1 file" in printed and f", {where}" in printed
    assert A_KEY not in printed  # not even when the key is in the name of the file


def test_the_key_check_does_not_find_a_key_that_was_split_up(tmp_path):
    """What the check cannot do, written down: the key belongs in .env and nowhere else."""
    root = a_project(tmp_path)
    path = put(root / "backend" / "app" / "llm.py", f'KEY = "{A_KEY[:10]}" + \\\n    "{A_KEY[10:]}"\n')
    assert package_submission.files_with_key([path], [A_KEY], root) == []


def test_the_key_check_says_when_it_could_not_be_done(tmp_path, monkeypatch, capsys):
    root = a_project(tmp_path)
    monkeypatch.setattr(package_submission, "ROOT", root)
    (root / ".env").unlink()
    assert package_submission.main(["--list"]) == 0
    assert "there is no key in a .env file here" in capsys.readouterr().out
    put(root / ".env", "OPENAI_API_KEY=local\n")  # a placeholder for a local model server
    assert package_submission.main(["--list"]) == 0
    assert "too short to be a real one" in capsys.readouterr().out
    (root / ".env").write_bytes("OPENAI_API_KEY=abc".encode("utf-16"))  # as Windows PowerShell's echo saves it
    assert package_submission.main(["--out", str(tmp_path / "x.zip")]) == 1
    printed = capsys.readouterr().out
    assert "STOPPED" in printed and "not saved as UTF-8" in printed and not (tmp_path / "x.zip").exists()
