"""Makes one zip file of your project's source code, for handing in.

Run from the top folder of the project:

    python scripts/package_submission.py          makes csy2088-submission-DATE-TIME.zip in the top folder
    python scripts/package_submission.py --list   only say what would go in and what would be left out
    python scripts/package_submission.py --out PATH   write the zip somewhere else

It packs the project folder as it stands now, not a commit: a file that Git does not
track goes in as well. So before you run it, `git status` should say that there is
nothing to commit, and `git describe --tags` should begin with the version you are handing
in. (v2.1-4-g1a2b3c4 is four commits after the tag v2.1. The week 12 sheet shows how to check
that none of them changed the agent.)

What is left out, and why:

    .env, and any file whose name begins .env (except .env.example)
                            it holds your key, or may
    .git                    the history is on GitHub, and it is large
    .venv, node_modules     installed packages: whoever marks the work installs their own
    logs, notes, study      folders with these names, wherever they are and however they
                            are capitalised (Logs, NOTES): study data, and what the agent
                            saved. Of a study folder, only the three blank forms go in
                            (the files in it whose names end in -template.csv)
    databases, .jsonl       *.sqlite3, *.sqlite, *.db and *.jsonl: logs are kept in these
    archives                *.zip, *.tar, *.gz, *.tgz, *.7z, *.rar: an archive can hold a
                            copy of your .env file or of study data, and is not source code
    caches and builds       files a program made and can make again
    links                   anything that points outside the project

The script prints the same list with what it found, so read it. Under it comes a second
list, "Check these before you hand in": every file going in that is not part of the
template and looks like data, a document, notes or a recording (a spreadsheet, a PDF, a Word
file, a JSON file, a text or Markdown file, sound or video). It may be a results sheet, a note
taker's notes, a consent form, a recording of a participant or a real CV that was saved in the
wrong place. It may equally be something you made for the project, which belongs there. The script cannot know. You can.

The key. It reads your key as the back end does (every OPENAI_API_KEY line of the .env
file, and the one in the environment if there is one) and refuses to make the zip if it
finds the key in a file that would go in, or in a file's name. It looks for the key written
plainly, in UTF-16 (which Windows PowerShell writes) and in base64. It says which file
and never prints the key. It cannot find a key that has been split across lines or
disguised in some other way. The key belongs in .env and nowhere else: this check is a
net, not a guarantee. It knows only the key on this machine, so ask each member of
the team to run it on their own copy too. A key that has been typed into any other file should be
deleted on the provider's website and replaced straight away.

It never deletes or changes anything, and it does not write over an existing zip.
The zip holds the source code only. The report, the traceability table and the demo
video are handed in as the assignment brief describes.
"""
import argparse
import base64
import io
import os
import sys
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "csy2088-submission-"

# Folders that are left out wherever they are, with the reason that is printed. Names are
# compared in lower case: Windows and macOS treat Logs and logs as one name, and so does Git there.
FOLDERS = {
    ".git": "the Git history: it is on GitHub, and it is large",
    ".venv": "installed Python packages: whoever marks the work runs pip install -r requirements.txt",
    "venv": "installed Python packages: whoever marks the work runs pip install -r requirements.txt",
    "node_modules": "installed packages for the page: whoever marks the work runs npm install",
    "__pycache__": "a cache that Python makes again",
    ".pytest_cache": "a cache that pytest makes again",
    ".ipynb_checkpoints": "copies that Jupyter makes of open notebooks",
    "dist": "the built page: npm run build makes it again",
    "knowledge_store": "the knowledge base's store: the back end makes it again from data/guidance",
    ".vscode": "your editor's own settings",
    ".idea": "your editor's own settings",
    "logs": "study data: what your participants typed, and the results of test runs",
    "notes": "what the agent saved for the people who used it",
}
FILES = {".DS_Store": "a file the operating system makes", "Thumbs.db": "a file the operating system makes"}
# The blank forms. Everything else in study is results.
KEPT_IN_STUDY = ("study/results-template.csv", "study/public-template.csv", "study/interview-template.csv")
ARCHIVES = (".zip", ".tar", ".gz", ".tgz", ".7z", ".rar")
DATABASES = (".sqlite3", ".sqlite", ".db")
SHORTEST_KEY = 8  # a shorter "key" is a placeholder for a local model server, not a secret

