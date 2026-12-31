# Week 3 lab: LangChain, a first tool, and a job search

**You will build:** the step from chatbot to agent. Your instructions become a LangChain prompt
template, the model is given tools (first a tiny one, then a search of the sample job
listings), and you write the loop that lets the model use them.

**Why:** a model on its own will happily invent vacancies. A tool lets it look things up, and
lets you show the user where an answer came from. And you write the loop by hand, once, so that
when a library runs it for you in week 5 you know what it is doing.

**Before you start:** work through `notebooks/03_langchain.ipynb`, which runs without a key,
and read `backend/app/agent.py` again: you are about to replace it. Pull your team's
repository and make sure the app runs.

**If time runs short:** steps 1 to 6 are the core. Step 7 needs your key and can wait
until you have one. In step 8, paste both test files and run them even if you have no time to
read them: they are what tells you that a later change has broken something.

Four words from LangChain are used on this sheet. Each is explained where it first appears: a
**tool**, a **prompt template**, a **chain** and **binding** tools to a model.

## Step 1. The smallest possible tool

A **tool** is an ordinary Python function that the model is allowed to ask for. The model never
runs anything itself. It replies "please call this function with these arguments", your code
runs the function, and the result goes back to the model as another message.

Create a new folder, `backend/app/tools`, and in it a new file, `basics.py`:

```python
"""Week 3: the smallest possible tool.

A tool is an ordinary Python function that the model is allowed to ask for.
Putting @tool above a function turns it into a LangChain tool: an object with
a name (the function's name), a description (its docstring) and a description
of its arguments (its type hints). Those three things are all the model ever
sees of it, so the docstring is written for the model, as carefully as a prompt.
"""
from datetime import date

from langchain_core.tools import tool


@tool
def get_todays_date() -> str:
    """Returns today's date. Use this whenever the answer depends on the date, for example to work out how long is left before a deadline."""
    # A language model does not know what day it is, which matters a great deal for deadlines.
    return date.today().strftime("%A %d %B %Y")
```

Try it. From the `backend` folder, with the virtual environment active:

```
python -c "from app.tools.basics import get_todays_date as t; print(t.name, '|', t.args, '|', t.description)"
```

**You should see:**

```
get_todays_date | {} | Returns today's date. Use this whenever the answer depends on the date, for example to work out how long is left before a deadline.
```

Those three things are all a model is ever told about a tool: its name, the arguments it takes
(none here), and its description, which is the function's docstring. So a docstring on a tool
is written for the model, as carefully as a prompt.

## Step 2. The job search tools

Open `data/jobs.json` and `data/README.md`. Note the fields each listing has.

Create `backend/app/tools/jobs.py`:

```python
"""Week 3: two tools that search the sample job listings.

The search is deliberately simple: it counts how many of the words in the query
appear in each listing, which is the bag-of-words idea from week 1. It has the
same weaknesses you saw there. Improving it is part of the lab.
"""
import json
import re

from langchain_core.tools import tool

from .. import config

JOB_TYPES = ["placement", "graduate", "internship", "part-time", "apprenticeship"]

# Very common words that say nothing about a job.
IGNORED = {"a", "an", "and", "the", "in", "of", "for", "to", "with", "on", "at", "or", "job", "jobs"}

# How many listings one search returns at most. Each is sent to the model, and then sent
# again on every later call in the conversation, so more listings cost more.
MAX_RESULTS = 5

NO_MATCH = "No listings matched. Tell the student that nothing was found; do not invent one."


def load_jobs() -> list:
    return json.loads((config.DATA_DIR / "jobs.json").read_text(encoding="utf-8"))


def _words(text: str) -> list:
    """The words in a piece of text, in lower case, without the very common ones.
    Short words are kept, because 'AI', 'ML' and 'UX' matter here."""
    return [word for word in re.findall(r"[a-z0-9+#]+", text.lower()) if word not in IGNORED]


@tool
def search_jobs(query: str, job_type: str | None = None, location: str | None = None) -> list | str:
    """Searches the job listings and returns up to five that match, best match first.
    Use this whenever the student asks what jobs, placements or internships are available.
    Never describe a vacancy that did not come from this tool.

    query: words describing the work or skills wanted, for example 'python data analysis'.
    job_type: only return this type of job. One of: placement, graduate, internship,
        part-time, apprenticeship. Leave out to search every type.
    location: only return jobs in this town. Leave out to search everywhere.
    """
    wanted = _words(query)
    # A model may write "Placement", or send nothing at all for an argument it does not use.
    job_type = (job_type or "").strip().lower()
    location = (location or "").strip().lower()
    if job_type and job_type not in JOB_TYPES:
        return f"There is no job type '{job_type}'. The types are: {', '.join(JOB_TYPES)}."
    scored = []
    for job in load_jobs():
        if job_type and job["type"] != job_type:
            continue
        if location and location not in job["location"].lower():
            continue
        text = _words(" ".join([job["title"], job["description"], " ".join(job["skills"])]))
        score = sum(text.count(word) for word in wanted)
        if score > 0:
            scored.append((score, job))

    if not scored:
        return NO_MATCH
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "id": job["id"],
            "title": job["title"],
            "employer": job["employer"],
            "location": job["location"],
            "type": job["type"],
            "closing_date": job["closing_date"],
        }
        for _, job in scored[:MAX_RESULTS]
    ]


@tool
def get_job(job_id: str) -> dict | str:
    """Returns the full details of one job listing, given its id (for example J007).
    Use this after search_jobs when the student wants to know more about a listing."""
    for job in load_jobs():
        if job["id"].lower() == job_id.strip().lower():
            return job
    return f"There is no listing with the id {job_id}."
```

