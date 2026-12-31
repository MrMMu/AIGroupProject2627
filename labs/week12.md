# Weeks 12 and 13: presentation, viva and submission

**You will build:** nothing new. In week 12 you work out the results of the public showcase,
present your project, answer questions, and are given feedback. Then you revise. In week 13 you
hand in.

**Why:** this is where the evidence becomes a report. The feedback is your last chance to put
something right before the work is marked. And a hand-in can fail for dull reasons: a key left in a
file, a folder of participants' data packed into a zip, a project that starts on no machine but yours.

**Before you start:** `study/results.csv` (round 1), `study/public.csv` and `study/interviews.csv` (round 2), and
`logs/public_combined.sqlite3` are on one machine. On that machine, `git switch main` and
`git pull`. Know the time and the place of your slot: they are on NILE.

**If time runs short:** steps 1 and 2 must be finished before your slot. After the slot, do what your
feedback says must be put right first, then steps 6 and 7. Leave a whole day for step 6.

## Step 1. Work out the results (before your slot)

You wrote the analysis in week 10, so now you only run it. Put your own task's number in place of 3:

```text
python scripts/compare_rounds.py --before study/results.csv --task 3 --after study/public.csv
python scripts/study_measures.py --db logs/public_combined.sqlite3
```

If a row cannot be used, the first script says which one, and stops. Go back to the note sheet and
put the row right. Do not guess.

Then fill the gaps you left in your report:

- **How many.** People you asked, people who took part, and why the others did not.
- **The table**, with both rounds side by side, as the script prints it.
- **What you may say.** For the invented example, "10 of 12 visitors completed the task. In round 1,
  6 of 10 did." is a fact. "Version 2.1 is better" is not. `notebooks/10_two_rounds.ipynb` has
  a table of such sentences in section 8.
- **What went down, or did not change.** Report it beside what went up.
- **Who they were.** This was a convenience sample: you asked whoever was there and willing. Say so. Say how many were
  from your user group, where you found them, and who is missing. Claim nothing about all students.
- **What the evidence does not show.** The people, the place, the length of the visit and the
  number of tasks were different in the two rounds, and chance alone can make a gap. In round 2 everybody was
  stopped at five minutes. If somebody in round 1 completed the task after more than 300 seconds, say so: in round 2 that
  would have been `partly`.

Complete the traceability table: the **Result** column now has two rounds in it.

## Step 2. Put the numbers and the words together (before your slot)

The log, the note taker's clock and the questionnaire say **what** happened. The note sheets and the
interviews say **why**. Neither is enough by itself.

1. **Read every answer** in `study/interviews.csv` twice before you sort anything. Read one question at a time.
2. **Sort by hand.** Two of you do it separately: put answers that say the same thing together, and give each group a
   name that a stranger would understand. That is a **theme**. Then compare. Where you differ, read the answer again and agree.
   Do not paste the answers into an AI service that your visitors were not told about.
3. **Count** how many people are in each theme, out of how many you asked. Keep the odd ones: a theme with one person is
   still something that happened.
4. **Put each theme beside the log, the results sheet and the note sheets**, under the same codes:

| Theme | How many said it | Codes | What they did (results sheet, log and note sheets) | Ease |
| --- | --- | --- | --- | --- |
| | | | | |
| | | | | |

For the invented example, four of the twelve visitors named the same hardest part: the request for approval was out of
sight. They are the two who did not complete the task and the two slowest who did. The table of step 1 could never have told you
that. `notebooks/10_two_rounds.ipynb`, section 7, works it through with `data/study-example/interviews.csv`.

In the report, give the theme, the count, and one short quotation under its code. Before you quote, ask whether the words
would show who said them. If so, leave that part out, show it with [...], and add no words of your own. A problem that nobody met in round 1 is a finding.

## Step 3. Present, and answer questions (week 12)

Your slot is about 30 minutes. A suggested split: 10 minutes to present, 12 minutes of questions, 8
minutes of feedback. The brief and NILE say what applies to you.

