"""Checks that this machine is ready to run the project.

Run it from the top folder of the project:

    python setup_check.py        (Mac or Linux, before the virtual environment exists:  python3 setup_check.py)

Run it once before you install anything, to check the programs, and again
afterwards. It only looks; it changes nothing. It uses nothing outside Python's standard
library, so it works before you have installed anything. Each line says OK or
PROBLEM, and a PROBLEM line tells you what to do about it.
"""
from __future__ import annotations  # lets this file run on old Pythons, so it can tell you to upgrade

import importlib.util
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
problems = 0
warnings = 0


def ok(message: str) -> None:
    print(f"  OK       {message}")


def problem(message: str, fix: str) -> None:
    global problems
    problems += 1
    print(f"  PROBLEM  {message}\n           -> {fix}")


def warning(message: str, fix: str) -> None:
    global warnings
    warnings += 1
    print(f"  NOTE     {message}\n           -> {fix}")


def version_of(command: list) -> str | None:
    """Run a command such as ['node', '--version'] and return what it prints, or None."""
    program = shutil.which(command[0])
    if program is None:
        return None
    try:
        # shell=True is needed on Windows for commands that are .cmd files, such as npm.
        done = subprocess.run(
            " ".join(command) if os.name == "nt" else command,
            capture_output=True, text=True, timeout=30, shell=(os.name == "nt"),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return (done.stdout or done.stderr).strip().splitlines()[0] if (done.stdout or done.stderr).strip() else ""


def numbers(text: str) -> tuple:
    """'v20.11.1' -> (20, 11, 1)"""
    digits = "".join(ch if ch.isdigit() or ch == "." else " " for ch in text).split()
    if not digits:
        return ()
    return tuple(int(part) for part in digits[0].split(".") if part)


def port_is_free(port: int) -> bool:
    """True if nothing answers on this port. Both kinds of local address are tried,
    because some programs listen on one and some on the other."""
    for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(family, socket.SOCK_STREAM) as probe:
                probe.settimeout(0.5)
                if probe.connect_ex((address, port)) == 0:
                    return False
        except OSError:
            continue  # this machine does not have that kind of address
    return True


def read_env(name: str = ".env") -> dict | None:
    """Read a settings file. Returns None if it is not plain UTF-8 text."""
    path = ROOT / name
    if not path.exists():
        return {}
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in raw:
        return None  # saved as UTF-16, which the back end cannot read
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    try:
        # The same reader the back end uses, if it is installed yet.
        import io

        from dotenv import dotenv_values

        return {key: (value or "") for key, value in dotenv_values(stream=io.StringIO(text)).items()}
    except ImportError:
        pass
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            value = value.strip()
            if value[:1] in ("'", '"'):
                value = value[1:].split(value[0])[0]
            elif value.startswith("#"):
                value = ""  # nothing but a comment after the equals sign
            else:
                value = value.split(" #")[0].strip()
            values[key.strip()] = value
    return values


print("\n1. Programs you need")
# The project was tested on Python 3.10 and 3.13. The libraries it uses are published for 3.10 to 3.13.
if sys.version_info < (3, 10):
    problem(
        f"Python {sys.version.split()[0]} is too old",
        "Install Python 3.12 or 3.13 from python.org. If a .venv folder already exists, delete it "
        "(it remembers the old Python) and create it again with the new one. Then run this again.",
    )
elif sys.version_info >= (3, 14):
    warning(
        f"Python {sys.version.split()[0]} is newer than the versions this project was tested with (3.10 to 3.13)",
        "It may work. If installing the packages fails, install Python 3.12 or 3.13 from python.org, "
        "delete the .venv folder and create it again with that one.",
    )
elif sys.version_info < (3, 12):
    ok(f"Python {sys.version.split()[0]} (it works; 3.12 or 3.13 is recommended if you are installing afresh)")
else:
    ok(f"Python {sys.version.split()[0]}")

node = version_of(["node", "--version"])
if node is None:
    problem("Node.js was not found", "Install the LTS version from nodejs.org, then open a NEW terminal.")
elif numbers(node) and (numbers(node) >= (22, 12) or (20, 19) <= numbers(node) < (21,)):
    ok(f"Node.js {node}")
else:
    problem(f"Node.js {node} is too old or an unsupported version", "Install the current LTS version from nodejs.org. (What works: 20.19 or later within version 20, or 22.12 and anything later.)")

npm = version_of(["npm", "--version"])
if npm is None:
    problem("npm was not found", "It comes with Node.js. Reinstall Node.js from nodejs.org.")
else:
    ok(f"npm {npm}")

git = version_of(["git", "--version"])
if git is None:
    problem("Git was not found", "Install it from git-scm.com, then open a NEW terminal.")
else:
    ok(git)

print("\n2. The Python side")
in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
if in_venv:
    ok("A virtual environment is active")
else:
    warning(
        "No virtual environment is active",
        ("Activate it with:  " if (ROOT / ".venv").is_dir() else
         "Create one with:  " + ("python" if os.name == "nt" else "python3") + " -m venv .venv   then activate it with:  ")
        + (".venv\\Scripts\\activate" if os.name == "nt" else "source .venv/bin/activate"),
    )

needed = {"fastapi": "fastapi", "uvicorn": "uvicorn", "openai": "openai", "dotenv": "python-dotenv",
          "multipart": "python-multipart", "pypdf": "pypdf", "docx": "python-docx", "pytest": "pytest",
          "langchain": "langchain", "langchain_core": "langchain-core", "langchain_openai": "langchain-openai",
          "langgraph": "langgraph", "langchain_text_splitters": "langchain-text-splitters",
          "langchain_chroma": "langchain-chroma"}
missing = [package for module, package in needed.items() if importlib.util.find_spec(module) is None]
if missing:
    problem("Python packages are missing: " + ", ".join(missing),
            "With your virtual environment active, run:  pip install -r requirements.txt")
else:
    ok("All Python packages are installed")
    # Being installed is not the same as working. These are the libraries the agent is built
    # with: load them for real, so that a broken install shows up now and not in a lab.
    try:
        import langchain_core.messages  # noqa: F401
        import langchain_openai  # noqa: F401
        import langgraph.graph  # noqa: F401

        ok("LangChain and LangGraph load")
    except Exception as error:
        problem(f"LangChain or LangGraph is installed but does not load ({type(error).__name__}: {str(error)[:120]})",
                "With your virtual environment active, run:  pip install -r requirements-tested.txt   "
                "(the exact versions the project was tested with). See docs/SETUP.md.")
    # Chroma is the store the knowledge base uses from week 4. It is the one library here that
    # depends on parts of the machine, so it gets its own line.
    try:
        import langchain_chroma  # noqa: F401

        ok("Chroma loads (the store the knowledge base uses from week 4)")
    except Exception as error:
        warning(f"Chroma is installed but does not load on this machine ({type(error).__name__}: {str(error)[:120]})",
                "Everything up to week 3 works without it. From week 4 the agent falls back to a simpler store "
                "held in memory and says so when it starts. Show this line to your tutor.")

print("\n3. The web page side")
if (ROOT / "frontend" / "node_modules").is_dir():
    ok("The web page's packages are installed")
else:
    problem("The web page's packages are not installed", "Run:  cd frontend   then   npm install")

print("\n4. Your settings")
env = read_env()
if not (ROOT / ".env").exists():
    warning("There is no .env file yet", "Copy .env.example to .env. Until you do, the practice model is used, which is fine for today.")
elif env is None:
    problem(".env is not saved as plain UTF-8 text, so the back end cannot read it",
            "Delete it, copy .env.example to .env again, and edit it in VS Code. (Creating it with echo in PowerShell causes this.)")
elif env.get("OPENAI_API_KEY"):
    ok("A model key is set (it is not shown here)")
    if "MODEL" in env and not env["MODEL"]:
        warning("MODEL is empty in .env", "The default model name will be used. To choose one yourself, set MODEL in .env.")
    if env.get("ALLOW_REMOTE", "").lower() in ("1", "true", "yes"):
        warning("ALLOW_REMOTE is switched on while a real key is set",
                "Anyone on the same network can now use your agent and spend your budget. Remove ALLOW_REMOTE from .env.")
elif env.get("OPENAI_BASE_URL"):
    warning("OPENAI_BASE_URL is set but OPENAI_API_KEY is empty, so the practice model is used",
            "A model server on your own machine still needs some text as the key. Put any word after OPENAI_API_KEY=")
else:
    warning("No model key is set in .env", "The practice model will be used. See 'Your model key' in docs/SETUP.md for how to make one.")

example = read_env(".env.example")
if example and example.get("OPENAI_API_KEY"):
    problem("There is a key in .env.example, and that file IS uploaded to GitHub",
            "Move the key into .env and leave OPENAI_API_KEY= empty in .env.example. "
            "If it was ever committed, delete the key on the provider's website and make a new one.")

tracked = None
if git is not None and (ROOT / ".git").exists():
    try:
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", ".env"], cwd=ROOT,
                                 capture_output=True, text=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        tracked = None
if tracked:
    problem(".env is being tracked by Git, so your key would be uploaded",
            "Run:  git rm --cached .env   then commit. If it was ever pushed, delete the key on the provider's website and make a new one.")
elif tracked is False:
    ok(".env is not tracked by Git")

print("\n5. Ports")
for port, what in ((8000, "the Python back end"), (5173, "the web page")):
    if port_is_free(port):
        ok(f"Port {port} is free for {what}")
    else:
        warning(f"Port {port} is already in use",
                f"If {what} is already running, that is fine. Otherwise close the program that is using it.")

print()
if problems:
    print(f"{problems} problem(s) to fix. Fix them from the top, then run this again.")
    sys.exit(1)
print("Ready." + (f" ({warnings} note(s) above are worth reading.)" if warnings else ""))
