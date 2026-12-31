# Week 1 lab: get your chatbot running

**By the end of this lab** every member of your team has the starter template running on their
own machine and has changed how it behaves. Do not share one laptop: you each need this working
for the rest of the module.

What you download today is a **simple chatbot** with a web page: it sends your message to a
language model and shows the reply. It is built with a library called **LangChain**, which gives
every model provider the same face, so that the rest of the code does not care which model
answers. Each later lab adds one part, until it is a career agent designed for the students you
have researched.

## Step 1. Check your setup

You need Python, Node.js and Git. If you have not installed them, follow `docs/SETUP.md` now.
Check your Python version before anything else (the README says how). It must be 3.10, 3.11,
3.12 or 3.13: an older Python, or one too new for the libraries, is the most common reason for
this lab going wrong.

## Step 2. Get the code

One person creates the team's copy of the repository and invites the others. Everyone then
clones the team's copy. The exact steps are in `docs/GIT.md` under "Once per team" and
"Once per person".

## Step 3. Run it

Follow "Get it running" in `README.md`, steps 1 to 6. The install in step 1 brings in
everything the module uses in the whole term, so it takes a few minutes: start it and read on
while it runs.

You are done when http://localhost:5173 shows the page and the line under the title says
*Model: practice model (no key, no cost) · Tools: none*.

Run `python setup_check.py` if anything fails. Ask a tutor after you have read what it says.

## Step 4. Watch what it does

Use the practice model for this step. It is not a language model: it follows a few fixed rules,
which makes it easy to see what your own code is doing.

1. Type `hello` and press Send. **You should see** a reply that begins `[practice model]`. It
   quotes the first line of its instructions and what you said, and ends
   `I was sent 2 messages in this call.` Look at **Agent activity** on the right: three lines,
   one for your message, one for the call to the model, one for the reply.
2. Type `hello again`. **You should see** `I was sent 4 messages in this call.` Nothing about
   the model changed. Work out with a teammate what the four messages are before you read on.
3. Press **Show** under **What the model sees**. This is the full list of messages that would be
   sent on the next call: your instructions first (`system`), then everything that you
   (`user`) and the model (`assistant`) have said. The model itself remembers nothing. It seems
   to remember because the back end sends the whole conversation again every time.
4. Press **New conversation**, then send `hello`. **You should see** `2 messages` again.

Write down, for your team's notes: how many times was the model called for each message you
sent, and how did the number of tokens sent ("tokens in" on the line that begins *Model called*) change
from the first message to the second? Tokens are what a real model charges for.

## Step 5. Make your first change

Open `backend/app/prompts.py`. `SYSTEM_PROMPT` is the chatbot's instructions.

1. With the practice model, change the first line of the prompt and save. Send `hello` again.
   The reply quotes the first line of its instructions, so **you should see** your change
   arrive. You will also see a note that the back end was restarted and has forgotten the
   conversation. Saving a back-end file always does this: the conversation lives in the back
   end's memory. Wait a few seconds after saving before you send, to give it time to restart.
2. If you have your own key already, put it in `.env` and restart the back end. The line under
   the title should now show the model's name. No key yet? Carry on with the practice model, and
   get a key when you are ready (`docs/SETUP.md`, "Your model key").
3. Rewrite the instructions for **one specific kind of student**, for example a mature student
   changing career, or an international student looking for a first UK job.
4. Ask the same question before and after your change, for example
   *"I'm in my second year. What should I do this month to find a placement?"*
   Keep both answers. (With the practice model you can only see that the instructions arrived.
   What they do to the answers needs a real model.)

Things to try in the prompt: who the student is, what tone to take, what it must never do, how
long an answer should be, what to ask before giving advice.

## Step 6. Look at the code

Open `backend/app/agent.py` and read the comment at the top. It is short on purpose: this is
the file you will watch grow all term. With a teammate, find:

- the line where the model is called (it ends `.invoke(...)`). It is the same call as in the
  lecture and in notebook 1, a list of messages in and one message out, written the LangChain
  way. Week 2 puts the two side by side;
- the function that builds the list of messages, and the three kinds of message it uses. A
  `SystemMessage` carries your instructions, a `HumanMessage` what the person said, and an
  `AIMessage` is what the model returns. These are LangChain's names for the three speakers;
- where the model's reply is added to the conversation;
- what happens if the model cannot be reached (`take_back`).

Then open `backend/app/llm.py` and find `chat_model`. Which line decides whether the practice
model or a real model answers? Notice that `agent.py` does not know.

You do not need to understand every line today. You will be changing `agent.py` in week 3.

## Step 7. Run the tests

In a terminal, with the virtual environment active:

```
cd backend
python -m pytest -q
```

**You should see** a row of dots and letters and a last line like `176 passed, 14 skipped`.
A dot is a test that passed. An `s` is a test that was skipped: those test scripts that need
tools the chatbot does not have yet, and they start to run by themselves as the labs of weeks 3
and 5 add the tools. An `F` is a failure: if you see one, read the lines above it, and if you
have changed nothing but the prompt, show it to a tutor. If the last line also says
`1 warning`, that is one of the libraries remarking on its own future versions: it is not a
fault in your project and you can leave it.

The tests use the practice model, so they cost nothing. Run them before every commit.

## Step 8. Save your work

You have each changed the same file, so you cannot all push it. Compare your prompts and choose
one to be the team's for now. The person whose prompt was chosen saves it:

```
git add .
git commit -m "Rewrite system prompt for <your kind of student>"
git push
```

Everyone else keeps a copy of their own prompt in their notes, then throws their change away
and fetches the team's:

```
git restore backend/app/prompts.py
git pull
```

Check on GitHub that the commit is there, and that `.env` is not.

## Before you leave

- The page runs on every member's own machine, and the tests pass on each.
- The team's first prompt is committed and pushed.
- You can each explain to a teammate, without looking at the screen: what gets sent to the
  model when you press Send; where your instructions go, and whether the user ever sees them;
  and why the chatbot "remembers" what you said two messages ago.

Due before the next session (from the assignment brief):

- your team charter, roles and task board, with your tutor given access to the board and to your
  repository;
- a review of at least four existing tools that students can already use.

## If you finish early

- Upload `data/cvs/cv_second_year_ai_student.txt` and send a message. Look at
  **What the model sees** again: where did the CV go, and which kind of message carries it? Why
  is it not part of your instructions?
- Open http://127.0.0.1:8000/docs and send a message to `/api/chat` by hand.
- Open `notebooks/01_first_model_call.ipynb` and run it from the top. It makes the same call
  without the web page around it.
