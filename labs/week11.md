# Week 11: the public showcase

**There is no class this week. Your team runs its own stand.** Print the checklist below and bring it. The steps after it
say how to do each thing, for when you need them.

**You will build:** nothing new. Version 2.1 was finished and frozen last week. At the public showcase, visitors
who agree to take part are your participants, and what they do is the main evidence of your
evaluation.

**Why:** you need the results of at least 10 visitors who agreed to take part, on version 2.1.
Two things can lose them. The first is a demonstration that fails for a dull reason: the network,
the key, yesterday's notes still on the screen. The second is data that leaves the room on one
laptop and is never found again. Both can be prevented, with a check before the doors open and a
check before you go home.

**Before you start:** bring both laptops, their chargers, and all the paper from week 10. On each
laptop run `git describe --tags`. It must print `v2.1`. If it does not, run
`git fetch --tags` and `git switch --detach v2.1`. Have the short recording of your live moment on both
laptops as a file, not as a link.

**If time runs short:** steps 1 and 5 cannot be left out. If step 1 does not say READY and you
cannot see why within five minutes, message your tutor, and start with the laptop that does. Step 5
comes before anybody goes home, however tired you are.

## The checklist

**Before week 11**

- [ ] Version 2.1 frozen, and READY on both laptops
- [ ] Every test case run again
- [ ] The key has enough left for 14 visits
- [ ] Consent form read by another team
- [ ] Paper printed, 16 of each, and the bag packed
- [ ] Visit and pitch rehearsed and timed
- [ ] Back-up video of the agent on both laptops
- [ ] Jobs agreed, and the order of the pitches with the other teams
- [ ] Analysis script tried, report drafted

**On the day**

- [ ] 30 minutes early: start the agent and run the check, on both laptops
- [ ] Table set: sign, notice, task cards, CVs, all four papers, clocks, pens
- [ ] Every visitor: 18 or over, the six things, signed form, slip
- [ ] Ask "Are you a [user group]?" and type the code
- [ ] The task: no help, stop at 5 minutes
- [ ] Questionnaire, then interview. The code on both papers
- [ ] New conversation, empty code box and notes folder
- [ ] Tally everybody you ask: took part, said no, under 18, been before

**Before you go home**

- [ ] Both programs stopped, both logs copied to the university storage
- [ ] Results typed in, and the interviews by tomorrow
- [ ] The same number of signed forms, results rows and codes in the log
- [ ] Any recordings of visitors moved, and deleted from phones
- [ ] One person keeps the signed forms

**Before your slot in week 12:** results, traceability table, slides.

**The agent fails?** Try once more. **Still stuck, or somebody upset?** Stop. Tutor: ____________

## The day

| Minutes | What | Step |
| --- | --- | --- |
| 30 | set up | 1 |
| 25 | the pitches, one team after another | |
| 95 | the stands are open: this is when you gather your data | 2, 3 and 4 |
| 10 | thanks, and a vote if the teams want one | |
| 20 | make the data safe | 5 |

These are example times. The date, the room and the times are on NILE. The teams agree the order of the pitches among themselves.

## Step 1. Before the doors open

Do this on **both** laptops. Start the back end and the page as usual. Then, from the top folder
of the project:

```text
python scripts/demo_check.py --reset
```

`--reset` moves whatever is in the `notes` folder into a new folder beside it, named with the
date and time. Nothing is deleted. Then six lines:

| Line | It is checking that |
| --- | --- |
| Tests | the tests pass |
| Version | you know which version visitors are about to use: it must be `2.1` |
| Git | nothing is uncommitted, and this is the commit tagged `v2.1` |
| Model | the model answers (one small call; `--offline` leaves it out) |
| Notes | nothing saved in an earlier session can appear in front of a visitor |
| Page | the page has been built, or its development server is answering. If the server is answering, the back end behind it must answer too, and must be running the version in `VERSION` |

The last line says READY or NOT READY. A PROBLEM line says what to do. A NOTE is for you to
read. If it says that this is the practice model, put that right: no visitor can take part on the
practice model, because it is not your agent.

**READY does not mean that the page and the back end are running.** A page that was built at
some time counts for the Page line even when nothing is running, and the line then says so in
a NOTE. There is no separate line for the back end: the Page line covers both. So read the
Page line itself, and start the back end and the page before the doors open.

Then tick these by hand. No script can.

- [ ] The page says **Version: 2.1** on both laptops, and both use the same model.
- [ ] The laptops are labelled A and B. The first code is written on a card beside each: A01, B01. It is
      not typed until the visitor has signed.
