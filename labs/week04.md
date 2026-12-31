# Week 4 lab: a knowledge base

**You will build:** a knowledge base made from the careers guidance documents, and a tool the
agent can call to search it. The tool returns the passages closest in meaning to a question,
each with the document it came from.

**Why:** a model has never read your university's guidance. Asked about it, it produces advice
that sounds right and may be invented. Handing it the right passages, and making it say where
each point came from, gives your user something they can check.

**Before you start:** work through `notebooks/04_simple_rag.ipynb`. It runs without a key: with
the practice model you see word-count vectors, and with your key you see real embeddings.
Pull the latest version of your team's repository and make sure the tests pass.

**If time runs short:** step 7 needs your key and can be finished after the lab. In step
8, paste the test file and run it even if you have no time to read it. Step 9 cannot wait: do it
before you leave.

Four words from LangChain are used on this sheet, each explained where it first appears: a
**Document**, a **text splitter**, a **vector store** and a **retriever**.

## Step 1. Look at the documents

Open two of the files in `data/guidance`. Each has a title (a line that starts with `# `) and
then sections, each under a heading (a line that starts with `## `). They are sample guidance
written for teaching. Next week your team replaces them with material you have gathered
yourselves, so notice what makes them easy to search: one topic under each heading, short
sections, plain words.

## Step 2. Choose where the vectors come from

The template already has the plumbing: `embeddings()` in `backend/app/llm.py` gives you an
embedding model, which turns each text into a list of numbers (a vector). Read it, and read
`PracticeEmbeddings` at the bottom of `backend/app/practice_model.py`.

- With the practice model the numbers are word counts. Two texts are close only if they share words.
- With a real model the numbers come from the embedding model named by `EMBEDDING_MODEL` in
  your `.env` file. It is set for you already. Two texts are close if they are
  about the same thing.

For your first run use the practice model, so that what you see matches this sheet. If your
`.env` has a key in it, set this line in it for now (step 7 puts it back):

```text
MODEL_PROVIDER=mock
```

The back end reads `.env` once, when it starts. Stop it and start it again after any change to `.env`.

With a real embedding model, the text of every passage and every question the tool is asked are
sent to the provider. That is fine for these documents. Remember it when you add your own.

## Step 3. Build the knowledge base

Create `backend/app/knowledge.py`:

