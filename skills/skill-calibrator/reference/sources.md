# Where corrections live

No two setups keep corrections in the same place. Check what this person actually has before
assuming anything. `scripts/inventory.py` lists all of the below in one go:

```
python3 scripts/inventory.py --days 30 --project <their project folder>
```

It takes `--claude-dir` (default: `$CLAUDE_CONFIG_DIR`, else `~/.claude`) and `--since YYYY-MM-DD`.

## The places, in the order worth reading

**1. Memory notes.** Claude Code's auto memory is on by default and writes one file per memory
into `~/.claude/projects/<project>/memory/`, with a `MEMORY.md` index. Notes about how the
person wants Claude to work usually have `type: feedback` in their frontmatter or `feedback` in
the file name. This is the best source when it exists: each note is one correction, already
written up, often with the person's words in it. The folder can be moved with the
`autoMemoryDirectory` setting (the inventory follows it) and turned off entirely, so an empty
result here is normal.

**2. Rule files.** `~/.claude/CLAUDE.md`, the project's `CLAUDE.md` / `.claude/CLAUDE.md` /
`CLAUDE.local.md`, anything under `.claude/rules/`, and `AGENTS.md`. Lines here are standing
instructions, and many started life as a correction. They carry no date and rarely the person's
exact words, so treat them as the rule, not as a quote: a proposal that rests on a rule file
says "your CLAUDE.md says…" and quotes the line as it is written there.

**3. Session transcripts.** `~/.claude/projects/<project>/<session>.jsonl`. This is where
corrections that were never saved anywhere still exist. Two limits, both real: Claude Code
deletes transcripts after 30 days by default, and the file format is internal and can change.
Do not read the raw files. Run

```
python3 scripts/user_messages.py --out <pass folder>/sources/user-messages.md --days 30
```

which writes only the messages the person typed, as plain text, each with the tail of what
Claude had just said. Add `--likely` when the month is too large to read; it keeps messages that
look like a correction and misses polite ones, so tell the person you used it. Quotes taken from
this file are checked against this file, so list it in `sources_read`.

**4. Wherever they tell you.** A notes app export, a "lessons" document, a team wiki page, a
folder of their own. Ask. If it is text on disk, it can be a source like any other.

## Their skills

- Personal: `~/.claude/skills/<name>/SKILL.md`
- Project: `<project>/.claude/skills/<name>/SKILL.md`
- From a plugin: under `~/.claude/plugins/`. The inventory marks these `editable: false`. An
  update to the plugin would overwrite any edit, so never propose editing one. A correction
  about a plugin's skill stays a note, and you say why.

The inventory shows when each skill was last modified. A skill untouched for months that the
person has corrected repeatedly is where a pass pays off most.

## What they declined before

`<state>/declined.json`. Read it before drafting. `check.py` blocks a repeat, but the point is
not to draft it in the first place.

## If there is nothing to read

No notes, no rule files, transcripts already cleaned up: say so plainly and stop. Offer the one
thing that would make a future pass possible (keeping corrections as memory notes, which is the
default behaviour when auto memory is on), and do not invent a pass from general advice.
