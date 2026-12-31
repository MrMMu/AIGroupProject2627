# Lab sheets

One sheet per week, with weeks 12 and 13 on one sheet. The sheets of weeks 1 to 10 build your team's
agent, with LangChain and LangGraph, and the scripts you use to evaluate it. Each one ends with tasks
that are yours to design and justify. The last two are checklists.

| Week | Sheet | You build | New this week |
|---|---|---|---|
| 1 | [week01.md](week01.md) | The starter running on every member's machine: a simple chatbot. Your first change to its instructions | a chat model and messages |
| 2 | [week02.md](week02.md) | A CV reader that turns a CV into a profile the person can check | structured output with a Pydantic class |
| 3 | [week03.md](week03.md) | A first tool, then a job search tool over the sample listings | LangChain: a prompt template, a chain, `@tool`, and the agent loop written by hand |
| 4 | [week04.md](week04.md) | A knowledge base: the guidance documents split, embedded and stored, and a tool that searches them | text splitters, embeddings, Chroma, a retriever |
| 5 | [week05.md](week05.md) | A workflow that asks before it acts: a note tool and a shortlist that wait for a yes, then your team's own tool | LangGraph: state, nodes, edges, memory, `interrupt` |
| 6 | [week06.md](week06.md) | Version 1: the full agent with all its tools, several steps in one turn, the answer shown as it is written, a model choice and a cost estimate | tool schemas, the step limit of a graph, streaming |
| 7 | [week07.md](week07.md) | Smarter retrieval, measured on your own test set of twenty cases; another team's bug reports; the version your study will use | a second graph that plans, searches again and checks |
| 8 | [week08.md](week08.md) | A local model option and a comparison table; three guardrails, built on a branch and held back until your study ends | a model on your own machine; guardrails as graph nodes |
| 9 | [week09.md](week09.md) | Version 2: your study's results worked out, each change traced to a finding, every case run again, and what it all cost | nothing new: evidence |
| 10 | [week10.md](week10.md) | Ready for the showcase: version 2.1, the final version, frozen; a script that puts the two rounds of your evaluation side by side, written before the data exists; a rehearsal on two laptops | nothing new: evidence |
| 11 | [week11.md](week11.md) | The public showcase. No class: your team runs its own stand, and the visitors who take part give you your main evaluation data. One checklist, and how to do each thing on it. Nothing new is built | |
| 12 and 13 | [week12.md](week12.md) | Presentation, viva and submission: the results, the feedback, the last revision, and packing the project. Nothing new is built | |

The matching notebooks are in the `notebooks` folder: `01_first_model_call`,
`02_simple_chatbot`, `03_langchain`, `04_simple_rag`, `05_langgraph`, `06_agents_with_tools`,
`07_agentic_rag`, `08_local_models_and_guardrails`, `09_study_results` and `10_two_rounds`. Try an idea there
first, then build it in. Every notebook runs from top to bottom without a key. Notebooks 1 to 8 do so
on the practice model, and say in one cell what changes when your key is in `.env`.
Notebooks 9 and 10 call no model at all.

Each sheet builds on the ones before it: week 3's loop is what week 5's graph replaces, week 5
uses the job search from week 3, and week 6 joins everything from weeks 2 to 5. So do them in
order, and if your team falls behind, finish the earlier sheet first. Weeks 7 to 11 are one
piece of work. Week 7 freezes the version that round 1 of your study uses. Week 8 builds on a
branch so that the frozen version does not change. Week 9 joins the two as version 2. Week 10
finishes and freezes version 2.1, and in week 11 the visitors of round 2 use it.

Every sheet is written the same way. A numbered step gives you complete code to type or paste,
says which file it goes in, and says what you should SEE when it works. "Try it without a
model" uses the practice model and costs nothing. "Try it with a real model" needs your
key. "Test it" adds tests. "Your turn" is the part that is not given: what your team designs and
builds for its own users. "Before you leave" lists what must be true before you go, and what
the assignment brief says is due before the next session.

Week 2, and weeks 6 to 12, also use scripts and forms that are already in the template:

| Week | Already here | What it is for |
|---|---|---|
| 2 to 12 | `docs/PRIVACY-AND-CONSENT.md` | What to tell people before they agree to anything, and examples of the forms, the notice and the code slip to adapt |
| 7 | `docs/BUG-REPORT.md`, `docs/STUDY-SESSION.md` | The form for each thing another team finds; the script and note sheet for a study session, and for a twelve-minute visit in week 11 |
| 7 | `scripts/run_cases.py` with `--repeat`, `--only`, `--show`, `--save`, `--compare` | Running cases several times, keeping the results and comparing a later run with them |
| 7 to 11 | `scripts/study_measures.py --sessions` | Which version each conversation ran on |
| 8 and 9 | `scripts/combine_logs.py`, `scripts/study_summary.py`, `study/results-template.csv` | The logs of several machines joined into one (again in week 11); the results table of round 1, from your results sheet |
| 9 | `docs/CHANGELOG-EXAMPLE.md` | The form of the change log |
| 9 to 12 | `scripts/demo_check.py` | Six checks before other people use your agent, or watch it |
| 10 | `scripts/remove_participant.py` | Takes everything recorded under one code out of a log |
| 10 and 11 | `study/public-template.csv`, `data/study-example/public.csv` | The blank sheet for the visitors to the public showcase; an invented one that is filled in |
| 11 and 12 | `study/interview-template.csv`, `data/study-example/interviews.csv` | The same for what visitors say in the short interview |
| 12 | `scripts/package_submission.py` | One zip of the project folder as it stands, to hand in. It leaves out `.env`, the logs, the notes and your study folder, and stops if it finds your key in a file |

Each is listed under the week whose sheet first uses it.

Run `git pull` at the start of each session to get your teammates' work. New sheets are added
to the starter repository during term and do not arrive with `git pull`: see "Getting each
week's new lab sheet" in [docs/GIT.md](../docs/GIT.md).