```python
"""Week 4: the knowledge base.

A model has never read your guidance documents, so on its own it can only guess
what they say. This file finds the few passages that are closest in meaning to a
question, so that they can be handed to the model with the name of the document
each one came from. Finding them is called retrieval. Answering from what was
found is called RAG (retrieval-augmented generation).

The steps, in the order the code below takes them:

  1. LOAD    every document in data/guidance.
  2. SPLIT   each one into passages: at its headings, and again if a section is long.
  3. EMBED   each passage: the embedding model (llm.embeddings()) turns it into a
             list of numbers.
  4. STORE   the passages with their numbers in a vector store. Ours is Chroma, kept
             in the folder knowledge_store, so that the passages are embedded once
             and not on every search.
  5. SEARCH  embed the question in the same way, and ask the store for the passages
             whose numbers point most nearly the same way.

With the practice model the numbers are word counts, so "close" only means
"shares words". With a real embedding model it means "is about the same thing".
"""
import hashlib
import json
import re
import threading

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from . import config, llm

# A section longer than this many characters (about 200 words) is cut again.
MAX_CHARACTERS = 1200


def load() -> list:
    """Step 1. Every guidance document as a LangChain Document: its text (page_content)
    and where it came from (metadata)."""
    return [
        Document(page_content=path.read_text(encoding="utf-8"), metadata={"source": path.name})
        for path in sorted((config.DATA_DIR / "guidance").glob("*.md"))
    ]


def split(documents: list) -> list:
    """Step 2. Cut the documents into passages.

    A passage is one section: the text under a heading that starts with "## ". The
    text between the title and the first such heading is a passage too. A section of
    more than MAX_CHARACTERS characters is cut again, where a paragraph ends if it can
    be. A line that is only a note in italics (*like this*) is left out.

    Each passage is a Document. Its metadata says where it came from: source (the
    file name), title (the document's title) and heading.
    """
    by_heading = MarkdownHeaderTextSplitter([("#", "title"), ("##", "heading")])
    by_length = RecursiveCharacterTextSplitter(chunk_size=MAX_CHARACTERS, chunk_overlap=0)
    passages = []
    for document in documents:
        source = document.metadata["source"]
        text = re.sub(r"^\*[^*\n].*\*[ \t]*$", "", document.page_content, flags=re.MULTILINE)
        for section in by_heading.split_text(text):
            title = section.metadata.get("title", source)
            heading = section.metadata.get("heading", title)
            # The title and heading are put at the top of each passage, so that they are
            # embedded with it: a section headed "Tips" says little until you know that
            # it belongs to the document about cover letters.
            top = title if heading == title else f"{title}: {heading}"
            for piece in by_length.split_text(section.page_content):
                passages.append(
                    Document(page_content=f"{top}\n{piece}", metadata={"source": source, "title": title, "heading": heading})
                )
    return passages


def made_from(passages: list) -> str:
    """A fingerprint of everything a store is made from: the embedding model and every
    passage. If either changes, the fingerprint changes, and the store is made again.
    (Vectors from two different embedding models cannot be compared with each other.)"""
    model = "practice vectors" if llm.uses_practice_embeddings() else f"{config.EMBEDDING_MODEL} at {config.OPENAI_BASE_URL}"
    everything = [model, [[passage.metadata, passage.page_content] for passage in passages]]
    return hashlib.sha256(json.dumps(everything).encode("utf-8")).hexdigest()


def _empty_store():
    """Steps 3 and 4. A vector store that will use our embedding model."""
    try:
        from langchain_chroma import Chroma
    except ImportError:
        print(
            "[knowledge] Chroma could not be imported, so the passages are kept in memory "
            "and embedded again every time the back end starts."
        )
        return InMemoryVectorStore(llm.embeddings())
    return Chroma(
        collection_name="guidance",
        # Always say which embedding model to use. Left out, Chroma would fetch one of its own.
        embedding_function=llm.embeddings(),
        persist_directory=str(config.KNOWLEDGE_STORE),
        # Compare vectors by the direction they point in (cosine), which is what search() assumes.
        collection_metadata={"hnsw:space": "cosine"},
    )


# The store in use and what it was made from, so that it is opened once and not on every search.
_open: dict = {"made_from": None, "store": None}
_one_at_a_time = threading.Lock()  # two requests must not make the store at the same moment


def store():
    """The vector store, with every passage in it.

    It is made the first time it is needed. After that the passages are embedded
    again only if a document or the embedding model has changed: a note of what
    the store on disk was made from (the fingerprint) is kept beside it.
    """
    with _one_at_a_time:
        passages = split(load())
        wanted = (made_from(passages), str(config.KNOWLEDGE_STORE))
        if _open["made_from"] == wanted:
            return _open["store"]

        new = _empty_store()
        on_disk = not isinstance(new, InMemoryVectorStore)
        note = config.KNOWLEDGE_STORE / "made_from.txt"
        up_to_date = (
            on_disk
            and note.exists()
            and note.read_text(encoding="utf-8") == wanted[0]
            and len(new.get(include=[])["ids"]) == len(passages)
        )
        if not up_to_date:
            if on_disk:
                note.unlink(missing_ok=True)  # until the new note is written, the store on disk is not to be trusted
                new.reset_collection()  # empty it: a passage from an older document must never be found
            if passages:
                new.add_documents(passages)  # this is where every passage is embedded
            if on_disk:
                note.write_text(wanted[0], encoding="utf-8")
        _open.update(made_from=wanted, store=new)
        return new


def search(question: str, k: int = 3) -> list:
    """Step 5. The k passages closest to the question, closest first.

    Each is a dictionary with the passage's source, heading and text, and a score:
    how close it is to the question, from 0 (nothing in common) to 1 (the same text).
    """
    try:
        found = store().similarity_search_with_score(question, k=k)
    except Exception as error:
        # The texts are embedded inside the store, so a model that cannot be reached shows up here.
        raise llm.ModelError(llm.explain(error, config.EMBEDDING_MODEL, "EMBEDDING_MODEL")) from error
    # The two kinds of store count differently. Chroma answers with a distance (0 means
    # the same direction). The store in memory answers with a similarity (1 means the
    # same direction). This function always gives a similarity.
    in_memory = isinstance(_open["store"], InMemoryVectorStore)
    return [
        {
            "source": passage.metadata["source"],
            "heading": passage.metadata["heading"],
            "text": passage.page_content,
            # Rounded here, so that the number compared with a minimum is the number you see.
            "score": round(max(0.0, number if in_memory else 1 - number), 2),
        }
        for passage, number in found
    ]


def retriever(k: int = 3):
    """The same search as a LangChain retriever: a step that can be put in a chain. It is
    given a question and returns the k closest passages as Documents, without scores.
    The notebook 04_simple_rag builds a chain on one."""
    return store().as_retriever(search_kwargs={"k": k})
```

The file takes the five steps of the notebook in the same order: load, split, embed, store,
search. The LangChain words in it:

- A **Document** is a piece of text (`page_content`) with a dictionary of facts about it
  (`metadata`). Here the facts are where the text came from.
- A **text splitter** cuts text into pieces. Two are used: one cuts at headings, the other cuts
  anything that is still too long.
- A **vector store** keeps each passage beside its vector, and finds the passages whose vectors
  are closest to a question's. Ours is Chroma, a small database that lives in a folder of your
  project.
- A **retriever** is a vector store dressed as one step of a chain: a question goes in, passages
  come out. The notebook builds a chain on one. The agent does not use it: it gets the search as
  a tool, in step 4.

Try the first two steps. From the `backend` folder, with the virtual environment active:

```
python -c "from app import knowledge; passages = knowledge.split(knowledge.load()); print(len(passages), 'passages'); print(passages[1].metadata); print(passages[1].page_content.splitlines()[0])"
```

**You should see:**

```
33 passages
{'source': 'cover-letters.md', 'title': 'Cover letters', 'heading': 'Structure'}
Cover letters: Structure
```

Then the rest:

```
python -c "from app import knowledge; [print(found['score'], found['source'], '|', found['heading']) for found in knowledge.search('How do I prepare for an interview?')]"
```

**You should see:**

```
0.32 interview-preparation.md | Before the day
0.17 interview-preparation.md | Afterwards
0.15 interview-preparation.md | Online interviews
```

Now look in the top folder of your project. **You should see** a new folder, `knowledge_store`,
holding Chroma's files and one of ours, `made_from.txt`. The passages were embedded once, when
you ran that search, and are kept there. Run the search again: nothing is embedded but the
question. The folder is made from your documents, so it is not uploaded to GitHub (it is named
in `.gitignore`), and you can delete it at any time: it is made again when it is next needed.

Three decisions are built into this file. You must be able to defend each of them, or change it.

**How the documents are cut into passages.** At their `## ` headings.