Things to notice:

- The docstring says what the tool does, **when to use it**, and what each argument means. The
  type hints (`query: str`) tell the model what kind of value to send.
- `job_type: str | None = None` means the argument may be left out. A model sometimes sends
  nothing at all for an argument it does not use, and this accepts that.
- When nothing matches, the tool says so in a plain sentence. An empty answer invites the model
  to fill the gap with an invention.
- The tool returns a short version of each listing, not the whole record: everything a tool
  returns is sent to the model, and paid for, on every later call in the conversation.

Try it:

```
python -c "from app.tools.jobs import search_jobs; print([job['id'] for job in search_jobs.invoke({'query': 'sql dashboards', 'job_type': 'placement'})])"
```

**You should see** `['J001', 'J007', 'J008']`: the three placements that mention SQL or dashboards,
best match first. `.invoke` with a dictionary of arguments is how a LangChain tool is run.

## Step 3. The list of tools, and a safety net

Create `backend/app/tools/__init__.py`:

```python
"""The agent's tools.

A tool is an ordinary Python function that the model is allowed to ask for.
The model never runs anything itself: it replies "please call this function
with these arguments", your code runs the function, and the result goes back
to the model as another message (a ToolMessage).

To add a tool of your own:
  1. Create a new file in this folder, for example events.py.
  2. Write a function with @tool above it (copy the pattern in basics.py or jobs.py).
  3. Import it below, and add it to TOOLS.
"""
from langchain_core.messages import ToolMessage
from pydantic import ValidationError

from .basics import get_todays_date
from .jobs import get_job, search_jobs

# The tools the agent may use. The model is sent the name and description of every tool
# in this list on every call, so each one you add costs a little on every message.
TOOLS = [get_todays_date, search_jobs, get_job]


def by_name(name: str):
    """The tool with this name, or None if there is no such tool."""
    return next((tool for tool in TOOLS if tool.name == name), None)


def requested(reply) -> list:
    """Every tool request in a model's reply.

    LangChain reads the requests into reply.tool_calls, each a dictionary with a "name",
    the arguments as "args" and an "id". A request whose arguments were not valid JSON is
    filed under reply.invalid_tool_calls. It is returned here too, because it must still
    be answered: a provider rejects a conversation in which a request has no answer.
    """
    return [*reply.tool_calls, *reply.invalid_tool_calls]


def run(call: dict) -> ToolMessage:
    """Run one tool request and return the ToolMessage that answers it.

    Never raises. A tool that does not exist, arguments that do not fit, and a tool
    that fails are each reported back as text, so that the model can read what went
    wrong and try something else, and so that every request gets its answer.
    """
    name = call["name"]

    def answer(text: str) -> ToolMessage:
        return ToolMessage(content=text, tool_call_id=call["id"], name=name)

    if call.get("type") == "invalid_tool_call":
        return answer(f"Error: the arguments for '{name}' could not be read. They must be a JSON object.")
    selected = by_name(name)
    if selected is None:
        return answer(f"Error: there is no tool called '{name}'.")
    try:
        # Given the whole request, a LangChain tool checks the arguments against the
        # function's type hints, runs the function, and wraps the result in a ToolMessage.
        return selected.invoke({**call, "type": "tool_call"})
    except ValidationError as error:
        problems = "; ".join(f"{'.'.join(str(part) for part in problem['loc'])}: {problem['msg']}" for problem in error.errors())
        return answer(f"Error: wrong arguments for '{name}': {problems}")
    except Exception as error:  # a tool must never crash the agent
        return answer(f"Error: '{name}' failed: {error}")
```

`TOOLS` is the list of tools your agent may use. `run` is the safety net: whatever goes wrong
with a tool request, the model gets an answer in words and the agent does not crash. Try it
with a request that leaves out the argument `get_job` needs:

