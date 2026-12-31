# Setting up your machine

Do this before the week 1 session. It takes about 40 minutes, most of it waiting for downloads.

## 1. Install three programs

| Program | Version | Where | Notes |
|---|---|---|---|
| Python | 3.12 or 3.13 (3.10 and 3.11 also work) | python.org/downloads | **Windows:** tick "Add python.exe to PATH" on the first screen of the installer. |
| Node.js | the current LTS version | nodejs.org | Accept the defaults. This also installs `npm`. |
| Git | any recent version | git-scm.com/downloads | Accept the defaults. Mac: typing `git` in Terminal offers to install it. |

After installing, **close and reopen your terminal** so that it can find the new programs.

Check each one:

```
python --version
node --version
git --version
```

On a Mac, use `python3 --version`. If it says 3.9 or older, that is the Python that came with
the Mac. Install a newer one from python.org, open a new terminal, and use the command it gives
you (for example `python3.12`) in place of `python3` when you create the virtual environment.
If you already created a `.venv` folder with the old Python, delete it and create it again.

**Which Python, and why it matters here.** The project is built with LangChain and LangGraph,
and those libraries are published for particular versions of Python. The project was tested on
Python 3.10 and on Python 3.13. If your Python is newer than 3.13, the libraries may not have
caught up with it yet, and `pip install` may fail or try to build something from source: install
3.12 or 3.13 beside it and create the virtual environment with that one (on Windows:
`py -3.12 -m venv .venv`).

You also need a code editor. Visual Studio Code (code.visualstudio.com) is free and is what
the tutors use.

## 2. Get the code

The starter repository is at https://github.com/MrMMu/AIGroupProject2627.
One person creates the team's copy; everyone else clones that copy. See [GIT.md](GIT.md).

Put the project somewhere simple, such as `Documents\csy2088`. Avoid folders that are synced
by OneDrive, Google Drive or iCloud: they interfere with Git and with the thousands of small
files that `npm install` creates.

## 3. Follow "Get it running" in the README

Then run:

```
python setup_check.py
```

`npm install` may print warnings about "install scripts" or packages "looking for funding".
They are not errors. Only a line that begins `npm error` is a problem.

`pip install -r requirements.txt` installs everything the module uses in the whole term, in one
step: about two hundred packages, a few hundred megabytes. That is normal. It means that no
later lab begins with an install.

## Your model key

You can do all of week 1 without a key: the practice model answers until you add one. A key is a
password that spends money, so treat it like one.

The module does not hand out keys. How you get one, and how you pay for it, is your choice. We
suggest that you **start with £5 of credit, set a spending limit and keep an eye on your
spending**. In previous years most groups told us they spent less than £5. Yours may spend more,
above all with a dearer model.

1. Make an account at https://platform.openai.com. It may ask for a mobile number. A ChatGPT
   subscription is separate, and does not pay for keys.
2. In the settings, open **Billing**, add a way to pay and buy credit. OpenAI charges in dollars.
   The amount starts at $10: change it to $5, the least you can buy. Tax may be added. **Turn off
   "auto-reload" before you pay**: it starts switched on, and buys more credit by itself. Credit can
   take a few minutes to arrive, lasts one year and is not normally refunded.
3. Open https://platform.openai.com/api-keys and choose **Create new secret key**. Name it, for
   example `csy2088`. Under **Monthly spend limit**, set a hard limit, for example $2. A mistake in
   your code is then unlikely to use up all your credit. You can raise the limit later.
4. Copy the key straight away. The whole key is shown only once. If you lose it, delete it and make
   another.
5. In the project's top folder, copy `.env.example` to a new file called `.env`. Paste the key
   after `OPENAI_API_KEY=`, with no spaces or quotation marks.
6. Restart the back end and reload the page. It should now show the model's name.

**Look at your spending every week**, on the Usage page of OpenAI's website. If it jumps, or you
cannot explain it, delete the key, because somebody else may have it, and speak to your lecturer.

**Sharing the cost as a team?** One account can hold a project for all of you. Its owner invites the
others, and each of you makes your own key in it. Before you make it, check that the team's project
is the one selected, not your own account. The owner should also set a hard limit on the whole
project, because the limits on separate keys add up. Do not pass one key round: OpenAI does not
allow it, and with a key each, one that gets out can be deleted without stopping everybody else.

**No key yet?** The practice model is free, and week 8 shows how to run a free model on your own
computer. Your team does need a real model for its test results and its user study. If paying is a
problem, speak to your lecturer early.

These steps were checked against OpenAI's help pages in December 2026. If a button has moved, look
for "API keys" in the settings.

### Choosing a model

`MODEL=` in `.env` names the model. It starts as `gpt-6-luna`, OpenAI's cheapest in December 2026.
Before you change it:

- **Check the price** at https://developers.openai.com/api/docs/pricing. Some models cost twenty
  times as much, or more.
- **Check that it works with this project.** The agent asks for tools through what OpenAI calls Chat
  Completions, with `REASONING_EFFORT=none`. In December 2026 OpenAI's pages said that `gpt-6-luna`,
  `gpt-5.6-luna` and the dearer `gpt-6-sol` accept this, and that several newer models, such as
  `gpt-6.1-terra` and `gpt-6.2-sol`, do not. If you use one of those, your agent says that the
  provider rejected the request, and emptying the setting does not help.
- **Try it** with one question that needs a tool before you rely on it.

Providers also retire old models. If yours stops answering, choose a newer one in the same way.

### If something goes wrong with a key