- A sentence is too small. "This should be the longest part" means nothing without the lines around it.
- A whole document is too large. Its vector is a blur of every topic in it, and all of it would be
  sent to the model, and sent again on every later call in the conversation.
- The guidance is written with one topic under each heading, so a section is the smallest piece
  that still makes sense by itself. The title and heading are put at the top of each passage,
  because a section headed "Tips" says little until you know it belongs to the document about
  cover letters.
- A section of more than 1200 characters is cut again, where a paragraph ends if
  it can be. None of the sample documents needs that. Your own material might.
- What it costs: an answer that is spread over two sections arrives as two passages, or as one of
  them only. A section that covers two topics gets a vector that is good for neither.

**When the passages are embedded again.** Only when they have to be.

- Embedding costs time, and with a real model it costs money, so it is done once and kept.
- The danger of keeping anything is that it goes out of date. So `made_from` takes a
  fingerprint of every passage and of the name of the embedding model, and `store` compares it
  with the note beside the store on every search. Change a document, or `EMBEDDING_MODEL`, and
  the store is emptied and made again. You never have to remember to do it.
- Vectors from two different embedding models cannot be compared with each other, which is why
  the model's name is part of the fingerprint.

**What a score means.** Always a similarity, from 0 (nothing in common) to 1 (the same text).

- Chroma answers a search with a distance, where 0 is the closest. `search` turns it round, in
  one place, so that the rest of your code and your report only ever deal with one kind of number.

## Step 4. Give the agent the search as a tool

Create `backend/app/tools/knowledge.py`. (Yes, the same file name as in step 3, in a different
folder: that one does the finding, this one is what the model sees.)

```python
"""Week 4: a tool that looks things up in the careers guidance documents.

The work of finding passages is done by backend/app/knowledge.py. This file is
the part the model sees: the tool, and the rule for what is close enough to show.
"""
from langchain_core.tools import tool

from .. import knowledge, llm

# How many passages the model is given at most. Each one is sent again on every
# later model call in the conversation, so more passages cost more.
MAX_PASSAGES = 3

# How close a passage must be to the question before the model is shown it. A score
# runs from 0 (nothing in common) to 1 (the same text). The right number depends on
# what makes the vectors, so there are two, and both are yours to set from evidence:
# step 6 of the lab sheet shows how.
MINIMUM_SCORE_PRACTICE = 0.15  # word-count vectors, measured on the sample documents
MINIMUM_SCORE_REAL = 0.30  # a real embedding model: a starting guess until you measure it

NOTHING_FOUND = "Nothing relevant was found in the guidance documents. Tell the student that: do not make advice up."


def minimum_score() -> float:
    """The minimum score for the kind of vectors in use."""
    return MINIMUM_SCORE_PRACTICE if llm.uses_practice_embeddings() else MINIMUM_SCORE_REAL


@tool
def search_guidance(question: str) -> list | str:
    """Searches the careers guidance documents and returns up to three passages that are closest
    in meaning to the question, best match first, each with the document it came from.
    Use this whenever the student asks for advice about CVs, cover letters, interviews,
    placements or working while studying. Base your advice on the passages returned and say
    which document each point came from. If nothing relevant comes back, say so: do not make
    advice up.

    question: what the student wants to know, as a whole sentence, for example 'How long should my CV be?'
    """
    question = question.strip()
    if not question:
        return NOTHING_FOUND
    close_enough = [passage for passage in knowledge.search(question, MAX_PASSAGES) if passage["score"] >= minimum_score()]
    return close_enough or NOTHING_FOUND
```

Then add the tool to the agent's list. In `backend/app/tools/__init__.py`, add this line under
the other imports:

```python
from .knowledge import search_guidance
```

and add the tool's name to the list, so that the line reads:

```python
TOOLS = [get_todays_date, search_jobs, get_job, search_guidance]
```

One more decision is built into the tool.

**How "nothing relevant" is decided.** By a minimum score.

- The closest passage to "How do I cook pasta?" is still some passage. If the tool always returned
  its best three, the model would be handed three passages and would be tempted to build advice on them.
- So a passage must be at least as close as the minimum score, or it is left out. If none is left,
  the tool says so in words, and tells the model not to make advice up.
- The right number depends on what makes the vectors. It has to be measured, not guessed. Step 6
  measures it.
- No number is perfect. Too low, and the model is given passages that have nothing to do with the
  question. Too high, and the tool says "nothing found" when the answer was there. Which mistake
  is worse for your users?

## Step 5. Try the tool without a model

Restart the back end if it does not restart itself, then **reload the page**. **You should see**
`search_guidance` at the end of the list of tools under the title.

For each of these three, say first which document you expect to come back. Then type it into the
page (the command must be the whole message) and look at **Agent activity**.

```text
/tool search_guidance {"question": "How do I prepare for an interview?"}
```

```text
/tool search_guidance {"question": "Do I need a photo on my resume?"}
```

```text
/tool search_guidance {"question": "How do I cook pasta?"}
```

**You should see** the first find three passages of `interview-preparation.md`. The second gets
nothing back, although `writing-a-cv.md` says to leave a photo out: the question says "resume"
and the document says "CV", and word counts cannot tell that those mean the same. The third gets
nothing back, which is the right answer.

## Step 6. Measure, then choose the minimum score

Create `scripts/measure_guidance.py`:

