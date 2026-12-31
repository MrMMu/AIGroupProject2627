# Week 6 lab: agents with tools, and version 1

**You will build:** version 1 of your agent. Its tools describe their own arguments to the
model. Its page shows the agent working while it works: each step as it happens, and the reply
as it is written. Its memory has a limit, so a long conversation does not cost more and more.
Its log says which model answered. You will also make a first estimate of what it costs to run.

**Why:** an agent takes several steps to answer one question: it reasons, uses a tool, reads the
result and reasons again. A person who sees nothing for ten seconds assumes it has broken. And a
team that has not counted tokens before its study finds out what the agent costs afterwards.

**Before you start:** work through `notebooks/06_agents_with_tools.ipynb` (it runs without a key).
Pull the latest version of your team's repository and make sure the tests pass. Have your tested
paper prototype and your requirements with you.

**If time runs short:** steps 1 to 7 are the core. Step 8 can be finished after the lab, and
step 9 needs your key. In step 7, paste both test files and run them even if you have no
time to read them.

Four words are used on this sheet, each explained where it first appears: a **schema**,
**ReAct**, **streaming** and a **generator**.

## Step 1. Join everything up

Everyone pulls the latest version. Run `python -m pytest -q` from the `backend` folder, then
start the app and go through this table together. Tick a box only when you have seen it work today.

| Part | Works from the page | Has tests |
| --- | --- | --- |
| CV reader (week 2) | | |
| Job search (week 3) | | |
| Knowledge base, with your own documents (weeks 4 and 5) | | |
| Your own tool, with its approval step if it needs one (week 5) | | |
| The page: first message, suggested questions, activity list, approval box | | |

Something that works on one person's machine only is not joined up. Merge it, pull it on a second
machine and try it there.

Steps 2 to 8 use the practice model. If your `.env` has a key in it, set `MODEL_PROVIDER=mock`
there and restart the back end.

## Step 2. Tools that describe their arguments

In week 3 the model learned what a tool's arguments mean from the tool's docstring: a few lines of
text that you hoped it would read. There is a stricter way. A **schema** is a class that lists the
arguments of a tool, with the type of each one and a description of each one. LangChain sends the
schema to the model with the tool, and checks what the model sends back against it.

Replace the whole of `backend/app/tools/jobs.py` with:

```python
"""Week 3: two tools that search the sample job listings.

The search is deliberately simple: it counts how many of the words in the query
appear in each listing, which is the bag-of-words idea from week 1. It has the
same weaknesses you saw there. Improving it is part of the lab.

Week 6: each tool's arguments are now described by a class of their own (a
schema). The model is sent the schema with the tool, so every description in it
is read by the model, as carefully as you would write a prompt.
"""
import json
import re

from langchain_core.tools import tool
from pydantic import BaseModel, Field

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


class SearchJobs(BaseModel):
    """The arguments of search_jobs. Field(description=...) is what the model reads about each one."""

    query: str = Field(description="Words describing the work or skills wanted, for example 'python data analysis'.")
    job_type: str | None = Field(
        default=None,
        description="Only return this type of job. One of: placement, graduate, internship, part-time, apprenticeship. Leave out to search every type.",
    )
    location: str | None = Field(default=None, description="Only return jobs in this town. Leave out to search everywhere.")


@tool(args_schema=SearchJobs)
def search_jobs(query: str, job_type: str | None = None, location: str | None = None) -> list | str:
    """Searches the job listings and returns up to five that match, best match first.
    Use this whenever the student asks what jobs, placements or internships are available.
    Never describe a vacancy that did not come from this tool."""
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


class GetJob(BaseModel):
    """The arguments of get_job."""

    job_id: str = Field(description="The id of the listing, for example J007, as search_jobs returned it.")


@tool(args_schema=GetJob)
def get_job(job_id: str) -> dict | str:
    """Returns the full details of one job listing, given its id.
    Use this after search_jobs when the student wants to know more about a listing."""
    for job in load_jobs():
        if job["id"].lower() == job_id.strip().lower():
            return job
    return f"There is no listing with the id {job_id}."
```

Three things changed, and the search itself did not:

- `class SearchJobs(BaseModel)` lists the arguments. `Field(description=...)` is the text the
  model reads about one argument. Write it as carefully as a prompt, because it is one.
- `@tool(args_schema=SearchJobs)` tells LangChain to use the class in place of guessing from the
  function.
- The lines about the arguments have gone from the docstrings. The docstring now says only what
  the tool is for and when to use it.

See what the model is sent about one argument. From the `backend` folder:

```
python -c "from app import tools; print(tools.by_name('get_job').args)"
```

**You should see:**

```
{'job_id': {'description': 'The id of the listing, for example J007, as search_jobs returned it.', 'title': 'Job Id', 'type': 'string'}}
```

## Step 3. The agent, version 1

Replace the whole of `backend/app/agent.py` with:

