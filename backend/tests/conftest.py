"""Shared set-up for the tests.

The tests always use the practice model, a throwaway log file and a throwaway
folder for the knowledge base, so they cost nothing and never touch your real
log or anything else in your project. Run them from the backend folder:

    python -m pytest -q
"""
import atexit
import importlib.util
import os
import shutil
import sys
import tempfile
from pathlib import Path

# A folder for what the tests write, removed again when they finish.
_throwaway = Path(tempfile.mkdtemp())
atexit.register(shutil.rmtree, _throwaway, ignore_errors=True)

# These must be set before the app is imported, because config.py reads them once.
os.environ["MODEL_PROVIDER"] = "mock"
os.environ["OPENAI_API_KEY"] = ""
os.environ["LOG_DB"] = str(_throwaway / "test_log.sqlite3")
os.environ["KNOWLEDGE_STORE"] = str(_throwaway / "knowledge_store")

# Let "import app" work when pytest is started from the backend folder or the top folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from langchain_core.language_models.chat_models import BaseChatModel  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402
from langchain_core.outputs import ChatGeneration, ChatResult  # noqa: E402
from langchain_core.runnables import RunnableLambda  # noqa: E402

from app import agent, config, llm, practice_model  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def own_knowledge_store(tmp_path, monkeypatch):
    """Every test gets an empty folder of its own for the knowledge base's store (week 4),
    so that no test finds what an earlier one left behind."""
    monkeypatch.setattr(config, "KNOWLEDGE_STORE", tmp_path / "knowledge_store")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A test version of the web server, with notes written to a temporary folder."""
    monkeypatch.setattr(config, "NOTES_DIR", tmp_path / "notes")
    monkeypatch.setattr(config, "MODEL_PROVIDER", "mock")
    agent.SESSIONS.clear()
    return TestClient(app)


@pytest.fixture()
def log(tmp_path, monkeypatch):
    """An empty log file for the length of one test, so that a test can read back exactly what
    it caused. Name it before session_id in a test's arguments if the start of the session
    should be in it too."""
    path = tmp_path / "log.sqlite3"
    monkeypatch.setattr(config, "LOG_DB", path)
    return path


@pytest.fixture()
def session_id(client):
    return client.post("/api/session", json={"participant_code": "P01"}).json()["session_id"]


def needs_tools(*names) -> None:
    """Skip the test that calls this until the agent has these tools. The labs add them:
    get_todays_date in week 3 and save_note in week 5. From then on the test runs."""
    have = []
    if importlib.util.find_spec("app.tools") is not None:
        from app import tools

        have = [tool.name for tool in tools.TOOLS]
    missing = [name for name in names if name not in have]
    if missing:
        pytest.skip(f"waits for a tool that a later lab adds: {', '.join(missing)}")


class ScriptedModel(BaseChatModel):
    """A model for tests that says exactly what the test tells it to.

    It is given a list of replies and plays them back, one for each call. A reply
    can be text, a whole AIMessage (for example one that asks for a tool), an
    error to raise, or a function that is given the messages and returns any of
    those. The last reply is used again for every call after the list runs out.
    Every call's messages are kept in .calls, so a test can check what was sent.
    """

    script: list = []
    calls: list = []
    tools: list = []

    @property
    def _llm_type(self) -> str:
        return "scripted-model-for-tests"

    def bind_tools(self, tools, **kwargs):
        self.tools = list(tools)
        return self

    def _next(self, messages):
        """The next reply in the script. An error in the script is raised here."""
        self.calls.append(list(messages))
        reply = self.script[min(len(self.calls), len(self.script)) - 1]
        if callable(reply) and not isinstance(reply, type):
            reply = reply(messages)
        if isinstance(reply, BaseException):
            raise reply
        return reply

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        reply = self._next(messages)
        if isinstance(reply, str):
            reply = AIMessage(content=reply)
        return ChatResult(generations=[ChatGeneration(message=reply.model_copy())])

    def with_structured_output(self, schema, **kwargs):
        """Does what a real model's structured output does with the next reply in the script:
        text is read as JSON and checked against the class (a bad answer raises, as it does
        with a real model); anything else, such as None, is handed back as it is."""

        def build(value):
            reply = self._next(practice_model.as_messages(value))
            return schema.model_validate_json(reply) if isinstance(reply, str) else reply

        return RunnableLambda(build)


@pytest.fixture()
def scripted(monkeypatch):
    """Put a ScriptedModel in the place of the real model:  model = scripted("first reply", "second")"""

    def use(*replies):
        model = ScriptedModel(script=list(replies))
        monkeypatch.setattr(llm, "chat_model", lambda: model)
        return model

    return use
