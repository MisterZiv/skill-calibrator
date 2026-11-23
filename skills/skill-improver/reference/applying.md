# Applying the marks

```
python3 scripts/apply.py <pass folder>
```

It needs `proposals.json` and `marks.json` in the pass folder and refuses to run without the
person's own marks for this pass. Do not write `marks.json` from memory of what they said in
chat; it is the page's output, or the text they pasted from Copy my choices.

## What it does

For each proposal marked **yes**:

- *Edit*: copies the original skill file into `<pass folder>/backup/`, makes the change, then
  reads the file back from disk and compares it with the backup. The report shows the exact
  lines added and removed, and states whether the file is the reviewed change and nothing else.
- *New skill*: copies the draft's folder into the skills folder and confirms the installed file
  is identical to the draft. It never writes over an existing skill.

For each **no**: adds the proposal to `<state>/declined.json`, with their note, so later passes
do not offer it again.

**Unanswered** items are left alone. If they ticked **None of these work**, nothing changes.

Stop the review server, if you started one, before you apply, so a late tap cannot change the
marks under you.

An edit is skipped, not forced, when the skill file no longer contains the "now" text they
reviewed (someone changed the skill in between). The report says which and why.

It writes `report.md` (the summary and the differences) and `applied.json` (the record undo
uses) into the pass folder, and will not apply the same pass twice.

## What you tell them

Read `report.md` and report in plain words, in this order:

1. what changed, per skill, in a sentence each
2. what was installed
3. what they declined, and that it will not come back unless they raise it
4. what was not applied and why
5. anything their notes left open (a conflict they did not settle, a proposal to redraft)

State it as fact once it is verified. Do not soften a clean result, and do not round a failure
up to success. If the report carries a warning that a file does not match, say so first.

## Afterwards

- The notes behind an applied edit stay where they are; the skill now names them as its detail.
  Do not delete or rewrite the person's notes as part of this pass.
- If a declined proposal contradicts a skill that is still wrong, the skill stays wrong. That
  was their call. You may say once, in the report, what the consequence is. The same goes when
  applying some items and not others leaves two skills disagreeing: say it once.
- A no with a note like "not yet" is still a no. It is recorded, and it comes back only when
  they raise it. Do not turn it into a reminder.
- An item they left unanswered is not a no. Mention it once in the report as left alone. It may
  be shown again in a later pass if it still applies.
- If they ask for another pass straight away, nothing new has come in. Say so; do not pad one.
- Suggest when a next pass would be worth it (when a month of new corrections has built up).
  Do not schedule anything yourself.

## Undo

```
python3 scripts/apply.py <pass folder> --undo
```

Puts every edited file back from its backup and removes the skills this pass installed. A file
that was changed again after the pass is left alone and reported, so undo never destroys newer
work. The declined ledger is not touched.
