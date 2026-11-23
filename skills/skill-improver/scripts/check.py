#!/usr/bin/env python3
"""Check a pass before the user sees it. The review page is not built until this passes.

It checks that:
  - proposals.json has everything the page needs (what yes means, what no means, a pick, ...)
  - every edit's "now" text is really in the skill file, exactly once, so the diff shown is true
  - every new skill's draft exists, has a name and description, and would not overwrite anything
  - every quote of the user is in the named source file, word for word
  - every other "quoted phrase" of three words or more (double or single quotes) is found in a
    source file, or is listed under not_quotes with a reason (a button label, ...)
  - a quote's date matches the date in its file's name, when the name has one
  - nothing the user declined before is offered again

Usage:
  python3 check.py PASS_DIR [--claude-dir ~/.claude] [--ledger FILE]

Exit code 0 when clean, 1 when there are problems. Fix the proposals, never the checker.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (DATE_RE, ID_RE, MAX_SKILL_LINES, apply_parts, claude_dir, expand, frontmatter,  # noqa: E402
                    in_skills_dir, is_plugin_path, ledger_path, load_json, normalize, quoted_spans, read_date, read_text)

REQUIRED = ("id", "kind", "title", "what", "yes", "no", "pick")


def text_fields(p):
    """Every piece of a proposal's text that the user will read (the "now" text is checked separately)."""
    out = [p.get(k, "") for k in ("title", "what", "from", "yes", "no", "pick")]
    out += list(p.get("points") or []) + list(p.get("conflicts") or [])
    out += [s.get("about", "") for s in p.get("sources") or []]
    for part in p.get("parts") or []:
        out += [part.get("label", ""), part.get("after", "")]
    return [t for t in out if isinstance(t, str) and t]