- **Present the story, with the evidence on show:** who it is for, what you found out, what you
  built, what round 1 showed, what you changed, what the visitors to the showcase did, and what you
  still do not know. Show the traceability table, the results of both rounds, and version 2.1 running.
- **Check the machine first**, on the tag, as last week: `git switch --detach v2.1`, start the back
  end and the page, then `python scripts/demo_check.py --reset`. Have the recording ready.
- **Every member is asked questions, about any part of the project:** the research, a requirement, a
  design decision, a prompt, a tool and its argument schema, a node or an edge of the graph, the
  request for approval, the knowledge base and the way it is searched, a guardrail, the page, a
  test case, a result, a cost, a change. Take turns asking each other beforehand, with the code open.
- **If you do not know, say so**, and say how you would find out. A guess is easy to notice.

## Step 4. Use the feedback

At the end of the slot you are given feedback, in words and on one sheet for the team. It gives
no mark, and it does not say what your mark will be. It has four parts:

| On the sheet | What to do with it |
| --- | --- |
| What works | Keep it. Do not rewrite it by accident. |
| What must be put right before you submit | Do these first. |
| What would make it better | Choose the ones you have time for. |
| A question you could not answer yet | Find the answer, and put it in the report where a reader would look for it. |

One person writes during the feedback. On the same day, copy each point into this table. It is the
one at the foot of the feedback sheet, and it goes in an appendix of your report:

| Point | What we did, or why we did not | Where to see it | Who |
| --- | --- | --- | --- |
| | | | |
| | | | |

If you decide not to act on a point, write the reason in the second column. **Who** is the
person who acts on it.

## Step 5. Revise, and know what must not change

These limits are suggested ones: the brief has the wording that applies.

| Part | May it change now? |
| --- | --- |
| The report, the traceability table, the README, comments, tests, the video | Yes. |
| The results | Only to correct a mistake in the sheet or in the sums, and the report says that you did. No new participants. |
| The agent | Only a fault that stops it working, or a safety or privacy fault. |
| An improvement you would like to make | No. It goes in the report, under "what we would do next". |

The reason is simple. Your visitors used 2.1. If you improve the agent now, the results in your
report describe an agent that you are not handing in.

**If the agent does have such a fault**, the version becomes 2.2. Put `2.2` in the file `VERSION`.
Write the case that shows the fault, see it fail, make the change, and see it pass. Then run
every case again:

```text
python scripts/run_cases.py --repeat 3 --save logs/cases-2.2.json --compare logs/cases-2.1.json
```

Write an entry in `CHANGELOG.md`, under the heading `## Version 2` like the others. Commit, tag
the commit `v2.2`, and push the commit and the tag. In the report, write that the results of the
public showcase are for 2.1.

## Step 6. Package the source code

On a machine with everything pulled, on `main`. The script packs the project folder **as it
stands now**, including files that Git does not track. So first find out what the folder is:

```text
git status
git describe --tags
git diff --stat v2.1 -- VERSION backend/app frontend data
```

The first should say that there is nothing to commit. The second begins with `v2.1`. If it says
more, such as `v2.1-4-g1a2b3c4`, there are four commits after the tag. That is what you expect,
because you added the script of week 10 and revised your documents. The third lists every file of
the agent that has changed since the tag. **It should print nothing.** If it names a file, look at the
change with `git diff v2.1` and the file's name. A corrected comment may stay. Any other change to the
agent goes back, or it is version 2.2 (step 5). If you made version 2.2, use `v2.2` in these commands.

Then look at what would go in:

```text
python scripts/package_submission.py --list
```

Read the list headed "Left out". It should name whichever of these your folder holds: `.env`,
`.git`, `.venv`, `node_modules`, folders named `logs`, `notes` or `study` wherever they are,
databases, archives and caches. The three blank forms in `study` stay in.

