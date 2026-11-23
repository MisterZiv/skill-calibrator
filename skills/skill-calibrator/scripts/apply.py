#!/usr/bin/env python3
"""Apply the user's marks. Only items marked yes are touched.

For each yes:
  - an edit: the original skill file is copied to the pass's backup folder first, the change is
    made, and the file on disk is read back and compared with the backup
  - a new skill: the draft is copied into the skills folder (never over an existing skill)
For each no: the proposal goes into the declined ledger, so it is not offered again.
Unanswered items are left alone. If the user ticked "None of these work", nothing is changed.

Writes report.md (plain summary plus the exact differences) and applied.json into the pass folder.

Usage:
  python3 apply.py PASS_DIR [--marks FILE] [--claude-dir ~/.claude] [--ledger FILE]
  python3 apply.py PASS_DIR --undo      put every changed file back and remove installed skills
"""
import argparse
import datetime as dt
import difflib
import hashlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (apply_parts, claude_dir, expand, frontmatter, in_skills_dir, is_plugin_path, ledger_path,  # noqa: E402
                    load_json, normalize, read_text, tidy, write_json)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def backup_name(path):
    parts = Path(path).parts
    tail = parts[len(parts) - 1 - parts[::-1].index("skills"):] if "skills" in parts else parts[-3:]
    return hashlib.sha256(str(path).encode()).hexdigest()[:8] + "__" + "__".join(tail)