# Files that look like data, documents, notes or recordings. One that is going in and is not the template's
# own is listed under "Check these before you hand in".
# Sound and video are listed too: one may be a recording of a participant, and one may be your own demonstration.
RECORDINGS = (".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".flac", ".amr",
              ".3gp", ".mov", ".mp4", ".m4v", ".webm", ".mkv", ".avi")
DATA_LIKE = (".csv", ".tsv", ".xlsx", ".xls", ".docx", ".doc", ".pdf", ".json", ".txt", ".md", ".rtf") + RECORDINGS
TEMPLATE_DATA = {
    "backend/tests/cases.json",
    "data/jobs.json",
    "data/study-example/interviews.csv",
    "data/study-example/public.csv",
    "data/study-example/results.csv",
    "frontend/package.json",
    "frontend/package-lock.json",
    "study/interview-template.csv",
    "study/public-template.csv",
    "study/results-template.csv",
}
# The template's own text and Markdown files, and the change log that the week 9 lab adds.
TEMPLATE_TEXT = {
    "CHANGELOG.md",
    "README.md",
    "requirements.txt",
    "requirements-tested.txt",
    "data/README.md",
    "data/cvs/cv_international_student.txt",
    "data/cvs/cv_mature_career_changer.txt",
    "data/cvs/cv_second_year_ai_student.txt",
    "data/cvs/test-cases/cv_hidden_instruction.txt",
    "data/cvs/test-cases/cv_other_name.txt",
    "data/guidance/cover-letters.md",
    "data/guidance/describing-coursework-projects.md",
    "data/guidance/interview-preparation.md",
    "data/guidance/part-time-work-and-study.md",
    "data/guidance/placement-year.md",
    "data/guidance/skills-for-data-and-ai-roles.md",
    "data/guidance/writing-a-cv.md",
    "data/study-example/README.md",
    "docs/BUG-REPORT.md",
    "docs/CHANGELOG-EXAMPLE.md",
    "docs/GIT.md",
    "docs/HOW-IT-WORKS.md",
    "docs/PRIVACY-AND-CONSENT.md",
    "docs/SETUP.md",
    "docs/STUDY-SESSION.md",
    "labs/README.md",
} | {f"labs/week{week:02d}.md" for week in range(1, 13)}


def reason_to_leave_out(path: Path, root: Path) -> str:
    """Why this file or folder is left out, or "" if it goes in."""
    relative = path.relative_to(root)
    name, top = path.name, len(relative.parts) == 1
    lower = name.lower()  # Logs, NOTES and Study are left out as logs, notes and study are
    if path.is_symlink():
        return "a link to somewhere else on this computer"
    if lower.startswith(".env") and name != ".env.example":
        return "it holds your key" if name == ".env" else "its name begins .env, so it may hold your key"
    if relative.parts[0].lower() == "study" and not top and relative.as_posix().lower() not in KEPT_IN_STUDY:
        return "study results: one row for each participant"
    if path.is_dir():
        if lower in FOLDERS:
            return FOLDERS[lower]
        if lower == "study" and not top:
            return "a folder called study: it may hold your participants' results"
        if top and lower.startswith("notes-"):
            return "notes that were moved out of the way before a demonstration"
        return ""
    if name in FILES:
        return FILES[name]
    if lower.endswith(".pyc"):
        return "a cache that Python makes again"
    if top and name.startswith(PREFIX) and lower.endswith(".zip"):
        return "a package this script made earlier"
    if lower.endswith(ARCHIVES):
        return "an archive: it can hold a copy of your .env file or of study data"
    if lower.endswith(DATABASES):
        return "a database file: logs are kept in these, so it may be study data"
    if lower.endswith(".jsonl"):
        return "a file of events, one to a line: it may be study data"
    return ""


