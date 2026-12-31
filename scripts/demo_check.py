"""A check to run just before other people use your agent, or watch it.

Use it before you freeze a version, before the public showcase, and before you present.

Run from the top folder of the project:

    python scripts/demo_check.py             six checks, then READY or NOT READY
    python scripts/demo_check.py --offline   the same, without calling the model
    python scripts/demo_check.py --reset     first move what is in the notes folder out of the way
    python scripts/demo_check.py --page URL  where the page is, if not http://localhost:5173

The six checks, one line each:

    Tests     the tests in backend/tests pass
    Version   what the file VERSION says, so that you know what you are about to show
    Git       nothing is uncommitted, so what you show is what is in your history
              (skipped if this folder is not a Git repository)
    Model     the model in your .env file answers one small question
              (skipped with --offline; with a real model this one call costs a little)
    Notes     the notes folder is empty, so nothing saved in an earlier session can
              appear in front of your audience
    Page      the page has been built, or its development server is answering. If the
              server is answering, the back end behind it must answer too, and must be
              running the version that the file VERSION names

Each line begins OK, NOTE, SKIPPED or PROBLEM. A NOTE is something to know, such as
"this is the practice model". Only a PROBLEM makes the last line say NOT READY, and
each one says what to do about it.

READY does not mean that the page and the back end are running. A page that has been
built and is not being served gives a NOTE, not a PROBLEM. Read the Page line: it says
whether the page and the back end behind it answered. Start both before you begin.

This script looks, and changes nothing, with one exception that you have to ask for:
--reset moves whatever is in the notes folder into a new folder beside it, named
with the date and time. It moves; it never deletes. If something cannot be moved, it
says so, leaves it where it is, and the last line says NOT READY. The page in your
browser still shows the old conversation afterwards, so select New conversation
before you begin.

The key is never printed. Nothing here reads it except the back end's own code.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = "http://localhost:5173"

sys.path.insert(0, str(ROOT / "backend"))
from app.version import read_version  # noqa: E402  (nothing else of the back end is loaded here)

OK, NOTE, SKIPPED, PROBLEM = "OK", "NOTE", "SKIPPED", "PROBLEM"


def version(root=None) -> str:
    """The version this project says it is: the first line of the file VERSION in the top folder,
    read by the same function as the back end uses (backend/app/version.py)."""
    return read_version(Path(root or ROOT))


def check_tests(root=None) -> tuple:
    """Run the tests in the backend folder and report the last line pytest prints."""
    try:
        done = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            cwd=Path(root or ROOT) / "backend", capture_output=True, text=True, timeout=900,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return PROBLEM, f"the tests could not be run ({type(error).__name__})", "Run pytest in the backend folder and read what it says."
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    summary = re.sub(r"\s+in [\d.]+s.*$", "", lines[-1].strip("= ")) if lines else "pytest printed nothing"
    summary = re.sub(r", \d+ warnings?", "", summary)  # a warning comes from a library, and is not what this line is about
    if done.returncode == 0:
        return OK, summary, ""
    return PROBLEM, summary, "Run pytest in the backend folder to see which tests fail. Do not demonstrate a version whose tests fail."


def check_version(root=None) -> tuple:
    try:
        name = version(root)
    except SystemExit as stopped:  # the file is there and cannot be read: the back end would not start either
        return PROBLEM, "the file VERSION cannot be read", str(stopped)
    if name == "dev":
        return NOTE, "dev", "This is the version you develop on. A demonstration should be of a version you have tagged."
    return OK, name, ""


def _git(root, *arguments):
    """Run one Git command in the project. None if Git is not installed or the command fails."""
    try:
        done = subprocess.run(["git", *arguments], cwd=root, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def check_git(root=None) -> tuple:
    root = Path(root or ROOT)
    top = _git(root, "rev-parse", "--show-toplevel")
    if top is None:
        return SKIPPED, "this folder is not a Git repository, or Git is not installed", ""
    changed = [line[3:] for line in (_git(root, "status", "--porcelain") or "").splitlines() if line.strip()]
    if changed:
        shown = ", ".join(changed[:5]) + (f" and {len(changed) - 5} more" if len(changed) > 5 else "")
        return (
            PROBLEM,
            f"{len(changed)} file{'' if len(changed) == 1 else 's'} changed or new since the last commit: {shown}",
            "Commit them, or put them back with git restore, so that what you show is what is in your history.",
        )
    tags = (_git(root, "tag", "--points-at", "HEAD") or "").split()
    return OK, "nothing uncommitted; " + (f"this commit is tagged {', '.join(tags)}" if tags else "this commit has no tag"), ""


def check_model() -> tuple:
    """One small call to the model in .env. The key is used by the back end's code and never shown."""
    try:
        from app import config, llm
    except (Exception, SystemExit) as error:  # the packages are missing, or .env or VERSION cannot be read
        return PROBLEM, f"the back end's code could not be loaded ({type(error).__name__})", "Activate the virtual environment, then run python setup_check.py."
    name = llm.describe()["model"]
    started = time.perf_counter()
    try:
        reply = llm.chat_model().invoke("Reply with the one word: ready")
    except Exception as error:
        return PROBLEM, f"{name} did not answer. {llm.explain(error)}", "Put that right, or decide now to demonstrate with your recording."
    seconds = time.perf_counter() - started
    if config.MODEL_PROVIDER == "mock":
        return NOTE, name, "It is not a language model. If you demonstrate with it, say so."
    if not llm.text(reply).strip():
        return PROBLEM, f"{name} answered with nothing, in {seconds:.1f} seconds", "Try again. If it happens twice, demonstrate with your recording."
    return OK, f"{name} answered in {seconds:.1f} seconds", ""


