# CSY2088 career agent: starter template

This is the starting point for your team's project. Today it is a small, working chatbot with
a web page in front of it. Over the module you turn it into a career agent designed for a group
of students you have researched, and you build it with two libraries that the module teaches:
**LangChain** and **LangGraph**.

It already does these things:

- a web page where someone can chat with it;
- a chatbot that keeps the conversation and sends it to the model through LangChain;
- CV upload (`.txt`, `.md`, `.pdf`, `.docx`);
- a log of everything that happens, identified by a code and not a name, for your user study;
- a **practice model** that needs no key and costs nothing, so you can run everything today.

It cannot yet look anything up, remember a shortlist or ask before it acts. Each week's lab
adds one part:

| Week | What the lab adds | What it is built with |
|---|---|---|
| 1 | The starter running; your first change to its instructions | a LangChain chat model and messages |
| 2 | A CV reader: a CV becomes a profile the agent can use | structured output |
| 3 | A first tool, then a job search tool | a prompt template, a chain, `@tool`, and the agent loop written by hand, once |
| 4 | A knowledge base the agent can look things up in | text splitters, embeddings, the Chroma store |
| 5 | A workflow that asks before it acts, and your own tool | LangGraph: a graph that can pause |
| 6 | The full agent, version 1 | tool schemas, several steps in one turn, streaming |
| 7 | Smarter retrieval, and a test set | a second, small graph; test cases |
| 8 | A local model option, and safety rules | a model on your own machine; guardrails |
| 9 | Version 2 | what your study showed |

The display is deliberately bare. Deciding what your users see, and when, is your job.

## What is in here

| Folder or file | What it is |
|---|---|
| `backend/` | The Python back end: the agent and the logs. Your key lives here. |
| `frontend/` | The web page, written in React. It never sees your key. |
| `data/` | Made-up job listings, guidance notes and CVs to develop with, and an invented example of a study's results. |
| `labs/` | The lab sheet for each week. Start with `labs/week01.md`. |
| `notebooks/` | Notebooks for trying ideas out before you build them in. They run without a key. |
| `docs/` | Setup help, a Git guide, an explanation of how the parts fit together, words about privacy and permission to adapt (from week 2), and three forms for weeks 7 to 9: a bug report, a study session script and a change log. |
| `scripts/` | Small helpers: export the log, estimate costs, count the measures for your study, run your test cases, join the logs of several machines, work out your results table, remove a participant who asks you to, check that you are ready for a demonstration, pack the project for handing in. |
| `study/` | Where your results sheets go. It holds three blank forms to copy. What you add here stays on your machine. |
| `VERSION` | One line naming the version of your agent. It says `dev` until you freeze a version for your study in week 7. |
| `requirements.txt` | The Python packages the project needs, for every week. `requirements-tested.txt` lists the exact versions it was tested with. |
| `setup_check.py` | Tells you whether your machine is ready. |

## Get it running

You need **Python 3.10, 3.11, 3.12 or 3.13** (3.12 or 3.13 if you are installing it now),
**Node.js 22.12 or newer** (version 20 also works, from 20.19) and **Git**. If any is missing,
or anything below fails, see [docs/SETUP.md](docs/SETUP.md).

Open a terminal in this folder.