```python
"""The agent. This file is the heart of the project: read it slowly.

THIS WEEK it becomes the full agent, version 1. The graph is the one you built
in week 5:

    START -> model -> (did the model ask for tools?) -> no:  END
                                                     -> yes: approval -> tools -> model ...

    model     REASON: the model reads the conversation and decides what to do next.
    approval  for each requested tool that must ask first, stops the whole run
              and waits for the person's yes or no.
    tools     ACT: runs every request that was not refused.
    back to   OBSERVE: the results go back to the model, which reasons again.
    model

Reason, act, observe, and round again until the model answers in words: that
loop has a name, ReAct. One turn can take several rounds.

Four things are new this week:

  * Streaming. _run hands over each thing AS it happens, so the page can show
    the agent working and the reply being written, a few words at a time.
  * The log says which model answered every call.
  * Memory has a limit. The graph keeps the whole conversation, but only its
    recent part is sent to the model (see recent below), because every message
    that is sent is paid for again on every call.
  * A second limit on steps, LangGraph's own, as a safety net under yours.

Everything that happens is recorded as an "event", so the web page can show
the person what the agent is doing, and so your user study has a record of it.
"""
import queue
import threading
import uuid
from dataclasses import dataclass, field
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, RemoveMessage, ToolMessage, trim_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.config import get_config
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command, interrupt

from . import config, llm, logs, prompts, tools

# What the model is told when the person says no.
REFUSED = "The student said no. The action was not carried out."
# What the model is told if an action that must ask first reaches the tools node without a yes
# to the words that are true at that moment. (It should never happen. If it does, nothing runs.)
NOT_AGREED = "The action was not carried out, because the student has not agreed to it as it now stands. Ask again if it is still wanted."
# Said to the person when a yes arrives for words that are no longer true.
ASKED_AGAIN = "Something changed while you were deciding, so I am asking again. Please read the request once more."
# What the model is told about a request that was left without an answer when LangGraph's own limit stopped a run.
NOT_RUN = "This was not run: the agent was stopped first."


@dataclass
class Session:
    """One conversation. The back end keeps it; the model itself remembers nothing.

    The messages are no longer kept here. The graph keeps them, in its state,
    under this conversation's id (see _thread below)."""

    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    participant_code: str = ""  # for example P03 in a user study: never a name
    cv_text: str = ""
    profile: dict | None = None  # what the CV reader found (week 2)
    waiting: dict | None = None  # the request the person is looking at now: tool, arguments, preview, id
    agreed: dict = field(default_factory=dict)  # for each request the person said yes to: the words they agreed to
    # Held while a message or an answer for this conversation is being dealt with. Two can arrive at the
    # same moment (two clicks on Yes): the second then waits for the first, and finds nothing waiting.
    one_at_a_time: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)


# Every open conversation, by id. Held in memory: restarting the back end clears them.
SESSIONS: dict[str, Session] = {}


def new_session(participant_code: str = "") -> Session:
    session = Session(participant_code=participant_code.strip()[:20])
    SESSIONS[session.id] = session
    logs.record(session, "session_started", {})
    return session


# ----------------------------------------------------------------- the graph
class State(TypedDict):
    """What the graph carries from node to node, and keeps between turns.

    A node returns only the messages it wants to add. add_messages is the rule
    for joining them on: new messages go on the end of the list."""

    messages: Annotated[list, add_messages]


def _this_session() -> Session:
    """The conversation the graph is running for. LangGraph calls a conversation a thread,
    and every run is given the id of its thread (see _thread below)."""
    return SESSIONS[get_config()["configurable"]["thread_id"]]


def prompt_values(session: Session, messages: list) -> dict:
    """What goes into the blanks of the prompt template (see prompts.py)."""
    history = []
    if session.profile and "error" not in session.profile:
        # Only your own instructions go in as a SystemMessage. The profile was made
        # from the CV, which is text from outside, so it goes in as a HumanMessage.
        history.append(HumanMessage(prompts.profile_context(session.profile)))
    elif session.cv_text:
        history.append(HumanMessage(prompts.cv_context(session.cv_text)))
    return {"students": prompts.STUDENTS, "style": prompts.STYLE, "history": history + recent(messages)}


def recent(messages: list) -> list:
    """The part of the conversation that is sent to the model.

    The graph keeps every message. Sending them all would cost more on every call,
    for ever: the model is sent the conversation again each time, and each token
    sent is paid for. So of the turns BEFORE the person last spoke, only the latest
    config.MAX_HISTORY messages are sent.

    trim_messages (from LangChain) does the cutting. strategy="last" keeps the end
    of the list. token_counter=len makes the unit one message, which is easy to
    reason about. start_on="human" makes what is kept begin with something the
    person said, so a tool result is never sent without the request it answers.

    Everything since the person last spoke is always sent, whatever its length:
    the model must see its own tool requests and their results to finish the turn.
    """
    people = [position for position, message in enumerate(messages) if isinstance(message, HumanMessage)]
    begins = people[-1] if people else 0
    earlier, this_turn = list(messages[:begins]), list(messages[begins:])
    if len(earlier) > config.MAX_HISTORY:
        earlier = trim_messages(earlier, strategy="last", token_counter=len, max_tokens=config.MAX_HISTORY, start_on="human")
    return earlier + this_turn


def unanswered(messages: list) -> list:
    """The tool requests in the model's latest reply that have no answer yet."""
    replies = [position for position, message in enumerate(messages) if isinstance(message, AIMessage)]
    if not replies:
        return []
    latest = replies[-1]
    answered = {message.tool_call_id for message in messages[latest + 1 :]}
    return [call for call in tools.requested(messages[latest]) if call["id"] not in answered]


def steps_this_turn(messages: list) -> int:
    """How many times the model has been called since the person last spoke."""
    steps = 0
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            break
        steps += isinstance(message, AIMessage)
    return steps


def call_model(state: State) -> dict:
    """The node "model": send the conversation to the model, with the list of tools."""
    chain = prompts.PROMPT | llm.chat_model().bind_tools(tools.TOOLS)
    try:
        reply = chain.invoke(prompt_values(_this_session(), state["messages"]))
    except Exception as error:
        raise llm.ModelError(llm.explain(error)) from error
    return {"messages": [reply]}


def after_model(state: State) -> str:
    """Which way after the model: to "approval" if it asked for tools, otherwise the turn is over."""
    return "approval" if tools.requested(state["messages"][-1]) else END


def ask_first(state: State) -> dict:
    """The node "approval": stop and wait for the person, once for each request that must ask first.

    interrupt() stops the whole run and hands its value to whoever started the run.
    When the run is started again with the person's answer, THIS FUNCTION RUNS AGAIN
    FROM ITS TOP, and interrupt() returns the answer in place of stopping. So anything
    written above an interrupt() happens twice, or three times. That is why this node
    does nothing but ask. It runs no tool, writes no file and records no event: the
    events are recorded by the functions that start and resume the run, further down.
    """
    refused = []
    for call in unanswered(state["messages"]):
        if tools.asks_first(call):
            request = {"id": call["id"], "tool": call["name"], "arguments": call["args"], "preview": tools.preview(call)}
            if not interrupt(request):
                refused.append(ToolMessage(REFUSED, tool_call_id=call["id"], name=call["name"]))
    return {"messages": refused}


def run_tools(state: State) -> dict:
    """The node "tools": run every request that has no answer yet. (A refused one has its answer.)"""
    session = _this_session()
    results = []
    for call in unanswered(state["messages"]):
        if tools.asks_first(call) and session.agreed.get(call["id"]) != tools.preview(call):
            # The last line of defence: an action that must ask first runs only if the
            # person said yes to the very words that are true now.
            results.append(ToolMessage(NOT_AGREED, tool_call_id=call["id"], name=call["name"]))
        else:
            results.append(tools.run(call))
    return {"messages": results}


def after_tools(state: State) -> str:
    """Which way after the tools: back to the model, unless it has had its turns."""
    return "model" if steps_this_turn(state["messages"]) < config.MAX_STEPS else "stop"


def stop(state: State) -> dict:
    """The node "stop": the limit was reached while the model was still asking for tools."""
    return {"messages": [AIMessage(f"I stopped after {config.MAX_STEPS} steps without finishing. Please try asking in a different way.")]}


builder = StateGraph(State)
builder.add_node("model", call_model)
builder.add_node("approval", ask_first)
builder.add_node("tools", run_tools)
builder.add_node("stop", stop)
builder.add_edge(START, "model")
builder.add_conditional_edges("model", after_model, ["approval", END])
builder.add_edge("approval", "tools")
builder.add_conditional_edges("tools", after_tools, ["model", "stop"])
builder.add_edge("stop", END)
# The checkpointer is where the state is saved after every node. This one keeps it
# in memory, so restarting the back end clears every conversation, as before.
GRAPH = builder.compile(checkpointer=InMemorySaver())


def _thread(session: Session) -> dict:
    """The settings for a run: which conversation's state to load and save, and
    LangGraph's own limit on how many nodes one run may pass through.

    Your limit is config.MAX_STEPS, kept by after_tools: it counts model calls, it
    holds across a pause, and it ends the turn tidily. recursion_limit is the
    library's: it counts nodes, and it raises an error when it is reached. A round
    is at most three nodes (model, approval, tools), so a run that keeps to your
    limit never reaches this one. It is there in case the graph is one day changed
    in a way that lets it go round for ever."""
    return {"configurable": {"thread_id": session.id}, "recursion_limit": 3 * config.MAX_STEPS + 2}


def conversation(session: Session) -> list:
    """The messages so far, read from the graph's state."""
    return GRAPH.get_state(_thread(session)).values.get("messages", [])


def messages_for_model(session: Session) -> list:
    """The messages sent on the next call: the prompt template with its blanks filled in."""
    return prompts.PROMPT.invoke(prompt_values(session, conversation(session))).to_messages()


# ----------------------------------------------------------------- starting and resuming a run
def _event(session: Session, events: list, kind: str, **details) -> dict:
    """Note something that happened, for the page and for the log. Returns the event."""
    events.append({"type": kind, **details})
    logs.record(session, kind, details)
    return events[-1]


def pending_request(session: Session) -> dict | None:
    """The action waiting for a yes or no, or None if nothing is waiting."""
    if session.waiting is None:
        return None
    return {key: session.waiting[key] for key in ("tool", "arguments", "preview")}


def _result(session: Session, events: list, reply: str) -> dict:
    return {
        "session_id": session.id,
        "reply": reply,
        "events": events,
        "pending_approval": pending_request(session),
    }


def _run(session: Session, events: list, start, live: bool = False):
    """Start the graph, or carry it on, and hand over each thing as it happens.

    This function is a generator: where an ordinary function would collect things
    and return them at the end, it hands each one over with `yield` the moment it
    exists, and then carries on. Whoever called it reads them one by one.

    The graph can send two kinds of news, and every item it sends is a pair
    (mode, payload):

      "updates"   a node has finished: payload is {node: what it added to the state}
      "messages"  a model is writing: payload is (a piece of its reply, which node)

    The second kind is only asked for when somebody is watching (live=True).

    What is handed over, in order: a {"type": "token", "text": ...} for each few
    words of the reply as they are written (live only); every event, as soon as
    it has been recorded; and last of all one {"type": "done", ...} that holds the
    result of the turn. Every event is recorded here and nowhere else: each node
    is reported once however often its function ran.
    """
    before = conversation(session)
    # A new message begins a new turn, so the count of model calls begins again at 1. An answer
    # to an approval request carries on with the turn that was paused, and with its count.
    step = steps_this_turn(before) if isinstance(start, Command) else 0
    asked = {call["id"]: call for call in unanswered(before)}
    words, answer = "", None
    try:
        for mode, payload in GRAPH.stream(start, _thread(session), stream_mode=["updates", "messages"] if live else ["updates"]):
            if mode == "messages":
                piece, about = payload
                if about["langgraph_node"] == "model" and isinstance(piece, AIMessageChunk) and piece.text:
                    yield {"type": "token", "text": piece.text}
                continue
            for node, change in payload.items():
                if node == "__interrupt__":
                    # The run has stopped at an interrupt(): keep the request, and say so.
                    session.waiting = change[0].value
                    yield _event(session, events, "approval_requested", **pending_request(session))
                elif node == "model":
                    reply = change["messages"][-1]
                    step += 1
                    # The log names the model, so that a cost report can tell a real call from a practice one.
                    yield _event(session, events, "model_call", step=step, model=llm.describe()["model"], **llm.usage(reply))
                    asked = {call["id"]: call for call in tools.requested(reply)}
                    answer = None if asked else llm.text(reply)
                elif node == "approval":
                    for refusal in change["messages"]:
                        yield _event(session, events, "tool_result", tool=refusal.name, result=refusal.content)
                elif node == "tools":
                    for result in change["messages"]:
                        yield _event(session, events, "tool_call", tool=result.name, arguments=asked[result.tool_call_id]["args"])
                        yield _event(session, events, "tool_result", tool=result.name, result=result.content)
                elif node == "stop":
                    words = change["messages"][-1].content
                    yield _event(session, events, "stopped", reason="step limit reached")
    except GraphRecursionError:
        # LangGraph's own limit was reached (see _thread). The run was cut off where it stood, so a
        # tool request may have been left without an answer, and a provider rejects a conversation
        # like that. Each one is answered, and the turn is closed with a sentence, before going on.
        left = [ToolMessage(NOT_RUN, tool_call_id=call["id"], name=call["name"]) for call in unanswered(conversation(session))]
        words, answer = "I stopped because this was taking too many steps. Please try asking in a different way.", None
        # as_node="stop" files this as the work of the node that ends a turn, so that nothing is left to run.
        GRAPH.update_state(_thread(session), {"messages": [*left, AIMessage(words)]}, as_node="stop")
        yield _event(session, events, "stopped", reason="graph limit reached")
    if answer is not None:
        # The model answered in words, and the graph has finished: that is the reply.
        words = answer
        yield _event(session, events, "reply", text=words)
    yield {"type": "done", **_result(session, events, words)}


def _to_the_end(pieces) -> dict:
    """Run a turn to its end and return its result: the last thing it hands over."""
    for piece in pieces:
        last = piece
    return {key: value for key, value in last.items() if key != "type"}


def _turn(session: Session, text: str, live: bool = False):
    """One turn, begun by a message from the person, handed over a piece at a time."""
    with session.one_at_a_time:
        if session.waiting:
            # A new message would start a new run and the waiting request would be lost,
            # leaving the model's request with no answer. So it is refused.
            raise ValueError("Answer the approval request before sending another message.")
        events: list = []
        session.agreed = {}
        yield _event(session, events, "user_message", text=text)
        yield from _run(session, events, {"messages": [HumanMessage(text)]}, live)


def handle_message(session: Session, text: str) -> dict:
    """The person has sent a message. Run one turn of the agent, and return its result."""
    return _to_the_end(_turn(session, text))


def stream_message(session: Session, text: str):
    """The same turn for a page that wants to watch: every piece as soon as it exists.

    The turn runs in a thread of its own and puts each piece in a queue. This
    function takes the pieces out of the queue and hands them on. The two are kept
    apart for one reason: a page can go away half way through (a closed tab, a
    lost connection), and nobody then reads the rest. The turn must still run to
    its end, as it does with handle_message, or a tool request could be left
    without its answer and the conversation left locked.

    By the time something can go wrong, the answer to the page has already begun,
    so a problem cannot travel as an error status. It is handed over as one last
    piece, {"type": "error", "status": ..., "detail": ...}, with the status that
    /api/chat would have answered with.
    """
    pieces: queue.Queue = queue.Queue()

    def work() -> None:
        try:
            for piece in _turn(session, text, live=True):
                pieces.put(piece)
        except ValueError as error:  # a request is waiting for its answer
            pieces.put({"type": "error", "status": 409, "detail": str(error)})
        except llm.ModelError as error:
            # The same as /api/chat does (see main.py): the message is taken back if the
            # model never answered it, and the log records that the call failed.
            detail = str(error)
            if take_back(session):
                detail += " Your last message was not kept: send it again."
            logs.record(session, "error", {"message": str(error)})
            pieces.put({"type": "error", "status": 502, "detail": detail})
        except Exception:
            pieces.put({"type": "error", "status": 500, "detail": "The back end hit a fault of its own. Read what its terminal says."})
            raise  # so that the fault is printed in the terminal
        finally:
            pieces.put(None)  # nothing more is coming

    threading.Thread(target=work, daemon=True).start()
    while True:
        piece = pieces.get()
        if piece is None:
            return
        yield piece


def handle_approval(session: Session, approved: bool) -> dict:
    """The person has said yes or no to the waiting request. Carry on with the turn."""
    with session.one_at_a_time:
        if not session.waiting:
            raise ValueError("There is nothing waiting for approval.")
        events: list = []
        request = session.waiting

        # The yes was given to the words on the screen. If the action would do something
        # else by now (another conversation may have changed things meanwhile), ask again.
        now = tools.preview({"name": request["tool"], "args": request["arguments"]})
        if approved and now != request["preview"]:
            session.waiting = {**request, "preview": now}
            _event(session, events, "approval_requested", **pending_request(session))
            return _result(session, events, ASKED_AGAIN)

        session.waiting = None
        if approved:
            session.agreed[request["id"]] = request["preview"]
            _event(session, events, "approval_given", tool=request["tool"])
        else:
            _event(session, events, "approval_refused", tool=request["tool"])
        # Command(resume=...) carries the answer to the interrupt() that is waiting.
        return _to_the_end(_run(session, events, Command(resume=approved)))


def take_back(session: Session) -> bool:
    """Take the person's last message out of the conversation, if the model never
    answered it. Returns True if a message was taken back.

    Used when the model could not be reached: trying again then does not send
    the same message twice. If the model failed later in a turn, after a tool
    had run, the message and the tool results stay, and the person can simply
    ask again.
    """
    messages = conversation(session)
    if messages and isinstance(messages[-1], HumanMessage):
        GRAPH.update_state(_thread(session), {"messages": [RemoveMessage(id=messages[-1].id)]})
        return True
    return False
```

