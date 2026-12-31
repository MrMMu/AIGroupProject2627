"""Settings for the back end.

Everything that changes between machines or teams is read from the file `.env`
in the top folder of the project (copy `.env.example` to `.env` to create it).
Nothing secret is ever written in the code itself.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# The top folder of the project (the one that holds README.md).
ROOT = Path(__file__).resolve().parents[2]

# Read .env if it exists. Values already set in the environment win.
try:
    load_dotenv(ROOT / ".env")
except UnicodeDecodeError:
    raise SystemExit(
        "The .env file could not be read because it is not saved as UTF-8 text. "
        "(This happens when it is created with echo in Windows PowerShell.) "
        "Delete it, copy .env.example to .env again, and edit it in VS Code."
    ) from None


def _number(name: str, default: str, kind=float):
    """Read a number from the settings, with a plain message if it is not one."""
    text = os.getenv(name, "").strip() or default
    try:
        return kind(text)
    except ValueError:
        raise SystemExit(f"{name} in your .env file must be a number, and it is '{text}'.") from None


# Your model key. Never print it, never commit it, never send it to the web page.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()

# Leave empty for OpenAI. Set it to use another provider that speaks the same
# protocol, for example a local model server.
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip()

# The name of the model to call. Providers retire old models, so this may need changing one day.
MODEL = os.getenv("MODEL", "").strip() or "gpt-6-luna"

# How much the model thinks before it answers. "none" is quick and cheap, and OpenAI requires it
# before gpt-6-luna may use tools through Chat Completions, which is how this project calls it.
# A line left empty in .env means: do not send the setting. It is sent to OpenAI only.
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "none").strip().lower()

# The model that turns text into a list of numbers (an embedding), used from week 4 to
# search by meaning. It is only called when a real model is in use: the practice model
# makes its own word-count vectors. Set it to mock to use those with a real model too.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "").strip() or "text-embedding-3-small"

# How many seconds to wait for one answer from the model before giving up.
MODEL_TIMEOUT = _number("MODEL_TIMEOUT", "60")

# Which model to use:
#   auto    the real model if a key is set, otherwise the practice model
#   openai  always the real model (fails with a clear message if there is no key)
#   mock    always the practice model, which needs no key and costs nothing
_requested = os.getenv("MODEL_PROVIDER", "").strip().lower() or "auto"  # a line left empty means auto
if _requested == "auto":
    MODEL_PROVIDER = "openai" if OPENAI_API_KEY else "mock"
else:
    MODEL_PROVIDER = _requested

# The agent stops after this many model calls in one turn, so a confused model
# cannot loop for ever and spend your budget.
MAX_STEPS = _number("MAX_STEPS", "6", int)

# The back end only answers requests addressed to this computer (localhost).
# ALLOW_REMOTE=1 switches that check off. Do not do it while a real key is set:
# anyone on the same network could then use your agent and spend your budget.
ALLOW_REMOTE = os.getenv("ALLOW_REMOTE", "").strip().lower() in ("1", "true", "yes")

# Where things live.
DATA_DIR = ROOT / "data"
NOTES_DIR = ROOT / "notes"
LOG_DB = Path(os.getenv("LOG_DB", str(ROOT / "logs" / "agent_log.sqlite3")))
# The knowledge base's store (from week 4): the guidance documents cut into passages, with
# the numbers that let them be searched by meaning. It is made from the documents, and made
# again when they change, so it is not uploaded to GitHub and can be deleted at any time.
KNOWLEDGE_STORE = Path(os.getenv("KNOWLEDGE_STORE", str(ROOT / "knowledge_store")))

# Uploaded CVs: size limit for the file, and how much of its text is passed to the model.
MAX_CV_BYTES = 2 * 1024 * 1024
MAX_CV_UNPACKED_BYTES = 20 * 1024 * 1024  # a Word file is a zip: this is its size once unpacked
MAX_CV_CHARS = 12000