```python
"""Week 4: how close is the best passage, for questions that should and should not find one?

Run from the top folder of the project:

    python scripts/measure_guidance.py

Use what it prints to choose the minimum score in backend/app/tools/knowledge.py.
Change the two lists to questions your own user group would ask.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import config, knowledge, llm  # noqa: E402
from app.tools.knowledge import minimum_score  # noqa: E402

# The documents can answer these. The last two ask in words the documents do not use.
SHOULD_FIND = [
    "How long should my CV be?",
    "What should I put in a cover letter?",
    "How do I prepare for an interview?",
    "Should I do a placement year?",
    "How many hours can I work while studying?",
    "Can I use AI to write my cover letter?",
    "Do I need a photo on my resume?",
    "How do I get ready for a video call with an employer?",
]

# The documents say nothing about these.
SHOULD_NOT_FIND = [
    "What is the capital of France?",
    "How do I cook pasta?",
    "Which football team will win the league?",
    "What time does the gym open?",
    "How do I renew my passport?",
    "Tell me a joke",
    "What is the weather like tomorrow?",
    "How do I fix a puncture on my bicycle?",
]

made_by = "the practice model (word counts)" if llm.uses_practice_embeddings() else config.EMBEDDING_MODEL
print("Vectors made by:", made_by)
print("Minimum score in use:", minimum_score())
for title, questions in (("These should find something", SHOULD_FIND), ("These should find nothing", SHOULD_NOT_FIND)):
    print()
    print(title)
    for question in questions:
        try:
            closest = knowledge.search(question, 1)
        except llm.ModelError as error:
            raise SystemExit(str(error)) from None
        if not closest:
            raise SystemExit("There are no documents in data/guidance.")
        best = closest[0]
        kept = "kept   " if best["score"] >= minimum_score() else "dropped"
        # With nothing in common, which passage comes "first" is chance: do not name one.
        closest_is = f"{best['source']}: {best['heading']}" if best["score"] > 0 else "(nothing in common with any passage)"
        print(f"  {best['score']:.2f}  {kept}  {question}  ->  {closest_is}")
```

Run it from the top folder of the project:

```text
python scripts/measure_guidance.py
```

With the practice vectors and the sample documents, **you should see** exactly this:

```text
Vectors made by: the practice model (word counts)
Minimum score in use: 0.15

These should find something
  0.33  kept     How long should my CV be?  ->  writing-a-cv.md: Checking your CV against an advert
  0.36  kept     What should I put in a cover letter?  ->  cover-letters.md: Cover letters
  0.32  kept     How do I prepare for an interview?  ->  interview-preparation.md: Before the day
  0.62  kept     Should I do a placement year?  ->  placement-year.md: The placement year: basics
  0.33  kept     How many hours can I work while studying?  ->  part-time-work-and-study.md: Part-time work alongside your degree
  0.32  kept     Can I use AI to write my cover letter?  ->  cover-letters.md: Using AI tools
  0.09  dropped  Do I need a photo on my resume?  ->  part-time-work-and-study.md: Technical part-time work
  0.09  dropped  How do I get ready for a video call with an employer?  ->  cover-letters.md: Cover letters

These should find nothing
  0.00  dropped  What is the capital of France?  ->  (nothing in common with any passage)
  0.00  dropped  How do I cook pasta?  ->  (nothing in common with any passage)
  0.20  kept     Which football team will win the league?  ->  describing-coursework-projects.md: Group projects
  0.23  kept     What time does the gym open?  ->  part-time-work-and-study.md: Your rights
  0.00  dropped  How do I renew my passport?  ->  (nothing in common with any passage)
  0.13  dropped  Tell me a joke  ->  interview-preparation.md: The STAR pattern
  0.12  dropped  What is the weather like tomorrow?  ->  skills-for-data-and-ai-roles.md: A caution
  0.00  dropped  How do I fix a puncture on my bicycle?  ->  (nothing in common with any passage)
```

Read the output before you read on.

- Which questions in the first list were dropped? What do they have in common?
- Which questions in the second list were kept? Which word did it?
- Is there a minimum score that would put every line on the correct side?

There is not. The two questions asked in other words score 0.09, which is lower than "Tell me
a joke": no line can be drawn that keeps them and drops it. That is the limit of counting words.

The rest can be put right. The minimum in the file, 0.15, lets through "football
team" and "gym", which each share an everyday word with a passage (the higher of the two scores
0.23). The lowest of the six good matches scores 0.32. Any minimum between
those two figures turns both of them away and loses nothing. Do it now: change
`MINIMUM_SCORE_PRACTICE` in `backend/app/tools/knowledge.py`, run the script again, and see
which lines moved.

## Step 7. Try it with real embeddings and a real model

In `.env`, set `MODEL_PROVIDER` back to `auto`, check that `EMBEDDING_MODEL` is still
`text-embedding-3-small` and that your key is there, and restart the back end.

1. Run `python scripts/measure_guidance.py` again. The first line it prints names your embedding
   model: the store noticed the change and embedded every passage again, this time by sending
   them to your provider. The scores are on a different scale now. Write both lists down. Choose
   `MINIMUM_SCORE_REAL` from what you see: the value in the file, 0.30, is a starting
   guess that nobody has measured with your model.
2. Ask the agent in ordinary words, for example *"Do I need a photo on my resume?"* Look at the
   activity list. Did the model call the tool? What question did it send? Did its answer say which
   document each point came from?
3. Ask about something the documents do not cover. Does the agent admit that nothing was found,
   or does it give advice anyway?

## Step 8. Test it

Create `backend/tests/test_knowledge.py`:

