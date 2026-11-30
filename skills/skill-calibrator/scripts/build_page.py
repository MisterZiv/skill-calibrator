#!/usr/bin/env python3
"""Build the review page for a pass from its proposals.json. Runs check.py first and refuses
to build while it reports problems, so the user never sees an unverified quote or a false diff.

Writes two files into the pass folder:
  page.html           a complete page: open it as a file, or serve it with serve_review.py
  page.artifact.html  the same page as a fragment, for publishing as a private Claude artifact

Usage:
  python3 build_page.py PASS_DIR [--claude-dir ~/.claude] [--ledger FILE]
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
from common import expand, frontmatter, read_text, tidy  # noqa: E402

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "page.template.html"
SHELL = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
         '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
         '<meta name="robots" content="noindex">\n</head>\n<body>\n{page}\n</body>\n</html>\n')


def page_data(data, pass_dir):
    out = {k: data.get(k) for k in ("pass", "title", "lede", "kept_title", "kept")}
    out["proposals"] = []
    for p in data["proposals"]:
        q = {k: p.get(k) for k in ("id", "kind", "title", "emphasis", "what", "from", "origin", "parts", "points",
                                   "conflicts", "yes", "no", "pick") if p.get(k) is not None}
        if p["kind"] == "edit":
            q["file_label"] = tidy(expand(p["file"], pass_dir))
            q["skill_label"] = expand(p["file"], pass_dir).parent.name
        else:
            q["file_label"] = "new skill: " + p["skill"]
            q["skill_label"] = p["skill"]
            text = read_text(expand(p["draft_path"], pass_dir))
            q["draft"] = text
            q["draft_words"] = len(frontmatter(text)[1].split())
        q["sources"] = [{"quote": s.get("quote"), "date": s.get("date"), "about": s.get("about"),
                         "file_label": Path(s.get("file") or "").name} for s in p.get("sources") or []]
        if q.get("parts"):
            q["parts"] = [{"label": x.get("label"), "before": x.get("before") or "", "after": x.get("after")} for x in q["parts"]]
        out["proposals"].append(q)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pass_dir")
    ap.add_argument("--claude-dir", default=None)
    ap.add_argument("--ledger", default=None)
    a = ap.parse_args()
    pass_dir = Path(a.pass_dir).expanduser().resolve()

    problems, stats, data = check.run(pass_dir, a.claude_dir, a.ledger)
    if problems:
        print(f"Page NOT built: {len(problems)} problems to fix first.")
        for x in problems:
            print(" -", x)
        sys.exit(1)

    blob = json.dumps(page_data(data, pass_dir), ensure_ascii=False).replace("<", "\\u003c")
    fragment = read_text(TEMPLATE).replace("__DATA__", blob)
    (pass_dir / "page.artifact.html").write_text(fragment, encoding="utf-8")
    (pass_dir / "page.html").write_text(SHELL.format(page=fragment), encoding="utf-8")
    print(f'Built {pass_dir / "page.html"} ({len(fragment)} bytes, {stats["proposals"]} proposals, '
          f'{stats["quotes"]} quotes and {stats["phrases"]} quoted phrases checked).')
    print("Also wrote page.artifact.html for publishing as a private Claude artifact.")


if __name__ == "__main__":
    main()