**Before anything else, check which Python you have.** Type `python --version` on Windows or
`python3 --version` on a Mac. It must say 3.10, 3.11, 3.12 or 3.13. If it does not, stop and
follow [docs/SETUP.md](docs/SETUP.md): an older Python installs everything without complaint and
then fails when you start the back end, and a very new one may not be able to install the
libraries yet. (A Mac's built-in `python3` is often 3.9.)

**1. Set up the Python side (once)**

Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Mac or Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

This installs everything the module uses, for the whole term, so it takes a few minutes and a
few hundred megabytes. You do it once.

**2. Set up the web page side (once)**

```
cd frontend
npm install
cd ..
```

**3. Check your machine**

```
python setup_check.py
```

Fix any line marked PROBLEM before you go on. (You can also run it before step 1, to check the
programs alone, with `python3 setup_check.py` on a Mac. It will then list the packages as
missing, which is expected.)

**4. Start the back end**

In the same terminal, with the virtual environment active:

```
cd backend
uvicorn app.main:app --reload
```

Leave it running. It prints each request as it arrives, and any errors.

**5. Start the web page**

Open a **second** terminal in this folder:

```
cd frontend
npm run dev
```

**6. Open http://localhost:5173 in your browser** and say hello.

The line under the title tells you which model is in use. Until you add a key it says
*practice model*.

To stop either part, click in its terminal and press Ctrl+C.

## Every time after that

Two terminals, two commands:

| Terminal 1 (back end) | Terminal 2 (web page) |
|---|---|
| activate the virtual environment, then `cd backend` and `uvicorn app.main:app --reload` | `cd frontend` and `npm run dev` |

Both restart themselves when you save a file, so you rarely need to stop them. One thing to
know: when the **back end** restarts it forgets every conversation, because conversations are
kept in its memory. The page tells you when that has happened and sends your message again as
the start of a new conversation. After adding a tool, reload the page as well, so that the line
under the title lists it.

## Only on this computer

The page and the back end answer only the computer they run on. Keep it that way. There is no
login, so anyone who could reach the agent from another machine could use it and **spend your
money**. The back end therefore refuses any request that did not come from this
computer, even if someone starts the page with `--host`. The setting `ALLOW_REMOTE` switches
that refusal off: never use it while a real key is in `.env`. For a user study, sit the
participant at the machine that is running the agent.

## Using a real model

1. Copy `.env.example` to a new file called `.env` in this folder.
2. Get a key ([docs/SETUP.md](docs/SETUP.md), "Your model key") and put it after `OPENAI_API_KEY=`.
   `MODEL=` names a small, cheap model. Before you change it, read "Choosing a model" in the same
   document.
   From week 4 the agent also uses an embedding model, named by `EMBEDDING_MODEL=`.
3. Stop the back end (Ctrl+C) and start it again, then reload the page. It should now show the
   model's name.

If a call to the model fails, the page says why in plain words, and the provider's own message
is printed in the back end's terminal.

**Keep the key secret.** `.env` is listed in `.gitignore` so that Git leaves it out. Never paste
the key into code, a chat, a screenshot or a commit. Every call costs a little: use the practice
model (`MODEL_PROVIDER=mock` in `.env`) while you work on the page or on plumbing, and the real
model when you need real answers.

Anything typed into the agent is sent to the model provider when a real model is in use.
Use the made-up CVs in `data/cvs/`, not real ones.

## The practice model

It is not a language model. It follows a few fixed rules so that you can see the whole system
work. To LangChain it looks like any other chat model, so your code is the same whichever
model answers. The rules, in the order they are tried:

1. Type `/tool NAME {"argument": "value"}` as the whole message and it asks for that tool with
   those arguments, which is how you try out tools you have written yourself. Join several with
   the word `then` and it asks for them one after another, each in its own step. Join several
   with the word `and` and it asks for them all in one reply.
2. Ask it to **save**, **note** or **remember** something and it asks for a tool called
   `save_note`, if the agent has one (from week 5).
3. Mention **today** or the **date** and it asks for a tool called `get_todays_date`, if the
   agent has one (from week 3).
4. After a tool has run, it reports what the tool returned.
5. Send it a message with a part that begins `Context:` and a part that begins `Question:` and
   it quotes the sentence of the context that shares most words with the question (week 4).
6. Anything else, and it quotes the first line of its instructions and what you said.

Asked to fill in a structure (week 2), it fills the field `skills` with the words of your text
that are on a short list of well-known skills, says in `summary` who made it, and leaves every
other field empty. Two more fields have a rule of their own, for the search of week 7:
`queries` holds your question cut where it says "and" or "also", and `relevant` holds the
numbers of the passages that share at least two words with the question.

When its answer is shown as it is written (week 6), it hands the words over with a short pause
between them, so that you can watch the page fill in. The pause is not thinking.

It also stands in for an **embedding model** (week 4), by counting words: two pieces of text
come out as close only if they share words.

**It will mislead you if you forget what it is.** A real model differs in ways that matter:

- A real model chooses tools by reading your tool descriptions. The practice model looks for
  keywords, so rewriting a description changes nothing until you use a real model.
- A real model decides for itself how many tools to ask for and in what order, can decline to
  answer, can answer with nothing, and can fill in a structure wrongly. The practice model does
  only what the rules above say.
- A real model reads a CV. The practice model looks for words on a list.
- A real model plans a search in words of its own and judges a passage by reading it (week 7).
  The practice model cuts the question in pieces and counts shared words.
- A real model takes seconds, sometimes many. The practice model answers at once.
- A real model costs money for every token, including your instructions and every tool
  description, on every call. The practice model's token counts are rough estimates.
- A real embedding model places texts by what they mean. The practice model's vectors only
  count shared words, so to it "CV" and "resume" have nothing in common.
- A real provider rejects some requests outright. The practice model copies four of those
  refusals (a tool request left unanswered, a tool result nobody asked for, a badly formed
  tool, two tools with one name), and in the notebooks a fifth (JSON mode asked for when no
  message contains the word JSON), but not all of them.

So: build and test your plumbing with the practice model, and judge your agent's behaviour only
with a real one.

## Where to change things

| To change | Edit |
|---|---|
| How the agent behaves | `backend/app/prompts.py` |
| How a turn runs | `backend/app/agent.py` |
| Which model answers | `.env` (the code that reads it is `backend/app/llm.py`) |
| What the agent can do | from week 3: add a file in `backend/app/tools/` |
| What the page shows | `frontend/src/App.jsx` and `frontend/src/components/` |
| How the page looks | `frontend/src/styles.css` |

[docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) explains how the parts talk to each other.

## Checking your work

From the `backend` folder, with the virtual environment active:

```
python -m pytest -q
```

The tests use the practice model, so they are free. Some are marked `s`, for skipped: they
test scripts that need tools the agent does not have yet, and they start to run by themselves
as the labs of weeks 3 and 5 add those tools. Add a test whenever you add a tool.

Those tests check your code. From week 7 you also check the agent's answers, with test cases
written from your acceptance criteria in `backend/tests/cases.json`. From the top folder:

```
python scripts/run_cases.py
```

It uses the model in your `.env` file, so with a key each run costs a little. It never carries
out an action that needs approval. You run every case three times, keep the results, and
compare a later run with them:

```
python scripts/run_cases.py --repeat 3 --save logs/cases-study-1.json
python scripts/run_cases.py --repeat 3 --compare logs/cases-study-1.json
```

A case that passes only sometimes is failing. The top of `scripts/run_cases.py` lists everything
a case may hold and every option.

## Working as a team

One person creates the team's copy of this repository and invites the others.
[docs/GIT.md](docs/GIT.md) has the handful of Git commands you need, and what to do when two
people have changed the same file.

Save your work to GitHub at the end of every session. Lab PCs may be wiped.

## The log

Everything the agent does is written to `logs/agent_log.sqlite3` on your machine. To get a
spreadsheet file:

```
python scripts/export_logs.py
```

Two more scripts read the log (week 6). Each explains itself at the top of its file:

```
python scripts/study_measures.py      time, messages, tool calls and approvals for each participant code
python scripts/cost_report.py         tokens for each conversation, and a cost if you give it prices
```

## Your study, the public showcase and handing in

These are for weeks 7 to 13. Each explains itself at the top of its file. None of them deletes
anything, with one exception: `remove_participant.py` with `--remove`.

```
python scripts/study_measures.py --sessions      each conversation, with the version it ran on
python scripts/combine_logs.py logs/from-machines/alex.sqlite3 logs/from-machines/sam.sqlite3 --out logs/study_combined.sqlite3
                                                 the logs of several machines, joined into one new file
python scripts/study_summary.py --results study/results.csv
                                                 the results table of round 1, from your results sheet
python scripts/remove_participant.py P03         what the log holds under one code; with --remove, takes it out for good
python scripts/demo_check.py                     six checks before other people use your agent, then READY or NOT READY
python scripts/package_submission.py             one zip of the project folder as it stands, to hand in
```

In the week 10 lab you add one more, `scripts/compare_rounds.py`. It puts round 1 (week 8) and
round 2 (the visitors to the public showcase in week 11) side by side in one table.

- Study data is kept in `logs/` and `study/`, or outside the project, and never in the top
  folder: logs and copies of logs from other machines, results sheets, interview answers,
  observation notes, consent forms. Git leaves those two folders out. **Recordings of people never go
  in the project folder.** Read `git status` before every `git add .`.
- `package_submission.py` packs the folder **as it stands now**, including files that Git does
  not track. So first run `git status` (it should say there is nothing to commit) and
  `git describe --tags` (it should begin with `v2.1`, your final version; the week 12 sheet says
  what to do if there are commits after the tag). The script leaves out `.env` and every other
  file whose name begins `.env` except `.env.example`; folders named `logs`, `notes` or `study`
  wherever they are, in capitals too (the three blank forms stay); databases, `.jsonl` files
  and archives; and what can be made again. It refuses to make the zip if your key is written in
  a file that would go in, plainly, in UTF-16 or in base64. It cannot find a key that has been
  split up or disguised, and it cannot tell whether a spreadsheet, a document, a PDF, a text
  file, sound or video somewhere else in the folder is study data: it lists those under "Check these before you
  hand in", and you look. The key belongs in `.env` and nowhere else; this check is a net, not
  a guarantee.

- You have two results sheets, one for each round. Round 1 is `study/results.csv`: copy
  `study/results-template.csv`. Round 2, the public showcase, is `study/public.csv`: copy
  `study/public-template.csv`. Fill in one row for each person, under a code and never a name.
  What visitors say in the short interview goes in a third sheet, `study/interviews.csv`: copy
  `study/interview-template.csv`.
  Everything in `study/` except the three blank forms is left out of GitHub and out of the zip.
  To see what the summary looks like before you have results, run it on the invented example:
  `python scripts/study_summary.py --results data/study-example/results.csv`.
- **Before you talk to anybody**, in week 2 or later, read
  [PRIVACY-AND-CONSENT.md](docs/PRIVACY-AND-CONSENT.md): the six points to tell every person, and
  examples of the forms, the notice and the code slip for you to adapt.
- The other forms are in `docs/`: [BUG-REPORT.md](docs/BUG-REPORT.md) for week 7,
  [STUDY-SESSION.md](docs/STUDY-SESSION.md) for the sessions of both rounds, and
  [CHANGELOG-EXAMPLE.md](docs/CHANGELOG-EXAMPLE.md) for the change log of week 9.
- `VERSION` names what your participants met. Once the lab of week 7 is done, the page shows it
  and the log records it for every conversation, so you can show that everybody in one round used
  the same version. It is `study-1` in round 1, `2.0` in week 9 and `2.1` at the public showcase.

The log does not ask for names: each conversation has a random id and an optional participant
code such as `P03`. But it stores the words: everything typed, everything the agent answers, and
every tool request and result. If a participant types personal details, or the agent quotes
them from a CV, they are in the log. (One exception, once the guardrails of the week 8 lab are
in: a message that the "needs a person" rule acts on is not stored. The log holds
`(not kept: a guardrail acted on this message)` in its place, and the fact that the rule acted.) Treat the file as study data: it stays on your machine, is
not uploaded to GitHub, and should be copied to the university
storage named on your consent form after each session.

- **Do not open the database in another program while a study is running.** That can lock it.
  Export it and open the export. Events that cannot be written are kept in
  `logs/failed_events.jsonl`, and the export tells you if that file exists.
- The `save_note` tool of the week 5 lab writes every note to one file, `notes/notes.txt`,
  whoever asked. The shortlist of the same lab does the same with `notes/shortlist.json`. Empty
  the `notes` folder between participants, or replace the tools.
- Press **New conversation** between participants. It clears the conversation, the CV and the
  participant code. Type the next code only when the next person has signed the form.

## Who made this, and how to cite it

Created by Professor Mu, University of Northampton, for CSY2088 Group Project (AI), with AI
assistance.

This is a template for learning. It has no login and has not been made ready for real users. If
you develop it further, you are responsible for testing it, keeping it secure and protecting the
data of the people who use it.

It is provided as it is, with no promise that it is complete, correct or right for your purpose.
As far as the law allows, neither Professor Mu nor the University of Northampton is liable for any
loss or damage that comes from using it, or from anything that anybody builds on it.

If you use it or build on it, please cite it:

> Mu, M. (2027) *CSY2088 Group Project (AI): designing and building a career agent*. University
> of Northampton.
