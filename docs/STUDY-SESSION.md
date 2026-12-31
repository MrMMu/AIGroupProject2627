# Running a study session: the facilitator's script and the note taker's sheet

Your study has two rounds, and this document has the words for both.

- **Round 1 (week 8):** at least 5 participants from outside your team, at least 3 of them from your
  user group. Three tasks, about 30 minutes for each person, on the version `study-1`. That is
  everything from here to "Twelve minutes with a visitor".
- **Round 2 (week 11), at the public showcase:** at least 10 visitors, one task, about 12 minutes
  each, on the version `2.1`. That is the section "Twelve minutes with a visitor".

The words about privacy and permission, and the forms to adapt, are in
[PRIVACY-AND-CONSENT.md](PRIVACY-AND-CONSENT.md). Read that first.

This is a starting point. Adapt it to your own tasks and your own user group, rehearse it on
another team in week 7, try it on your two pilot users, and then keep it the same for every
participant in round 1. Members of the other teams on this module are not counted in either round.

**Who takes part.** You ask whoever you can reach and who is willing. This is called **convenience
sampling**. It is quick, and it is good enough for this project. It also means that the people you
tested with are not a picture of all students. So your report says who they were, and claims nothing
about everybody.

**You gather two kinds of data.**

| Kind | Where it comes from | What it tells you |
|---|---|---|
| **Quantitative:** things you can count | the agent's log, which it writes by itself (time, steps, tools used, approvals, tokens), and the questionnaire | what happened, and how often |
| **Qualitative:** words and actions | the note taker's sheet, and the interview at the end | why it happened |

Three roles. With fewer than three people, one person takes two, and never the first two together.

| Role | Does | Does not |
|---|---|---|
| **Facilitator** | reads the script, gives the tasks, keeps the participant talking | help, explain the screen, defend the design |
| **Note taker** | writes what the participant does and says, and the time | speak, unless asked |
| **The one who looks after the machine** | sets up before, exports the log after | touch anything during a task |

## Before the participant arrives (the one who looks after the machine)

- [ ] `git status` says there is nothing to commit, and the page shows the frozen version:
      **Version: study-1** under "What the model sees". If you have just restarted the back
      end, reload the page first: it reads the version when it loads.
- [ ] The model named under the title is the one you chose in week 6.
- [ ] The `notes` folder is empty (`python scripts/demo_check.py --offline --reset` moves old notes aside).
- [ ] **New conversation** has been selected. The participant's code (P01, P02 ...) is written on a card beside the
      laptop. It is **not typed yet**: that waits until they have signed.
- [ ] A made-up CV from `data/cvs` is ready for them to upload. No real CV is used.
- [ ] The consent form (checked against the six points, and read by another team), the task cards, the questionnaire and the note sheet are on the table.
- [ ] Phones are silent. A clock that shows seconds is where the note taker can see it.

## The script (the facilitator reads this, in these words)

**Welcome.** "Thank you for coming. My name is ___ and this is ___, who will be taking notes.
This will take about ___ minutes. Before we start: are you 18 or over?" (If no: "Thank you for telling us.
We can only ask people of 18 or over to take part." Stop there.)

**What it is.** "We are students on a group project. We have built a careers assistant for
[your user group], and we would like to see what it is like to use. We are testing the
assistant, not you. There are no wrong answers. If something is hard to do, that is a fault in
what we built, and it is exactly what we need to find out."

**Privacy.** "The software records what you type and do, and we take notes. We keep both under a code,
not your name. We may quote what you say, without your name. What you type is also sent to the company that runs the language model. So please use
this made-up CV, not your own, and do not type anything personal."

**Consent.** "Here is the consent form. It says the same, and how to have your data removed later. Please
read it, and ask me anything. You can stop at any time without giving a reason, and you can skip any task or
question." (Wait. Do not start until it is signed.)

**Only if you record.** "May we also record [the sound / the screen]? You can say no and still take part."
(It has a form of its own. Do not press record before it is signed.)

**Think aloud.** "While you work, please say what you are thinking: what you are looking for,
what you expect to happen, anything that surprises you. I will remind you if you go quiet. I
cannot help you with the tasks, because we need to see what happens when we are not there."

**The tasks.** Now type the code in the box, before anything is sent or uploaded: the box is locked once a
conversation has begun. Hand over one task card at a time. Read it aloud once. Say "Tell me when you
have finished, or when you would give up." Start the clock when they first touch the keyboard.

- Task 1: ___
- Task 2: ___
- Task 3: ___

After each task: "How easy or difficult was that, from 1, very difficult, to 7, very easy?"

**If they go quiet:** "What are you thinking now?"
**If they ask you what to do:** "What would you do if I were not here?"
**If they are stuck for more than ___ minutes:** "Thank you, let us go on to the next one."
**If they become upset, or tell you about a serious problem:** "Let us stop there. Thank you for
your help. Student support can help with this, and here is how to reach them." End the session,
and tell your tutor the same day.

