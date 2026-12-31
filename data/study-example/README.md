# The example study (invented)

Three invented sheets for a study of a career agent. **Nobody took part:** the figures were
made up to teach the sums.

- `results.csv` is round 1: ten participants, P01 to P10, three tasks each, on the version study-1.
  It has ten people so that there is something to count. Your own round 1 has at least five.
- `public.csv` is round 2, at the public showcase: twelve visitors, A01 to A06 on laptop A and B01
  to B06 on laptop B, on version 2.1. Each did one task, the third one below. 15 people were asked:
  12 took part, 2 said no, and 1 was under 18.
- `interviews.csv` is what the same twelve visitors said in the short interview, in their own words. Nobody
  said these things either: they were written to go with the figures. An empty cell means that there was no
  time to ask. It does not mean "no".

The three tasks:
1. Find a placement that fits your CV.
2. Find out what the guidance says about a gap in a CV.
3. Put one job on your shortlist and take another one off.

Columns of `results.csv`: user_group (yes or no: is the person from the team's user group), taskN (done, partly or no),
taskN_seconds (time taken, only where the task was done), easeN (the single ease question after each
task, 1 very difficult to 7 very easy), sus1 to sus10 (the System Usability Scale, 1 strongly disagree
to 5 strongly agree).

Columns of `public.csv`: the same, for one task: user_group, task (done, partly or no), seconds
(only where the task was done), ease, sus1 to sus10.

Columns of `interviews.csv`: code, hardest ("What was the hardest part?"), change_first ("What would you change first?"),
would_use ("Would you use it? Why, or why not?", asked only if there was time).

**One thing to spot.** One answer in `interviews.csv` would show who the person is, although there is no name in it.
That is on purpose. Find it before you read on, and decide what you would leave out before it goes into a report.

The answer: B06's last one. A country, a course and a job together fit one person. "Yes. [...] I would use it on my break."
keeps the point and gives nobody away. Show with [...] that you left something out, and add no words of your own.

## Using it

From the top folder of the project, this prints the results table for round 1:

```
python scripts/study_summary.py --results data/study-example/results.csv
```

`notebooks/09_study_results.ipynb` works through the same sums by hand.

And this puts the two rounds side by side, once you have written the script in the week 10 lab:

```
python scripts/compare_rounds.py --before data/study-example/results.csv --task 3 --after data/study-example/public.csv
```

`notebooks/10_two_rounds.ipynb` works through those sums, sorts the interview answers into themes, and says what you may
write about both.

For your own study, do not edit these files. For round 1, copy `study/results-template.csv` to
`study/results.csv`. For the public showcase, copy `study/public-template.csv` to
`study/public.csv`, and `study/interview-template.csv` to `study/interviews.csv`. Fill in one row for each person, and run the scripts on those.
