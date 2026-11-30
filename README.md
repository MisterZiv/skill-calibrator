# Skill Calibrator

A Claude Code skill that turns the corrections you have given Claude into proposed edits to your
skills. You review them on one page, on your phone if you like, and say yes or no to each.
Nothing is installed or edited until you say yes to that item.

![The review page on a phone: the list of proposals with Yes and No marked, then one proposal with the words it comes from and the skill text now and proposed](docs/review-page.png)

## Why I made this

I am not a developer. I work with Claude Code, and I correct it all the time: how a page I
review should work, what a picture should look like, what must never go in front of a client.

Claude saved those corrections as memory notes. After a few months I had more than two hundred
of them. My skills, the files that tell Claude how to do each job, had hardly changed since the
day I installed them. So the same mistakes kept coming back, and I kept writing the same
correction again in different words.

In November 2026 I read about Anthropic's article
[How Warp builds self-improving agents on Claude](https://claude.com/blog/how-warp-builds-self-improving-agents-on-claude).
Warp's idea is simple: keep what the agent knows in a skill file, collect human feedback where
people already give it, let a second agent propose one small edit to the skill on a schedule,
and have a person review every edit before it lands.

I asked Claude to run that on my own setup. It read a month of my corrections and came back
with a page of six proposals: three edits to skills I already had, and three new skills
gathered from corrections that were scattered across dozens of notes. For each one I could see
the text now and the text proposed, my own words quoted back to me with the date, the places
where I had contradicted myself, what yes would mean and what no would mean. I went through
them one by one. Five yes, one no. Claude applied the five, kept the originals, and showed me
the differences. It also told me which corrections it had left as notes on purpose, and why.
Most of my corrections were on that list, not among the proposals.

I liked it enough to want other people to have it. This repository is that experience,
packaged so you can run it on your own corrections.

## What a pass looks like

1. You say "calibrate my skills". Claude asks how far back to look.
2. It reads your corrections and your skills. Corrections can come from Claude Code's memory
   notes, your `CLAUDE.md` and rule files, your recent session transcripts, or any file you
   point it to.
3. It sorts every correction into one of three groups and tells you why:
   edits to skills you already have, new skills worth writing, and corrections that stay
   notes on purpose.
4. It checks its own work before you see it. Every quote of yours is compared word for word
   with the file it came from. Every "this is what the skill says now" is compared with the
   real skill file. A script does this, and the page is not built until it passes.
5. You get one link. Each proposal shows the skill text now and proposed, where it comes from,
   where your corrections disagree and which one the draft follows, what yes means, what no
   means, and Claude's pick. There is a Yes, a No and a note box on each, a "None of these work"
   option, and a "Copy my choices" button. Every tap saves.
6. Claude waits.
7. Only the items you marked yes are applied. The original of every edited skill is backed up
   first, the changed file is compared with it, and you get a plain report.
8. What you declined is recorded and is not offered again unless you bring it up.

## Five promises

These are written into the skill, and the scripts enforce the ones a script can enforce.

1. Nothing is installed or edited without your yes on that item.
2. Your words are quoted exactly, or not quoted.
3. Claude says where your words end and its own reading begins.
4. Originals are kept, every change is compared, and one command puts everything back.
5. A no is final.

## Install

It needs Claude Code and Python 3. There is nothing else to install.

As a plugin, inside Claude Code:

```
/plugin marketplace add MisterZiv/skill-calibrator
/plugin install skill-calibrator@skill-calibrator
```

Or copy the skill folder into your personal skills:

```
git clone https://github.com/MisterZiv/skill-calibrator
cp -R skill-calibrator/skills/skill-calibrator ~/.claude/skills/
```

Then, in any Claude Code session, say: **calibrate my skills**.

## Where your corrections have to be

A default Claude Code setup already has two of these.

| Source | Where | Notes |
| --- | --- | --- |
| Memory notes | `~/.claude/projects/<project>/memory/` | Auto memory is on by default. Best source: one note per correction. |
| Rule files | `CLAUDE.md`, `.claude/rules/`, `AGENTS.md` | Standing instructions. No dates, rarely your exact words. |
| Session transcripts | `~/.claude/projects/<project>/*.jsonl` | For corrections nobody wrote down. Claude Code deletes these after 30 days by default, and their format is internal and can change, so this source is best effort. |
| Anything else | A file or folder you name | Notes export, a lessons document. |

Skills installed by a plugin are never edited, because the plugin's next update would overwrite
the change. A correction about one of those stays a note, and the page says so.

## The review page, three ways

| Route | Opens on your phone | Where your marks go | What it needs |
| --- | --- | --- | --- |
| Private Claude artifact | Yes, wherever you are signed in to Claude | The artifact's own store | The Claude desktop app or claude.ai |
| Local review server | Yes, on the same Wi-Fi (`--lan`) | A file next to the page | Python 3 |
| Plain file | If you send the file to it | Your browser, then "Copy my choices" pasted to Claude | A browser |

The page loads nothing from the internet. With the second and third routes, nothing leaves your
computer.

## What was tested, and what was not

Tested, on 23 November 2026, on macOS with Python 3.14. The end-to-end pass was run before the
review page got its present design (30 November 2026) and before the project was renamed from
its working name. Each line below says what was repeated with the present page:

- **A clean end-to-end pass on the invented sample.** A fresh Claude session (Opus) was given
  only this skill and the request to run a pass. It read 18 notes, a `CLAUDE.md`
  and one session, proposed six edits and one new skill, and left ten corrections as notes with
  reasons. The page was marked in a browser at phone width: five yes, one no with a note, one
  left blank. It applied the five, recorded the no, left the blank one alone, and every changed
  file matched its reviewed change. Notes, the plugin's skill and the untouched skill were
  compared with the originals afterwards and were identical. That run is in `examples/`.
- **The local review server.** Page loads, every tap saved to `marks.json`, marks reload after
  a refresh, a request without the key is refused, and marks for another pass or an unknown
  proposal are refused. It was reached at the computer's network address from the same
  computer. With the present page: it loads from the server with saved marks and no script
  errors; taps on it were not repeated there.
- **The plain file route.** The page opens as a file, and when copying is blocked the choices
  appear in a text box. With the present page: yes, no, notes, "None of these work" and the
  list of kept notes were clicked through at phone width; the blocked copy was not repeated.
- **The Claude artifact route.** With the present page, on 30 November 2026: the sample page,
  published as a private artifact, was opened by its signed-in owner in a desktop browser when
  it already held marks. An answer was changed, a note typed and a second answer given; after a
  reload the marks were there, and the artifact's store held the same.
- **The scripts.** 17 automated tests cover: marks loaded on a return visit can still change, a changed quote is caught, a false "now" text is
  caught, an unsourced quoted phrase is caught, a plugin's skill is refused, no page is built
  while the check fails, nothing is applied without marks, only yes items are applied, a no is
  blocked from a later pass, undo restores the originals, and an edit is skipped when the skill
  changed after review.
- **Plugin packaging.** `claude plugin validate` passes with no warnings.
- **Installing from GitHub.** `claude plugin marketplace add` and `claude plugin install` were
  run against this repository into an empty settings folder, and the plugin was listed as
  installed and enabled. The repository was still private then, so this used the owner's access.

Not tested:

- **A real phone.** Neither the artifact route nor the local server (`--lan`) was opened on
  one with the present page, so the keyboard closing on Return and the clipboard copy
  succeeding on a phone are untried.
- **A pass started from the installed plugin.** Installing was tested (see above), but the
  end-to-end pass was run from the skill folder, not from a plugin install.
- **Windows and Linux.** The scripts use only Python's standard library, but were run on macOS.
- **Reading real session transcripts at scale.** The reader was run on the sample session and
  on the structure of real ones, not on a month of real history.
- **Whether a draft's rules all follow from your corrections.** The check verifies quotes,
  dates and file text. It cannot verify reasoning. That is what the full draft on the page, and
  your reading of it, are for.

## Try it without touching your own setup

`examples/sample-setup` is an invented setup: a bakery owner called Noor, three skills, eighteen
notes and one short session. `examples/sample-pass` is a real pass run on it, with the page you
would have been sent. Open `examples/sample-pass/passes/2026-11-23/page.html` in a browser to
see it.

To run the checks yourself:

```
python3 -m unittest discover tests -v
```

## Limits

- It proposes; it does not measure. I have no numbers showing that skills improved this way
  perform better. My own first pass was in November 2026, so I cannot tell you yet what it
  does over months.
- It is as good as your corrections. If they were never written down and the transcripts are
  gone, there is nothing to read, and the skill says so instead of inventing a pass.
- Your corrections can be wrong, or right for one case only. That is why every proposal shows
  its source and why the page asks you, one item at a time.
- It edits skills only. Corrections that apply to every reply belong in memory or `CLAUDE.md`,
  and the pass leaves them there.
- It does not run on a schedule by itself. Run it when a month of corrections has built up.

## Credit and related work

The idea is Warp's. Zach Lloyd described it in
[How to build a self-improvement loop for your Skills](https://www.warp.dev/blog/self-improvement-loop-for-skills),
and Anthropic wrote it up in
[How Warp builds self-improving agents on Claude](https://claude.com/blog/how-warp-builds-self-improving-agents-on-claude)
(Michael Segner, August 2026). Warp's loop improves a team's agent from comments on pull
requests and issues. This project applies the same loop to one person's own corrections, and
puts the weight on the review: a page a non-developer can judge. It is not affiliated with or
endorsed by Warp or Anthropic.

Others have worked on the same problem from different sides, and you may prefer one of them:

- [claude-reflect](https://github.com/BayramAnnakov/claude-reflect) catches corrections as you
  work and offers them in the terminal, mainly for `CLAUDE.md`.
- [darwin-skill](https://github.com/alchaincyf/darwin-skill) improves a skill against test
  sets, round by round.
- Anthropic's [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator)
  builds and iterates on one skill at a time with evals.

## Licence

MIT. See [LICENSE](LICENSE).
