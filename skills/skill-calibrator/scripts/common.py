"""Shared helpers for the skill-calibrator scripts. Standard library only."""
import json
import os
import re
import sys
from pathlib import Path

MIN_QUOTE_WORDS = 3
MAX_SKILL_LINES = 500
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
DATE_RE = re.compile(r"(20\d\d)-(\d\d)-(\d\d)")


def claude_dir(arg=None):
    """The Claude Code config folder: --claude-dir, else $CLAUDE_CONFIG_DIR, else ~/.claude."""
    return Path(arg or os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser().resolve()


def expand(path, base=None):
    """Expand ~ and resolve a path written in proposals.json. Relative paths are relative to the pass folder."""
    p = Path(os.path.expanduser(str(path)))
    if not p.is_absolute() and base is not None:
        p = Path(base) / p
    return p.resolve()


def read_text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def state_dir(pass_dir):
    """<state>/passes/<pass>/ -> <state>. The ledger of declined proposals lives in <state>/declined.json."""
    return Path(pass_dir).resolve().parent.parent


def ledger_path(pass_dir, arg=None):
    return Path(arg).expanduser().resolve() if arg else state_dir(pass_dir) / "declined.json"


def normalize(text):
    """Make text comparable word for word: straighten quote marks, unify dashes, collapse whitespace."""
    table = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "}
    for a, b in table.items():
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def quoted_spans(text):
    """Every "double-quoted" span of MIN_QUOTE_WORDS words or more, with edge punctuation trimmed."""
    spans, text = [], normalize_keep_lines(text)
    patterns = (r'"([^"\n]{3,600})"',
                # 'single-quoted', allowing apostrophes inside words (don't, Noor's)
                r"(?<!\w)'((?:[^'\n]|(?<=\w)'(?=\w)){3,600})'(?!\w)")
    for pattern in patterns:
        for m in re.finditer(pattern, text):
            span = m.group(1).strip().strip(".,;:!?").strip()
            if len(span.split()) >= MIN_QUOTE_WORDS:
                spans.append(span)
    return spans


def normalize_keep_lines(text):
    table = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "}
    for a, b in table.items():
        text = text.replace(a, b)
    return text


def frontmatter(text):
    """Very small YAML-frontmatter reader: top-level `key: value` pairs only."""
    if not text.startswith("---"):
        return {}, text
    parts = text.split("\n---", 1)
    if len(parts) < 2:
        return {}, text
    head, body = parts[0][3:], parts[1].lstrip("-").lstrip("\n")
    meta, parent = {}, ""
    for line in head.splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            parent = m.group(1)
            meta[parent] = m.group(2).strip().strip('"').strip("'")
            continue
        m = re.match(r"^\s+([A-Za-z_][\w-]*):\s*(.*)$", line)  # one level down, e.g. metadata: / type: feedback
        if m and parent:
            meta[f"{parent}.{m.group(1)}"] = m.group(2).strip().strip('"').strip("'")
    return meta, body


MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}


def read_date(text):
    """(year, month, day) from '2026-11-09', '9 Nov 2026' or 'November 9, 2026'. None if it cannot be read."""
    text = str(text or "")
    m = DATE_RE.search(text)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    year = re.search(r"\b(20\d\d)\b", text)
    month = next((n for name, n in MONTHS.items() if re.search(rf"\b{name}[a-z]*\b", text.lower())), None)
    day = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", re.sub(r"\b20\d\d\b", "", text))
    if year and month and day:
        return int(year.group(1)), month, int(day.group(1))
    return None


def tidy(path):
    """A path as the person thinks of it: ~/.claude/skills/x/SKILL.md, or from the skills folder on."""
    path = Path(path)
    parts = path.parts
    for marker in (".claude", "skills"):
        if marker in parts:
            at = len(parts) - 1 - parts[::-1].index(marker)
            lead = "~/" if Path(*parts[:at]) == Path.home() else "…/"
            return lead + "/".join(parts[at:])
    return str(path)


def is_plugin_path(path):
    return "plugins" in Path(path).parts


def in_skills_dir(path):
    return "skills" in Path(path).parts


def apply_parts(text, parts):
    """Apply an edit proposal's parts to text, in order. Returns (new_text, problems)."""
    problems = []
    for i, part in enumerate(parts, 1):
        before, after = part.get("before") or "", part.get("after") or ""
        label = part.get("label") or f"part {i}"
        if not after:
            problems.append(f'"{label}": the proposed text is empty')
            continue
        if before:
            n = text.count(before)
            if n != 1:
                problems.append(f'"{label}": the text shown as "now" is found {n} times in the file (must be exactly once)')
                continue
            text = text.replace(before, after, 1)
        else:
            anchor = part.get("anchor") or ""
            if anchor:
                n = text.count(anchor)
                if n != 1:
                    problems.append(f'"{label}": the anchor line is found {n} times in the file (must be exactly once)')
                    continue
                at = text.index(anchor) + len(anchor)
                head, tail = text[:at], text[at:].lstrip("\n")
                text = head + "\n" + after.rstrip("\n") + "\n" + (("\n" + tail) if tail.strip() else "")
            else:
                text = text.rstrip("\n") + "\n\n" + after.rstrip("\n") + "\n"
    return text, problems


def die(message, code=1):
    print(message, file=sys.stderr)
    sys.exit(code)
