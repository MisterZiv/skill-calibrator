# The review page

`scripts/build_page.py <pass folder>` writes the page. It runs the check first and builds
nothing while the check fails. It writes two files with the same content:

- `page.html`: a complete page, for a browser.
- `page.artifact.html`: the same page without the outer document tags, for publishing as a
  Claude artifact.

The page loads nothing from the internet: no fonts, no scripts, no images.

It works out by itself where to keep the person's marks, and tells them under the list at the top
and again at the end of the page: "Saved 14:02:11" when marks go somewhere you can read, or "Kept in this browser only: copy to
hand it over." when they do not.

Pick the first route that fits. Ask which device they will review on; a link that does not open
on the phone in their hand is not a review page.

## Route 1: a private Claude artifact

Use when you have a tool that publishes artifacts with a data store (the Claude desktop app and
claude.ai have one). The page opens anywhere they are signed in to Claude, phone included, and
is private to them unless they share it.

1. Publish `page.artifact.html` with the `db` capability (`capabilities: {"db": {}}`).
2. Give them the link.
3. The page saves every tap to the artifact's store, document `marks/<pass>`.
4. When they are done, read that document with the artifact data tool (get, collection `marks`,
   document id = the pass name) and save it unchanged as `marks.json`.

Publishing sends the page, with their quoted corrections in it, to their own Claude account.
Say so before you publish if they have asked for everything to stay on the machine.

## Route 2: the local review server

Use when there is no artifact tool, or they want nothing to leave the computer.

```
python3 scripts/serve_review.py <pass folder>            # this computer only
python3 scripts/serve_review.py <pass folder> --lan      # also a phone on the same Wi-Fi
```

Run it in the background and give them the address it prints. Every tap is written to
`marks.json` in the pass folder. Stop the server when the review is done.

The address contains a random key. With `--lan`, anyone on the same network who has the full
address can open the page, so use it on a home or office network they trust, not on public
Wi-Fi, and tell them that in one line.

## Route 3: a plain file

Always works. Open `page.html` in any browser (on this computer, or sent to their phone however
they normally move a file). Marks are kept in that browser only. When they are done they press
**Copy my choices** and paste the result into the chat; save what they paste as `marks.json`.
If copying is blocked, the page shows the same text in a box to select and copy by hand.

## Before you send the link

Look at the page yourself, in a browser, and check what they will meet:

- every proposal is there, with its now/proposed text, its source, yes, no and your pick
- the status line under the list at the top shows where marks are being kept
- at phone width nothing is cut off

Do not tap Yes or No on the link you are about to send: on routes 1 and 2 every tap is saved as
if it were theirs. To try the buttons and Copy my choices, open `page.html` as a plain file,
where marks stay in your own test browser. Before sending, make sure no marks exist yet (no
`marks.json` in the pass folder, nothing in the artifact's store).

Then send one link, say how many decisions are waiting, and stop. Do not summarise the
proposals in chat as a substitute for the page, and do not ask for a blanket yes.

## Reading the marks

- `answers` holds `yes` or `no` per proposal id. Missing means not answered.
- `comments` are their notes per proposal; `overall` is their note on the whole pass.
- `none: true` means "None of these work". Nothing is applied.

A note is information, not an instruction to rewrite the proposal on the fly. If a note changes
what they are agreeing to ("yes, but two not three"), apply nothing for that item, redraft it,
and show it again.
