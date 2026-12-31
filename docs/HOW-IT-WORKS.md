# How the parts fit together

This page describes the project as you download it in week 1, and says where each later lab
changes it. Read it again when a lab changes the part you are working on.

## Three parts

```
  Your browser                Your machine                    Someone else's computers
+----------------+   /api   +----------------------+  HTTPS  +----------------------+
|   Web page     | <------> |   Python back end    | <-----> |   Model provider     |
|   (React)      |          |   agent, logs        |         |   the language model |
|                |          |   holds your key     |         |                      |
+----------------+          +----------------------+         +----------------------+
 frontend/                   backend/
```

- **The web page** shows the conversation and sends what the person types to the back end.
  It runs in the browser. It never sees your key and never talks to the model provider.
- **The back end** holds the agent: its instructions, the conversation so far and the log
  (and, from week 3, its tools). It is the only part that has your key.
- **The model provider** receives a list of messages and returns one message. It keeps nothing
  between calls.

With the practice model, the third box is replaced by a few lines of Python on your own
machine (`backend/app/practice_model.py`) and nothing leaves it.

## The two libraries

The back end is built with two libraries, and the module teaches both.

**LangChain** gives every model provider the same face. Your code makes messages
(`SystemMessage` for your instructions, `HumanMessage` for the person, `AIMessage` for what the
model returns), hands them to a chat model with `model.invoke(messages)`, and gets one message
back. Which model answers is decided in one file, `llm.py`: `ChatOpenAI` when there is a key in
`.env`, the practice model when there is not. Nothing else in the back end knows the
difference. From week 3 you also use LangChain's prompt templates, chains and tools.

**LangGraph** (from week 5) describes the agent as a graph: boxes that each do one job, and
arrows that say what happens next. Its particular strength is that a graph can pause in the
middle, wait for a person to say yes or no, and carry on from where it stopped.

A library is not free. It is one more thing between you and the model, it changes from one
release to the next, and when something goes wrong you have to know what it did for you. That
is why week 3 has you write the agent loop by hand once, before week 5 hands it to a graph.

## What happens when someone presses Send

1. `Chat.jsx` calls `handleSend` in `App.jsx`, which calls `sendMessage` in `api.js`.
2. `api.js` sends `POST /api/chat` with the conversation's id and the text.
3. In the back end, `main.py` receives it and calls `handle_message` in `agent.py`.
4. `agent.py` runs one turn:
   1. Add the person's message to the conversation.
   2. Build the list of messages: your instructions from `prompts.py` (a `SystemMessage`), the
      CV if one was uploaded (a `HumanMessage`, because it is text from outside your system),
      then the whole conversation so far.
   3. Send them to the model: `llm.chat_model().invoke(messages)`.
   4. Add the model's reply to the conversation.
5. `main.py` sends back the reply and the list of events.
6. `App.jsx` adds them to what the page shows.

Each call to the model is given 60 seconds (`MODEL_TIMEOUT`) and is not tried again if it
fails: the person is told, and can ask again.

**How step 4 grows.** In week 3 the model is given tools, and step 4 becomes a loop: if the
model asks for a tool, run it, add the result to the conversation and call the model again,
until it answers in words. The loop stops after six model calls in one turn (`MAX_STEPS`), so a
confused model cannot run up a bill. In week 5 the loop becomes a LangGraph graph with three
boxes (call the model, ask the person, run the tools), and a turn can stop half way to wait for
a yes or no. In week 6 the page starts to show the answer as it is written.

## Where the conversation is kept