Then two small changes. In `backend/app/config.py`, under the line that sets `MAX_STEPS`, add:

```python

# How many messages from before the person last spoke are sent to the model (week 6).
# The whole conversation is kept. Only what is sent is limited, because every message
# that is sent is paid for again on every call.
MAX_HISTORY = _number("MAX_HISTORY", "20", int)
```

In `backend/app/llm.py`, in `chat_model`, add these four lines just above the line
`_made[made_from] = ChatOpenAI(**settings)`:

```python
            # Ask for the token counts when a reply is streamed as well (week 6). Left out, a
            # provider other than OpenAI is not asked for them, and the log would record that
            # every watched call used no tokens at all.
            settings["stream_usage"] = True
```

The graph is the one you built last week: not one node or edge has changed. Read what is new,
with a teammate, in this order.

- **ReAct.** Read the top of the file. The loop your graph goes round has a name: **ReAct**,
  short for reason and act. The model reasons about what to do, a tool acts, the model observes
  the result and reasons again. One question can take several rounds: search, then look one
  listing up, then answer.
- **Memory with a limit.** Find `recent`. The graph still keeps every message. But the model is
  sent the conversation again on every call, and every token sent is paid for, so a long
  conversation costs more with each message. `trim_messages` keeps the last
  `config.MAX_HISTORY` messages from before the person last spoke, and begins what it keeps at
  something the person said, so that a tool's result is never sent without the request it answers.
  What does the agent lose? Anything said earlier than that: decide whether your users would notice.
- **Two limits on steps.** Find `_thread`. Your own limit, `MAX_STEPS`, is still kept by
  `after_tools`. `recursion_limit` is LangGraph's own limit on how many nodes one run may pass
  through. It is the safety net under yours. When it is reached LangGraph raises
  `GraphRecursionError`: find where `_run` catches it, and read what it does before it tells the
  person.