**If your key gets out** (in a commit, a chat or a screenshot), delete it at
https://platform.openai.com/api-keys straight away and make a new one. Removing it from the file is
not enough: Git keeps the history.

## The exact versions the project was tested with

`requirements.txt` names each library and lets `pip` choose a recent version. That is usually
what you want. Libraries in this field change quickly, though, and a version released after the
project was tested can behave differently. **If an install from `requirements.txt` misbehaves,
install `requirements-tested.txt` instead:**

```
pip install -r requirements-tested.txt
```

It lists the exact version of every package that the project's tests passed with, for every
operating system and for Python 3.10 to 3.13. Use it when: the install fails; `setup_check.py`
says that LangChain or LangGraph does not load; the tests fail on a fresh copy of the project
that nobody has changed; or one member of your team gets different behaviour from the others.
Agree as a team which of the two files you all install from, and say so in your team charter.

What was and was not tested: the tests were run on a Mac, on Python 3.10 and on Python 3.13.
The list of versions for Windows and Linux was worked out by the installer and not run there.
If something fails on a Windows lab PC, bring the exact message to your tutor.

## If something goes wrong

**"python is not recognised" or "command not found" (Windows)**
Python is not on your PATH. Run the installer again, choose Modify, and tick "Add Python to
environment variables". Or try `py` in place of `python`.

**"running scripts is disabled on this system" when activating the virtual environment
(Windows PowerShell)**
Run this once, then try again:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Or use Command Prompt in place of PowerShell, where the command is `.venv\Scripts\activate.bat`.

**`pip install` fails with a permissions error**
Your virtual environment is not active. The start of your prompt should show `(.venv)`.
Activate it and run the command again. Never use `sudo` or "Run as administrator" for `pip`.

**`pip install` or `npm install` cannot connect**
University networks sometimes block downloads. Try the eduroam Wi-Fi, or a phone hotspot for
the one-off install. Tell your tutor so IT can be asked.

**"uvicorn is not recognised"**
The virtual environment is not active in this terminal. Activate it. Each new terminal needs
activating again.

**"address already in use" or "port 8000 is already in use"**
The back end is already running in another terminal. Find that terminal and use it, or close
it. The same applies to port 5173 for the web page.

**The page opens but says the back end is not reachable**
Start the back end (step 4 in the README) and reload the page. If it is running, read what its
terminal says: a mistake in a Python file stops it from starting, and the terminal shows the
line.

**The page is blank**
Look at the terminal running `npm run dev` for a red error, and at the browser's console
(press F12, then Console). A mistake in a `.jsx` file is the usual cause.

**"The model could not be reached"**
The rest of the sentence on the page says why, and the back end's terminal shows the provider's
own message on a line that begins `[model]`. Check, in this order: is the key in `.env`
complete, with no spaces or quotes around it? Is `MODEL` the name of a model that your provider
still offers, and that works with this project ("Choosing a model", above)? Did you restart the
back end after editing `.env`? Has your credit run out, or has the key reached its limit? To keep
working meanwhile, set `MODEL_PROVIDER=mock`.

**"The .env file could not be read"**
It was saved in a form the back end cannot read, which happens when it is created with `echo`
in PowerShell. Delete it, copy `.env.example` to `.env` in File Explorer or VS Code, and edit
it there.

**"The practice model rejected the conversation"**
Your code left a tool request without a result, or sent a result nobody asked for. A real
provider refuses this too. Look at **What the model sees**: every message that asks for a tool
must be followed by one `tool` message for each request.

**`pip install` takes a very long time, or prints "Building wheel for ..." and then fails**
Your Python is probably newer than the libraries have been published for, so `pip` is trying to
build one from its source code. Check `python --version`. Install Python 3.12 or 3.13, delete
the `.venv` folder, create it again with that Python, and install again. If it still fails,
install `requirements-tested.txt` (see above).

**`setup_check.py` says "Chroma is installed but does not load"**
Chroma is the store your knowledge base uses from week 4. It is the one library here that
depends on parts of your machine. Nothing before week 4 needs it. From week 4 the agent falls
back to a simpler store that is held in memory, and says so in the back end's terminal when it
does: everything still works, but the store is built again each time the back end starts. Show
the line to your tutor.

**"This back end only answers the computer it runs on"**
You opened the page from another device, or by this machine's network address, or something
on your machine is relaying the request (a tunnel, a port-forwarding tool, some browser
extensions). Open http://localhost:5173 directly, on the machine that is running the agent.
See "Only on this computer" in the README before changing this.

**A notebook says the project's packages are missing**
The notebook is running with a different Python from the project's. In VS Code, click the
kernel name at the top right of the notebook and choose the one inside `.venv`. The message
the notebook prints gives the exact steps.

**My conversation vanished**
You saved a back-end file, so the back end restarted and forgot it. That is how the template
works: see "Every time after that" in the README.

**It worked last week and does not now**
Someone may have added a package. With the virtual environment active, run
`pip install -r requirements.txt` (or `requirements-tested.txt`, if that is what your team
installs from), then `cd frontend` and `npm install`.

## Lab PCs

Your tutor will confirm in week 1 which labs have Python, Node.js and Git installed. On a lab PC you still create the virtual environment and
run `npm install` yourself, in a folder on the local disk. Files on a lab PC may be removed
when you log out, so **push your work to GitHub before you leave**, every time. Your `.env`
file is not on GitHub: keep a copy of your key somewhere safe and private, such as a password
manager, and recreate `.env` when you sit down.

## Still stuck?

Bring the exact error message, and what you typed just before it, to the lab or post it in the
module's discussion area. Copy the text; a photo of a screen is hard to read. Never post your key.