- [ ] The sign that says who the agent is for can be read from two metres away.
- [ ] A task card is at each laptop, in large print: the same card.
- [ ] Consent forms, code slips, questionnaires, note sheets, a sheet for counting the people you ask, pens, the student
      support address, and two clocks that show seconds are on the table.
- [ ] A notice is on the table: what you type is recorded and sent to the company that runs the
      model, so please type nothing personal.
- [ ] A made-up CV from `data/cvs` is ready at each laptop. No visitor uses a real one.
- [ ] The recording is open in another window, ready to play.
- [ ] Nothing from an earlier participant is on show: no log, no results sheet, no note sheet.
- [ ] There is one box for signed forms, and one named person who keeps it. The forms have no code on them.
- [ ] The card "Before anybody agrees" (step 2) is where the facilitator can see it.
- [ ] Only if you will record: the separate agreement is on the table, and the camera or phone sees nobody but the person who agreed.
- [ ] The screen can be read from where a visitor sits. Zoom the browser if it cannot.

## Step 2. A visitor who takes part

**The card for the stand: before anybody agrees.** Copy it out, or print it. `docs/PRIVACY-AND-CONSENT.md` has the full words.

| Tell them | In a few words |
| --- | --- |
| 1. who you are, and what it is for | students, a group project, testing the assistant and not the person |
| 2. what they do, and how long | one task, ten statements, two or three questions: twelve minutes |
| 3. what you collect | what they type and do, which the software records; their answers; your notes |
| 4. where it goes, and who sees it | the team, its tutor, the university storage, the company that runs the model: so nothing personal |
| 5. how they stay anonymous | a code, not a name, and no list of names; you may quote what they say, without their name |
| 6. their choice | say no, skip, stop, or have it removed with the slip until the date on it; everything is deleted by the date on the form |

**Recording is asked separately**, or not at all.

A visitor who sits down to do your task is a participant. So they **agree first**, and nothing is
recorded about them before that. `docs/STUDY-SESSION.md` has the words to say. The order is
always the same:

1. **"Are you 18 or over?"** If not, thank them, and stop there. They may watch and ask, and do not type (step 3).
2. **The privacy words and the consent form.** Say the six points. They read the form, ask what they like, and
   sign it. If they do not want to, thank them. Put the form in the box straight away, in no order, and
   **do not write the code on it**.
3. **The slip.** As soon as the form is signed, give them the slip with their code on it: somebody who stops
   early needs it too.
4. **"Are you a [user group]?"** Write yes or no. People outside your user group may take part. Then type the
   code into the box yourself: the one on the card. Never a name.
5. **The task**: hand over the card and start the clock. Do not help. After five minutes say "Thank
   you, let us stop there." Mark the task `done`, `partly` or `no`. If you
   helped after all, it is `partly`, with "with help" in the notes. Write the time only if it is `done`.
6. **The ease question and the ten statements.** Write the code on the questionnaire and on the note sheet. The visitor fills in the questionnaire. Do not look over
   their shoulder.
7. **The short interview.** "What was the hardest part?" "What would you change first?" If there is time: "Would you
   use it? Why, or why not?" Ask, then wait. Write their own words, not a summary.
8. **Thank you.** Then select **New conversation**, see that the code box is empty, empty the `notes` folder, and write the
   next code on the card. Do not type it yet.

That is about twelve minutes, so seven visitors for each laptop.

- **Keep two people at each laptop if you can:** one talks to the visitor and one writes notes. In
  a team of three, one laptop has two people and the other has one, who does both. Never leave a
  laptop alone with a conversation open.
- **One person, one row.** Two friends at one laptop take turns: each needs a form, a code and a visit of their own.
- **Nobody is counted twice.** Somebody who took part in your round 1 or in your pilot is welcome
  to use the agent, and is not counted today: give them no code. Members of the other teams on
  this module are not counted either. A visitor may take part at more than one team's stand.
- **You ask whoever is there and willing.** This is a convenience sample. Do not turn people away because they are
  not from your user group, and do not promise yourselves a number who are. Ask, and count.
- **A visitor may stop at any time**, without a reason. If they ask you to remove what you have,
  do it today, with the code on their slip: `docs/STUDY-SESSION.md` says how.
- **If you record,** record only the person who agreed. If they change their mind, stop, and delete it in front of them.
  Photographs and films of the event need the permission of the people in them too.
- **Count the people you ask, as numbers only.** One mark on a sheet for each: took part, said no,
  under 18, had taken part before. If somebody who took part asks to be removed, make a stroke in a fifth place, "removed at
  their request", as well. Your report needs a sentence such as "15 asked, 12 took part,
  2 said no, 1 was under 18."

## Step 3. A visitor who only looks

People who watch, or who try the agent for themselves, are welcome. They have not read your form
and have not agreed to anything, so **they are not data**. Select **New conversation** and leave the
code box empty. What they type is still recorded and sent to the company that runs the model. That is
why the notice is on the table.