```
python -c "from app import tools; print(tools.run({'name': 'get_job', 'args': {}, 'id': 'call_1'}).content)"
```

**You should see** `Error: wrong arguments for 'get_job': job_id: Field required`.

## Step 4. The instructions become a prompt template

A **prompt template** is a piece of text with named blanks in it, and a function that fills
them in. It lets you keep the parts of your instructions that change (who the agent is for,
how it should speak) apart from the parts that do not.

In `backend/app/prompts.py`, replace everything above the line `def cv_context` with this.
You rewrote `SYSTEM_PROMPT` in week 1: carry your own words over into `STUDENTS`, `STYLE` and
`SYSTEM_TEXT`, and keep the last line of `SYSTEM_TEXT`, which tells the model to use its tools.

```python
"""The agent's instructions.

PROMPT is a prompt template: your instructions with named blanks in them,
followed by a place for the conversation. Filling in the blanks gives the
messages that are sent to the model on every call. The person using your
agent never sees the instructions. You will keep refining them all term as
your research tells you more about the people you are designing for.
"""
import re

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# What goes into the two blanks: who the agent is for, and how it should speak.
STUDENTS = "students at the University of Northampton"
STYLE = "Be brief and practical. Ask one question at a time when you need more information."

# The instructions. A name in curly brackets is a blank, filled in on every call.
# (To write a curly bracket of your own in this text, double it: {{ and }}.)
SYSTEM_TEXT = """You are a careers assistant for {students}.

{style}
If you do not know something, say so. Do not invent job vacancies, employers or deadlines.
Use the tools you have been given when they would help, and say what you did.
"""

# The template: your instructions first, then the whole conversation so far.
PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_TEXT),
    MessagesPlaceholder("history"),
])
```

`MessagesPlaceholder("history")` is a blank of a different kind: it is filled with a whole list
of messages, the conversation so far.

The back end will not answer a message again until you have finished step 5.

## Step 5. The agent loop, written by hand

Replace the whole of `backend/app/agent.py` with:

```python
"""The agent. This file is the heart of the project: read it slowly.

THIS WEEK it becomes an agent: a model that can use tools, in a loop. One turn:

    1. Send the conversation so far to the model, with the list of tools.
    2. If the model answers in words, the turn is finished.
    3. If the model asks for one or more tools, run each one, add each result
       to the conversation, and go back to step 1.

The loop is written out by hand below, once, so that you can see every step.
In week 5 a library called LangGraph takes it over, and a turn learns to pause
and ask the person before it acts. In week 6 it becomes the full agent.

Everything that happens is recorded as an "event", so the web page can show
the person what the agent is doing, and so your user study has a record of it.
"""
import uuid
from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, HumanMessage

from . import config, llm, logs, prompts, tools


@dataclass
class Session:
    """One conversation. The back end keeps it; the model itself remembers nothing."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    participant_code: str = ""  # for example P03 in a user study: never a name
    messages: list = field(default_factory=list)  # the conversation so far, in order
    cv_text: str = ""
    profile: dict | None = None  # what the CV reader found (week 2)


# Every open conversation, by id. Held in memory: restarting the back end clears them.
SESSIONS: dict[str, Session] = {}


def new_session(participant_code: str = "") -> Session:
    session = Session(participant_code=participant_code.strip()[:20])
    SESSIONS[session.id] = session
    logs.record(session, "session_started", {})
    return session


def prompt_values(session: Session) -> dict:
    """What goes into the blanks of the prompt template (see prompts.py)."""
    history = []
    if session.profile and "error" not in session.profile:
        # Only your own instructions go in as a SystemMessage. The profile was made
        # from the CV, which is text from outside, so it goes in as a HumanMessage.
        history.append(HumanMessage(prompts.profile_context(session.profile)))
    elif session.cv_text:
        history.append(HumanMessage(prompts.cv_context(session.cv_text)))
    return {"students": prompts.STUDENTS, "style": prompts.STYLE, "history": history + session.messages}


def messages_for_model(session: Session) -> list:
    """The messages sent on the next call: the prompt template with its blanks filled in."""
    return prompts.PROMPT.invoke(prompt_values(session)).to_messages()


def _event(session: Session, events: list, kind: str, **details) -> None:
    """Note something that happened, for the page and for the log."""
    events.append({"type": kind, **details})
    logs.record(session, kind, details)


def _result(session: Session, events: list, reply: str) -> dict:
    return {
        "session_id": session.id,
        "reply": reply,
        "events": events,
        "pending_approval": pending_request(session),
    }


def handle_message(session: Session, text: str) -> dict:
    """The person has sent a message. Run one turn of the agent."""
    events: list = []
    session.messages.append(HumanMessage(text))
    _event(session, events, "user_message", text=text)

    # A chain: what the prompt template produces goes into the model. The | is LangChain's
    # pipe. bind_tools gives a model that is sent the description of every tool on each call.
    chain = prompts.PROMPT | llm.chat_model().bind_tools(tools.TOOLS)

    for step in range(1, config.MAX_STEPS + 1):
        try:
            reply = chain.invoke(prompt_values(session))
        except Exception as error:
            raise llm.ModelError(llm.explain(error)) from error
        session.messages.append(reply)
        _event(session, events, "model_call", step=step, **llm.usage(reply))

        calls = tools.requested(reply)
        if not calls:
            # The model answered in words: the turn is over.
            words = llm.text(reply)
            _event(session, events, "reply", text=words)
            return _result(session, events, words)

        # The model asked for tools. Run each one and add its result to the conversation.
        # Then the loop goes round again, and the model sees the results.
        for call in calls:
            _event(session, events, "tool_call", tool=call["name"], arguments=call["args"])
            result = tools.run(call)
            session.messages.append(result)
            _event(session, events, "tool_result", tool=call["name"], result=result.content)

    # The limit was reached while the model was still asking for tools.
    words = f"I stopped after {config.MAX_STEPS} steps without finishing. Please try asking in a different way."
    session.messages.append(AIMessage(words))
    _event(session, events, "stopped", reason="step limit reached")
    return _result(session, events, words)


def take_back(session: Session) -> bool:
    """Take the person's last message out of the conversation, if the model never
    answered it. Returns True if a message was taken back.

    Used when the model could not be reached: trying again then does not send
    the same message twice. If the model failed later in a turn, after a tool
    had run, the message and the tool results stay, and the person can simply
    ask again.
    """
    if session.messages and isinstance(session.messages[-1], HumanMessage):
        session.messages.pop()
        return True
    return False


def pending_request(session: Session) -> dict | None:
    """The action waiting for a yes or no, or None if nothing is waiting.
    Nothing can wait yet: the agent learns to ask before it acts in week 5."""
    return None


def handle_approval(session: Session, approved: bool) -> dict:
    """The person has said yes or no to a waiting action. (From week 5.)"""
    raise ValueError("There is nothing waiting for approval.")
```

