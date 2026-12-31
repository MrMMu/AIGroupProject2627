# Git for your team: the short version

Git keeps the history of your project. GitHub keeps a copy online that the whole team shares.
You need about eight commands, and five more for branches and tags from week 7.

## Once per team

One person:

1. Open the starter repository's page, https://github.com/MrMMu/AIGroupProject2627.
   Choose **Use this template**, then **Create a new repository**. Make it **Private**.
2. In the new repository, go to **Settings**, then **Collaborators**, and invite the rest of
   the team and your tutor.

## Once per person

Accept the invitation, then get your own copy:

```
git clone https://github.com/YOUR-TEAM/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
```

The first time you use Git on a machine, tell it who you are:

```
git config --global user.name "Your Name"
git config --global user.email "your.university.email@example.ac.uk"
git config --global pull.rebase false
```

The third line tells Git how to combine your work with a teammate's when you have both
committed. Without it, `git pull` stops with "Need to specify how to reconcile divergent
branches".

When Git combines two people's work it sometimes opens a text editor with a message already
written, such as "Merge branch 'main'". The message is fine: save and close the editor. If the
editor is unfamiliar and shows `~` down the left side, it is Vim: type `:wq` and press Enter.

## Every time you sit down

```
git pull
```

This fetches what your teammates have done. Do it **before** you start, not after.

## Every time something works

```
git status                         # what have I changed?
git add .                          # include all of it
git commit -m "Add job search tool with type filter"
git push                           # send it to GitHub
```

Write commit messages that say what changed, in a few words. "Fix" and "update" tell your
teammates, and your markers, nothing.

Commit small and often. A commit after each lab step that works is about right.

## When two people changed the same thing

If `git push` is refused because a teammate pushed first, run `git pull` and then push again.
Usually Git combines the two sets of changes by itself. If you both changed the same lines, it
says there is a conflict. Do not panic, and do not delete the folder.

1. Run `git pull` (if you have changes you have not committed, commit them first). Git marks
   the clashing places in the file like this:

   ```
   <<<<<<< HEAD
   your version of the lines
   =======
   your teammate's version of the lines
   >>>>>>> a long code that identifies your teammate's commit
   ```

2. Open the file. Decide what the lines should be, edit them, and delete the three marker lines.
   Talk to your teammate if you are not sure.
3. Then:

   ```
   git add .
   git commit -m "Merge teammate's changes to the job search tool"
   git push
   ```

Conflicts are rarer when you pull before you start, commit often, and agree who is working on
which file.

## Getting each week's new lab sheet

Your team's repository is a copy of the starter, made once. New lab sheets and notebooks are
added to the starter during term, and they do not reach your copy by themselves.

Once per person, tell Git where the starter is:

```
git remote add starter https://github.com/MrMMu/AIGroupProject2627.git
```

Then one person per team, each week:

```
git fetch starter
git checkout starter/main -- labs
git commit -m "Add this week's lab sheet"
git push
```

This copies the starter's `labs` folder over yours and touches nothing else. Everyone else then
runs `git pull`.

If a sheet names a notebook you do not have, fetch the whole `notebooks` folder the same way
before you commit: `git checkout starter/main -- notebooks`. The folder holds the notebooks and
the helper file they import, so fetching one notebook by itself may not be enough.

## Branches and tags (weeks 7 to 12)

A **tag** is a name for one commit, so that you can find it again: the version your study used,
the version you hand in. A **branch** is a second line of work beside `main`, so that new work
does not change what your participants meet.

```
git tag study-1                    # give the commit I am on a name
git push origin study-1            # git push does not send tags: send each one by name
git describe --tags                # which tag am I on?
```

`git describe --tags` prints `study-1` when you are exactly on the tag. `study-1-3-g1a2b3c4`
means three commits after it: that is not the tagged version any more.

**Never move a tag.** If the tagged version has to change, give the new one a new name
(`study-2`) and tag that.

To make a laptop hold exactly the tagged version, for a day when other people use your agent:

```
git fetch --tags                   # get the names your teammates have pushed
git switch --detach v2.1           # the files are now as they were at the tag
git switch main                    # afterwards: back to main, before you change anything
```

Git calls the second state a "detached HEAD": you are looking at a tagged version and are on no
branch. Do not commit there. Go back to `main` first.

```
git switch -c after-study          # make a branch and move to it
git push -u origin after-study     # the first push of a new branch says where it goes
git switch main                    # back to main: the files in the folder change with you
git switch after-study             # and to the branch again
```

A teammate gets onto your branch with `git pull`, then `git switch after-study`.

Commit before you switch. Changes you have not committed either travel with you to the other
branch or stop the switch, and neither is what you want. After you switch, stop the back end
and start it again, then reload the page: both read their files when they start.

When the work on the branch is ready to join `main`:

```
git switch main
git pull
git merge after-study              # bring the branch's work into main
git push
```

A merge can report a conflict, exactly as `git pull` can: see "When two people changed the same
thing" above. The branch is still there afterwards, and nothing on it is lost.

## Things that must never be committed

- **`.env`**, because it holds your key. The `.gitignore` file already leaves it out. If
  `git status` ever lists `.env`, stop and ask. Never type the key into `.env.example`: that
  file is uploaded.
- Real CVs or anything else that identifies a real person.
- The `logs` folder, which holds what study participants typed.
- Any other study data: results sheets, interview answers, observation notes, consent forms, the list
  of codes, copies of the log from other machines. Keep them in `logs/` and `study/`, which `.gitignore` leaves out, or
  outside the project. Never in the top folder.
- **Recordings of people.** Never save one in the project folder. As a net, `.gitignore` leaves out a folder called
  `recordings` and the usual kinds of sound and video file, except in `frontend/public` and `frontend/src`, where your
  page's own clips belong. So never put a recording of a person there. If your agent needs a clip somewhere else, name
  it: `git add -f` and the file.

Read `git status` before every `git add .`. A file listed there that you did not expect is
about to be uploaded.

If a key does reach GitHub, delete the key on the provider's website straight away and make a new
one (`docs/SETUP.md`, "Your model key"). Deleting the file afterwards is not enough: the key stays in the history.

## Useful extras

```
git log --oneline          # the history, one line per commit
git diff                   # exactly what I have changed since the last commit
git restore FILE           # throw away my changes to FILE (cannot be undone)
```

## Your contribution

The history shows who committed what, and it is part of the evidence for the project
management mark. Commit your own work from your own account. If you worked as a pair, say so in
the commit message.