- **Somebody under 18 may watch and ask, and does not type:** what is typed is recorded and sent to a company.
- Let the others drive. Give them the situation on the card, not instructions.
- When the agent does something wrong, do not explain it away. Ask what they expected.
- Do not ask them your questionnaire or your interview questions, or for their opinion as if they were taking part.
- Write down no name, no quotation and nothing that identifies anybody. If you noticed something
  useful, write it in your own words, on a page headed "informal feedback, not data". That is what
  it is called in your report too.

If such a person then wants to take part, begin at the top of step 2, with a new conversation.
Tell your note taker if they have already tried your task: they have had practice, and your
report says so.

## Step 4. If it goes wrong

- Say what has happened, in one sentence, and do not apologise for longer than that. Try once more.
- If it fails during a visit, the visit still counts. Mark the task as it ended, and write on the
  note sheet what failed and when. Do not leave the visitor out: that would make your results look
  better than the day was.
- If the model cannot be reached at all, stop taking participants on that laptop and tell your
  tutor. Show the recording, and say that it is a recording.
- **Do not improve the agent during the day.** Write the problem down. If a fault stops everybody, or puts
  somebody's privacy or safety at risk, stop taking visitors and tell your tutor. If it is then put right, it is a
  new version with a new number, and visitors on two versions are reported as two groups.
- Never type the key, or open `.env`, on a screen that others can see.

## Step 5. Make the data safe, before anybody goes home

Twenty minutes, together.

1. **Stop the back end on both laptops.**
2. **Copy both logs to the university storage named on your consent form.** Never to GitHub, and
   never to a personal account. The log is `logs/agent_log.sqlite3`. Name the copies
   `laptop-a.sqlite3` and `laptop-b.sqlite3`. If there is a file `logs/failed_events.jsonl`, copy
   it as well.
3. **Join them.** Put laptop B's copy in the folder `logs/from-machines` on laptop A, and there:

```text
python scripts/combine_logs.py logs/agent_log.sqlite3 logs/from-machines/laptop-b.sqlite3 --out logs/public_combined.sqlite3
python scripts/study_measures.py --db logs/public_combined.sqlite3 --sessions
```

   Every line with a code that begins A or B should say `2.1` under **Version**.
4. **Fill in the results sheet now**, while the notes are fresh. Copy `study/public-template.csv`
   to `study/public.csv`, one row for each visitor who took part, and copy the finished sheet to
   the same storage.
5. **Type in the interviews**, in the visitors' own words. Copy `study/interview-template.csv` to `study/interviews.csv`, and
   use the same codes. Leave a cell empty if you did not ask. If an answer would show who somebody is, leave out that
   detail and put [...] in its place. Copy this sheet to the same storage. If there is no time left today, do it tomorrow from the note sheets: the logs and
   the results sheet come first.
6. **If you recorded:** name each file with the code, move it to the same storage, and delete it from the phone or laptop. Do it now.
7. **Check that three numbers agree:** the signed forms, the rows in the sheet, and the codes A
   and B in the log. The forms carry no code, so you compare only how many there are. If the numbers are not the same,
   find out why today. Look for a note sheet where "Form signed" is not marked yes: that visitor comes out of the
   sheets and out of the log. A code missing from the log is a visit run with no code, or with a used
   one: say so in your report. One form too many is a visitor whose notes are missing, or one who
   asked to be removed. The strokes under "removed at their request" tell you which. Never look for, or rebuild, the row of
   somebody who asked to be removed.
8. **Give the paper to the one person you named.** Mix the forms before you put them in the envelope: the codes were
   given in the order in which people came. The signed forms go in one envelope, and the questionnaires and note
   sheets in another.

## Your turn

Before your slot in week 12. The week 12 sheet has the steps.

1. **Work out the results** with the script you wrote in week 10, and fill the gaps in your report.
2. **Sort what people said and did**, from the interviews and the note sheets, into themes: step 2 of the week 12 sheet says how.
3. **Complete the traceability table**, and make your slides.

## Before you leave

- Both logs, the results sheet and the interview sheet are in the university storage, and joined on one machine.
- Rows and codes are the same number, and so are the forms, apart from anybody removed at their request. You have written the
  numbers down.
- You have written down how many people you asked, and why the others did not take part.
- One named person has the signed forms, and nobody has a list of names and codes.
- No recording is left on anybody's phone or laptop.
- Nothing about anybody who only looked is in your sheet.
- Everybody knows the time of your slot in week 12.

Due before the next session (from the assignment brief): before your slot in week 12, the results of the public showcase worked out, the traceability table completed, and your slides.