```python
"""Tests for the knowledge base and its tool (week 4).

Most of them use three small documents written here, not the ones in data/guidance,
so they keep passing when your team swaps the sample documents for its own. Every
test has a store folder of its own (see conftest.py), so nothing is written into
your project and no test finds what another one left.
"""
import sys

import pytest
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from test_real_client import real_client_pointed_at_stand_in, seen_requests  # noqa: F401  a stand-in provider on this machine

import stand_in
from app import config, knowledge, llm, practice_model, tools
from app.tools.knowledge import MAX_PASSAGES, NOTHING_FOUND, search_guidance
from app.tools import knowledge as tool_file

CV = """# Writing a CV

*A note in italics that is not guidance.*

Keep your CV to two pages.

## What to include

List your projects and your skills. Put the newest first.

## Common mistakes

Spelling mistakes. Ask a friend to read your CV.
"""

INTERVIEWS = """# Interviews

## Before the day

Prepare one example for each thing the advert asks for. Practise your answers aloud before the interview.
"""

LONG = "# A long document\n\n## One long section\n\n" + "\n\n".join(
    f"Paragraph {number} " + "placement " * 60 for number in range(1, 6)
)


@pytest.fixture()
def documents(tmp_path, monkeypatch):
    """Three small guidance documents in a temporary folder, used in place of data/guidance."""
    folder = tmp_path / "guidance"
    folder.mkdir()
    (folder / "writing-a-cv.md").write_text(CV, encoding="utf-8")
    (folder / "interviews.md").write_text(INTERVIEWS, encoding="utf-8")
    (folder / "long.md").write_text(LONG, encoding="utf-8")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    return folder


class Counting(Embeddings):
    """The practice vectors, with a note of how many texts were embedded in each call."""

    def __init__(self):
        self.calls = []
        self.inner = practice_model.PracticeEmbeddings()

    def embed_documents(self, texts):
        self.calls.append(len(texts))
        return self.inner.embed_documents(texts)

    def embed_query(self, text):
        return self.embed_documents([text])[0]


@pytest.fixture()
def counting(monkeypatch):
    counter = Counting()
    monkeypatch.setattr(llm, "embeddings", lambda: counter)
    return counter


def as_if_restarted():
    """Forget the open store, as happens when the back end is stopped and started again."""
    knowledge._open.update(made_from=None, store=None)


def search(question):
    """Call the tool as the agent does, and give back what the function returned."""
    return search_guidance.func(question)


# ----------------------------------------------------------------- load and split
def test_each_document_is_loaded_with_the_name_of_its_file(documents):
    loaded = knowledge.load()
    assert [document.metadata for document in loaded] == [
        {"source": "interviews.md"}, {"source": "long.md"}, {"source": "writing-a-cv.md"}
    ]
    assert loaded[0].page_content == INTERVIEWS


def test_documents_are_cut_into_passages_at_their_headings(documents):
    passages = [p for p in knowledge.split(knowledge.load()) if p.metadata["source"] == "writing-a-cv.md"]
    assert [p.metadata["heading"] for p in passages] == ["Writing a CV", "What to include", "Common mistakes"]
    assert all(p.metadata["title"] == "Writing a CV" for p in passages)
    # The title and heading sit on top of the text, and the note in italics is left out.
    assert passages[0].page_content == "Writing a CV\nKeep your CV to two pages."
    assert passages[2].page_content == "Writing a CV: Common mistakes\nSpelling mistakes. Ask a friend to read your CV."


def test_a_long_section_is_cut_again_where_its_paragraphs_end(documents):
    passages = [p for p in knowledge.split(knowledge.load()) if p.metadata["source"] == "long.md"]
    assert len(passages) == 5  # five paragraphs of 611 characters: two together would be too long
    assert all(len(p.page_content) <= knowledge.MAX_CHARACTERS + len("A long document: One long section\n") for p in passages)
    assert all(p.page_content.startswith("A long document: One long section\nParagraph ") for p in passages)
    assert " ".join(p.page_content for p in passages).count("placement") == 300  # nothing is lost


def test_every_document_in_the_real_folder_gives_passages_with_a_source():
    passages = knowledge.split(knowledge.load())
    files = {path.name for path in (config.DATA_DIR / "guidance").glob("*.md")}
    assert files and {p.metadata["source"] for p in passages} == files
    assert all(p.metadata["heading"] and p.metadata["title"] and p.page_content.strip() for p in passages)
    assert not any("Sample guidance written for teaching" in p.page_content for p in passages)


# ----------------------------------------------------------------- search
def test_a_search_returns_at_most_three_passages_best_first_with_their_sources(documents, monkeypatch):
    monkeypatch.setattr(tool_file, "MINIMUM_SCORE_PRACTICE", 0.0)  # every passage is now close enough
    found = search("What are common mistakes on a CV?")
    assert len(found) == MAX_PASSAGES == 3
    assert [set(p) for p in found] == [{"source", "heading", "text", "score"}] * 3
    assert (found[0]["source"], found[0]["heading"]) == ("writing-a-cv.md", "Common mistakes")
    assert [p["score"] for p in found] == sorted((p["score"] for p in found), reverse=True)
    assert found[0]["score"] > found[2]["score"]


def test_a_score_is_a_similarity_from_0_to_1_whichever_store_is_used(documents, monkeypatch):
    """Chroma counts in distances and the store in memory in similarities. search() must give
    the same numbers from both: 1 for the same text, 0 for nothing in common."""
    question = "Writing a CV: Common mistakes\nSpelling mistakes. Ask a friend to read your CV."
    from_chroma = knowledge.search(question, 8)
    assert from_chroma[0]["score"] == 1.0 and from_chroma[0]["heading"] == "Common mistakes"
    assert from_chroma[-1]["score"] == 0.0 and len(from_chroma) == 8
    assert not isinstance(knowledge.store(), InMemoryVectorStore)

    monkeypatch.setitem(sys.modules, "langchain_chroma", None)  # from here on, importing Chroma fails
    as_if_restarted()
    from_memory = knowledge.search(question, 8)
    assert isinstance(knowledge.store(), InMemoryVectorStore)
    assert [p["score"] for p in from_memory] == [p["score"] for p in from_chroma]
    assert from_memory[0] == from_chroma[0]


def test_nothing_relevant_is_said_plainly(documents):
    assert search("How do I cook pasta?") == NOTHING_FOUND
    assert search("") == search("   ") == NOTHING_FOUND
    assert search("what should I do with the") == NOTHING_FOUND  # only very common words: nothing to compare
    # A model may send nothing at all. LangChain refuses that before the function runs.
    answer = tools.run({"name": "search_guidance", "args": {"question": None}, "id": "call_1"}).content
    assert answer.startswith("Error: wrong arguments for 'search_guidance'")


def test_a_passage_below_the_minimum_score_is_left_out(documents, monkeypatch):
    question = "Should I ask a friend to read my CV?"
    scores = [p["score"] for p in knowledge.search(question, 3)]
    assert scores[0] > scores[1] > 0
    monkeypatch.setattr(tool_file, "MINIMUM_SCORE_PRACTICE", scores[0])  # exactly the best score: it is kept
    assert [p["score"] for p in search(question)] == [scores[0]]
    monkeypatch.setattr(tool_file, "MINIMUM_SCORE_PRACTICE", scores[0] + 0.01)
    assert search(question) == NOTHING_FOUND


def test_word_counts_miss_a_question_asked_in_other_words(documents):
    # "Practise your answers aloud" answers this, but shares no word with it. The practice
    # vectors cannot see that. A real embedding model usually can: try it with your key.
    assert search("How do I rehearse for a job?") == NOTHING_FOUND


def test_the_ranking_follows_the_vectors_whatever_makes_them(documents, monkeypatch):
    """A stand-in for a real embedding model: it places texts by topic, not by shared words."""

    class ByTopic(Embeddings):
        def embed_documents(self, texts):
            return [[1.0, 0.1] if ("rehearse" in text or "Practise" in text) else [0.1, 1.0] for text in texts]

        def embed_query(self, text):
            return self.embed_documents([text])[0]

    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "stand-in-for-a-real-model")
    monkeypatch.setattr(llm, "embeddings", lambda: ByTopic())
    assert tool_file.minimum_score() == tool_file.MINIMUM_SCORE_REAL
    found = search("How do I rehearse for a job?")
    assert found[0]["source"] == "interviews.md" and found[0]["score"] == 1.0
    monkeypatch.setattr(tool_file, "MINIMUM_SCORE_REAL", 0.5)
    assert len(search("How do I rehearse for a job?")) == 1  # the rest fall below it


def test_with_a_real_provider_the_passages_and_the_question_are_sent_to_its_embedding_model(
    documents, real_client_pointed_at_stand_in
):
    # LangChain's real client is used, pointed at a stand-in server on this machine (see test_real_client.py).
    found = search("What are common mistakes on a CV?")
    sent = [request["body"] for request in seen_requests]
    assert [len(body["input"]) for body in sent] == [9, 1]  # nine passages in one request, then the question
    assert all(body["model"] == "test-embedding-model" for body in sent)
    assert any("Keep your CV to two pages." in text for text in sent[0]["input"])  # your documents' text does leave this machine
    assert sent[1]["input"] == ["What are common mistakes on a CV?"]
    assert (found[0]["source"], found[0]["heading"]) == ("writing-a-cv.md", "Common mistakes")
    assert all(passage["score"] >= tool_file.MINIMUM_SCORE_REAL for passage in found)


def test_no_documents_at_all_is_not_an_error(tmp_path, monkeypatch):
    (tmp_path / "guidance").mkdir()
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    assert knowledge.search("How long should my CV be?") == []
    assert search("How long should my CV be?") == NOTHING_FOUND


def test_the_retriever_gives_the_closest_passages_as_documents(documents):
    found = knowledge.retriever(2).invoke("What are common mistakes on a CV?")
    assert len(found) == 2
    assert found[0].metadata == {"source": "writing-a-cv.md", "title": "Writing a CV", "heading": "Common mistakes"}
    assert found[0].page_content.endswith("Ask a friend to read your CV.")


# ----------------------------------------------------------------- the store: made once, made again when it must be
def test_passages_are_embedded_once_and_again_when_a_document_changes(documents, counting, monkeypatch):
    search("What are common mistakes on a CV?")
    search("How do I prepare for an interview?")
    assert counting.calls == [9, 1, 1]  # nine passages once, then one question at a time

    (documents / "interviews.md").write_text(INTERVIEWS + "\n## Afterwards\n\nSend a short thank-you email.\n", encoding="utf-8")
    found = search("Should I send a thank-you email?")
    assert counting.calls[3:] == [10, 1] and found[0]["heading"] == "Afterwards"

    (documents / "interviews.md").write_text(INTERVIEWS, encoding="utf-8")  # the section is taken out again
    assert search("Should I send a thank-you email?") == NOTHING_FOUND  # and is never found from the old store
    assert counting.calls[5:7] == [9, 1]

    # The same number of passages, with one word changed: the words are what counts, not how many there are.
    (documents / "interviews.md").write_text(INTERVIEWS.replace("aloud", "with a friend"), encoding="utf-8")
    assert "with a friend" in search("How do I prepare for an interview?")[0]["text"]
    assert counting.calls[7:] == [9, 1]


def test_passages_are_embedded_again_when_the_embedding_model_changes(documents, counting, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "one-model")
    knowledge.search("What are common mistakes on a CV?")
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "a-different-model")  # vectors from two models cannot be compared
    knowledge.search("What are common mistakes on a CV?")
    assert counting.calls == [9, 1, 9, 1]
    monkeypatch.setattr(config, "OPENAI_BASE_URL", "http://127.0.0.1:9/v1")  # the same name at another provider may be another model
    knowledge.search("What are common mistakes on a CV?")
    assert counting.calls == [9, 1, 9, 1, 9, 1]


def test_the_store_is_kept_on_disk_so_a_restart_does_not_embed_the_passages_again(documents, counting):
    first = search("What are common mistakes on a CV?")
    assert (config.KNOWLEDGE_STORE / "made_from.txt").exists()
    as_if_restarted()
    assert search("What are common mistakes on a CV?") == first
    assert counting.calls == [9, 1, 1]  # after the restart only the question was embedded


def test_a_store_on_disk_that_was_made_from_other_documents_is_made_again(documents, counting):
    search("What are common mistakes on a CV?")
    as_if_restarted()
    (documents / "interviews.md").write_text(INTERVIEWS + "\n## Afterwards\n\nSend a short thank-you email.\n", encoding="utf-8")
    assert search("Should I send a thank-you email?")[0]["heading"] == "Afterwards"
    assert counting.calls == [9, 1, 10, 1]


def test_a_store_on_disk_that_does_not_hold_every_passage_is_made_again(documents, counting):
    """The note beside the store says that it is up to date, but passages are missing from it."""
    search("What are common mistakes on a CV?")
    held = knowledge.store().get(include=[])["ids"]
    knowledge.store().delete(ids=held[:4])
    as_if_restarted()
    found = search("What are common mistakes on a CV?")
    assert found[0]["heading"] == "Common mistakes" and len(knowledge.store().get(include=[])["ids"]) == 9
    assert counting.calls == [9, 1, 9, 1]


def test_a_store_that_could_not_be_finished_is_not_trusted_later(documents, monkeypatch):
    """The embedding model fails half way through making the store again. When it works
    again, the store must be made again, even if the documents are back as they were."""
    search("What are common mistakes on a CV?")  # a good store, and a note of what it was made from

    class Broken(Embeddings):
        def embed_documents(self, texts):
            raise RuntimeError("the embedding model is down")

        def embed_query(self, text):
            raise RuntimeError("the embedding model is down")

    (documents / "interviews.md").write_text(INTERVIEWS + "\n## Afterwards\n\nSend a short thank-you email.\n", encoding="utf-8")
    with monkeypatch.context() as broken:
        broken.setattr(llm, "embeddings", lambda: Broken())
        with pytest.raises(llm.ModelError):
            knowledge.search("Should I send a thank-you email?")
    assert not (config.KNOWLEDGE_STORE / "made_from.txt").exists()

    (documents / "interviews.md").write_text(INTERVIEWS, encoding="utf-8")  # back as they were
    as_if_restarted()
    found = search("What are common mistakes on a CV?")
    assert found != NOTHING_FOUND and found[0]["heading"] == "Common mistakes"


def test_without_chroma_the_passages_are_kept_in_memory_and_one_line_says_so(documents, counting, monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "langchain_chroma", None)  # importing Chroma now fails
    found = search("What are common mistakes on a CV?")
    search("How do I prepare for an interview?")
    assert (found[0]["source"], found[0]["heading"]) == ("writing-a-cv.md", "Common mistakes")
    assert isinstance(knowledge.store(), InMemoryVectorStore)
    printed = capsys.readouterr().out.strip().splitlines()
    assert len(printed) == 1 and printed[0].startswith("[knowledge] Chroma could not be imported")
    assert counting.calls == [9, 1, 1]  # still embedded once while the back end runs
    assert not config.KNOWLEDGE_STORE.exists()  # nothing is written to disk
    as_if_restarted()
    search("What are common mistakes on a CV?")
    assert counting.calls[3:] == [9, 1]  # but a restart embeds them again


def test_the_store_is_written_only_where_the_settings_say(documents, tmp_path):
    search("What are common mistakes on a CV?")
    assert config.KNOWLEDGE_STORE == tmp_path / "knowledge_store"  # conftest.py points every test at a folder of its own
    assert (config.KNOWLEDGE_STORE / "chroma.sqlite3").exists()  # Chroma's own file is there, and so is our note
    assert (config.KNOWLEDGE_STORE / "made_from.txt").read_text(encoding="utf-8") == knowledge.made_from(knowledge.split(knowledge.load()))


# ----------------------------------------------------------------- when the embedding model fails
def test_a_model_that_cannot_be_reached_is_reported_to_the_agent_not_raised(documents, monkeypatch):
    monkeypatch.setattr(config, "MODEL_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(config, "OPENAI_BASE_URL", f"http://127.0.0.1:{stand_in.free_port()}/v1")  # nothing listens here
    result = tools.run({"name": "search_guidance", "args": {"question": "How long should my CV be?"}, "id": "call_1"})
    assert result.content.startswith("Error: 'search_guidance' failed") and "could not be reached" in result.content
    assert result.tool_call_id == "call_1"


def test_a_wrong_key_is_reported_in_plain_words_with_no_part_of_the_key(documents, real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(config, "OPENAI_API_KEY", stand_in.WRONG_KEY)
    result = tools.run({"name": "search_guidance", "args": {"question": "How long should my CV be?"}, "id": "call_1"})
    assert "did not accept the key" in result.content
    assert "sk-" not in result.content and "1234" not in result.content


def test_an_unknown_embedding_model_names_the_setting_to_check(documents, real_client_pointed_at_stand_in, monkeypatch):
    monkeypatch.setattr(config, "EMBEDDING_MODEL", "no-such-embedding-model")
    with pytest.raises(llm.ModelError) as caught:
        knowledge.search("How long should my CV be?")
    assert "EMBEDDING_MODEL in your .env" in str(caught.value) and "EMBEDDING_MODEL=mock" in str(caught.value)


# ----------------------------------------------------------------- in the agent
def test_the_agent_can_use_the_tool(client, session_id):
    assert "search_guidance" in [tool["name"] for tool in client.get("/api/health").json()["tools"]]
    result = client.post(
        "/api/chat",
        json={"session_id": session_id, "message": '/tool search_guidance {"question": "How do I prepare for an interview?"}'},
    ).json()
    kinds = [event["type"] for event in result["events"]]
    assert "tool_call" in kinds and "tool_result" in kinds
    assert ".md" in result["reply"]  # the practice model repeats what the tool returned, sources included
```