def undo(pass_dir):
    record = load_json(pass_dir / "applied.json")
    if not record:
        sys.exit("Nothing to undo: this pass has no applied.json.")
    lines = []
    for e in record.get("edited", []):
        target, backup = Path(e["file"]), Path(e["backup"])
        if not target.exists() or sha(target) != e["sha_after"]:
            lines.append(f"LEFT ALONE {tidy(target)}: it changed after the pass, so it was not overwritten. The original is at {backup}")
            continue
        shutil.copy2(backup, target)
        lines.append(f"RESTORED {tidy(target)}" if sha(target) == e["sha_before"] else f"FAILED to restore {tidy(target)}")
    for s in record.get("installed", []):
        folder = Path(s["path"]).parent
        if not Path(s["path"]).exists():
            lines.append(f"ALREADY GONE {tidy(folder)}")
        elif sha(s["path"]) != s["sha"]:
            lines.append(f"LEFT ALONE {tidy(folder)}: it changed after it was installed")
        else:
            shutil.rmtree(folder)
            lines.append(f"REMOVED {tidy(folder)}")
    (pass_dir / "applied.json").rename(pass_dir / f"applied.undone-{dt.datetime.now():%Y%m%d-%H%M%S}.json")
    print("\n".join(lines) or "Nothing had been changed.")
    print("The declined ledger was not touched.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pass_dir")
    ap.add_argument("--marks", default=None)
    ap.add_argument("--claude-dir", default=None)
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    pass_dir = Path(a.pass_dir).expanduser().resolve()
    if a.undo:
        return undo(pass_dir)

    data = load_json(pass_dir / "proposals.json")
    if not data:
        sys.exit(f"No proposals.json in {pass_dir}.")
    if (pass_dir / "applied.json").exists():
        sys.exit("This pass was already applied. See report.md, or run with --undo first.")
    marks_file = Path(a.marks).expanduser() if a.marks else pass_dir / "marks.json"
    marks = load_json(marks_file)
    if not isinstance(marks, dict):
        sys.exit(f"No marks at {marks_file}. Nothing is applied without the user's own marks.")
    if marks.get("pass") != data["pass"]:
        sys.exit(f'These marks are for pass "{marks.get("pass")}", not "{data["pass"]}". Nothing applied.')
    answers, comments = marks.get("answers") or {}, marks.get("comments") or {}
    known = {p["id"] for p in data["proposals"]}
    stray = sorted(set(answers) - known)
    if stray:
        sys.exit(f"The marks name proposals this pass does not have: {', '.join(stray)}. Nothing applied.")

    cdir = claude_dir(a.claude_dir)
    ledger_file = ledger_path(pass_dir, a.ledger)
    backup_dir = pass_dir / "backup"
    edited, installed, declined, unanswered, skipped = {}, [], [], [], []
    none = bool(marks.get("none"))

    for p in data["proposals"]:
        pid, answer = p["id"], "" if none else answers.get(p["id"], "")
        if answer == "no":
            declined.append(p)
            continue
        if answer != "yes":
            unanswered.append(p)
            continue
        if p["kind"] == "edit":
            target = expand(p["file"], pass_dir)
            if not target.is_file() or is_plugin_path(target) or not in_skills_dir(target) or target.suffix != ".md":
                skipped.append((p, "the file is missing, is not a skill file, or belongs to a plugin"))
                continue
            current = read_text(target)
            new_text, problems = apply_parts(current, p["parts"])
            if problems:
                skipped.append((p, "the skill file changed since you reviewed it: " + "; ".join(problems)))
                continue
            key = str(target)
            if key not in edited:
                backup = backup_dir / backup_name(target)
                if backup.exists() and sha(backup) != sha(target):
                    skipped.append((p, f"a different backup already exists at {backup}; not overwriting it"))
                    continue
                backup.parent.mkdir(parents=True, exist_ok=True)
                if not backup.exists():
                    shutil.copy2(target, backup)
                if sha(backup) != sha(target):
                    skipped.append((p, "the backup did not match the original; nothing changed"))
                    continue
                edited[key] = {"file": key, "backup": str(backup), "sha_before": sha(target), "ids": [], "expected": current}
            target.write_text(new_text, encoding="utf-8")
            edited[key]["ids"].append(pid)
            edited[key]["expected"] = new_text
        else:
            draft = expand(p["draft_path"], pass_dir)
            dest = expand(p.get("install_to") or cdir / "skills", pass_dir) / p["skill"]
            if not draft.is_file():
                skipped.append((p, "the draft is missing"))
            elif dest.exists():
                skipped.append((p, f"a skill already exists at {tidy(dest)}; not overwriting it"))
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(draft.parent, dest)
                ok = (dest / draft.name).is_file() and sha(dest / draft.name) == sha(draft)
                if not ok:
                    skipped.append((p, "the installed copy does not match the draft"))
                else:
                    installed.append({"id": pid, "skill": p["skill"], "path": str(dest / draft.name), "sha": sha(draft),
                                      "words": len(frontmatter(read_text(draft))[1].split())})

    # Compare every changed file on disk with its backup.
    report = [f"# Skill calibration pass {data['pass']}: what was done", ""]
    title = {p["id"]: p["title"] for p in data["proposals"]}
    if none:
        report += ['You ticked "None of these work". Nothing was changed.', ""]
    report += [f"- Changed: {sum(len(e['ids']) for e in edited.values())} proposals applied to {len(edited)} skill files",
               f"- Installed: {len(installed)} new skills",
               f"- Declined (will not be offered again): {len(declined)}",
               f"- Not answered (left alone): {len(unanswered)}",
               f"- Could not be applied: {len(skipped)}", ""]
    all_match = True
    for e in edited.values():
        on_disk, original = read_text(e["file"]), read_text(e["backup"])
        match = on_disk == e.pop("expected")
        all_match = all_match and match
        e["sha_after"] = sha(e["file"])
        diff = list(difflib.unified_diff(original.splitlines(), on_disk.splitlines(), "before", "after", lineterm="", n=1))
        added = sum(1 for d in diff if d.startswith("+") and not d.startswith("+++"))
        removed = sum(1 for d in diff if d.startswith("-") and not d.startswith("---"))
        e["lines_added"], e["lines_removed"], e["matches_expected"] = added, removed, match
        report += [f"## Changed: {tidy(e['file'])}", "",
                   "Proposals applied: " + ", ".join(f"{title[i]} (`{i}`)" for i in e["ids"]),
                   f"Compared with the original: {added} lines added, {removed} lines removed. "
                   + ("The file on disk is exactly the reviewed change and nothing else." if match
                      else "WARNING: the file on disk is not what was expected. Check it by hand."),
                   f"Original kept in the pass folder: backup/{Path(e['backup']).name}", "", "```diff", *diff, "```", ""]
    for s in installed:
        report += [f"## Installed: {tidy(s['path'])}", "", f"{title[s['id']]} (`{s['id']}`), {s['words']} words. "
                   "The installed file is identical to the draft you reviewed.", ""]
    if declined:
        report += ["## Declined", ""] + [f"- {p['title']} (`{p['id']}`)" + (f": your note: {comments[p['id']]}" if comments.get(p["id"]) else "")
                                         for p in declined] + [""]
    if unanswered:
        report += ["## Not answered", ""] + [f"- {p['title']} (`{p['id']}`)" for p in unanswered] + [""]
    if skipped:
        report += ["## Could not be applied", ""] + [f"- {p['title']} (`{p['id']}`): {why}" for p, why in skipped] + [""]
    notes = {k: v for k, v in comments.items() if v and k in known}
    if notes or marks.get("overall"):
        report += ["## Your notes", ""] + [f"- {title[k]}: {v}" for k, v in notes.items()]
        report += ([f"- On the whole pass: {marks['overall']}"] if marks.get("overall") else []) + [""]
    report += ["To put everything back: `python3 apply.py <this pass folder> --undo`", ""]
    (pass_dir / "report.md").write_text("\n".join(report), encoding="utf-8")

    ledger = load_json(ledger_file, []) or []
    for p in declined:
        ledger.append({"id": p["id"], "kind": p["kind"], "title": p["title"], "pass": data["pass"],
                       "file": str(expand(p["file"], pass_dir)) if p["kind"] == "edit" else None,
                       "skill": p.get("skill"), "note": comments.get(p["id"], ""),
                       "afters": [normalize(x.get("after") or "") for x in p.get("parts") or []]})
    if declined:
        write_json(ledger_file, ledger)
    write_json(pass_dir / "applied.json", {
        "pass": data["pass"], "applied_at": dt.datetime.now().isoformat(timespec="seconds"), "none": none,
        "edited": list(edited.values()), "installed": installed,
        "declined": [p["id"] for p in declined], "unanswered": [p["id"] for p in unanswered],
        "skipped": [{"id": p["id"], "why": why} for p, why in skipped]})

    print("\n".join(report[2:8]))
    for e in edited.values():
        print(f"  changed {tidy(e['file'])}: {e['lines_added']} lines added, {e['lines_removed']} removed, "
              + ("matches the reviewed change" if e["matches_expected"] else "DOES NOT MATCH, check by hand"))
    for s in installed:
        print(f"  installed {tidy(s['path'])}")
    for p, why in skipped:
        print(f"  not applied {p['id']}: {why}")
    print(f"Full report: {pass_dir / 'report.md'}")
    if not all_match:
        sys.exit(2)


if __name__ == "__main__":
    main()
