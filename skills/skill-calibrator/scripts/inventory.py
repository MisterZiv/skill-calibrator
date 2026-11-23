#!/usr/bin/env python3
"""List what a skill-calibrator pass can draw on: the user's skills, their notes and rule files,
their recent session transcripts, and what they declined before. Reads only; changes nothing.

Usage:
  python3 inventory.py [--days 30 | --since YYYY-MM-DD] [--project .] [--claude-dir ~/.claude] [--state-dir DIR] [--out FILE]

Prints JSON. Dates are taken from a YYYY-MM-DD in the file name when there is one, else from the
file's modification time.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATE_RE, claude_dir, frontmatter, load_json, read_text  # noqa: E402


def file_date(path):
    m = DATE_RE.search(path.name)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), "name"
        except ValueError:
            pass
    return dt.date.fromtimestamp(path.stat().st_mtime), "modified"


def skill_entry(skill_md, where):
    text = read_text(skill_md)
    meta, body = frontmatter(text)
    return {
        "name": meta.get("name") or skill_md.parent.name,
        "path": str(skill_md),
        "where": where,
        "editable": where != "plugin",
        "modified": dt.date.fromtimestamp(skill_md.stat().st_mtime).isoformat(),
        "words": len(body.split()),
        "lines": text.count("\n") + 1,
        "description": (meta.get("description") or "")[:200],
        "is_link": skill_md.parent.is_symlink() or skill_md.is_symlink(),
    }


def find_skills(cdir, project):
    out = []
    for root, where in ((cdir / "skills", "personal"), (project / ".claude" / "skills", "project")):
        if root.is_dir():
            for f in sorted(root.glob("*/SKILL.md")):
                out.append(skill_entry(f, where))
    plugins = cdir / "plugins"
    if plugins.is_dir():
        seen = set()
        for f in sorted(plugins.glob("**/skills/*/SKILL.md")):
            key = (f.parent.name, f.stat().st_size)
            if key in seen:
                continue
            seen.add(key)
            out.append(skill_entry(f, "plugin"))
    return out


def memory_dirs(cdir):
    dirs = []
    for settings in (cdir / "settings.json", cdir / "settings.local.json"):
        moved = (load_json(settings, {}) or {}).get("autoMemoryDirectory")
        if moved:
            dirs.append(Path(moved).expanduser())
    projects = cdir / "projects"
    if projects.is_dir():
        dirs += sorted(p for p in projects.glob("*/memory") if p.is_dir())
    return dirs


def find_notes(cdir, since):
    notes, older = [], 0
    for d in memory_dirs(cdir):
        for f in sorted(d.rglob("*.md")):
            if f.name == "MEMORY.md":
                continue
            day, how = file_date(f)
            if day < since:
                older += 1
                continue
            meta, body = frontmatter(read_text(f))
            kind = meta.get("type") or meta.get("metadata.type") or ("feedback" if f.name.startswith("feedback") else "")
            notes.append({
                "path": str(f), "date": day.isoformat(), "date_from": how, "type": kind,
                "summary": (meta.get("description") or (body.strip().splitlines()[0] if body.strip() else ""))[:200],
                "words": len(body.split()),
            })
    return notes, older


def find_rule_files(cdir, project):
    out = []
    candidates = [cdir / "CLAUDE.md", project / "CLAUDE.md", project / ".claude" / "CLAUDE.md",
                  project / "CLAUDE.local.md", project / "AGENTS.md"]
    for root in (cdir / "rules", project / ".claude" / "rules"):
        if root.is_dir():
            candidates += sorted(root.rglob("*.md"))
    for f in candidates:
        if f.is_file():
            out.append({"path": str(f), "modified": dt.date.fromtimestamp(f.stat().st_mtime).isoformat(),
                        "lines": read_text(f).count("\n") + 1})
    return out


def find_transcripts(cdir, since):
    per_project = {}
    projects = cdir / "projects"
    if projects.is_dir():
        for f in projects.glob("*/*.jsonl"):
            if dt.date.fromtimestamp(f.stat().st_mtime) >= since:
                per_project.setdefault(f.parent.name, 0)
                per_project[f.parent.name] += 1
    return [{"project_folder": k, "sessions_in_window": v} for k, v in sorted(per_project.items())]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=30, help="how far back to look (default 30)")
    ap.add_argument("--since", default=None, help="look back to this date instead (YYYY-MM-DD)")
    ap.add_argument("--project", default=".", help="project folder to check for project skills and rule files")
    ap.add_argument("--claude-dir", default=None)
    ap.add_argument("--state-dir", default=None, help="where passes and the declined ledger live (default <claude-dir>/skill-calibrator)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    cdir = claude_dir(a.claude_dir)
    project = Path(a.project).expanduser().resolve()
    since = dt.date.fromisoformat(a.since) if a.since else dt.date.today() - dt.timedelta(days=a.days)
    state = Path(a.state_dir).expanduser().resolve() if a.state_dir else cdir / "skill-calibrator"
    notes, older = find_notes(cdir, since)
    result = {
        "claude_dir": str(cdir),
        "project": str(project),
        "state_dir": str(state),
        "window": {"from": since.isoformat(), "to": dt.date.today().isoformat()},
        "skills": find_skills(cdir, project),
        "notes_in_window": notes,
        "notes_older_than_window": older,
        "rule_files": find_rule_files(cdir, project),
        "transcripts": find_transcripts(cdir, since),
        "declined_before": load_json(state / "declined.json", []) or [],
        "reminders": [
            "Skills marked editable: false are installed by a plugin. An update would overwrite an edit, so never propose editing them.",
            "Session transcripts are deleted after 30 days by default, and their file format is internal and may change. Treat them as a best-effort source.",
            "Ask the user whether their corrections also live somewhere this list cannot see.",
        ],
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {a.out}: {len(result['skills'])} skills, {len(notes)} notes in window, "
              f"{len(result['rule_files'])} rule files, {sum(t['sessions_in_window'] for t in result['transcripts'])} sessions")
    else:
        print(text)


if __name__ == "__main__":
    main()