Run the tests from the `backend` folder:

```
python -m pytest -q
```

**You should see** `246 passed, 12 skipped` on the last line: twenty-five new tests. Most of them
write their own small documents, so they will still pass when your team swaps the sample
documents for its own, and each has a store folder of its own, so none of them touches your
`knowledge_store`. Read three of them:

- `test_a_score_is_a_similarity_from_0_to_1_whichever_store_is_used` shows the same search
  giving the same scores from Chroma and from the simpler store that is used if Chroma cannot
  be installed on a machine.
- `test_passages_are_embedded_once_and_again_when_a_document_changes` counts how many texts are
  embedded.
- `test_with_a_real_provider_the_passages_and_the_question_are_sent_to_its_embedding_model`
  uses the real client with a stand-in for the provider, and shows what is sent: the text of
  your documents.

## Step 9. Suggested questions on the page (web lesson 2)

Every member of the team makes this change on their own machine. It is the practice from this
week's web lesson: a constant holds the data, and `map` turns each item into a button.

In `frontend/src/components/Chat.jsx`, add this above the line that begins `export default function Chat`:

```jsx
// Questions offered as buttons, so that nobody has to work out what they are allowed to ask.
// DESIGN: these are ours. Replace them with questions your own user group asks, in their words.
const SUGGESTIONS = [
  'How long should my CV be?',
  'What should I put in a cover letter?',
  'How do I prepare for an interview?',
]
```

