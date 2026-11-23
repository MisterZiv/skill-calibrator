#!/usr/bin/env python3
"""Pull the messages the user typed out of Claude Code session transcripts, as plain text.

Use this when the user's corrections were never saved as notes. The output file is plain text,
so quotes taken from it can be checked word for word (the transcripts themselves are JSON and
cannot be searched that way). Reads only; the output stays on this machine.

Usage:
  python3 user_messages.py --out PASS_DIR/sources/user-messages.md [--days 30 | --since YYYY-MM-DD] [--likely]
                           [--project-folder NAME] [--claude-dir ~/.claude] [--max-chars 1500]

--likely keeps only messages that look like a correction (no, don't, stop, I said, again, ...).
It is a rough filter to cut the reading down; it misses polite corrections, so say so if you use it.

The transcript format is internal to Claude Code and can change between versions. Lines this
script cannot read are counted and reported, never guessed at.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import claude_dir  # noqa: E402

LIKELY = re.compile(
    r"\b(no|nope|don'?t|do not|stop|never|always|wrong|again|instead|i said|i told you|i asked|"
    r"not what i|why did you|why are you|you forgot|you keep|you missed|too (long|short|much|many)|"
    r"from now on|remember|should(n'?t| not)? have|please don'?t|that'?s not)\b", re.I)


def typed_text(entry):
    """The text a person typed in this transcript line, or None."""
    if entry.get("type") != "user" or entry.get("isSidechain") or entry.get("isMeta"):
        return None
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return None
        text = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    else:
        return None
    text = text.strip()
    # Lines the app writes on the user's behalf start with a tag such as <command-name> or <system-reminder>.
    if not text or text.startswith("<") or text.startswith("[Request interrupted"):
        return None
    return text


def last_assistant_text(entry):
    if entry.get("type") != "assistant" or entry.get("isSidechain"):
        return None
    content = (entry.get("message") or {}).get("content")
    if not isinstance(content, list):
        return None
    text = " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text").strip()
    return text or None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--since", default=None, help="look back to this date instead (YYYY-MM-DD)")
    ap.add_argument("--likely", action="store_true", help="keep only messages that look like a correction")
    ap.add_argument("--project-folder", default=None, help="only this folder under <claude-dir>/projects")
    ap.add_argument("--claude-dir", default=None)
    ap.add_argument("--max-chars", type=int, default=1500, help="skip pasted walls of text longer than this")
    ap.add_argument("--context-chars", type=int, default=240, help="how much of Claude's previous reply to show")
    a = ap.parse_args()

    projects = claude_dir(a.claude_dir) / "projects"
    since = dt.date.fromisoformat(a.since) if a.since else dt.date.today() - dt.timedelta(days=a.days)
    files = sorted(projects.glob(f"{a.project_folder or '*'}/*.jsonl"))
    files = [f for f in files if dt.date.fromtimestamp(f.stat().st_mtime) >= since]

    kept, seen, unreadable, too_long = [], 0, 0, 0
    for f in files:
        before = ""
        try:
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            unreadable += 1
            continue
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                unreadable += 1
                continue
            if not isinstance(entry, dict):
                continue
            said = last_assistant_text(entry)
            if said:
                before = said
                continue
            text = typed_text(entry)
            if text is None:
                continue
            seen += 1
            if len(text) > a.max_chars:
                too_long += 1
                continue
            if a.likely and not LIKELY.search(text):
                continue
            stamp = (entry.get("timestamp") or "")[:10]
            kept.append((stamp, f.parent.name, f.stem[:8], before[-a.context_chars:], text))
            before = ""

    kept.sort(key=lambda k: k[0])
    out = Path(a.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as w:
        w.write(f"# Messages the user typed, {since.isoformat()} to {dt.date.today().isoformat()}\n\n")
        w.write(f"{len(kept)} messages kept of {seen} typed messages in {len(files)} sessions. "
                f"{too_long} skipped as longer than {a.max_chars} characters. "
                f"{unreadable} lines or files could not be read."
                + (" Filter: only messages that look like a correction." if a.likely else "") + "\n")
        for stamp, project, session, before, text in kept:
            w.write(f"\n---\n\n## {stamp or 'no date'} · {project} · session {session}\n\n")
            if before:
                w.write(f"Claude had just said (end of its reply): {' '.join(before.split())}\n\n")
            w.write("The user typed:\n\n" + text + "\n")
    print(f"wrote {out}: {len(kept)} of {seen} typed messages from {len(files)} sessions "
          f"({too_long} too long, {unreadable} unreadable)")


if __name__ == "__main__":
    main()
