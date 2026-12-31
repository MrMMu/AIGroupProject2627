"""Which version of the agent this is.

The file VERSION in the top folder of the project holds one line, for example study-1.
Everything that needs the version reads it with read_version below: the back end (from
the week 7 lab), scripts/run_cases.py and scripts/demo_check.py. It is one function so
that the three can never disagree about which version is running.
"""
from pathlib import Path

DEV = "dev"  # what a project is called until its team gives a version a name


def read_version(root) -> str:
    """The first line of the file VERSION in the folder `root` that is not blank.

    "dev" if there is no such file, or if it is empty. Blank lines before that line are
    passed over, nothing after it counts, and spaces around it are dropped. A file that
    is not UTF-8 text stops the program with a plain message, as a .env file that cannot
    be read does.
    """
    path = Path(root) / "VERSION"
    if not path.exists():
        return DEV
    unreadable = SystemExit(
        "The VERSION file could not be read because it is not saved as UTF-8 text. "
        "(This happens when it is written with echo in Windows PowerShell.) "
        "Open the project in VS Code and type its one line again there, for example study-1."
    )
    try:
        text = path.read_text(encoding="utf-8-sig")  # -sig: an invisible mark some editors put first is dropped
    except UnicodeDecodeError:
        raise unreadable from None
    if "\0" in text:  # UTF-16 without that mark reads as text with a NUL character after every letter
        raise unreadable
    lines = text.strip().splitlines()
    return lines[0].strip() if lines else DEV