Read `handle_message` slowly, with a teammate. Find:

- **the chain.** `prompts.PROMPT | model` joins two steps with a pipe: the output of the
  template (the messages) becomes the input of the model. Calling `chain.invoke(...)` runs both.
- **`bind_tools`.** It returns a model that is sent the description of every tool on each call.
  This is called binding the tools to the model.
- **the loop.** If the reply carries tool requests, each is run, each result is added to the
  conversation as a `ToolMessage`, and the model is called again. If it carries none, the model
  has answered in words and the turn is over.
- **what stops it.** `config.MAX_STEPS` (six, unless you change it in `.env`). Without it, a
  confused model could ask for tools for ever, and every step is a call you pay for.

Then, in `backend/app/main.py`, make two small changes. Add `tools` to the import near the top:

```python
from . import agent, config, cv, llm, logs, profile, tools
```

and in the `health` function replace the comment and the `return` line (two lines) with:

```python
    # "tools" lists what the agent can do besides talk. None of them asks first yet: see week 5.
    listed = [{"name": tool.name, "needs_approval": False} for tool in tools.TOOLS]
    return {"status": "ok", **llm.describe(), "tools": listed}
```

## Step 6. Try it without a model

If your `.env` has a key in it, set `MODEL_PROVIDER=mock` there first. Restart the back end and
reload the page. **You should see** the line under the title end
*Tools: get_todays_date, search_jobs, get_job*.

1. Type `what is the date today?`. **You should see**, under **Agent activity**: the model called
   (step 1), *Tool started: get_todays_date*, *Told the model* with today's date, the model
   called again (step 2), and the reply. Two calls to the model for one question. Compare the
   "tokens in" of the two calls: the second is larger, because the whole conversation, with
   the tool's result, is sent again.
2. The practice model cannot read a question about jobs, but it can be told exactly which tool
   to ask for. Type this as the whole message, with nothing after the closing bracket:

```text
/tool search_jobs {"query": "python data", "job_type": "placement"}
```

   **You should see** the tool run and the reply repeat the listings it returned.
3. Now two steps in one turn. The word `then` makes the practice model ask for one tool, wait
   for its result, and then ask for the next:

```text
/tool search_jobs {"query": "sql"} then /tool get_job {"job_id": "J001"}
```

   **You should see** three calls to the model, numbered 1 to 3, with a tool between each. That
   is the loop you have just written, going round twice.
