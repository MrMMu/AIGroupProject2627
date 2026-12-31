"""Shared set-up for the notebooks. It reads your settings and gives you a model.

    from helper import client, MODEL, show             # notebooks 1 and 2: the plain openai library
    from helper import chat_model, embeddings, show    # notebooks 3 to 5: LangChain

With your key in the file .env (in the top folder of the project, the
same one the back end uses) these are the real thing, and every call costs a
little. With no key they are the practice model: every notebook still runs from
top to bottom, at no cost, and every answer begins "[practice model]". The key
is never printed.
"""
import functools
import json
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

try:
    from langchain_core.messages import AIMessage
    from openai import OpenAI
    from openai.types.chat import ChatCompletion

    from app import config, llm, practice_model
except ImportError as error:
    raise SystemExit(
        f"This notebook is running with {sys.executable}\n"
        "which does not have the project's packages installed.\n"
        "In Visual Studio Code: click the kernel name at the top right and choose the project's .venv.\n"
        "In Jupyter: with the virtual environment active, run this once in a terminal, then pick the\n"
        "'csy2088' kernel from the Kernel menu:\n"
        "    python -m ipykernel install --user --name csy2088 --display-name csy2088"
    ) from error

# A notebook must never write into your team's real log, notes or knowledge base.
# Anything the back end's code records while a notebook runs goes to a throwaway folder.
SCRATCH = Path(tempfile.mkdtemp(prefix="csy2088-notebook-"))
config.LOG_DB = SCRATCH / "notebook_log.sqlite3"
config.NOTES_DIR = SCRATCH / "notes"
config.KNOWLEDGE_STORE = SCRATCH / "knowledge_store"

# True when a real model answers, False when the practice model does.
REAL = config.MODEL_PROVIDER != "mock"

# The name of the model in use, to pass to the plain openai library.
MODEL = config.MODEL if REAL else "practice-model"


def chat_model():
    """The chat model as a LangChain object: ChatOpenAI with a key, the practice model without."""
    return llm.chat_model()


def embeddings():
    """The embedding model as a LangChain object: real with a key, word counts without."""
    return llm.embeddings()


def show(value) -> None:
    """Print a list or dictionary neatly."""
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


class _PracticeClient:
    """Stands in for the openai library's client when there is no key.

    It takes the same call, client.chat.completions.create(model=..., messages=...),
    and gives back the same kind of object, but the answer comes from the practice
    model in backend/app/practice_model.py. Nothing is sent anywhere.
    """

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, *, model, messages, tools=None, response_format=None, **_ignored):
        asked = practice_model.as_messages([{**message, "content": message.get("content") or ""} for message in messages])
        practice = practice_model.PracticeChatModel().bind_tools(tools or [])
        if (response_format or {}).get("type") == "json_object":
            practice_model.check_request(asked, practice.tools)
            reply = practice._count(asked, AIMessage(content=practice_model.json_mode_reply(asked)))
        else:
            reply = practice.invoke(asked)
        message = {"role": "assistant", "content": practice_model.text_of(reply) or None}
        if reply.tool_calls:
            message["tool_calls"] = [
                {"id": call["id"], "type": "function", "function": {"name": call["name"], "arguments": json.dumps(call["args"])}}
                for call in reply.tool_calls
            ]
        counts = reply.usage_metadata
        return ChatCompletion.model_validate(
            {
                "id": "practice",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": model,
                "choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if reply.tool_calls else "stop"}],
                "usage": {
                    "prompt_tokens": counts["input_tokens"],
                    "completion_tokens": counts["output_tokens"],
                    "total_tokens": counts["total_tokens"],
                },
            }
        )


if REAL:
    # timeout: give up on a call after a while, so a stalled provider cannot hang the notebook.
    client = OpenAI(
        api_key=config.OPENAI_API_KEY,
        timeout=config.MODEL_TIMEOUT,
        max_retries=0,
        **({"base_url": config.OPENAI_BASE_URL} if config.OPENAI_BASE_URL else {}),
    )
    if config.REASONING_EFFORT and not config.OPENAI_BASE_URL:
        # The same setting as the back end uses (see .env.example), sent with every call.
        client.chat.completions.create = functools.partial(client.chat.completions.create, reasoning_effort=config.REASONING_EFFORT)
    print(f"Using a real model: {MODEL}. Every call costs a little.")
else:
    client = _PracticeClient()
    print("Using the practice model: no key, no cost. It is not a language model, so read its answers as a demonstration of the plumbing.")
