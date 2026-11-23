# Sorting corrections

Every correction in the window ends up in exactly one of three groups. The person sees all
three, with the reason for each.

## Edit to a skill they already have

The correction is about a job an existing skill does, and the skill either says the opposite or
says nothing. Read the whole skill first: the rule may already be there in other words.

- Prefer the smallest edit that makes the skill true. Replace the wrong line; do not rewrite the
  section around it.
- Several corrections to one skill can be one proposal or several. Split them when the person
  might reasonably say yes to one and no to the other.
- Your own findings count (a script the skill points to stopped working, a tool changed its
  menu). Mark them `origin: assistant` so the page says it is not a correction from them.
- If they approved or reviewed the skill recently, leave it alone and say so in the kept list.

## New skill

Several corrections describe the same repeatable job, and no skill covers it. One correction is
not a skill. Two is rarely one. Look for a job they do again and again, where the corrections
together already read like a method.

Write the draft the way a good skill is written:

- A description that says what the job is and the words this person uses when they ask for it.
- Principles with the reason for each, in the order the job is done. A rule with its why can be
  applied to a case nobody listed; a bare rule cannot.
- Each rule names the note it comes from, so it can be traced and the note stays the detail.
- Short. If it is heading past a page or two, the detail belongs in supporting files.
- Their words quoted only where the exact wording is the point.

## Stays a note, on purpose

Usually the largest group. A correction stays a note when a skill is the wrong home for it:

- **It applies to every reply**, not to one job: tone, length, format, when to stop and ask.
  A skill loads only for its job; this has to hold always. It belongs in memory or CLAUDE.md.
- **It is about one project, client or deadline.** It belongs with that project.
- **It limits what Claude may do anywhere**: spending, deleting, sending, permissions. These
  must hold everywhere, and should not depend on whether a skill happened to load. A rule that
  only ever comes up inside one job (how to answer an allergy question in a customer reply)
  belongs in that job's skill, even though it is about safety. If you cannot tell which kind it
  is, keep it a note and say on the page that you were unsure.
- **It concerns a plugin's skill.** It cannot be edited safely.
- **It is a one-off fact** or has already expired.
- **It stands alone.** One correction about a job with no skill: keep the note, and mention the
  job as a candidate for a later pass if more arrive.

Count plainly. One correction is one thing the person said that changes how Claude should
work: one note, one rule-file line you relied on, or one message from a session. Your own
findings are not their corrections; count them apart.

Write the kept list as groups with a reason and a count, in plain words: "How I talk to you:
these apply to every reply, so a skill is the wrong place." Name what you suggest for a later
pass and say that it is not started.

## When corrections disagree

They will. People change their minds, and say different things about different cases.

- Put both corrections on the card, quoted, with their dates.
- Say which one the draft follows and why. Later usually wins over earlier; specific wins over
  general; but check whether the two were about different situations, in which case the skill
  should say when each applies.
- If you cannot tell, say it is not settled and ask them to settle it in the note box. Do not
  pick silently, and do not hide the older correction.
- The same goes for one correction that can be read two ways. Say which reading the draft
  takes, next to the quote, and ask them to correct you in the note box.

## How much to propose

A pass someone can judge in one sitting: about four to eight proposals. If you have more, keep
the ones with the most corrections behind them and list the rest as candidates for next time.
Small passes get read. Large ones get a blanket yes, which is no review at all.