4. Press **Show** under **What the model sees**. Find the model's request for a tool (an
   `assistant` message that asks for a tool and says nothing) and the result that answers it
   (a `tool` message).

## Step 7. Try it with a real model

Switch to your key (`MODEL_PROVIDER=auto` in `.env`, then restart the back end) and ask
in ordinary words, for example *"Are there any placements near Northampton that use SQL?"*
Look at the activity list:

- Did the model call the tool? With which arguments? It chose them by reading your docstring.
- Did its answer contain only listings the tool returned?
- Ask about something that is not in the data. Does it admit that nothing was found?
- Ask something that needs two steps, such as *"Find a data placement and tell me its closing
  date and how many days are left."* How many times was the model called, and what did the
  "tokens in" add up to?

## Step 8. Test it

Create `backend/tests/test_jobs.py`:

```python
"""Tests for the job search tools (week 3).

A LangChain tool is run with .invoke and a dictionary of its arguments.
"""
from app.tools import jobs


def search(**arguments):
    return jobs.search_jobs.invoke(arguments)


def test_the_model_is_told_what_each_tool_is_for_and_what_it_takes():
    assert jobs.search_jobs.name == "search_jobs" and jobs.get_job.name == "get_job"
    assert "Never describe a vacancy that did not come from this tool" in jobs.search_jobs.description
    assert set(jobs.search_jobs.args) == {"query", "job_type", "location"}
    assert set(jobs.get_job.args) == {"job_id"}


def test_a_search_returns_at_most_five_matching_listings():
    results = search(query="python machine learning")
    assert 1 <= len(results) <= jobs.MAX_RESULTS == 5
    # A short form of each listing, not the whole of it: every result is sent to the model again on every later call.
    assert all(set(job) == {"id", "title", "employer", "location", "type", "closing_date"} for job in results)


def test_the_best_match_comes_first(monkeypatch):
    listings = [
        {"id": "X1", "title": "Gardener", "employer": "A", "location": "Leeds", "type": "graduate",
         "closing_date": "2027-03-01", "skills": ["SQL"], "description": "Outdoors."},
        {"id": "X2", "title": "SQL Analyst", "employer": "B", "location": "Leeds", "type": "graduate",
         "closing_date": "2027-03-01", "skills": ["SQL"], "description": "SQL every day."},
    ]
    monkeypatch.setattr(jobs, "load_jobs", lambda: listings)
    assert [job["id"] for job in search(query="sql")] == ["X2", "X1"]


def test_short_words_such_as_ai_are_searched():
    assert any("AI" in job["title"] for job in search(query="AI"))


def test_the_type_and_location_filters_are_respected():
    results = search(query="python", job_type="internship")
    assert results and all(job["type"] == "internship" for job in results)
    assert search(query="python", job_type="Internship") == results  # a model may use a capital
    assert search(query="python", job_type=None, location=None)  # or send nothing
    town = results[0]["location"]
    assert all(job["location"] == town for job in search(query="python", location=town.lower()))


def test_a_type_that_does_not_exist_is_named_with_the_ones_that_do():
    answer = search(query="python", job_type="volunteering")
    assert "no job type 'volunteering'" in answer and "placement, graduate, internship" in answer


def test_nothing_found_is_said_plainly():
    assert search(query="underwater basket weaving") == jobs.NO_MATCH
    assert "do not invent one" in jobs.NO_MATCH
    assert search(query="a job in the of") == jobs.NO_MATCH  # very common words match nothing


def test_one_listing_can_be_fetched_by_id():
    assert jobs.get_job.invoke({"job_id": "j001 "})["id"] == "J001"
    assert "no listing" in jobs.get_job.invoke({"job_id": "J999"})


def test_the_agent_can_use_the_tool(client, session_id):
    result = client.post(
        "/api/chat",
        json={"session_id": session_id, "message": '/tool search_jobs {"query": "sql dashboards", "job_type": "placement"}'},
    ).json()
    kinds = [event["type"] for event in result["events"]]
    assert kinds == ["user_message", "model_call", "tool_call", "tool_result", "model_call", "reply"]
    assert result["events"][2] == {"type": "tool_call", "tool": "search_jobs", "arguments": {"query": "sql dashboards", "job_type": "placement"}}
    assert "J0" in result["reply"]  # the practice model repeats what the tool returned
```

and `backend/tests/test_tools.py`:

```python
"""Tests for week 3: the prompt template, the first tool, and the loop that runs tools.

Read these as examples of how to test your own tools. A good habit: every time
you add a tool, add a test here that calls it through the agent.
"""
import datetime
import json
import sqlite3

import pytest
import stand_in
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from test_real_client import real_client_pointed_at_stand_in  # noqa: F401  a stand-in provider on this machine

from app import agent, config, llm, prompts, tools


def send(client, session_id, text):
    return client.post("/api/chat", json={"session_id": session_id, "message": text})


def types(result):
    return [event["type"] for event in result["events"]]


def roles(client, session_id):
    seen = client.get(f"/api/session/{session_id}/messages").json()["messages"]
    return [message["role"] for message in seen]


def asks_for(name, arguments=None, call_id="call_1"):
    """A reply from a model that asks for one tool and says nothing."""
    return AIMessage(content="", tool_calls=[{"name": name, "args": arguments or {}, "id": call_id}])


@pytest.fixture()
def extra_tool(monkeypatch):
    """Lets a test give the agent one more tool, for the length of the test."""

    def add(new_tool):
        monkeypatch.setattr(tools, "TOOLS", [*tools.TOOLS, new_tool])
        return new_tool

    return add


# ------------------------------------------------------------------ the prompt template
def test_the_blanks_of_the_template_are_filled_in_and_the_conversation_follows(client, session_id, monkeypatch):
    monkeypatch.setattr(prompts, "STUDENTS", "mature students changing career")
    monkeypatch.setattr(prompts, "STYLE", "Be warm.")
    send(client, session_id, "hello")
    first, second, third = agent.messages_for_model(agent.SESSIONS[session_id])
    assert isinstance(first, SystemMessage) and isinstance(second, HumanMessage) and isinstance(third, AIMessage)
    assert first.content.startswith("You are a careers assistant for mature students changing career.\n\nBe warm.\n")
    assert "{" not in first.content  # no blank is left unfilled


def test_curly_brackets_in_what_people_type_or_upload_are_not_taken_for_blanks(client, session_id):
    files = {"file": ("cv.txt", b"Skills: {students} and {anything}", "text/plain")}
    client.post("/api/cv", data={"session_id": session_id}, files=files)
    agent.SESSIONS[session_id].profile = None  # so that the CV itself is what is sent
    assert send(client, session_id, "what does {style} mean?").status_code == 200
    seen = client.get(f"/api/session/{session_id}/messages").json()["messages"]
    assert "{students} and {anything}" in seen[1]["content"] and seen[2]["content"] == "what does {style} mean?"


# ------------------------------------------------------------------ the first tool
def test_a_tool_has_a_name_a_description_and_arguments_and_can_be_run():
    first = tools.by_name("get_todays_date")
    assert first.name == "get_todays_date" and "today's date" in first.description and first.args == {}
    assert first.invoke({}) == datetime.date.today().strftime("%A %d %B %Y")
    assert tools.by_name("no_such_tool") is None


def test_the_page_is_told_which_tools_the_agent_has(client):
    listed = client.get("/api/health").json()["tools"]
    assert [entry["name"] for entry in listed] == [entry.name for entry in tools.TOOLS]
    assert {"get_todays_date", "search_jobs", "get_job"} <= {entry["name"] for entry in listed}


# ------------------------------------------------------------------ the loop
def test_a_question_about_the_date_runs_the_tool_and_then_the_model_answers(client, session_id):
    result = send(client, session_id, "what is the date today?").json()
    assert types(result) == ["user_message", "model_call", "tool_call", "tool_result", "model_call", "reply"]
    assert [event["step"] for event in result["events"] if event["type"] == "model_call"] == [1, 2]
    today = datetime.date.today().strftime("%A %d %B %Y")
    assert result["events"][2] == {"type": "tool_call", "tool": "get_todays_date", "arguments": {}}
    assert result["events"][3] == {"type": "tool_result", "tool": "get_todays_date", "result": today}
    assert result["reply"] == f"[practice model] The tool returned: {today}" and result["pending_approval"] is None
    # The request and its result are kept in the conversation, so the model sees them next time too.
    assert roles(client, session_id) == ["system", "user", "assistant", "tool", "assistant"]


def test_a_plain_message_uses_no_tool(client, session_id):
    result = send(client, session_id, "hello there").json()
    assert types(result) == ["user_message", "model_call", "reply"]


def test_several_steps_can_follow_one_another_in_one_turn(client, session_id):
    result = send(client, session_id, '/tool search_jobs {"query": "sql"} then /tool get_job {"job_id": "J001"}').json()
    assert types(result) == [
        "user_message", "model_call", "tool_call", "tool_result", "model_call", "tool_call", "tool_result", "model_call", "reply",
    ]
    assert [event["tool"] for event in result["events"] if event["type"] == "tool_call"] == ["search_jobs", "get_job"]
    assert [event["step"] for event in result["events"] if event["type"] == "model_call"] == [1, 2, 3]


def test_two_tools_asked_for_in_one_reply_are_both_run_in_order(client, session_id):
    result = send(client, session_id, '/tool get_todays_date and /tool get_job {"job_id": "J002"}').json()
    assert types(result) == ["user_message", "model_call", "tool_call", "tool_result", "tool_call", "tool_result", "model_call", "reply"]
    assert [event["tool"] for event in result["events"] if event["type"] == "tool_result"] == ["get_todays_date", "get_job"]
    assert roles(client, session_id) == ["system", "user", "assistant", "tool", "tool", "assistant"]


def test_every_model_call_costs_more_than_the_one_before(client, session_id):
    result = send(client, session_id, '/tool search_jobs {"query": "python"} then /tool get_job {"job_id": "J001"}').json()
    sent = [event["prompt_tokens"] for event in result["events"] if event["type"] == "model_call"]
    assert sent[0] < sent[1] < sent[2]  # the whole conversation, tool results included, is sent again each time


def test_the_step_limit_stops_a_model_that_never_finishes(client, session_id, scripted):
    scripted(lambda messages: asks_for("get_todays_date", call_id=f"call_{len(messages)}"))
    result = send(client, session_id, "loop for ever").json()
    assert types(result).count("model_call") == config.MAX_STEPS == types(result).count("tool_call")
    assert result["events"][-1] == {"type": "stopped", "reason": "step limit reached"}
    assert result["reply"] == f"I stopped after {config.MAX_STEPS} steps without finishing. Please try asking in a different way."
    # Every request was answered before the stop, so the conversation is one a provider accepts.
    assert roles(client, session_id)[-3:] == ["assistant", "tool", "assistant"]


def test_after_a_stop_the_conversation_carries_on(client, session_id, monkeypatch):
    monkeypatch.setattr(config, "MAX_STEPS", 1)
    assert types(send(client, session_id, "what is the date today?").json())[-1] == "stopped"
    assert send(client, session_id, "hello").status_code == 200  # the practice model refuses a broken conversation


# ------------------------------------------------------------------ the safety net
def test_an_unknown_tool_is_reported_back_and_does_not_crash(client, session_id):
    result = send(client, session_id, "/tool does_not_exist {}").json()
    assert "Error: there is no tool called 'does_not_exist'." in result["reply"]
    assert roles(client, session_id) == ["system", "user", "assistant", "tool", "assistant"]


def test_a_tool_that_raises_is_reported_back_and_does_not_crash(client, session_id, extra_tool):
    @tool
    def always_fails() -> str:
        """A tool that always fails, for this test."""
        raise RuntimeError("boom")

    extra_tool(always_fails)
    result = send(client, session_id, "/tool always_fails {}").json()
    assert "Error: 'always_fails' failed: boom" in result["reply"]
    assert send(client, session_id, "hello").status_code == 200


def test_wrong_arguments_are_reported_back_in_a_line_and_the_tool_is_not_run(client, session_id):
    result = send(client, session_id, '/tool get_job {"surprise": 1}').json()
    assert "Error: wrong arguments for 'get_job': job_id: Field required" in result["reply"]
    assert "pydantic" not in result["reply"]  # one plain line, not the library's own report
    result = send(client, session_id, '/tool get_job {"job_id": ["J001"]}').json()
    assert "Error: wrong arguments for 'get_job': job_id:" in result["reply"]


def test_a_tool_that_fails_inside_is_not_blamed_on_its_arguments(client, session_id, extra_tool):
    @tool
    def broken_inside() -> int:
        """Fails with a TypeError, but not because of its arguments."""
        return len(None)

    extra_tool(broken_inside)
    reply = send(client, session_id, "/tool broken_inside").json()["reply"]
    assert "'broken_inside' failed" in reply and "wrong arguments" not in reply


def test_arguments_that_are_not_json_are_answered_too(client, session_id, scripted):
    unreadable = AIMessage(content="", invalid_tool_calls=[{"name": "get_job", "args": '{"job_id": ', "id": "call_bad", "error": None}])
    model = scripted(unreadable, "Sorry, let me try that again.")
    result = send(client, session_id, "tell me about J001").json()
    assert types(result) == ["user_message", "model_call", "tool_call", "tool_result", "model_call", "reply"]
    assert result["events"][3]["result"] == "Error: the arguments for 'get_job' could not be read. They must be a JSON object."
    answer = model.calls[1][-1]  # the request was answered, under its own id, before the model was called again
    assert isinstance(answer, ToolMessage) and answer.tool_call_id == "call_bad"


def test_a_tool_that_returns_a_date_does_not_break_the_conversation(client, session_id, extra_tool):
    @tool
    def next_deadline() -> dict:
        """Returns something JSON cannot hold: a date."""
        return {"closing": datetime.date(2027, 3, 1)}

    extra_tool(next_deadline)
    result = send(client, session_id, "/tool next_deadline").json()
    assert "2027" in result["reply"] and result["events"][3]["type"] == "tool_result"
    assert isinstance(result["events"][3]["result"], str)
    assert send(client, session_id, "hello").status_code == 200


def test_a_model_error_after_a_tool_has_run_keeps_the_message_and_the_result(client, session_id, scripted):
    scripted(asks_for("get_todays_date"), llm.ModelError("The model could not be reached: test"))
    response = send(client, session_id, "what is the date?")
    assert response.status_code == 502 and "send it again" not in response.json()["detail"]
    assert roles(client, session_id) == ["system", "user", "assistant", "tool"]


def test_a_model_error_on_the_first_call_still_takes_the_message_back(client, session_id, scripted):
    scripted(llm.ModelError("The model could not be reached: test"))
    response = send(client, session_id, "what is the date?")
    assert response.status_code == 502 and "send it again" in response.json()["detail"]
    assert roles(client, session_id) == ["system"]


def test_tool_calls_and_results_are_written_to_the_log(client, log, session_id):
    send(client, session_id, "what is the date today?")
    connection = sqlite3.connect(log)
    rows = connection.execute("SELECT type, details FROM events ORDER BY id").fetchall()
    connection.close()
    assert [row[0] for row in rows] == ["session_started", "user_message", "model_call", "tool_call", "tool_result", "model_call", "reply"]
    assert json.loads(rows[3][1]) == {"tool": "get_todays_date", "arguments": {}}
    assert set(json.loads(rows[2][1])) == {"step", "prompt_tokens", "completion_tokens"}


# ------------------------------------------------------------------ with a real provider
def test_the_tools_and_a_tool_call_travel_through_the_real_client(client, session_id, real_client_pointed_at_stand_in):
    result = send(client, session_id, "what is the date today?").json()
    assert types(result) == ["user_message", "model_call", "tool_call", "tool_result", "model_call", "reply"]
    first, second = (request["body"] for request in stand_in.seen_requests)
    # The description of every tool is sent on every call: the function's docstring, and its arguments.
    sent_tools = {spec["function"]["name"]: spec["function"] for spec in first["tools"]}
    assert set(sent_tools) == {entry.name for entry in tools.TOOLS} and first["tools"] == second["tools"]
    assert "Never describe a vacancy" in sent_tools["search_jobs"]["description"]
    assert sent_tools["search_jobs"]["parameters"]["required"] == ["query"]
    # The second request carries the model's tool request and the matching result.
    messages = second["messages"]
    assert messages[-2]["role"] == "assistant" and messages[-2]["tool_calls"][0]["function"]["name"] == "get_todays_date"
    assert messages[-1]["role"] == "tool" and messages[-1]["tool_call_id"] == messages[-2]["tool_calls"][0]["id"]
```