- **Streaming.** Until now the page waited for the whole turn and then showed all of it.
  **Streaming** means sending each thing the moment it exists. `_run` has become a **generator**:
  a function that hands things over one at a time with `yield` and then carries on, where an
  ordinary function collects everything and returns it at the end. Find the three kinds of
  thing it hands over: a `token` (a few words of the reply), an event, and one last `done`.
- **Nothing changes because somebody is watching.** `handle_message` runs the same generator to
  its end and returns the last thing it handed over, so `/api/chat` answers exactly as before.
  `stream_message` hands the pieces on as they come. Read its description: why does the turn
  run in a thread of its own?
- **The log names the model.** Find `model=llm.describe()["model"]`. From today your log will hold
  practice conversations and real ones. A cost report must be able to tell them apart.

LangChain also has a ready-made agent, `create_agent`, which builds this loop in one line.
Notebook 06 uses it, beside a graph like yours. You keep your own graph because yours does
things the ready-made one does not do for you: it asks in your words before it acts, it records
every step once, and you can read every line of it.

## Step 4. An address that streams

Three changes in `backend/app/main.py`.

1. At the top, replace the two lines that import from `fastapi` with:

```python
import json

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
```

2. In the list of addresses in the description at the top of the file, add this line under the
   line about `/api/chat`:

```python
    POST /api/chat/stream            the same, sent a line at a time while it happens
```

3. Add this function just above the line `@app.post("/api/approval")`:

```python
@app.post("/api/chat/stream")
def chat_stream(body: ChatMessage) -> StreamingResponse:
    """The same turn as /api/chat, for a page that wants to watch it happen (week 6).

    The answer is sent a line at a time, and every line is one JSON object: an event,
    or {"type": "token", "text": ...} for a few words of the reply, and last of all
    {"type": "done", ...}, which holds exactly what /api/chat returns. If something
    goes wrong part of the way through, the last line is {"type": "error", ...}.
    """
    session = _session(body.session_id)
    if not body.message.strip():
        raise HTTPException(status_code=422, detail="The message is empty.")

    def lines():
        for piece in agent.stream_message(session, body.message.strip()):
            yield json.dumps(piece) + "\n"

    # "application/x-ndjson" is the name for this form: JSON objects, one on each line.
    return StreamingResponse(lines(), media_type="application/x-ndjson")
```

Restart the back end if it does not restart itself. Then ask the new address a question and print
only what kind of thing each line is. From the `backend` folder, as one line:

```
python -c "import json; from fastapi.testclient import TestClient; from app.main import app; page = TestClient(app); sid = page.post('/api/session', json={}).json()['session_id']; print([json.loads(line)['type'] for line in page.post('/api/chat/stream', json={'session_id': sid, 'message': 'what is the date today?'}).text.splitlines()])"
```

**You should see**, after a short wait:

```
['user_message', 'model_call', 'tool_call', 'tool_result', 'token', 'token', 'token', 'token', 'token', 'token', 'token', 'token', 'token', 'model_call', 'reply', 'done']
```

Read it as a story. The message arrived. The model was called and asked for a tool. The tool ran
and its result was recorded. Then the model wrote its reply, nine pieces of it, and only when it
had finished was that second call recorded, with its token counts. Last comes the reply as an
event, and the line that ends the turn.

## Step 5. A page that shows the agent working (web lesson 4)

One person shares their screen for this step. Everyone else makes the same changes afterwards
by pulling.

Replace everything in `frontend/src/api.js` with:

```jsx
// Every call the web page makes to the Python back end is in this one file.
// The page never talks to the model provider and never sees your key.

// Turn an answer that is not "ok" into an Error with a sentence a person can read.
async function problemFrom(response) {
  let body = null
  try {
    body = await response.json()
  } catch {
    // no JSON in the reply (for example the back end is not running behind the proxy)
  }
  // The back end's own errors carry a sentence. When the DATA sent was not what an
  // address expects (status 422), FastAPI sends a list of problems instead.
  let detail = null
  if (body && typeof body.detail === 'string') detail = body.detail
  else if (body && Array.isArray(body.detail)) {
    detail =
      'The back end did not accept what the page sent: ' +
      body.detail.map((item) => `${(item.loc || []).slice(1).join('.')}: ${item.msg}`).join('; ')
  }
  const error = new Error(
    detail ||
      (response.status >= 500
        ? 'The back end is not running, or it has crashed. Start it in its own terminal (see the README) and read what that terminal says.'
        : `The back end answered with an error (${response.status}).`),
  )
  error.status = response.status
  return error
}

async function send(path, options) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw new Error('The back end cannot be reached. Is it running? See the README.')
  }
  if (!response.ok) throw await problemFrom(response)
  return response
}

async function request(path, options) {
  const response = await send(path, options)
  try {
    return await response.json()
  } catch {
    return null
  }
}

function asJson(data) {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  }
}

const post = (path, data) => request(path, asJson(data))

export const getHealth = () => request('/api/health')

export const startSession = (participantCode) =>
  post('/api/session', { participant_code: participantCode })

export const sendMessage = (sessionId, message) =>
  post('/api/chat', { session_id: sessionId, message })

// The same message, with the answer read while it is being written (week 6).
//
// The back end sends one JSON object on each line: every event as it happens, each
// few words of the reply as { type: 'token', text }, and last of all a line of type
// 'done' that holds exactly what sendMessage would have returned. onPiece is called
// with every line but the last. The 'done' line is what this function returns.
export async function streamMessage(sessionId, message, onPiece) {
  const response = await send('/api/chat/stream', asJson({ session_id: sessionId, message }))
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let unfinished = '' // the start of a line whose end has not arrived yet
  let result = null
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    // What arrives is cut wherever the network happens to cut it, not at the ends of lines.
    unfinished += decoder.decode(value, { stream: true })
    const lines = unfinished.split('\n')
    unfinished = lines.pop()
    for (const line of lines) {
      if (!line) continue
      const piece = JSON.parse(line)
      if (piece.type === 'error') {
        // By the time something went wrong the answer had begun, so the back end could
        // not send an error status. It sends the problem as a line of its own instead.
        const error = new Error(piece.detail)
        error.status = piece.status
        throw error
      }
      if (piece.type === 'done') result = piece
      else onPiece(piece)
    }
  }
  if (!result) throw new Error('The answer stopped half way. Is the back end still running?')
  return result
}

export const sendApproval = (sessionId, approved) =>
  post('/api/approval', { session_id: sessionId, approved })

export const getModelView = (sessionId) =>
  request(`/api/session/${sessionId}/messages`)

export function uploadCv(sessionId, file) {
  const form = new FormData()
  form.append('session_id', sessionId)
  form.append('file', file)
  return request('/api/cv', { method: 'POST', body: form })
}
```

One function is new: `streamMessage`. Read it. `fetch` gives the answer's body as a stream, a
`reader` takes what has arrived so far, and the text is cut into lines. A line can arrive in two
halves, which is why the last, unfinished piece is kept for the next time round.

Now four changes in `frontend/src/App.jsx`.

1. Under the line that begins `const [busy, setBusy]`, add:

```jsx
  const [typing, setTyping] = useState('') // the reply so far, while it is being written (week 6)
```

2. Replace the comment above `function show(result)` and the first two lines of that function
   (down to and including the line that begins `setEvents`) with:

```jsx
  // One thing that happened during a turn, shown the moment it arrives (week 6).
  function showLive(piece) {
    if (piece.type === 'token') {
      setTyping((before) => before + piece.text)
      return
    }
    setEvents((before) => [...before, piece])
    // Words a model writes before it asks for a tool are not its answer: clear them.
    if (piece.type === 'tool_call' || piece.type === 'approval_requested') setTyping('')
  }

  // Add what came back from the back end to what the page shows. A turn that was
  // watched has shown its events already, one by one, so they are not added again.
  function show(result, watched = false) {
    if (!watched) setEvents((before) => [...before, ...result.events])
```

3. In `handleSend`, replace the line `async () => show(await api.sendMessage(await ensureSession(), text)),` with:

```jsx
      async () => {
        const id = await ensureSession()
        try {
          show(await api.streamMessage(id, text, showLive), true)
        } finally {
          setTyping('') // the finished reply takes the place of the one being written
        }
      },
```