If there is a list headed "Check these before you hand in", read every line of it. Those are
spreadsheets, documents, text files, sound, video and other data files that are not part of the template. The
script cannot tell whether one of them is study data, a note taker's notes, a consent form or a
recording of a person. You can. Move any that is out of the project folder, and run the command again. A file you
wrote for the project itself, such as a guidance document of your own, stays where it is. Then:

```text
python scripts/package_submission.py
```

It makes one zip file in the top folder, named with the date and time. It refuses if the key
in your `.env` file is written in any file that would go in, plainly, in UTF-16 or in base64,
and it tells you which file. If that happens, take the key out of the file,
delete that key on the provider's website and make a new one. The check knows
only the key on your own machine, so ask each member to run the script on their copy too. It
cannot find a key that has been split up or disguised. The key belongs in `.env` and nowhere else; this check is
a net, not a guarantee.

Open the zip and look. Then unpack it **on a machine that has never run the project** and
follow your own README from the top. This is a must, not an extra: a machine that has run the
project already has the packages, the `.env` file and the built page, so it cannot show you
what is missing. A lab machine or a team-mate's second laptop will do. If it does not start
there, the person marking it will not be able to start it either. Your README also says how to
add a key, and how to start the agent without one, on the practice model.

## Step 7. Hand in (week 13)

There is no teaching in week 13. The assignment brief says what to hand in, where, when and in
what form. Follow the brief, not this list, wherever they differ. The pieces your project has
produced:

- [ ] the technical report, assembled from your weekly sections, with both rounds of your
      evaluation, your comparison of models, your comparison of the two ways of searching and
      your running costs in it, and your answers to the feedback in an appendix;
- [ ] the traceability table, with every row filled in across its seven columns (they are
      set out under this list);
- [ ] the source code: the zip from step 6, with a README that says how to run it;
- [ ] `CHANGELOG.md`, which is inside the zip;
- [ ] the recorded demonstration, on your final version: about five minutes, your main scenario
      from start to finish, with a request for approval in it and nothing personal on the screen;
- [ ] from each member: a personal reflection in the report, and the peer assessment on NILE.

The seven columns of the traceability table are the ones you have used since week 3. If the
brief names them differently, use the brief's names:

| Finding | Persona | Requirement | Design | Test | Result | Change |
| --- | --- | --- | --- | --- | --- | --- |
| what you found, and who said it | whose need it is | the requirement and its acceptance criterion | the part of the agent that meets it | the test case and the study measure | what the test and each round of the study showed | what changed in version 2 or later, or "none" |

What stays with your team and is not handed in: the logs, the note sheets, the consent forms, any
recording whose date has not come, and the sheets with one row for each participant. Have them ready if your tutor asks to see
them.

**Delete on time.** Your consent form gave a date. Look it up now and put it in everybody's calendar. On that date delete
every copy: the university storage, each laptop and phone, the paper, and the list of names and codes from weeks 2 to 9. A
recording goes earlier, on its own date. You promised it to the people who helped you, so one of you tells the others when it is done.

## Your turn

After your slot, and before the hand-in.

1. **Answer every point of the feedback** (step 4), and fill in the table for the appendix.
2. **Read your report as a stranger would.** For every sentence that claims something, find the
   evidence beside it. Where there is none, cut the sentence or find the evidence.
3. **Write your own reflection**, about a page, and complete the peer assessment by yourself.
4. **Write one line about this project for your own CV**, and one answer for an interview: what
   the situation was, what you had to do, what you did, and what came of it.

## Before you leave

Before you leave your slot in week 12:

- Every point of the feedback is written down, and each has the name of the person who will act on it.
- You know what must be put right, and what must not change any more.

Before you hand in:

- The zip is made, you have opened it, and it runs from a fresh copy on a machine that has
  never run the project.
- The agent in the zip is 2.1, or it is 2.2 and the change log says why.
- The key is in `.env` and nowhere else. You have looked, and not only trusted the check.
- Every member knows what the brief asks of them alone, and by when.

Due (from the assignment brief): the final submission on NILE, revised after your feedback, by the date in week 13 at the top of the brief.
