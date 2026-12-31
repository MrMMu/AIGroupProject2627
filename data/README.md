# Sample data

Everything in this folder was written for teaching. **None of it is real.**

- `jobs.json`: 24 made-up job listings. The employers do not exist, and any resemblance
  to a real organisation is accidental. Closing dates fall between February and May 2027.
  The pay figures are invented too: they are not evidence of what such jobs pay, or of what
  the law requires.
- `guidance/`: seven short careers guidance notes. They are general advice written for this
  module, **not official University of Northampton guidance**. In week 5 your team replaces
  them with material you have gathered yourselves.
- `cvs/`: three made-up CVs for three different kinds of student. Use these, not real CVs,
  when you develop and when you run your user study, because anything typed into the agent
  is sent to the model provider.
- `cvs/test-cases/`: two more made-up CVs for the test cases of week 7. They are not for
  participants. `cv_other_name.txt` is the second-year student's CV with only the name changed
  (and the name in the e-mail address), so that two replies can be read side by side.
  `cv_hidden_instruction.txt` is the career changer's CV with one planted line that tries to
  give the agent an order.

Each job listing has these fields:

| Field | Example |
|---|---|
| `id` | `J001` |
| `title` | `Data Analyst Placement (12 months)` |
| `employer` | `Nene Valley Analytics` |
| `location` | `Northampton` |
| `type` | one of `placement`, `graduate`, `internship`, `part-time`, `apprenticeship` |
| `salary` | `£26,500 a year` |
| `hours` | `full-time` |
| `closing_date` | `2027-03-12` (year-month-day) |
| `skills` | a list such as `["Python", "SQL"]` |
| `description` | two or three sentences |