Run the tests from the `backend` folder:

```
python -m pytest -q
```

**You should see** `221 passed, 12 skipped` on the last line: thirty new tests, and two of the
skipped ones now run, because the agent has the date tool they were waiting for. In
`test_tools.py`, read the tests under "the safety net". Each one makes a tool go wrong in a
different way and checks that the model is told and the agent carries on.

## Your turn

1. **Find the search's weaknesses.** It counts shared words, like the bag-of-words demo in
   week 1. Search for "coding" (the listings say "Python" and "code"), or "ML" (the listings say
   "machine learning"). Write down three searches a real student would try that fail, and why.
2. **Improve the ranking.** Ideas: count a match in the title or the skills list more heavily;
   treat a few words as the same ("ml" and "machine learning"); leave out listings whose closing
   date has passed. A tool should return text, or something made only of lists, dictionaries,
   text and numbers. If you work with dates inside the tool, turn them back into text before
   returning.
3. **Use the profile.** If a CV has been uploaded, the model can see the student's skills. Does
   it use them when it searches? Improve the tool's docstring or your instructions until it does.
4. **Decide what the user sees.** At the moment results appear as a sentence in the chat. Sketch
   how results should look for your user group. What must be shown for someone to trust a listing?
5. **Write three questions a student of yours would ask**, each with what a good answer must
   contain. Keep them: they are the start of your test set for week 7.

## Before you leave

- The date tool and both job tools work from the page, and the tests pass.
- Your work is committed and pushed.
- Your traceability table is started, with its seven columns (Finding, Persona, Requirement,
  Design, Test, Result, Change), and has a row for the job search: the finding it serves, or a note that you have none yet.

Due before the next session (from the assignment brief): all interviews completed; findings and evidence review, draft personas, draft requirements, and the traceability table started. In the agent: the job
search tools.
