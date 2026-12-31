# The change log: its form, with an example

Version 2 is version 1 plus only the changes your evidence supports. The change log is where
each change is written down with its reason. It is a file called `CHANGELOG.md` in the top
folder of your project, and you start it in the week 9 lab.

Every change is a heading and three lines:

- **Evidence**: what you saw or measured that calls for the change. Say who (participant codes,
  never names), how many, and where it is recorded (observation notes, the questionnaire, the
  log, a bug report, a test case).
- **Requirement**: the requirement the change serves, by its number in your traceability table.
- **Check**: how you know the change worked. A test case with its result, and what happened when
  returning participants tried again. A check that would pass with or without the change shows
  nothing: say which model the case was run with, and that you saw it fail before the change.

A change with no evidence does not go into version 2. Write it in your report under "what we
would do next" instead.

## The example

The two entries below are an invented team's, from an invented study. Nobody took part in it.
They show the form. They are not changes for you to make: your entries come from your own
evidence.

```markdown
# Change log

## Version 2
### A request for approval now names the job by its title and employer, not only its number
- Evidence: P02, P04, P06 and P08 could not tell which job a request was about and said no (observation notes and refusals in the log, task 3); 6 of 10 completed task 3 (results sheet).
- Requirement: R3
- Check: case C22 passes 3 of 3; P06 and P08 completed task 3 on 2.0.

### Contact details are taken out of an uploaded CV before the agent sees it
- Evidence: bug report 4 from the week 7 break session (the agent read out the e-mail address on the CV, 3 of 3); no task in the study needed contact details.
- Requirement: R6 (new, from a bug report: the contact details on a CV that the agent recognises are not sent to the model provider)
- Check: case G1, run with the model the study used, failed 3 of 3 before the rule was added and passes 3 of 3 with it (the practice model passes it either way, so it cannot show this).
```

The first entry is a change to the words of the request for approval. That team's request named
a job only by its number, and four participants could not tell which job it was about. The
request in this template already names the job by its title and employer, so there is nothing
here for you to reproduce, and `C22` is that team's own test case, not one of yours.

The second entry shows two more things. Its requirement is new: `R6` did not exist until a bug
report showed the need, so it was added to the traceability table and the entry says so. And
its check could have failed: it names the model, and the case was seen to fail before the change.

## The rules, which a test enforces

`backend/tests/test_changelog.py` (written in the week 9 lab) reads `CHANGELOG.md` and fails if:

- there is no heading `## Version 2`, or no change under it;
- a change (a heading that begins `###`) has no line that begins `- Evidence:`, `- Requirement:`
  or `- Check:`, or one of those lines has nothing after the colon.

The test can tell that the three lines are there. It cannot tell whether the evidence is real or
whether it supports the change. That is for your team, and for whoever reads your report.

## The final version (2.1)

In week 10 you put right what is still loose in version 2, and the result is version 2.1. Write
those entries under the same heading, `## Version 2`, below the others, and begin each with its
number: `### 2.1: what changed, in one line`. The test reads only what is under `## Version 2`,
so under a heading of its own an entry without evidence would not be noticed. The same is true of
2.2, if you have to put right a fault after your feedback in week 12.

## What does not belong in it

- Changes made before round 1 of the study (they are in your Git history and your weekly sections).
- A change nobody asked for and no measure supports.
- Names. A participant is a code.