def check_notes(notes=None) -> tuple:
    notes = Path(notes or ROOT / "notes")
    if notes.exists() and not notes.is_dir():
        return (
            PROBLEM,
            f"{notes.name} is a file, and the agent keeps its notes in a folder of that name",
            "Move the file somewhere else yourself. This script will not touch it.",
        )
    try:
        found = sorted(path for path in notes.rglob("*") if path.is_file()) if notes.exists() else []
    except OSError:
        return PROBLEM, "the notes folder cannot be read", "Look at the folder's permissions in your file manager, then run this again."
    if not found:
        return OK, "the notes folder is empty", ""
    names = ", ".join(str(path.relative_to(notes)) for path in found[:5]) + (f" and {len(found) - 5} more" if len(found) > 5 else "")
    return (
        PROBLEM,
        f"the notes folder holds {len(found)} file{'' if len(found) == 1 else 's'} from earlier use: {names}",
        "Run this again with --reset to move them out of the way (nothing is deleted).",
    )


class CannotReset(Exception):
    """The notes could not all be moved. The message says what was moved and what was left."""


def reset_notes(notes=None, now=None) -> str:
    """Move everything in the notes folder into a new folder beside it. Returns what to tell the person.

    Each thing is renamed into the new folder, which either happens or does not: nothing is ever
    copied and then removed, so nothing can end up in two places or in none. Raises CannotReset,
    with a plain message, if anything could not be moved.
    """
    notes = Path(notes or ROOT / "notes")
    if notes.exists() and not notes.is_dir():
        raise CannotReset(f"Reset: {notes.name} is a file, not a folder, so there was nothing this script could move. It was left as it is.")
    try:
        inside = sorted(notes.iterdir()) if notes.exists() else []
    except OSError:
        raise CannotReset(f"Reset: the folder {notes.name} cannot be read, so nothing was moved. Look at its permissions.") from None
    if not inside:
        return "Reset: the notes folder is already empty, so nothing was moved."
    stamp = (now or datetime.now()).strftime("%Y-%m-%d-%H%M%S")
    kept = notes.with_name(f"notes-before-{stamp}")
    number = 1
    while kept.exists():  # never write over a folder that is already there
        number += 1
        kept = notes.with_name(f"notes-before-{stamp}-{number}")
    moved = 0
    try:
        kept.mkdir(parents=True)
        for path in inside:
            os.rename(path, kept / path.name)
            moved += 1
    except OSError as error:
        if moved == 0 and kept.is_dir():
            try:
                kept.rmdir()  # the empty folder this run made a moment ago, and nothing else
            except OSError:
                pass
        raise CannotReset(
            f"Reset: {len(inside) - moved} of the {len(inside)} item{'' if len(inside) == 1 else 's'} in {notes.name} could not be moved "
            f"({type(error).__name__}). " + (f"{moved} went to {kept.name}. " if moved else "") + "What could not be moved is still where it was.\n"
            "       Nothing was deleted. Is the folder read-only, or is a file in it open in another program?"
        ) from None
    return (
        f"Reset: moved {len(inside)} item{'' if len(inside) == 1 else 's'} from {notes.name} to {kept.name}. Nothing was deleted.\n"
        "       The page still shows the old conversation: select New conversation before you begin."
    )