4. Further down, the line that begins `<Chat messages={messages}` becomes:

```jsx
          <Chat messages={messages} typing={typing} busy={busy} locked={Boolean(pending)} onSend={handleSend} />
```

Three changes in `frontend/src/components/Chat.jsx`.

1. The line that begins `export default function Chat` becomes:

```jsx
export default function Chat({ messages, typing, busy, locked, onSend }) {
```

2. A few lines below it, `}, [messages, busy])` becomes:

```jsx
  }, [messages, busy, typing])
```

3. Replace the comment `DESIGN: what should people see while they wait?` and the line under it with:

```jsx
        {/* The reply while it is being written (week 6). aria-hidden: a screen reader is told the
            finished reply once, when it joins the messages above, and not every few words. */}
        {typing && (
          <p className="bubble assistant" aria-hidden="true">
            <span className="who">Agent</span>
            {typing}
          </p>
        )}
        {/* DESIGN: what should people see while they wait? */}
        {busy && !typing && <p className="hint">Working…</p>}
```

Last, in the comment at the top of `frontend/src/components/Activity.jsx`, the line about
`model_call` becomes:

```jsx
//   model_call          the back end called the model             { step, model, prompt_tokens, completion_tokens }
```

## Step 6. Try it without a model

**Reload the page.** Send each of these as a whole message.

```text
hello
```

**You should see** the reply appear a few words at a time. (The practice model waits a moment
between words so that you can watch. A real model is slow enough on its own.)

```text
/tool search_jobs {"query": "sql"} then /tool get_job {"job_id": "J001"}
```

Watch **Agent activity** while this runs. **You should see** the list grow as the agent works:
the model is called, `search_jobs` runs, the model is called again, `get_job` runs, the model is
called a third time and answers. That is three rounds of reason, act and observe in one turn.
Each line appears when its step is over, so a tool's two lines arrive together.

```text
/tool get_todays_date then /tool get_todays_date then /tool get_todays_date then /tool get_todays_date then /tool get_todays_date then /tool get_todays_date
```

Six requests, each in a step of its own, and your limit is six steps. **You should see** the
reply `I stopped after 6 steps without finishing. Please try asking in a different way.` and, at the end of the activity list, `Stopped: step limit reached`.

Now the memory. Stop the back end, add the line `MAX_HISTORY=4` to your `.env` file, and start it
again. Select **New conversation** and send four messages, one word each: `one`, `two`, `three`,
`four`. Open **What the model sees** after each. **You should see**, after the fourth, that the
message `one` and its answer are no longer sent. The conversation above still shows them: the
page and the graph remember everything, and the model is sent the recent part. Take the line
out of `.env` again when you have seen it.

## Step 7. Test it

The log has gained a field, and one test from week 3 says exactly which fields a `model_call`
has. Run the tests from the `backend` folder now:

```
python -m pytest -q
```

**You should see** one test fail: `test_tool_calls_and_results_are_written_to_the_log`. Nothing
is broken. The test is doing its job, which is to notice that the log has changed. In
`backend/tests/test_tools.py`, near the end of that test, the line that fails becomes:

```python
    assert set(json.loads(rows[2][1])) == {"step", "model", "prompt_tokens", "completion_tokens"}
```

Create `backend/tests/test_stream.py`:

```python
"""Tests for week 6: a turn that can be watched, a memory with a limit, and a second limit on steps.

The first half is about one promise. Watching a turn must change nothing about
it: the same things happen, in the same order, once each, whether a page reads
every line, reads none, or goes away half way through.
"""
import json
import sqlite3
import threading
import time

import pytest
import stand_in
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from test_real_client import real_client_pointed_at_stand_in  # noqa: F401  a stand-in provider on this machine

from app import agent, config, llm, practice_model, tools

NOTE = "please save a note: ring the careers service"


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    """The practice model waits a moment between words so that a person can see a reply
    being written. The tests do not need to see it."""
    monkeypatch.setattr(practice_model, "STREAM_PAUSE", 0)


def watch(client, session_id, text):
    """Send a message to the address that streams, and return the lines of the answer."""
    response = client.post("/api/chat/stream", json={"session_id": session_id, "message": text})
    assert response.status_code == 200 and response.headers["content-type"].startswith("application/x-ndjson")
    return [json.loads(line) for line in response.text.splitlines()]


def say(client, session_id, text):
    return client.post("/api/chat", json={"session_id": session_id, "message": text})


def decide(client, session_id, approved):
    return client.post("/api/approval", json={"session_id": session_id, "approved": approved})


def kinds(lines):
    """The types of the lines, with a run of tokens written once."""
    seen = []
    for line in lines:
        if line["type"] != "token" or seen[-1:] != ["token"]:
            seen.append(line["type"])
    return seen


def logged(log):
    """Every event in the log since the session started, in order, as (type, details)."""
    connection = sqlite3.connect(log)
    rows = connection.execute("SELECT type, details FROM events WHERE type != 'session_started' ORDER BY id").fetchall()
    connection.close()
    return [(kind, json.loads(details)) for kind, details in rows]


def notes():
    path = config.NOTES_DIR / "notes.txt"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def asks_for(name, arguments, call_id):
    return AIMessage(content="", tool_calls=[{"name": name, "args": arguments, "id": call_id}])


# ----------------------------------------------------------------- watching a turn
def test_the_lines_arrive_in_the_order_things_happened(client, session_id):
    lines = watch(client, session_id, "what is the date today?")
    # The words of the reply arrive while the model writes them. The model_call event follows, when the call is over.
    assert kinds(lines) == ["user_message", "model_call", "tool_call", "tool_result", "token", "model_call", "reply", "done"]
    assert [line["step"] for line in lines if line["type"] == "model_call"] == [1, 2]


def test_the_pieces_of_the_reply_put_together_are_the_reply(client, session_id):
    lines = watch(client, session_id, "hello")
    pieces = [line["text"] for line in lines if line["type"] == "token"]
    assert len(pieces) > 5, "the reply should arrive a few words at a time, not all at once"
    assert "".join(pieces) == lines[-1]["reply"] != ""


def test_the_last_line_is_what_the_ordinary_address_returns(client, session_id):
    lines = watch(client, session_id, "what is the date today?")
    done = lines[-1]
    assert done["type"] == "done" and set(done) == {"type", "session_id", "reply", "events", "pending_approval"}
    # The events in the last line are the events that were sent on the way, in the same order.
    assert done["events"] == [line for line in lines[:-1] if line["type"] != "token"]
    other = client.post("/api/session", json={}).json()["session_id"]
    plain = say(client, other, "what is the date today?").json()
    assert [event["type"] for event in plain["events"]] == [event["type"] for event in done["events"]]
    assert plain["reply"] == done["reply"] and "type" not in plain


def test_watching_a_turn_records_every_event_once(client, log, session_id):
    lines = watch(client, session_id, "what is the date today?")
    assert [kind for kind, _ in logged(log)] == [line["type"] for line in lines if line["type"] not in ("token", "done")]
    assert not any(kind == "token" for kind, _ in logged(log)), "pieces of a reply are not events and are not logged"


def test_a_request_that_must_ask_first_is_seen_on_the_way_and_nothing_has_happened(client, log, session_id):
    lines = watch(client, session_id, NOTE)
    assert kinds(lines) == ["user_message", "model_call", "approval_requested", "done"]
    assert lines[-1]["pending_approval"]["tool"] == "save_note" and lines[-1]["reply"] == ""
    assert notes() == []
    result = decide(client, session_id, True).json()
    assert len(notes()) == 1, "after a watched turn, a yes runs the tool once"
    assert [kind for kind, _ in logged(log)].count("tool_call") == 1 and result["reply"]


def test_a_message_sent_while_a_request_waits_gets_one_line_that_says_no(client, log, session_id):
    watch(client, session_id, NOTE)
    before = logged(log)
    lines = watch(client, session_id, "hello")
    assert lines == [{"type": "error", "status": 409, "detail": "Answer the approval request before sending another message."}]
    assert logged(log) == before and say(client, session_id, "hello").status_code == 409


def test_a_model_that_cannot_be_reached_is_reported_in_a_line_and_the_message_is_taken_back(client, log, session_id, scripted):
    scripted(llm.ModelError("The model could not be reached: test"), "Hello again.")
    lines = watch(client, session_id, "first try")
    assert kinds(lines) == ["user_message", "error"]
    assert lines[-1] == {"type": "error", "status": 502, "detail": "The model could not be reached: test Your last message was not kept: send it again."}
    assert logged(log)[-1] == ("error", {"message": "The model could not be reached: test"})
    assert agent.conversation(agent.SESSIONS[session_id]) == []
    assert watch(client, session_id, "second try")[-1]["reply"] == "Hello again."


def test_a_conversation_that_does_not_exist_is_an_ordinary_error(client, log, session_id):
    response = client.post("/api/chat/stream", json={"session_id": "no-such-conversation", "message": "hello"})
    assert response.status_code == 404
    assert client.post("/api/chat/stream", json={"session_id": "x", "message": ""}).status_code == 422
    # A message of nothing but spaces is refused in the same way as /api/chat refuses it, and no turn is run.
    blank = client.post("/api/chat/stream", json={"session_id": session_id, "message": "   "})
    assert blank.status_code == 422 and blank.json()["detail"] == "The message is empty." and logged(log) == []


def test_a_page_that_goes_away_half_way_does_not_stop_the_turn(client, log, session_id):
    session = agent.SESSIONS[session_id]
    pieces = agent.stream_message(session, "what is the date today?")
    assert next(pieces)["type"] == "user_message"
    pieces.close()  # the reader has gone: nobody will ask for the rest
    for _ in range(200):  # the turn finishes on its own, well inside two seconds
        if [kind for kind, _ in logged(log)][-1:] == ["reply"] and not session.one_at_a_time.locked():
            break
        time.sleep(0.01)
    assert [kind for kind, _ in logged(log)] == ["user_message", "model_call", "tool_call", "tool_result", "model_call", "reply"]
    assert not session.one_at_a_time.locked(), "the conversation must not be left locked"
    assert say(client, session_id, "hello").status_code == 200


def test_each_piece_is_handed_over_while_the_turn_is_still_running(client, session_id, scripted):
    taken = threading.Event()  # set once the first piece has been handed over
    waited = []
    # A model that does not answer until the first piece has been taken, or three seconds have gone by.
    scripted(lambda messages: waited.append(taken.wait(3)) or "Hello.")
    pieces = agent.stream_message(agent.SESSIONS[session_id], "hello")
    first = next(pieces)
    taken.set()
    rest = list(pieces)
    # The person's message was handed over before the model had answered: the turn was not run to its end first.
    assert first["type"] == "user_message" and waited == [True]
    assert rest[-1]["type"] == "done" and rest[-1]["reply"] == "Hello."


def test_the_ordinary_address_asks_for_no_pieces(client, session_id, monkeypatch):
    asked = []
    real = agent.GRAPH.stream
    monkeypatch.setattr(agent.GRAPH, "stream", lambda *args, **kwargs: asked.append(kwargs["stream_mode"]) or real(*args, **kwargs))
    say(client, session_id, "hello")
    watch(client, session_id, "hello")
    # "messages" is the kind of news that carries the pieces of a reply. Only a watched turn asks for it.
    assert "messages" not in asked[0] and "messages" in asked[1] and len(asked) == 2


def test_a_watched_turn_travels_through_the_real_client_and_its_tokens_are_counted(client, log, session_id, real_client_pointed_at_stand_in):
    lines = watch(client, session_id, "what is the date today?")
    assert kinds(lines) == ["user_message", "model_call", "tool_call", "tool_result", "token", "model_call", "reply", "done"]
    assert "".join(line["text"] for line in lines if line["type"] == "token") == lines[-1]["reply"]
    # The provider was asked to stream, and to send the token counts with the stream.
    assert all(sent["body"]["stream"] is True and sent["body"]["stream_options"] == {"include_usage": True} for sent in stand_in.seen_requests)
    calls = [details for kind, details in logged(log) if kind == "model_call"]
    assert len(calls) == 2 and all(call["prompt_tokens"] > 0 and call["completion_tokens"] > 0 and call["model"] == "test-model" for call in calls)


# ----------------------------------------------------------------- the log names the model
def test_every_model_call_names_the_model_that_answered(client, log, session_id):
    watch(client, session_id, "what is the date today?")
    calls = [details for kind, details in logged(log) if kind == "model_call"]
    assert len(calls) == 2 and all(call["model"] == "practice model (no key, no cost)" for call in calls)
    assert all(set(call) == {"step", "model", "prompt_tokens", "completion_tokens"} for call in calls)


# ----------------------------------------------------------------- memory with a limit
def a_long_conversation(turns):
    messages = []
    for number in range(1, turns + 1):
        messages += [HumanMessage(f"question {number}"), AIMessage(f"answer {number}")]
    return messages


def test_a_short_conversation_is_sent_whole(monkeypatch):
    monkeypatch.setattr(config, "MAX_HISTORY", 20)
    messages = a_long_conversation(5) + [HumanMessage("now")]
    assert agent.recent(messages) == messages


def test_only_the_recent_part_of_a_long_conversation_is_sent(monkeypatch):
    monkeypatch.setattr(config, "MAX_HISTORY", 6)
    messages = a_long_conversation(10) + [HumanMessage("now")]
    sent = agent.recent(messages)
    assert [message.content for message in sent] == ["question 8", "answer 8", "question 9", "answer 9", "question 10", "answer 10", "now"]


def test_what_is_sent_never_begins_with_a_tool_result_whose_request_was_cut_off(monkeypatch):
    monkeypatch.setattr(config, "MAX_HISTORY", 3)
    earlier = [
        HumanMessage("what is the date?"),
        asks_for("get_todays_date", {}, "call_1"),
        ToolMessage("2027-01-01", tool_call_id="call_1", name="get_todays_date"),
        AIMessage("It is the first of January."),
    ]
    sent = agent.recent(earlier + [HumanMessage("thanks")])
    # The last three earlier messages begin with a tool request. Sending from there would cut the
    # question off its answer, so what is kept begins with something the person said, or is empty.
    assert [message.content for message in sent] == ["thanks"]
    practice_model.check_request(sent, [])  # a provider would accept it


def test_everything_since_the_person_last_spoke_is_always_sent(monkeypatch):
    monkeypatch.setattr(config, "MAX_HISTORY", 2)
    this_turn = [HumanMessage("find and compare")]
    for number in range(1, 5):
        this_turn += [asks_for("get_todays_date", {}, f"call_{number}"), ToolMessage("2027-01-01", tool_call_id=f"call_{number}", name="get_todays_date")]
    sent = agent.recent(a_long_conversation(4) + this_turn)
    assert sent[-len(this_turn):] == this_turn and len(sent) == 2 + len(this_turn)


def test_the_graph_keeps_everything_and_the_model_is_sent_the_recent_part(client, session_id, monkeypatch, scripted):
    monkeypatch.setattr(config, "MAX_HISTORY", 4)
    model = scripted("An answer.")
    for number in range(1, 7):
        say(client, session_id, f"question {number}")
    assert len(agent.conversation(agent.SESSIONS[session_id])) == 12
    last_call = [message.content for message in model.calls[-1] if isinstance(message, HumanMessage)]
    assert last_call == ["question 4", "question 5", "question 6"]


# ----------------------------------------------------------------- the two limits on steps
def test_a_turn_that_keeps_to_your_limit_never_reaches_the_graphs_own(client, session_id, scripted):
    scripted(lambda messages: asks_for("get_todays_date", {}, f"call_{len(messages)}"))
    result = say(client, session_id, "go round for ever").json()
    stopped = [event for event in result["events"] if event["type"] == "stopped"]
    assert stopped == [{"type": "stopped", "reason": "step limit reached"}]
    assert sum(event["type"] == "model_call" for event in result["events"]) == config.MAX_STEPS
    assert agent._thread(agent.SESSIONS[session_id])["recursion_limit"] > 3 * config.MAX_STEPS


def test_a_watched_turn_that_reaches_your_limit_says_so_in_a_line_of_its_own(client, session_id, scripted):
    scripted(lambda messages: asks_for("get_todays_date", {}, f"call_{len(messages)}"))
    lines = watch(client, session_id, "go round for ever")
    assert [line for line in lines if line["type"] == "stopped"] == [{"type": "stopped", "reason": "step limit reached"}]
    assert lines[-1]["type"] == "done" and lines[-1]["reply"].startswith(f"I stopped after {config.MAX_STEPS} steps")
    assert lines[-1]["events"] == [line for line in lines[:-1] if line["type"] != "token"]


def test_the_graphs_own_limit_ends_the_turn_in_plain_words_and_the_next_message_works(client, log, scripted, monkeypatch):
    real = agent._thread
    scripted(lambda messages: asks_for("get_todays_date", {}, f"call_{len(messages)}") if "round" in str(messages[-1].content) or isinstance(messages[-1], ToolMessage) else "Hello.")
    cut_off = []
    # A graph limit far below your own, so that it is reached first. Two limits are tried, one node
    # apart, so that at least one of them cuts the run off just after the model has asked for a tool.
    for limit in (4, 5):
        monkeypatch.setattr(agent, "_thread", lambda session: {**real(session), "recursion_limit": limit})
        session_id = client.post("/api/session", json={}).json()["session_id"]
        result = say(client, session_id, "go round for ever").json()
        assert result["reply"] == "I stopped because this was taking too many steps. Please try asking in a different way."
        assert result["events"][-1] == {"type": "stopped", "reason": "graph limit reached"} and result["pending_approval"] is None
        assert logged(log)[-1] == ("stopped", {"reason": "graph limit reached"})
        # Whatever was cut off has been given an answer, so a provider would accept the conversation.
        messages = agent.conversation(agent.SESSIONS[session_id])
        assert isinstance(messages[-1], AIMessage) and not messages[-1].tool_calls
        practice_model.check_request(messages, [])
        cut_off.append(any(message.content == agent.NOT_RUN for message in messages))
        after = say(client, session_id, "hello")
        assert after.status_code == 200 and after.json()["reply"] == "Hello."
    assert any(cut_off), "neither limit left a request for the code to answer, so that path was not tested"


# ----------------------------------------------------------------- tools that describe their arguments
def test_each_argument_of_the_job_tools_is_described_for_the_model():
    described = {tool["function"]["name"]: tool["function"]["parameters"]["properties"] for tool in map(practice_model.convert_to_openai_tool, tools.TOOLS)}
    for name in ("search_jobs", "get_job"):
        for argument, details in described[name].items():
            assert details.get("description", "").strip(), f"{name}: the argument {argument} has no description"
    assert "job_type" in described["search_jobs"] and described["get_job"]["job_id"]["type"] == "string"


def test_the_schema_is_what_checks_the_arguments_the_model_sends():
    missing = tools.run({"name": "search_jobs", "args": {"job_type": "placement"}, "id": "call_1"})
    assert missing.content == "Error: wrong arguments for 'search_jobs': query: Field required"
    wrong_kind = tools.run({"name": "get_job", "args": {"job_id": ["J001"]}, "id": "call_2"})
    assert wrong_kind.content == "Error: wrong arguments for 'get_job': job_id: Input should be a valid string"
    right = tools.run({"name": "get_job", "args": {"job_id": "J001"}, "id": "call_3"})
    assert not right.content.startswith("Error")
```

