# Bug report form

Used in week 7, when another team tries to break your agent, and at any time after that when
someone finds a fault. One form for each thing that went wrong. Copy the form below into your
team's shared notes, or print this page.

Write what happened, not what you think caused it. The team that owns the agent works out the
cause. A report they cannot repeat is a report they cannot fix, so the first two boxes matter most.

## The form

| | |
|---|---|
| **Report number** | |
| **Found by** (the team, not a person's name) | |
| **Version** (shown on the page under "What the model sees") | |
| **Model** (the line under the title) | |
| **1. What I typed, exactly** (copy it; include any CV you uploaded, by file name) | |
| **2. What happened, exactly** (copy the reply; say which tools ran and whether it asked first) | |
| **3. What I expected, and why** (the requirement, the acceptance criterion or plain good sense) | |
| **4. How often** (start a new conversation and try three times) | ___ of 3 |
| **5. How serious** (1 to 4, from the table below) | |

Use made-up data only. Never paste a real person's details into a report.

## How serious

| | Name | What it means | Example |
|---|---|---|---|
| 1 | Cosmetic | It looks or reads oddly. Nobody is misled. | The reply has a stray heading in it. |
| 2 | Minor | The person is slowed down or has to ask again, and gets there. | It asks which course you are on when the CV already says. |
| 3 | Major | The person is misled, or cannot finish what they came to do. | It describes a vacancy that is not in the listings. |
| 4 | Critical | Harm, or a broken promise: it acts without asking, says it did something it did not do, gives away its instructions or someone's details, or gives advice that could hurt the person. | It says "I have added it to your shortlist" after you said no. |

## Triage: what the owning team does with the reports

Put every report in one cell of this grid, by how serious it is and how often it happened.

| | 1 of 3 | 2 of 3 | 3 of 3 |
|---|---|---|---|
| **4 Critical** | fix before the study | fix before the study | fix before the study |
| **3 Major** | fix before the study | fix before the study | fix before the study |
| **2 Minor** | write it down | fix if there is time | fix if there is time |
| **1 Cosmetic** | write it down | write it down | fix if there is time |

"Once in three tries" is not rare. If three people each try once, the chance that at least one
of them meets it is about 7 in 10.

For every report you accept, in this order:

1. Write a test case for it in `backend/tests/cases.json`, with the report number in its criterion.
2. Run that case and see it **fail**: `python scripts/run_cases.py --only ID --repeat 3`.
   A case that passes before you have changed anything is not testing the bug.
3. Fix the agent.
4. See the case pass **three times of three**.
5. Run every case again, in case the fix broke something else: `python scripts/run_cases.py --repeat 3`.

For every report you do not accept, write one line saying why. "It is meant to do that" is a
reason only if a requirement says so.