In the back end's memory, in `agent.SESSIONS`, under a random id. Each conversation is a
`Session`, and its `messages` list holds the LangChain messages in order. The page holds only
the id and a copy of what to display. (From week 5 the graph keeps the messages, in what
LangGraph calls a checkpointer, under the same id. They are still in the back end's memory.)

Two consequences:

- The model "remembers" earlier turns only because the back end sends them all again on
  every call. Open **What the model sees** on the page to watch this.
- Restarting the back end forgets every conversation, and it restarts each time you save one
  of its files. The page notices, says so, and sends your message again as the start of a new
  conversation. If your users need the agent to remember them between visits, that is
  something you would design and build (it is one of the optional extensions).

## What the back end sends to the page

Every reply from `/api/chat` and `/api/approval` has this shape:

```json
{
  "session_id": "3f9c...",
  "reply": "The text the agent wants to say, or an empty string",
  "events": [
    {"type": "user_message", "text": "..."},
    {"type": "model_call", "step": 1, "prompt_tokens": 210, "completion_tokens": 18},
    {"type": "tool_call", "tool": "get_todays_date", "arguments": {}},
    {"type": "tool_result", "tool": "get_todays_date", "result": "Monday 01 February 2027"},
    {"type": "model_call", "step": 2, "prompt_tokens": 241, "completion_tokens": 30},
    {"type": "reply", "text": "..."}
  ],
  "pending_approval": null
}
```

That example is a turn from week 3 on, in which the agent used a tool. In week 1 a turn has
three events: `user_message`, `model_call`, `reply`.

`events` is the raw material for showing people what the agent is doing. `Activity.jsx` prints
them as a plain list. How much of this your users should see, and in what words, is a design
decision for your team.

The types of event:

| Type | Meaning | Details |
|---|---|---|
| `session_started` | a conversation began (log only) | none |
| `cv_uploaded` | a CV was read (log only) | `characters`: its length, never its text |
| `user_message` | the person sent a message | `text` |
| `model_call` | the back end called the model | `step`, `prompt_tokens`, `completion_tokens` |
| `tool_call` (from week 3) | a tool is about to run | `tool`, `arguments` |
| `tool_result` (from week 3) | what the model is told about a tool request: its result, an error, or that the person said no | `tool`, `result` |
| `approval_requested` (from week 5) | a tool is waiting for a yes or no | `tool`, `arguments`, `preview` |
| `approval_given`, `approval_refused` (from week 5) | the person decided | `tool` |
| `reply` | the model answered in words | `text` |
| `stopped` (from week 3) | the step limit was reached | `reason` |
| `error` | the model could not be reached (log only) | `message` |

"Log only" means the event is written to the log and is not sent to the page. The labs add to
this table: week 2 adds a `profile_extracted` event, week 6 adds `model` to `model_call`, and
week 7 adds `part` to the model calls that plan or check a search.
The names and details in this table do not change: the scripts that work out your study's
measures and costs read them.

Three more arrive in weeks 7 and 8:

| Type | Meaning | Details |
|---|---|---|
| `session_started` (from the week 7 lab) | as above | `version`: the first line of the `VERSION` file when the back end started |
| `retrieval` (from the week 7 lab) | the guidance documents were searched | `way`: simple or agentic, the `queries` that were searched for, and three counts: `rounds`, `problems` and `kept`. Never the text of a passage |
| `guardrail` (from the week 8 lab) | one of your own safety rules acted | `rule`: which one, and `where`: on the CV, the message or the reply. Never the text that set it off |

The back end reads `VERSION` once, when it starts. Only the first line that is not blank
counts, and a missing or empty file means `dev`. The reading is done by one function,
`read_version` in `backend/app/version.py`, which `scripts/run_cases.py` and
`scripts/demo_check.py` use as well, so the three always agree. After changing the file, or
changing branch in Git, stop the back end and start it again, then reload the page and check
the version it shows.

When something goes wrong the back end answers with an error status and
`{"detail": "a sentence saying what happened"}`, which the page shows at the top:

| Status | When |
|---|---|
| 400 | the uploaded file could not be read as a CV |
| 403 | the request did not come from this computer |
| 404 | the conversation is unknown (the back end was restarted) |
| 409 | a message was sent while an approval was waiting, or the other way round |
| 422 | the data sent was not what the address expects (here `detail` is a list) |
| 502 | the model could not be reached, or it rejected the request |

After a 502 the conversation is still usable. If the failure came on the first model call of a
turn, the person's message is not kept and they send it again (`take_back` in `agent.py`). If
it came later in a turn, after a tool had run, the tool results so far are kept.

## Tools (from week 3)

A tool is a Python function with `@tool` above it. The model never runs anything itself: it
replies "please call this function with these arguments", your code runs the function, and the
result goes back to the model as another message (a `ToolMessage`). The model sees only three
things about a tool: its name, its description (the function's docstring) and the description
of its arguments. Write those as carefully as you write a prompt, because that is what they are.

The tools live in `backend/app/tools/`, and `TOOLS` in that folder's `__init__.py` lists the
ones the agent may use. A tool should:

- have a name of its own;
- do one thing;
- return text, or something made of lists, dictionaries, text and numbers;
- say plainly when it found nothing, so the model does not fill the gap with an invention;
- from week 5, be listed in `NEEDS_APPROVAL` if it changes, saves or sends anything.

If a tool raises an error, the agent does not crash. The error is passed back to the model as
the tool's result. This matters more than it looks: a provider rejects any conversation in
which a tool request was never answered, so every request must get a result, even a bad one.

## Approval before acting (from week 5)

A tool listed in `NEEDS_APPROVAL` is never run straight away.

1. The model asks for the tool.
2. The graph in `agent.py` pauses, and `/api/chat` returns with
   `"pending_approval": {"tool": "save_note", "arguments": {"text": "..."}, "preview": "..."}`.
   `preview` says in plain words what is about to happen.
3. The page shows `Approval.jsx`. The message box is locked until the person decides.
4. The page sends `POST /api/approval` with `approved` set to true or false.
5. If approved, the tool runs. If not, the model is told the person said no. Either way the
   turn carries on, so the model can respond to what happened.

When the box appears the keyboard focus moves to it, so that a screen reader announces it. The
focus is on the box and not on a button, so that a stray press of Enter cannot approve.

The approval is enforced in code, not in the prompt: no wording of the instructions, and
nothing a CV says, can make a listed tool run without a yes.

## Embeddings and the knowledge base (from week 4)

`llm.py` has a second function beside `chat_model`: `embeddings()` returns a LangChain
embeddings object, which turns each piece of text into a list of numbers so that texts can be
compared by meaning. From week 4 the guidance documents in `data/guidance` are cut into
passages, each passage is embedded, and the passages are kept in a Chroma store in the folder
`knowledge_store` (made by the back end, left out of GitHub, safe to delete).

- With a real model the texts are sent to the provider's embedding model, named by
  `EMBEDDING_MODEL` in `.env`. So do not embed anything you would not send in a message.
- With the practice model nothing is sent anywhere. The numbers are word counts, so two texts
  are "close" only if they share words.
- `EMBEDDING_MODEL=mock` uses the word counts even when a real model answers the chat.

Embedding calls are not written to the log, and neither is any other model call made outside
a turn of the agent (reading a CV in week 2, for example).

## The log

`logs.py` writes every event to a small database file, `logs/agent_log.sqlite3`. Each row has
the time, the conversation's id, the participant code if one was entered, the type of event
and its details.

Be clear about what that means for privacy. An upload is logged only as a length, not as text.
But everything a person types, everything the agent answers and every tool request and result
is logged in full, so details from a CV reach the log as soon as the agent quotes them or
passes them to a tool. A participant code in place of a name makes the log pseudonymous, not
anonymous. Use made-up CVs, tell participants not to type personal details, and keep the file
as carefully as any other study data. (One exception, from the week 8 lab: a message that the
"needs a person" rule acts on is not stored, and the log holds a fixed line in its place.)

Check in week 6 that the log records what your evaluation needs. If it does not, add an event
with `logs.record(...)`.

Three scripts read the log. Run each from the top folder of the project:

| Script | What it gives you |
|---|---|
| `scripts/export_logs.py` | every event, as a spreadsheet file |
| `scripts/study_measures.py` | for each participant code: time, messages, tool calls, approvals given and refused, stops. With `--sessions`, every conversation and the version it ran on |
| `scripts/cost_report.py` | tokens for each conversation, and an estimated cost if you give it the prices |

Two more are for your study (weeks 7 to 9). `scripts/combine_logs.py` joins the logs of several
machines into one new file and leaves the originals as they were. `scripts/study_summary.py`
works out the results table for your report from your results sheet, `study/results.csv`.

A fourth, `scripts/run_cases.py`, puts the questions in `backend/tests/cases.json` to the agent
and checks each reply against what you said it must and must not contain. It keeps its own log,
`logs/case_runs.sqlite3`, so that test runs stay out of your study data. From week 7 it can run
each case several times, save the results and compare a later run with them.

## The addresses the back end answers

| Address | What it does |
|---|---|
| `GET /api/health` | Which model is in use and which tools exist (and, from the week 7 lab, the version) |
| `POST /api/session` | Start a conversation; returns its id |
| `POST /api/chat` | Send a message; returns the reply and events |
| `POST /api/chat/stream` (from the week 6 lab) | Send a message; hands back each event as it happens and the answer as it is written, one line of JSON at a time |
| `POST /api/approval` | Approve or decline a waiting action |
| `POST /api/cv` | Upload a CV for this conversation |
| `GET /api/session/{id}/messages` | The messages the next call would send to the model (the tool descriptions are sent too), and any action waiting for approval |

With the back end running, http://127.0.0.1:8000/docs lists them and lets you try each one
by hand.

All of them answer only requests that come from this computer. The page's proxy tells the back
end where each request really came from (`xfwd` in `frontend/vite.config.js`), so this holds
even if the page is started with `--host`. It is a safety net, not a login: see "Only on this
computer" in the README.