**The questionnaire.** "Last, ten short statements about the assistant as a whole." (The System
Usability Scale from week 6. They fill it in themselves; do not read over their shoulder.)

**The interview.** Ask, then wait. Write their own words. "What was the hardest part?" "What would you
change first?" "Is there anything you expected it to do that it did not?" "Would you use it? Why, or why not?"
Ask everybody the same questions, in the same order.

**Thanks.** "Thank you. That was very useful. Would you be willing to try it once more in a few
weeks, after we have improved it?" (Write down yes or no: week 9 needs two or three people who return.)

## What the facilitator must not do

| Slip | What it sounds like | Say this |
|---|---|---|
| Helping | "Try the button on the left." | "What would you do if I were not here?" |
| Leading | "Did you find the approval box clear?" | "Tell me about that box." |
| Defending the design | "It does that because ..." | "Thank you, that is useful." |
| Explaining the screen | "That list shows what the agent is doing." | Nothing. Let them work it out, or not. |
| Filling a silence | Talking while they think. | Count to ten. Then: "What are you thinking now?" |
| Promising a fix | "We will change that." | "Thank you, we have written that down." |

## The note taker's sheet (one for each participant)

Participant code: ____ From our user group: yes / no Date: ____ Version: ____

| Time | Task | What they did | What they said (their words) | Where they stopped, and what they expected |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

Write what happened, not what you think it means. "Pressed Send twice, then looked at the
activity list" is an observation. "Was confused by the layout" is your interpretation: it can
wait until the analysis in week 8. Mark with a star any moment when the participant was stopped,
was misled or was pleased: you will want to find those again.

From version 2 on, the agent may answer a message with its support message and not with
careers advice (the "needs a person" rule of week 8). The log then records that the rule acted,
and not what was typed. If that happens to an ordinary careers question, your sheet is the only
record of the question: write it down, word for word, with a star.

At the end of each task:

| Task | Finished? (done / partly / no) | Seconds (only if done) | Ease, 1 to 7 |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

**If you helped** with a task, mark it `partly`, leave the time empty, and write "with help" and what you said in
the notes. It is not `done`. The same holds for a visitor in week 11.

These go into your results sheet, one row for each participant (the blank form is
`study/results-template.csv`), with the ten questionnaire answers.

## After the participant has left (the one who looks after the machine)

- [ ] If you recorded: stop the recording. Name the file with the code, move it to the university storage
      named on your consent form today, and delete it from the phone.