def _fetch(url: str):
    """The body of a page on this computer, or None if nothing answers there."""
    try:
        # No proxy: the address is on this computer.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url, timeout=4) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        return b"" if error.code < 500 else None
    except (OSError, ValueError):
        return None


def check_page(root=None, page: str = PAGE) -> tuple:
    root = Path(root or ROOT)
    page = page.rstrip("/")
    if _fetch(page) is not None:
        try:
            health = json.loads(_fetch(page + "/api/health") or b"")
        except ValueError:
            health = None
        if not isinstance(health, dict) or health.get("status") != "ok":
            return PROBLEM, f"the page is answering at {page}, and the back end behind it is not", "Start the back end in its own terminal (see the README), then run this again."
        running = health.get("version")
        try:
            named = version(root)
        except SystemExit:
            named = running  # the Version line has already said that the file cannot be read
        if running is not None and running != named:
            return (
                PROBLEM,
                f"the back end that is running says it is version {running}, and the file VERSION says {named}",
                "Stop the back end and start it again: it reads VERSION once, when it starts. Then reload the page.",
            )
        return OK, f"the page is answering at {page}, and so is the back end behind it", ""
    built = root / "frontend" / "dist" / "index.html"
    if built.exists():
        sources = [path for path in (root / "frontend" / "src").rglob("*") if path.is_file()]
        if any(path.stat().st_mtime > built.stat().st_mtime for path in sources):
            return PROBLEM, "the page was built, and files in frontend/src have changed since", "Run npm run build in the frontend folder again, or start the page with npm run dev."
        return NOTE, f"the page has been built (frontend/dist), and nothing is answering at {page}", "Nothing is running yet. Start the back end and the page before you begin."
    return PROBLEM, f"nothing is answering at {page}, and the page has not been built", "Start the page in its own terminal: cd frontend, then npm run dev."


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="A check to run just before a live demonstration.")
    parser.add_argument("--offline", action="store_true", help="do not call the model")
    parser.add_argument("--reset", action="store_true", help="first move what is in the notes folder to a dated folder beside it")
    parser.add_argument("--page", default=PAGE, help=f"the address of the page (default: {PAGE})")
    options = parser.parse_args(arguments)

    problems = 0
    if options.reset:
        try:
            print(reset_notes())
        except CannotReset as error:
            print(error)
            problems += 1
        print()
    checks = [
        ("Tests", check_tests),
        ("Version", check_version),
        ("Git", check_git),
        ("Model", (lambda: (SKIPPED, "not called, because you asked for --offline", "")) if options.offline else check_model),
        ("Notes", check_notes),
        ("Page", lambda: check_page(page=options.page)),
    ]
    for name, check in checks:
        state, text, advice = check()
        problems += state == PROBLEM
        print(f"  {state:<8} {name:<8} {text}")
        if advice:
            print(f"  {'':<8} {'':<8} -> {advice}")
    print()
    if problems:
        print(f"NOT READY: {problems} problem{'' if problems == 1 else 's'} to put right. Run this again afterwards.")
        return 1
    print("READY. Start a new conversation, and keep your recording to hand all the same.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
