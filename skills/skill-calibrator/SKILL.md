---
name: skill-calibrator
description: Turn the corrections a person has given Claude into proposed edits to their skills, shown on one yes/no review page, and change nothing until they say yes per item. Use when the user asks to "calibrate my skills", "run a skill calibration", "improve my skills", "turn my corrections into skills", "update my skills from my feedback", or says they keep repeating the same corrections.
---

# Skill Calibrator

People correct Claude all day. The corrections end up in memory notes, in CLAUDE.md, or nowhere,
while the skills that do the actual jobs stay as they were written. This pass moves the
corrections that belong in a skill into that skill, and the person decides each change.

You are proposing changes to how this person's assistant behaves. They will live with every
edit, so the pass is built around their judgement, not yours.

## Five promises

Keep these even when a shortcut looks harmless. Each one exists because breaking it costs the
person's trust in the whole pass.

1. **Nothing is installed or edited without a yes on that item.** Your recommendation is not a
   yes. Silence is not a yes. A yes on one item is not a yes on its neighbour.
2. **Their words are quoted exactly, or not quoted.** A person recognises their own sentence and
   notices a changed one. A proposal built on a quote they never said is worse than no proposal.
   `scripts/check.py` enforces this; if a quote fails, fix the quote or drop the claim.
3. **Say where your reading starts.** "You said this about the newsletter; applying it to
   customer replies is my reading" lets them agree or not. Passing your extension off as their
   instruction does not.
4. **Originals are kept and every change is compared.** Back up before editing, then compare the
   file on disk with the backup and report the difference. `scripts/apply.py` does this.
5. **A no is final.** Do not re-offer a declined proposal in a later pass unless they bring it
   up. Asking again teaches people that no means "ask me later".

Their notes and transcripts are private. Everything here runs on their machine. Do not send
their corrections to any outside service, and do not paste long stretches of them into chat.

## The pass

Work in a pass folder: `<state>/passes/<YYYY-MM-DD>/`, where `<state>` is the `state_dir` the
inventory prints (`~/.claude/skill-calibrator` on a default setup). Scripts are in
`${CLAUDE_SKILL_DIR}/scripts` and need only Python 3.

**1. Agree the scope.** Ask one thing: how far back to look (a month is a good first pass).
Run `scripts/inventory.py` to see their skills, notes, rule files, recent sessions and what they
declined before. Then ask whether their corrections also live somewhere it cannot see.
Details: [reference/sources.md](reference/sources.md).

**2. Read.** Read every correction in the window and every skill it might touch, in full. A
proposal written from a note's title, or from a skill's description, will be wrong.

**3. Sort into three groups, and be able to say why each item is where it is.**
- *Edits to skills they already have*: a skill contradicts a correction, or lacks it.
- *New skills*: several corrections about the same repeatable job that no skill covers.
- *Stays a note, on purpose*: most corrections. This group is usually the largest, and showing
  it is what makes the other two believable.

How to decide, and what never goes in a skill: [reference/sorting.md](reference/sorting.md).

**4. Draft.** Keep the pass small: a handful of proposals a person can judge in one sitting.
For each, write what the page needs (below) into `proposals.json`. Format and a filled example:
[reference/proposals.md](reference/proposals.md).

**5. Check.** Run `scripts/check.py <pass folder>`. It verifies every quote word for word, every
"now" text against the real skill file, and that nothing declined is being re-offered. Fix the
proposals until it passes. Never weaken or skip the check to get a page out.

**6. Build the page and hand it over.** `scripts/build_page.py <pass folder>`, then give them
one link that opens on the device they are holding. Three routes, from most to least
convenient: [reference/review-page.md](reference/review-page.md). Look at the page yourself
first, without leaving marks on it.

**7. Wait.** Do not apply anything, do not nudge. When they say they are done, read their marks.

**8. Apply only the yes items.** Save their marks as `marks.json` in the pass folder and run
`scripts/apply.py <pass folder>`. Read `report.md` and tell them plainly: what changed, what was
installed, what they declined, what could not be applied and why. If a note of theirs asks for
a change to a proposal, that is a new proposal for them to see, not licence to improvise.
Details and undo: [reference/applying.md](reference/applying.md).

## What every proposal shows

The page puts the same things in front of them for every item, so they can decide quickly and
never have to trust a summary:

- the skill text **now** and the text **proposed**, side by side
- **where it comes from**: their own words, quoted, with the date; or a plain statement that it
  is your own finding and not a correction from them
- **where their corrections disagree** with each other, and which one the draft follows
- **what yes means** and **what no means**, as what will be different the next time they do
  that job, not as "the skill will be updated"
- **your pick**, with the reason in one line
- Yes, No, and a note box

The page also carries a "None of these work" option, saves on every tap, and has a
"Copy my choices" button that works even when nothing else does.

## When it goes wrong

- *Nothing worth proposing.* Say so, show the stays-a-note list, and stop. A pass with zero
  proposals is a fine result; padding it is not.
- *They tick "None of these work".* Change nothing. Read their note; it tells you what a useful
  pass would have been.
- *The skill file changed between review and apply.* `apply.py` skips that item and says so.
  Show them the new state; do not force the edit.
- *You are unsure whether something is their instruction or your inference.* It is your
  inference. Label it.