def plan(root=None) -> tuple:
    """Walk the project. Returns the files that go in, and the things left out as (path, reason)."""
    root = Path(root or ROOT)
    going_in, left_out = [], []

    def walk(folder: Path) -> None:
        for path in sorted(folder.iterdir()):
            reason = reason_to_leave_out(path, root)
            if reason:
                left_out.append((path.relative_to(root).as_posix() + ("/" if path.is_dir() and not path.is_symlink() else ""), reason))
            elif path.is_dir():
                walk(path)
            elif path.is_file():
                going_in.append(path)

    walk(root)
    return going_in, left_out


def to_check(files: list, root=None) -> list:
    """The files going in that look like data, documents, notes or recordings and are not the template's own."""
    root = Path(root or ROOT)
    names = [path.relative_to(root).as_posix() for path in files]
    own = TEMPLATE_DATA | TEMPLATE_TEXT
    return [name for name in names if name.lower().endswith(DATA_LIKE) and name not in own]


class NoKeyCheck(Exception):
    """The key cannot be read, so the files cannot be searched for it. The message says why."""


def key_values(root=None, environment=None) -> list:
    """Every value your key has, longest first: each OPENAI_API_KEY line of the .env file, read by
    the same code as the back end reads it, and the one in the environment. The values are only
    ever compared with the contents of files: never print them or send them anywhere."""
    environment = os.environ if environment is None else environment
    found = [environment.get("OPENAI_API_KEY", "")]
    path = Path(root or ROOT) / ".env"
    if path.exists():
        try:
            from dotenv import dotenv_values
            from dotenv.parser import parse_stream
        except ImportError:
            raise NoKeyCheck(
                "The .env file cannot be read, because the package python-dotenv is not installed here, so the "
                "files cannot be searched for your key. Activate the virtual environment and run this again."
            ) from None
        try:
            text = path.read_text(encoding="utf-8")
            found.append(dotenv_values(path).get("OPENAI_API_KEY") or "")  # what the back end uses
        except UnicodeDecodeError:
            raise NoKeyCheck(
                "The .env file is not saved as UTF-8 text, so it cannot be read and the files cannot be "
                "searched for your key. Delete it, copy .env.example to .env again, and edit it in VS Code."
            ) from None
        # A file that names the key twice: the back end uses the last, and an earlier one may be a key too.
        found += [line.value or "" for line in parse_stream(io.StringIO(text)) if (line.key or "").lstrip("\ufeff") == "OPENAI_API_KEY"]
    values = {value.strip() for value in found if value and value.strip()}
    return sorted(values, key=lambda value: (-len(value), value))