def run(pass_dir, cdir=None, ledger=None):
    """Returns (problems, stats, data). data is proposals.json as loaded."""
    pass_dir = Path(pass_dir).expanduser().resolve()
    cdir = claude_dir(cdir)
    problems, stats = [], {"proposals": 0, "quotes": 0, "phrases": 0, "source_files": 0}
    data = load_json(pass_dir / "proposals.json")
    if not isinstance(data, dict):
        return [f"no readable proposals.json in {pass_dir}"], stats, None

    for key in ("pass", "title", "lede"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            problems.append(f'top level: "{key}" is missing')
    if isinstance(data.get("pass"), str) and not all(c.isalnum() or c in "._-" for c in data["pass"]):
        problems.append('top level: "pass" may only use letters, digits, dot, dash and underscore')
    proposals = data.get("proposals")
    if not isinstance(proposals, list):
        return problems + ['top level: "proposals" must be a list'], stats, data
    if not isinstance(data.get("kept"), list) or not data["kept"]:
        problems.append('top level: "kept" is missing. Say what stays a note, and why, even when it is one line')

    # The files quotes are checked against.
    corpus = {}
    for src in data.get("sources_read") or []:
        path = expand(src, pass_dir)
        if not path.is_file():
            problems.append(f"sources_read: no such file: {src}")
            continue
        corpus[str(path)] = normalize(read_text(path))
    stats["source_files"] = len(corpus)
    allowed = set()
    for item in data.get("not_quotes") or []:
        text = item.get("text") if isinstance(item, dict) else item
        if isinstance(item, dict) and not (item.get("why") or "").strip():
            problems.append(f'not_quotes: "{text}" has no reason')
        if text:
            allowed.add(normalize(text).strip(".,;:!?"))

    declined = load_json(ledger_path(pass_dir, ledger), []) or []
    seen_ids = set()
    for i, p in enumerate(proposals, 1):
        if not isinstance(p, dict):
            problems.append(f"proposal {i}: not an object")
            continue
        pid = p.get("id") or f"proposal {i}"
        stats["proposals"] += 1
        for key in REQUIRED:
            if not isinstance(p.get(key), str) or not p[key].strip():
                problems.append(f'{pid}: "{key}" is missing')
        if not ID_RE.match(str(p.get("id") or "")):
            problems.append(f"{pid}: id must be lowercase letters, digits and dashes")
        if pid in seen_ids:
            problems.append(f"{pid}: the id is used twice")
        seen_ids.add(pid)
        kind = p.get("kind")
        origin = p.get("origin", "user")
        if origin not in ("user", "assistant"):
            problems.append(f'{pid}: origin must be "user" or "assistant"')
        sources = p.get("sources") or []
        if origin == "user" and not sources:
            problems.append(f"{pid}: says it comes from the user but quotes nothing. Add a source, or mark origin as assistant")

        target_text = ""
        if kind == "edit":
            target = expand(p.get("file") or "", pass_dir)
            if not p.get("file") or not target.is_file():
                problems.append(f'{pid}: the skill file does not exist: {p.get("file")}')
            elif is_plugin_path(target):
                problems.append(f"{pid}: this skill is installed by a plugin; an update would overwrite the edit. Keep it as a note")
            elif not in_skills_dir(target) or target.suffix != ".md":
                problems.append(f"{pid}: only .md files inside a skills folder can be edited")
            else:
                target_text = read_text(target)
                if not p.get("parts"):
                    problems.append(f"{pid}: an edit needs at least one part with the text now and the text proposed")
                else:
                    _, part_problems = apply_parts(target_text, p["parts"])
                    problems += [f"{pid}: {x}" for x in part_problems]
        elif kind == "new":
            skill = str(p.get("skill") or "")
            if not ID_RE.match(skill):
                problems.append(f'{pid}: "skill" (the new skill\'s folder name) must be lowercase letters, digits and dashes')
            draft = expand(p.get("draft_path") or "", pass_dir)
            if not p.get("draft_path") or not draft.is_file():
                problems.append(f'{pid}: the draft does not exist: {p.get("draft_path")}')
            else:
                if pass_dir not in draft.parents:
                    problems.append(f"{pid}: the draft must be inside the pass folder")
                text = read_text(draft)
                meta, _ = frontmatter(text)
                if not meta.get("description"):
                    problems.append(f"{pid}: the draft has no description in its frontmatter")
                if meta.get("name") and meta["name"] != skill:
                    problems.append(f'{pid}: the draft is named "{meta["name"]}" but the proposal says "{skill}"')
                if text.count("\n") + 1 > MAX_SKILL_LINES:
                    problems.append(f"{pid}: the draft is over {MAX_SKILL_LINES} lines. Move detail into supporting files")
            dest = expand(p.get("install_to") or cdir / "skills", pass_dir) / skill
            if skill and dest.exists():
                problems.append(f"{pid}: a skill named {skill} already exists at {dest}. Propose an edit to it instead")
        else:
            problems.append(f'{pid}: kind must be "edit" or "new"')

        # Quotes of the user: word for word, in the named file.
        for s in sources:
            quote, src = (s.get("quote") or "").strip(), s.get("file") or ""
            if not quote or not src:
                problems.append(f"{pid}: a source needs both the quote and the file it is in")
                continue
            path = expand(src, pass_dir)
            if not path.is_file():
                problems.append(f"{pid}: source file does not exist: {src}")
                continue
            body = corpus.get(str(path)) or normalize(read_text(path))
            stats["quotes"] += 1
            if normalize(quote) not in body:
                problems.append(f'{pid}: this quote is not in {path.name} word for word: "{quote}"')
            said, named = read_date(s.get("date")), DATE_RE.search(path.name)
            if said and named and said != tuple(int(x) for x in named.groups()):
                problems.append(f'{pid}: the date given for a quote ("{s.get("date")}") does not match its file, {path.name}')

        # Every other quoted phrase the user will read.
        haystacks = list(corpus.values()) + ([normalize(target_text)] if target_text else [])
        haystacks += [normalize(s.get("quote") or "") for s in sources]
        texts = text_fields(p)
        if kind == "new" and p.get("draft_path") and expand(p["draft_path"], pass_dir).is_file():
            texts.append(read_text(expand(p["draft_path"], pass_dir)))
        for t in texts:
            for span in quoted_spans(t):
                stats["phrases"] += 1
                n = normalize(span)
                if n in allowed or any(n in h for h in haystacks):
                    continue
                problems.append(f'{pid}: quoted phrase not found in any source: "{span}". '
                                f"Fix it to the exact words, remove the quote marks, or list it under not_quotes with a reason")

        # A no is not offered again.
        for d in declined:
            same = d.get("id") == p.get("id")
            if kind == "new" and d.get("kind") == "new" and d.get("skill") == p.get("skill"):
                same = True
            if kind == "edit" and d.get("kind") == "edit" and d.get("file") and p.get("file") \
                    and expand(d["file"]) == expand(p["file"], pass_dir):
                mine = {normalize(part.get("after") or "") for part in p.get("parts") or []}
                if mine & set(d.get("afters") or []):
                    same = True
            if same and not p.get("raised_again_by_user"):
                problems.append(f'{pid}: the user said no to this in pass {d.get("pass")} ("{d.get("title")}"). '
                                f"Do not offer it again unless they raised it themselves")

    for t in [data.get("title", ""), data.get("lede", "")] + [k for k in data.get("kept") or [] if isinstance(k, str)]:
        for span in quoted_spans(t):
            stats["phrases"] += 1
            n = normalize(span)
            if n not in allowed and not any(n in h for h in corpus.values()):
                problems.append(f'top level: quoted phrase not found in any source: "{span}"')
    return problems, stats, data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pass_dir")
    ap.add_argument("--claude-dir", default=None)
    ap.add_argument("--ledger", default=None)
    a = ap.parse_args()
    problems, stats, _ = run(a.pass_dir, a.claude_dir, a.ledger)
    summary = (f'{stats["proposals"]} proposals, {stats["quotes"]} quotes and {stats["phrases"]} quoted phrases '
               f'checked against {stats["source_files"]} source files')
    if problems:
        print(f"NOT READY: {len(problems)} problems ({summary})")
        for x in problems:
            print(" -", x)
        sys.exit(1)
    print(f"OK: {summary}")


if __name__ == "__main__":
    main()