Then add this just above the line `<form className="row" onSubmit={handleSubmit}>`:

```jsx
      {/* Shown until the first message is sent. Selecting one sends it straight away. */}
      {messages.length === 0 && (
        <div className="row" role="group" aria-label="Questions you could ask">
          {SUGGESTIONS.map((question) => (
            <button key={question} type="button" onClick={() => onSend(question)} disabled={busy || locked}>
              {question}
            </button>
          ))}
        </div>
      )}
```

Save the file and look at the page. **You should see** three buttons, which go away once a
message has been sent. Now reword the questions for your own user group, in the words your
interviews recorded.

Each of you has now changed the same lines of the same file. Agree which wording the team keeps,
and let one person commit and push it. Everyone else then runs
`git restore frontend/src/components/Chat.jsx` and `git pull`, so that you all have the same
version. `docs/GIT.md` explains what happens if two of you push different versions.

## Your turn

The steps above are for the lab. These five tasks are your team's work between now and week 5.

1. **Set the minimum score for your real embedding model from evidence.** Replace the two lists
   in `scripts/measure_guidance.py` with questions your user group would ask, run it with your
   key, and choose the number. Keep the output: it belongs in your report.
2. **Find three questions where the tool lets your user down**: the wrong passage, or none when
   the answer was there. For each, say what caused it: how the documents are cut, the minimum
   score, the wording of the document, or a gap in the documents.