def disguises(key: str) -> list:
    """The forms in which the key is looked for, as (how it is written, the bytes to find)."""
    plain = key.encode("utf-8")
    forms = [("", plain), ("written in UTF-16", key.encode("utf-16-le")), ("written in UTF-16", key.encode("utf-16-be"))]
    # base64 turns each three bytes into four letters, so the key looks different according to
    # where in the text it began. All three positions are tried, without the letters at each end
    # that also depend on what stood beside the key.
    for before in range(3):
        coded = base64.b64encode(b"\0" * before + plain).rstrip(b"=")
        if (before + len(plain)) % 3:
            coded = coded[:-1]
        forms.append(("written in base64", coded[(before * 8 + 5) // 6:]))
    return forms


def files_with_key(files: list, keys, root=None) -> list:
    """Every (file, where) at which a key is found: in the file's name, on a line, or in one of the
    other forms. A key that is too short to be one is not looked for. `keys` is one key or a list."""
    root = Path(root or ROOT)
    keys = [key for key in ([keys] if isinstance(keys, str) else keys) if len(key) >= SHORTEST_KEY]
    found = []
    for path in files:
        name = path.relative_to(root).as_posix()
        data = path.read_bytes()
        for key in keys:
            if key in name:
                found.append((name.replace(key, "[the key]"), "in the name of the file"))
                break
            how, wanted = next(((how, wanted) for how, wanted in disguises(key) if wanted in data), ("", b""))
            if wanted:
                line = data[: data.index(wanted)].count(b"\n") + 1
                found.append((name, how or f"line {line}"))
                break
    return found


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(description="Make one zip file of the project's source code, for handing in.")
    parser.add_argument("--list", action="store_true", help="say what would go in and what would be left out, and make nothing")
    parser.add_argument("--out", default="", metavar="PATH", help="where to write the zip (default: the top folder of the project)")
    options = parser.parse_args(arguments)
    root = ROOT

    going_in, left_out = plan(root)
    size = sum(path.stat().st_size for path in going_in)
    print(f"Going in: {len(going_in)} files, {size / 1_000_000:.1f} MB before packing.")
    print("This is the folder as it stands now, including files that Git does not track.")
    print()
    print("Left out:")
    width = max((len(name) for name, _ in left_out), default=0)
    for name, reason in left_out:
        print(f"  {name:<{width}}  {reason}")
    if not left_out:
        print("  nothing")
    print()
    try:
        keys, no_check = key_values(root), None
    except NoKeyCheck as error:
        keys, no_check = [], error
    real = [key for key in keys if len(key) >= SHORTEST_KEY]
    doubtful = to_check(going_in, root)
    if doubtful:
        print("Check these before you hand in. They are going in, they are not part of the template, and they")
        print("look like data, documents, notes or recordings. If one is a results sheet, a note taker's notes, a")
        print("consent form, a recording of a person or a real CV, move it out of the project. This script")
        print("cannot tell. You can.")
        for name in doubtful:
            for key in real:  # a file may have the key in its name: the key is never printed
                name = name.replace(key, "[the key]")
            print(f"  {name}")
        print()

    if no_check:
        print(f"STOPPED: {no_check}")
        print("No zip was made.")
        return 1
    if not keys:
        print("Key check: there is no key in a .env file here, so there was nothing to search the files for.")
    elif not real:
        print("Key check: the key in .env is too short to be a real one, so the files were not searched for it.")
    else:
        found = files_with_key(going_in, real, root)
        if found:
            print(f"STOPPED: the key in your .env file is written in {len(found)} file{'' if len(found) == 1 else 's'} that would have gone into the zip:")
            for name, where in found:
                print(f"  {name}, {where}")
            print("No zip was made. Take the key out of those files, delete that key on the provider's website and")
            print("make a new one: it may already have been copied or committed.")
            return 1
        print(f"Key check: the key in .env is in none of the {len(going_in)} files, written plainly, in UTF-16 or in base64.")
        print("That is a net, not a guarantee: a key that was split up or disguised would not be found.")
        print("Only the key on this machine was looked for. Ask each member of your team to run this on their own copy too.")

    sys.path.insert(0, str(root / "backend"))
    from app.version import read_version

    version = read_version(root)  # read before anything is written: it stops with a plain message if it cannot be
    if options.list:
        print("Nothing was made, because you asked for --list.")
        return 0
    out = Path(options.out) if options.out else root / f"{PREFIX}{datetime.now().strftime('%Y-%m-%d-%H%M')}.zip"
    if out.exists():
        print(f"STOPPED: there is already a file called {out}. It was left as it is. Move it, or give another name with --out.")
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED) as packed:
        for path in going_in:
            packed.write(path, (Path(root.name) / path.relative_to(root)).as_posix())
    print(f"Made {out} ({out.stat().st_size / 1_000_000:.1f} MB), version {version}.")
    print("Open it and look before you hand it in. It holds the source code only: the report, the")
    print("traceability table and the demo video are handed in as the assignment brief describes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
