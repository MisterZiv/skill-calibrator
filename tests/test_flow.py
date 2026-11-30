"""End-to-end test of the scripts on a throwaway copy of the invented sample setup.

Run from the repo root:  python3 -m unittest discover tests -v
Standard library only. Nothing outside a temporary folder is read or written.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "skills" / "skill-calibrator" / "scripts"
SAMPLE = REPO / "examples" / "sample-setup" / "dot-claude"
MEMORY = "projects/-Users-noor-bakery-shop/memory"
sys.path.insert(0, str(SCRIPTS))
import serve_review  # noqa: E402

DRAFT = """---
name: customer-replies
description: Reply to customers of the shop. Use when Noor asks for replies to the shop inbox.
---

# Customer replies

- Delivery: say "usually within 3 working days" and nothing more exact. (replies-never-promise-a-day)
"""


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True)


class Flow(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="skill-calibrator-test-"))
        self.c = self.tmp / "dot-claude"
        shutil.copytree(SAMPLE, self.c)
        self.p = self.c / "skill-calibrator" / "passes" / "test-pass"
        (self.p / "drafts" / "customer-replies").mkdir(parents=True)
        (self.p / "drafts" / "customer-replies" / "SKILL.md").write_text(DRAFT)
        m = self.c / MEMORY
        self.data = {
            "pass": "test-pass",
            "title": "A month of corrections, turned into proposed skill edits",
            "lede": "Four proposals. Nothing changes until you say yes.",
            "sources_read": [str(m / "feedback_newsletter_no_prices_2026-11-09.md"),
                             str(m / "feedback_replies_never_promise_a_day_2026-10-20.md"),
                             str(m / "feedback_newsletter_start_with_the_bread_2026-10-28.md")],
            "kept": ["How I talk to you: this applies to every reply, so it stays a note."],
            "proposals": [
                {"id": "newsletter-no-prices", "kind": "edit", "file": str(self.c / "skills/newsletter/SKILL.md"),
                 "title": "Newsletter: no prices", "what": "The skill says to print prices.", "origin": "user",
                 "sources": [{"quote": "no prices in the newsletter text. prices change, the email doesn’t. link to the shop.",
                              "date": "9 Nov 2026", "file": str(m / "feedback_newsletter_no_prices_2026-11-09.md")}],
                 "parts": [{"label": "The line about prices", "before": "- Put the price next to each product you mention.",
                            "after": "- No prices in the email. Link to the product page."}],
                 "yes": "No figures next Friday.", "no": "The skill keeps printing prices.", "pick": "Yes."},
                {"id": "newsletter-opening", "kind": "edit", "file": str(self.c / "skills/newsletter/SKILL.md"),
                 "title": "Newsletter: open with the bread", "what": "The skill opens with the weather.", "origin": "user",
                 "sources": [{"quote": "stop opening with the weather. start with the bread.",
                              "file": str(m / "feedback_newsletter_start_with_the_bread_2026-10-28.md")}],
                 "parts": [{"label": "The opening line", "before": "- Open with a seasonal greeting: a line about the weather or the time of year.",
                            "after": "- Open with this week's main bake."}],
                 "yes": "The first line names a bake.", "no": "The weather opening stays.", "pick": "Yes."},
                {"id": "photos-shape", "kind": "edit", "file": str(self.c / "skills/product-photos/SKILL.md"),
                 "title": "Photos: upright", "what": "The shop theme changed.", "origin": "assistant", "from": "Seen on 11 Nov 2026.",
                 "parts": [{"label": "Export", "before": "3. Export square, 1200 pixels wide, as JPEG.",
                            "after": "3. Export upright, 1200 by 1500 pixels, as JPEG."},
                           {"label": "A new note at the end", "before": "", "after": "## Notes\n- The theme shows upright images."}],
                 "yes": "Upright exports.", "no": "Square exports stay.", "pick": "Yes."},
                {"id": "new-customer-replies", "kind": "new", "skill": "customer-replies",
                 "draft_path": "drafts/customer-replies/SKILL.md", "title": "New skill: customer replies",
                 "what": "One place for replies.", "origin": "user",
                 "sources": [{"quote": "never promise a delivery day", "file": str(m / "feedback_replies_never_promise_a_day_2026-10-20.md")}],
                 "points": ["The delivery sentence."], "yes": "Installed.", "no": "Nothing installed.", "pick": "Yes."},
            ],
        }
        self.save()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def save(self):
        (self.p / "proposals.json").write_text(json.dumps(self.data, ensure_ascii=False, indent=1))

    def marks(self, answers, comments=None, none=False):
        (self.p / "marks.json").write_text(json.dumps({"pass": "test-pass", "answers": answers, "comments": comments or {}, "none": none, "overall": ""}))

    def check(self):
        return run("check.py", self.p, "--claude-dir", self.c)

    def test_inventory_sees_the_setup(self):
        r = run("inventory.py", "--claude-dir", self.c, "--since", "2026-10-01", "--project", self.tmp / "none")
        inv = json.loads(r.stdout)
        skills = {s["name"]: s for s in inv["skills"]}
        self.assertEqual(set(skills), {"newsletter", "product-photos", "order-export", "spreadsheet-helper"})
        self.assertFalse(skills["spreadsheet-helper"]["editable"])
        self.assertEqual(len(inv["notes_in_window"]), 18)
        self.assertEqual(inv["transcripts"][0]["sessions_in_window"], 1)

    def test_user_messages_keeps_only_typed_text(self):
        out = self.p / "sources" / "user-messages.md"
        r = run("user_messages.py", "--claude-dir", self.c, "--since", "2026-10-01", "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        text = out.read_text()
        self.assertIn("wholesale goes to Sam, always. just forward it.", text)
        self.assertNotIn("tool_result", text)
        self.assertIn("4 messages kept of 4", text)

    def test_check_passes_then_catches_each_kind_of_fault(self):
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

        self.data["proposals"][0]["sources"][0]["quote"] = "no prices in the newsletter, ever."
        self.save()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("not in feedback_newsletter_no_prices_2026-11-09.md word for word", r.stdout)

    def test_check_catches_a_false_now_text(self):
        self.data["proposals"][0]["parts"][0]["before"] = "- Put a price beside every product."
        self.save()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("found 0 times", r.stdout)

    def test_check_catches_an_unsourced_quoted_phrase(self):
        self.data["proposals"][1]["what"] = 'You said "always lead with the sourdough loaf" last month.'
        self.save()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("quoted phrase not found in any source", r.stdout)

    def test_check_refuses_a_plugin_skill(self):
        self.data["proposals"][2]["file"] = str(self.c / "plugins/cache/office-tools/skills/spreadsheet-helper/SKILL.md")
        self.save()
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn("installed by a plugin", r.stdout)

    def test_page_is_not_built_while_the_check_fails(self):
        self.data["proposals"][0]["sources"][0]["quote"] = "something she never said"
        self.save()
        r = run("build_page.py", self.p, "--claude-dir", self.c)
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.p / "page.html").exists())

    def test_page_builds_and_makes_no_outside_requests(self):
        r = run("build_page.py", self.p, "--claude-dir", self.c)
        self.assertEqual(r.returncode, 0, r.stdout)
        page = (self.p / "page.html").read_text()
        self.assertTrue(page.startswith("<!doctype html>"))
        self.assertNotIn("__DATA__", page)
        self.assertNotIn("http://", page)
        self.assertNotIn("https://", page)
        self.assertIn("None of these work", page)
        self.assertIn("Copy my choices", page)
        self.assertFalse((self.p / "page.artifact.html").read_text().startswith("<!doctype"))

    def test_server_saves_valid_marks_and_refuses_the_rest(self):
        run("build_page.py", self.p, "--claude-dir", self.c)
        ids = {p["id"] for p in self.data["proposals"]}
        server = ThreadingHTTPServer(("127.0.0.1", 0), serve_review.make_handler(self.p, "k3y", ids, "test-pass"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_address[1]}"
        try:
            with urllib.request.urlopen(base + "/k3y/") as res:
                self.assertEqual(res.status, 200)
            for path in ("/", "/wrong/"):
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(base + path)
                cm.exception.close()

            def post(body):
                req = urllib.request.Request(base + "/k3y/marks", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req) as res:
                    return res.status
            self.assertEqual(post({"pass": "test-pass", "answers": {"photos-shape": "yes"}, "comments": {}}), 200)
            self.assertEqual(json.loads((self.p / "marks.json").read_text())["answers"], {"photos-shape": "yes"})
            for bad in ({"pass": "other", "answers": {}}, {"pass": "test-pass", "answers": {"not-a-proposal": "yes"}},
                        {"pass": "test-pass", "answers": {"photos-shape": "maybe"}}):
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    post(bad)
                cm.exception.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_nothing_is_applied_without_marks(self):
        r = run("apply.py", self.p, "--claude-dir", self.c)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual((self.c / "skills/newsletter/SKILL.md").read_text(), (SAMPLE / "skills/newsletter/SKILL.md").read_text())

    def test_apply_touches_only_yes_items_then_undo_restores(self):
        self.marks({"newsletter-no-prices": "yes", "newsletter-opening": "no", "new-customer-replies": "no"},
                   {"new-customer-replies": "not yet"})  # photos-shape left unanswered
        r = run("apply.py", self.p, "--claude-dir", self.c)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

        newsletter = (self.c / "skills/newsletter/SKILL.md").read_text()
        self.assertIn("- No prices in the email. Link to the product page.", newsletter)
        self.assertIn("- Open with a seasonal greeting", newsletter)             # the no was not applied
        self.assertEqual((self.c / "skills/product-photos/SKILL.md").read_text(),
                         (SAMPLE / "skills/product-photos/SKILL.md").read_text())  # unanswered: untouched
        self.assertFalse((self.c / "skills/customer-replies").exists())           # the no was not installed

        backups = list((self.p / "backup").iterdir())
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), (SAMPLE / "skills/newsletter/SKILL.md").read_text())
        report = (self.p / "report.md").read_text()
        self.assertIn("1 lines added, 1 lines removed", report)
        self.assertIn("exactly the reviewed change and nothing else", report)

        ledger = json.loads((self.c / "skill-calibrator" / "declined.json").read_text())
        self.assertEqual({d["id"] for d in ledger}, {"newsletter-opening", "new-customer-replies"})
        self.assertEqual(run("apply.py", self.p, "--claude-dir", self.c).returncode, 1)  # not twice

        # A later pass may not offer what was declined.
        later = self.c / "skill-calibrator" / "passes" / "later"
        shutil.copytree(self.p / "drafts", later / "drafts")
        again = dict(self.data, **{"pass": "later", "proposals": [dict(self.data["proposals"][1], id="opening-again"), self.data["proposals"][3]]})
        (later / "proposals.json").write_text(json.dumps(again))
        r = run("check.py", later, "--claude-dir", self.c)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout.count("said no to this"), 2)

        r = run("apply.py", self.p, "--undo")
        self.assertIn("RESTORED", r.stdout)
        self.assertEqual((self.c / "skills/newsletter/SKILL.md").read_text(), (SAMPLE / "skills/newsletter/SKILL.md").read_text())

    def test_yes_installs_a_new_skill_and_none_changes_nothing(self):
        self.marks({"new-customer-replies": "yes", "photos-shape": "yes"})
        self.assertEqual(run("apply.py", self.p, "--claude-dir", self.c).returncode, 0)
        self.assertEqual((self.c / "skills/customer-replies/SKILL.md").read_text(), DRAFT)
        photos = (self.c / "skills/product-photos/SKILL.md").read_text()
        self.assertIn("3. Export upright, 1200 by 1500 pixels, as JPEG.", photos)
        self.assertTrue(photos.rstrip().endswith("- The theme shows upright images."))
        run("apply.py", self.p, "--undo")
        self.assertFalse((self.c / "skills/customer-replies").exists())

        self.marks({"newsletter-no-prices": "yes"}, none=True)
        self.assertEqual(run("apply.py", self.p, "--claude-dir", self.c).returncode, 0)
        self.assertEqual((self.c / "skills/newsletter/SKILL.md").read_text(), (SAMPLE / "skills/newsletter/SKILL.md").read_text())

    def test_an_edit_is_skipped_when_the_skill_changed_after_review(self):
        self.marks({"newsletter-no-prices": "yes"})
        f = self.c / "skills/newsletter/SKILL.md"
        f.write_text(f.read_text().replace("- Put the price next to each product you mention.", "- Prices go in a table."))
        r = run("apply.py", self.p, "--claude-dir", self.c)
        self.assertIn("changed since you reviewed it", r.stdout)
        self.assertIn("- Prices go in a table.", f.read_text())


class ReturnVisit(unittest.TestCase):
    """Marks loaded from the artifact store arrive frozen. The page must still take new marks on a second visit."""

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_marks_loaded_from_a_frozen_read_can_still_change(self):
        page = (REPO / "skills" / "skill-calibrator" / "assets" / "page.template.html").read_text(encoding="utf-8")
        touched = re.search(r"^function touched\(\) \{.*?\}$", page, re.M).group(0)
        take = re.search(r"^function take\(saved\) \{.*?^\}$", page, re.M | re.S).group(0)
        script = """