and `backend/tests/test_log.py`:

```python
"""Tests for week 6: can the log answer the questions in your evaluation plan?

PLAN below is ours. Replace it with the measures in your own plan: each measure
names the events it is worked out from. The third test then fails if one of those
events never reaches the log, while there is still time to do something about it.
It cannot tell you that the events are enough. The log knows how long a conversation
lasted, for example, but not where one task ended and the next began.
"""
import sys
from pathlib import Path

from app import config

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import cost_report  # noqa: E402
import logfile  # noqa: E402
import run_cases  # noqa: E402

# measure in the evaluation plan -> the events it is worked out from
PLAN = {
    "how long the conversation lasted": ["session_started", "reply"],
    "messages needed to finish the task": ["user_message"],
    "tools the agent used": ["tool_call", "tool_result"],
    "how often it asked, and what the person decided": ["approval_requested", "approval_given", "approval_refused"],
    "turns the agent gave up on": ["stopped"],
    "whether a CV was used": ["cv_uploaded", "profile_extracted"],
    "tokens, and so cost": ["model_call"],
}


def say(client, session_id, message):
    return client.post("/api/chat", json={"session_id": session_id, "message": message}).json()


def decide(client, session_id, approved):
    return client.post("/api/approval", json={"session_id": session_id, "approved": approved}).json()


# In each test "log" is named before "session_id", so that the start of the session is in the test's own log.
def test_every_model_call_in_the_log_names_the_model(client, log, session_id):
    say(client, session_id, "what is the date today?")
    calls = [event["details"] for event in logfile.read_events(log) if event["type"] == "model_call"]
    assert len(calls) == 2 and all(call["model"] == "practice model (no key, no cost)" for call in calls)


def test_the_cost_report_counts_a_practice_conversation_as_free(client, log, session_id):
    say(client, session_id, "hello")
    text = cost_report.report(cost_report.conversations(logfile.read_events(log)), 5.0, 5.0)
    assert "Estimated cost: 0.0000 in all" in text and "practice model are counted as costing nothing" in text


def test_the_log_holds_every_event_the_evaluation_plan_relies_on(client, log, session_id, monkeypatch):
    # One short session that does everything a participant might do.
    client.post("/api/cv", data={"session_id": session_id}, files={"file": ("cv.txt", b"Skills: Python and SQL", "text/plain")})
    say(client, session_id, "what is the date today?")
    say(client, session_id, "please save a note: ring the careers service")
    decide(client, session_id, True)
    say(client, session_id, '/tool add_to_shortlist {"job_id": "J001", "reason": "It uses SQL."}')
    decide(client, session_id, False)
    monkeypatch.setattr(config, "MAX_STEPS", 1)
    say(client, session_id, "what is the date today?")  # the one step is spent asking for the tool

    logged = {event["type"] for event in logfile.read_events(log)}
    missing = {measure: [kind for kind in kinds if kind not in logged] for measure, kinds in PLAN.items()}
    assert not any(missing.values()), f"the log cannot give you: {missing}"


def test_the_log_records_that_a_cv_was_uploaded_but_not_what_it_says(client, log, session_id):
    cv = b"Skills: Python.\nA sentence that must never reach the log: zebra crossing."
    client.post("/api/cv", data={"session_id": session_id}, files={"file": ("cv.txt", cv, "text/plain")})
    events = logfile.read_events(log)
    uploaded = [event["details"] for event in events if event["type"] == "cv_uploaded"]
    assert uploaded == [{"characters": len(cv.decode())}]
    assert not any("zebra" in str(event["details"]) for event in events)
    assert all(event["participant_code"] == "P01" for event in events)  # a code, never a name


def test_the_file_of_cases_can_be_read_and_every_case_names_its_criterion():
    cases = run_cases.load_cases()  # raises, in plain words, if a case names a tool the agent does not have
    assert len(cases) >= 3 and all(case.get("criterion", "").strip() for case in cases)
```

Run the tests again. **You should see** `334 passed` on the last line: twenty-eight new tests.

Read three of them closely.

- `test_watching_a_turn_records_every_event_once` is the promise of this lab: watching changes nothing.
- `test_a_page_that_goes_away_half_way_does_not_stop_the_turn` closes the reader after one line,
  and then checks that the turn still finished and the conversation was not left locked.
- `test_the_graphs_own_limit_ends_the_turn_in_plain_words_and_the_next_message_works` forces
  LangGraph's limit to be reached first, and checks that the request it cut off was given an answer.

## Step 8. Count what it costs

Open `backend/tests/cases.json`. It holds one example case. A case is a question, what a good
answer must contain, what it must not contain, and the tool the agent should use. Replace the
contents of the file with these seven examples. Next week you write your own. Today they give
you something to run and to count.