3. **Change one decision and measure again.** For example set `MAX_CHARACTERS` to 300, or
   `MAX_PASSAGES` to 1 or to 5, or leave the title out of the top of each passage. Did the
   output of the script get better or worse? What did it do to the number of tokens sent?
   (You do not need to delete the store: it notices that the passages have changed.)
4. **Make the agent say where its advice came from.** With a real model, does the answer name the
   document? Improve the tool's docstring or your instructions in `prompts.py` until it does.
   Then sketch how a source should look on the page for your user group. What would make them
   trust it, or check it?
5. **Prepare your own material. Do not replace anything yet.** The sample documents stay until
   next week's lab. For now: list what you will gather for your user group, who wrote each item,
   whether you are allowed to use it, and how you would know it had gone out of date. Write one
   short document of your own in the same shape (a title, `## ` headings, one topic under each).
   Put it in `data/guidance` on your own machine, ask the tool two questions about it, look at how
   it was cut, and take it out again without committing it.

## Before you leave

- The tool works from the page, and the tests pass.
- Your work is committed and pushed. (`knowledge_store` is not part of it, and should not be.)
- Your traceability table is up to date, and has a row linking a requirement to the knowledge base.
- You have a list of the material your team will gather, with a name against each item.

Due before the next session (from the assignment brief): final personas and prioritised requirements with acceptance criteria; a paper prototype tested with at least two people from your user group, with the changes it led to; the traceability table brought up to date. In the agent: the
knowledge base.