const state = { answers: {}, comments: {}, none: false, overall: "" };
%s
%s
const freeze = o => { Object.values(o).forEach(v => v && typeof v === "object" && freeze(v)); return Object.freeze(o); };
take(freeze({ answers: { one: "yes" }, comments: { one: "first visit" }, none: false, overall: "" }));
state.answers.two = "no"; state.comments.two = "second visit"; delete state.answers.one;
console.log(JSON.stringify(state));
""" % (touched, take)
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), {"answers": {"two": "no"}, "comments": {"one": "first visit", "two": "second visit"}, "none": False, "overall": ""})


class SamplePass(unittest.TestCase):
    """The worked example in examples/sample-pass must stay true to the scripts."""
    PASS = REPO / "examples" / "sample-pass" / "passes" / "2026-11-23"

    def test_the_example_passes_the_check(self):
        r = run("check.py", self.PASS, "--claude-dir", SAMPLE)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_the_example_page_is_what_the_builder_makes(self):
        tmp = Path(tempfile.mkdtemp(prefix="skill-calibrator-test-"))
        try:
            shutil.copytree(REPO / "examples", tmp / "examples")
            copy = tmp / "examples" / "sample-pass" / "passes" / "2026-11-23"
            r = run("build_page.py", copy, "--claude-dir", tmp / "examples" / "sample-setup" / "dot-claude")
            self.assertEqual(r.returncode, 0, r.stdout)
            for name in ("page.html", "page.artifact.html"):
                self.assertEqual((copy / name).read_text(), (self.PASS / name).read_text(), name + " is out of date")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_replaying_the_example_marks_gives_the_example_result(self):
        tmp = Path(tempfile.mkdtemp(prefix="skill-calibrator-test-"))
        try:
            shutil.copytree(REPO / "examples", tmp / "examples")
            copy = tmp / "examples" / "sample-pass" / "passes" / "2026-11-23"
            c = tmp / "examples" / "sample-setup" / "dot-claude"
            r = run("apply.py", copy, "--claude-dir", c)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            after = REPO / "examples" / "sample-pass" / "result" / "skills-after"
            for skill in ("newsletter", "product-photos", "customer-replies"):
                self.assertEqual((c / "skills" / skill / "SKILL.md").read_text(), (after / skill / "SKILL.md").read_text())
            self.assertEqual((c / "skills/order-export/SKILL.md").read_text(), (SAMPLE / "skills/order-export/SKILL.md").read_text())
            def same_anywhere(text):  # a backup's name starts with a code that depends on where the folder is
                return re.sub(r"backup/[0-9a-f]{8}__", "backup/", text)
            self.assertEqual(same_anywhere((copy / "report.md").read_text()),
                             same_anywhere((REPO / "examples/sample-pass/result/report.md").read_text()))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
