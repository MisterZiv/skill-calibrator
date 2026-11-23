# Examples

Everything in this folder is invented. Noor, her bakery, her skills, her notes and her session
do not exist. They were written to give the skill something realistic to work on.

- `sample-setup/dot-claude/` stands in for a person's `~/.claude` folder: three personal
  skills, one skill installed by a plugin, eighteen memory notes, a `CLAUDE.md`, and one short
  session transcript with two corrections that were never written down as notes.
- `sample-pass/` is a real pass on that setup. A fresh Claude session was given only the skill
  and the request "Run a skill improver pass", and produced `passes/2026-11-23/`: the proposals,
  the drafted new skill, the transcript extract it quoted from, and the review page. The marks
  in `marks.json` were made by tapping that page in a browser: five yes, one no with a note,
  one left unanswered. `result/` holds the report and the three skills as they were afterwards.

Two things were changed to put the run in this repository, and nothing else: the file paths in
`proposals.json` were rewritten to point at `sample-setup` here, and the page and the report
were rebuilt from those same proposals and marks with the scripts in this repository. The tests
check that rebuilding them again gives the same files.

To see the review page, open `sample-pass/passes/2026-11-23/page.html` in a browser.

To run a pass on the sample yourself, copy `sample-setup/dot-claude` somewhere and ask Claude to
run a skill improver pass with `--claude-dir` pointing at the copy and `--since 2026-10-01`.