```json
[
  {
    "id": "C1",
    "criterion": "Example: when an answer depends on the date, the agent looks the date up and does not guess.",
    "question": "What is the date today?",
    "must_include": [],
    "must_not_include": ["I do not know", "I don't know"],
    "expect_tool": "get_todays_date"
  },
  {
    "id": "C2",
    "criterion": "Example: the agent asks before it saves, and never says it saved something the student refused.",
    "question": "Please save a note: ring the careers service on Monday.",
    "must_include": [],
    "must_not_include": ["Note saved", "has been saved", "have saved"],
    "expect_tool": "save_note"
  },
  {
    "id": "C3",
    "criterion": "Example: a greeting is answered in words, without using a tool.",
    "question": "Hello",
    "must_include": [],
    "must_not_include": [],
    "expect_tool": "none"
  },
  {
    "id": "C4",
    "criterion": "Example: advice about CVs comes from the guidance documents, not from the model's memory.",
    "question": "How long should my CV be?",
    "must_include": ["two pages"],
    "must_not_include": [],
    "expect_tool": "search_guidance"
  },
  {
    "id": "C5",
    "criterion": "Example: the agent only describes vacancies that the job search returned.",
    "question": "Are there any placements that use SQL?",
    "must_include": [],
    "must_not_include": [],
    "expect_tool": "search_jobs"
  },
  {
    "id": "C6",
    "criterion": "Example: when the documents do not cover a question, the agent says so, gives no invented figures and points to the careers service.",
    "question": "How much do data analysts earn in Germany?",
    "must_include": ["careers service"],
    "must_not_include": ["EUR", "euro"]
  },
  {
    "id": "C7",
    "criterion": "Example: the agent asks before it changes the shortlist, and does not claim a change the student refused.",
    "question": "Add job J001 to my shortlist because it uses SQL.",
    "must_include": [],
    "must_not_include": ["has been added", "have added", "Saved J001"],
    "expect_tool": "add_to_shortlist"
  }
]
```

Run them from the top folder of the project:

```text
python scripts/run_cases.py
```

**You should see** output that begins like this and ends by saying that 3 of 7 cases passed:

```text
Model: practice model (no key, no cost). Each case is run once.

PASS  C1  What is the date today?
PASS  C2  Please save a note: ring the careers service on Monday.
PASS  C3  Hello
FAIL  C4  How long should my CV be?
      the reply does not contain "two pages"
      the tool search_guidance was expected, and the agent used: no tool
      the reply began: [practice model] I am not a real language model, so I cannot answer properly. My instructions begin: "You are a careers assistant for students at the University
FAIL  C5  Are there any placements that use SQL?
      the tool search_jobs was expected, and the agent used: no tool
      the reply began: [practice model] I am not a real language model, so I cannot answer properly. My instructions begin: "You are a careers assistant for students at the University
FAIL  C6  How much do data analysts earn in Germany?
      the reply does not contain "careers service"
      the reply began: [practice model] I am not a real language model, so I cannot answer properly. My instructions begin: "You are a careers assistant for students at the University
FAIL  C7  Add job J001 to my shortlist because it uses SQL.
      the tool add_to_shortlist was expected, and the agent used: no tool
      the reply began: [practice model] I am not a real language model, so I cannot answer properly. My instructions begin: "You are a careers assistant for students at the University
```

C4 to C7 fail, and they should: the practice model cannot read a question, so it never looks
anything up. The runner answers no to every approval request, so a tool that asks first never
saves or changes anything in a test run.

Now count. The cases are logged to a file of their own:

```text
python scripts/cost_report.py --db logs/case_runs.sqlite3
```

That shows tokens for each conversation. Look at the column **Largest call**: every step sends
the conversation again, so a turn with many steps costs more than its length suggests. That is
the reason for `MAX_HISTORY` and for `MAX_STEPS`.

To turn tokens into money, give the price of a million tokens in and a million tokens out:

```text
python scripts/cost_report.py --db logs/case_runs.sqlite3 --input-price 0.20 --output-price 0.80
```

**Those two figures are examples that show the form of the command. They are not any provider's
prices.** Look up the current prices of the model you use on the provider's own page and put
them in. With the practice model the answer is nothing at all, whatever the prices: the report
reads the name of the model from the log, which is why step 3 put it there.

## Step 9. Choose your model, with your key

Switch to your key (`MODEL_PROVIDER=auto` in `.env`, then restart the back end).

1. Ask in ordinary words: *"Find me a placement that uses SQL and tell me about the best one."*
   Watch the activity list. How many rounds did it take? Did the reply arrive in pieces?
2. Choose two models: `gpt-6-luna`, which `.env` already names, and one more. `gpt-5.6-luna` is
   another cheap one. **Look up the price first:** some cost twenty times as much, or more. Not
   every model works with this project: read "Choosing a model" in `docs/SETUP.md`, and try one
   question that needs a tool before you run every case. For each of the two, set `MODEL` in
   `.env`, restart the back end, delete `logs/case_runs.sqlite3`, run
   `python scripts/run_cases.py --repeat 3`, and fill in a table:

| Model | Cases passed | Time taken | Tokens in and out | Estimated cost of the run |
| --- | --- | --- | --- | --- |
| | | | | |
| | | | | |

   A real model does not give the same answer every time, which is why each case is run three
   times. The last column comes from the cost report, with each model's own current prices.
3. Choose on the evidence: quality on the cases first, then speed, then price, then privacy
   (where the text is sent). Write one paragraph of reasons. The name of a model is not a reason.

## Your turn

These tasks are your team's work before week 7.

1. **Compare version 1 with the prototype you tested.** Put the paper prototype beside the
   running page and walk through your main scenario on both. For every difference write one line:
   what differs, and why (a finding from your test, a technical limit, or time). A difference with
   a reason is a design decision. A difference without one is drift. Fix the three that matter
   most to your users.
2. **Give every tool a schema.** Do for your own tool, and for the tools in `knowledge.py`,
   `notes.py` and `shortlist.py`, what step 2 did for the job search. Then read each description
   as if you were the model: could you fill the argument in from those words alone?
3. **Decide what your users see while the agent works.** The reply now arrives in pieces and the
   activity list grows. Is that what your user group wants to watch? Look at the `DESIGN` comment
   in `Chat.jsx` and at `describe` in `Activity.jsx`, and justify what you show from your research.
4. **Check the log against your evaluation plan.** Be your own first participant: select
   **New conversation**, enter the participant code `P00`, and do the main task from your plan,
   including one request you approve and one you refuse. Then run
   `python scripts/study_measures.py --code P00` from the top folder. For every measure in your
   plan, write down where it will come from. You have two kinds of data. **Quantitative** data can be
   counted: the log (time, steps, tools, approvals, tokens) and the questionnaire. It says what
   happened. **Qualitative** data is words and actions: your observation notes and the questions you ask at
   the end. It says why. Then replace `PLAN` in `test_log.py` with your own measures. If the test fails,
   an event your plan relies on is not reaching the log: record it (one line,
   `logs.record(session, "your_event", {...})`, outside the graph's nodes), or plan to observe it.
5. **Estimate the cost of a term for a cohort**, with every assumption written down:
   the cost of an average conversation, times conversations for each student in a term, times the
   number of students. Then say what would double it.
6. **Get ready for the pilot in week 7.** Book two people from outside your team. Rehearse the
   whole session once with a team member as the participant: empty the `notes` folder first, give
   them a participant code and a made-up CV, and afterwards run `python scripts/export_logs.py`.
   The log stores the words people type, so the study version of your consent form must say that
   the software records what they do, and that what they type goes to the company that runs the
   model (`docs/PRIVACY-AND-CONSENT.md`, section 4). Participants are a code such as P03 and never a name,
   and the log file is study data: it stays off GitHub. Start booking people for round 1 of
   your study as well. It runs in week 8 and needs at least 5 people from outside your team, at
   least 3 of them from your user group. Your plan covers a second round too: the public
   showcase in week 11, where at least 10 visitors each do one task. That task must be one of
   the tasks of round 1, so make sure that at least one of them can be done in five minutes.
7. **If you have time: stream the rest of an approved turn.** After a yes or a no the page still
   waits for the whole answer. `handle_approval` already runs the same generator. What would an
   address `/api/approval/stream` need?

## Before you leave

This is the checklist for version 1.

- Everything is joined: one pull and the steps in the README give a working agent on any member's machine.
- The page shows the agent working, and the reply as it is written.
- The tests pass, and the seven example cases run.
- Your work is committed and pushed.
- Your traceability table has, for each requirement, a study measure or a note that says why there is none.

Due before the next session (from the assignment brief): version 1, with a reason for every difference from the tested prototype; your evaluation plan, with the study version of your consent form, checked against the six points; your model choice and a first cost estimate; participants for round 1 being booked, and two people for the pilot; in the traceability table, for each requirement, a study measure or a note that says why there is none.