- [ ] `python scripts/export_logs.py P03` (with this participant's code), then copy the `logs`
      folder to the university storage named on your consent form. It never goes on GitHub.
- [ ] Fill in this participant's row of the results sheet while the notes are fresh.
- [ ] Write down, in a separate list, any improvement you thought of. Do not make it: the version
      is frozen until the last participant has gone.
- [ ] Empty the `notes` folder and select **New conversation** before the next person sits down.

## Twelve minutes with a visitor (week 11)

At the public showcase, visitors who agree to take part are your participants, like the people in
round 1. They agree first. There is one task, the same for every visitor, and it is one that round 1 used. You ask whoever is
there and willing, so nobody can say in advance how many will be from your user group. Ask, and report the number.

**Two laptops, A and B.** Codes are A01, A02 and so on for laptop A, and B01, B02 and so on for
laptop B, so that two laptops never give two people the same code.

| | Laptop A | Laptop B |
|---|---|---|
| Team of four | one facilitator, one note taker | one facilitator, one note taker |
| Team of three | one facilitator, one note taker | one person who does both |

The facilitator says the words below and types the code. The note taker holds the clock, marks the
result and writes what happened. With one person at a laptop, say "I will write while you work."
Never leave a laptop alone with a conversation open.

| Minutes | What |
|---|---|
| 2 | welcome and age, privacy, the consent form, the slip, the question about your user group |
| 5 | the task, at most |
| 2 | the ease question and the ten statements |
| 2 | the short interview |
| 1 | thank them, get ready for the next person |

**Welcome.** "Hello. We are students, and we have built a careers assistant for [your user group]. Would
you like to help us test it? It takes about twelve minutes." (If no: "Thank you. You are welcome
to watch." Make one mark on your count of people asked, and write nothing else.)

**Age.** "Before we start: are you 18 or over?" (If no: "Thank you for telling us. We can only ask
people of 18 or over to take part. You are welcome to watch and to ask." They do not type.)

**Privacy and consent.** "We are testing the assistant, not you. The software records what you type and do, and
we take notes, under a code and not your name. We may quote what you say, without your name. What you type also goes to the company that runs the language
model, so please type nothing personal. You can say no, skip a question or stop at any time. This form says the
same. Is there anything you would like to ask?" (Wait. Do not start until it is signed. **Do not write the code
on the form.** Put the form in the box straight away, in no order.)

**The slip.** Give it as soon as they have signed, with their code on it: the one on the card. "This slip has your code on it.
If you want your answers removed, write to the address on it before the date. We have no list of names, so please keep
it." (Now somebody who stops early has it too.)

**Only if you record.** "May we also record [the sound / the screen]? You can say no and still take part." (It has a
form of its own.)

**User group.** "Are you a [user group]?" (Write yes or no. Both may take part.)

**The task.** Now that they have signed, type the code in the box. Hand over the card and read it aloud once. "Please use this
made-up CV, not your own. Say what you are thinking while you work, if you can. I cannot help you,
because we need to see what happens when we are not there. Tell me when you have finished, or when you
would give up." Start the clock when they first touch the keyboard.

**If they ask you what to do, go quiet, or become upset:** the words are the same as in round 1, above.

**After five minutes, if they have not finished:** "Thank you, let us stop there. That was useful."
Mark the task `partly` or `no`, and write no time.

**Ease.** "How easy or difficult was that, from 1, very difficult, to 7, very easy?"

**The questionnaire.** "Now ten short statements about the assistant." They fill it in by themselves. (Write their code on it.)

**The short interview.** The same two questions for everybody, in these words:

1. "What was the hardest part?"
2. "What would you change first?"
3. Only if there is time: "Would you use it? Why, or why not?"

Ask, then wait. Count to ten before you say anything else. Do not suggest an answer, and do not defend the design.
The note taker writes the person's own words, not a summary. If you did not reach the third question, leave its
place empty. That is not a "no".

**Thank you.** "Thank you. That is all. Please keep the slip."

**Before the next person:** select **New conversation**, see that the code box is empty, empty the `notes`
folder, and write the next code on the card. Do not type it until the next person has signed. Do not export anything now.

### The note sheet for a visitor

Code: ____ Time started: ____ From our user group: yes / no Form signed: yes / no Agreed to a recording: no / sound / screen / video

Already tried it as an onlooker: yes / no

| What they did | What they said (their words) | Where they stopped, and what they expected |
|---|---|---|
| | | |
| | | |

Result: done / partly / no. Seconds (only if done): ____ Ease, 1 to 7: ____

| The short interview | Their own words |
|---|---|
| What was the hardest part? | |
| What would you change first? | |
| Would you use it? Why, or why not? (only if there was time) | |

The first part goes into `study/public.csv` (the blank form is `study/public-template.csv`), one row for each
visitor, with the ten answers. The interview goes into `study/interviews.csv` (the blank form is
`study/interview-template.csv`), under the same code. Type both in a spreadsheet program and save them as CSV: it
takes care of the commas in what people said. If an answer would show who the person is, such as a job, a course and a
country together, leave out that detail when you type it, and put [...] in its place. Add no
words of your own.

No name goes on this sheet, and it is not kept with the signed forms.

### The form, the slip and the notice

All three are in [PRIVACY-AND-CONSENT.md](PRIVACY-AND-CONSENT.md), ready to adapt: the one-page form for the
showcase, the separate agreement to be recorded, the slip and the notice for the table. Your team checks its form against
the six points, and another team reads it in week 10. The responsibility is yours. Not sure about something? Ask your tutor
before the day.

There is **no list of names** at the showcase, because you do not need to reach anybody again. That is why the code
is on the slip and not on the form.

### People who only look

They are welcome, and they are not participants. Select **New conversation** and leave the code empty. What
they type is still recorded and sent to the company that runs the model, so keep the notice on the table.
Write down no name, no quotation and nothing that identifies anybody. Anything you noticed is "informal
feedback, not data".

**Somebody under 18 may watch and ask, and does not type:** what is typed is recorded and sent to a company.

Somebody who took part in round 1 or in the pilot may use the agent too, without a code: nobody is
counted twice in your study. A visitor may take part at more than one team's stand.

## If a participant asks you to remove what they told you

Your consent form gives a date up to which they can ask. If they do, remove it from every record
your team holds. For the log there is a script. Stop the back end first. Run it on every machine
that holds a log, and on every copy of the log, those in the university storage included (`--db`, then
the file):

```text
python scripts/remove_participant.py P03
python scripts/remove_participant.py P03 --remove
```

The codes of the public showcase, such as A04, work in the same way. There you have no list of names, so the visitor
gives you the code from their slip. Without the code, tell them kindly that nobody can tell which row is theirs.
If it happens on the day, make a stroke on your count of people, under "removed at their request". Their signed form is
still in the box, so there is now one form more than there are rows.

The first says what it would remove and changes nothing: check that every conversation it lists is
theirs. The second removes them for good, and lists what is left to do by hand: the copies,
exported files, the agent's saved notes, the sheets in `study`, their questionnaire and note sheet, any
recording, the list of codes if you keep one, and the message in which they asked, once you have answered it. Do not delete a whole copy of the log: it holds the other participants
too. What was typed has already gone to the company that runs the language model and cannot be called
back, so your consent form must say so.
