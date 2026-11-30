# proposals.json

One file per pass, in the pass folder. It is the frozen record of what the person was shown:
build the page from it, apply from it, and do not edit it after they have started marking.

```json
{
  "pass": "2026-11-23",
  "title": "A month of corrections, turned into proposed skill edits",
  "lede": "Four proposals. Three fix skills you already have. One gathers scattered corrections into a new skill. Nothing is installed or changed until you say yes here, and every tap saves.",
  "sources_read": [
    "~/.claude/projects/-Users-me-shop/memory/feedback_newsletter_no_prices_2026-11-09.md",
    "sources/user-messages.md"
  ],
  "not_quotes": [
    { "text": "Warm regards, the bakery team", "why": "the sign-off the draft tells Claude to stop using" }
  ],
  "kept_title": "What stays a note: 6 of 18 corrections",
  "kept": [
    "How I talk to you (short paragraphs, no bullet lists): this applies to every reply, not to one job, so a skill is the wrong place for it.",
    "Spending: asking before any purchase must hold everywhere.",
    "A later pass, not started: social posts. One correction so far."
  ],
  "proposals": [ ]
}
```

- `pass`: the pass's name; marks are saved under it. Use the date.
- `title`, `lede`: the page's headline and opening line. Plain, in the person's own terms. Say
  how many proposals there are and that nothing changes without their yes.
- `sources_read`: every file a quote may come from. Write paths as the inventory printed them.
  Relative paths are relative to the pass folder. `~` means the real home folder, so do not use
  it when their Claude folder is somewhere else.
- `not_quotes`: phrases in double quotes that are not the person's words (a button label, a
  line the skill should stop using), each with a reason. Keep this list short and honest; it is
  not a way past a failed quote check.
- `kept`: the stays-a-note groups, each one line with its reason. Required, even if short.

## An edit

```json
{
  "id": "newsletter-no-prices",
  "kind": "edit",
  "file": "~/.claude/skills/newsletter/SKILL.md",
  "title": "Newsletter: link to the shop, no prices in the email",
  "what": "The skill tells me to put a price next to each product. On 9 November you said the opposite.",
  "origin": "user",
  "sources": [
    {
      "quote": "no prices in the newsletter text. prices change, the email doesn't. link to the shop.",
      "date": "9 Nov 2026",
      "file": "~/.claude/projects/-Users-me-shop/memory/feedback_newsletter_no_prices_2026-11-09.md",
      "about": "Said about the Friday newsletter."
    }
  ],
  "parts": [
    {
      "label": "The line about prices",
      "before": "- Put the price next to each product you mention.",
      "after": "- No prices in the email. Name the product and link to its page: an email cannot be corrected once it is sent."
    }
  ],
  "conflicts": [],
  "yes": "Next Friday's draft names each bake and links to it, with no figures.",
  "no": "The skill keeps telling me to print prices. Your correction stays a note the skill contradicts, so the mistake can come back.",
  "pick": "Yes."
}
```

- `id`: short, lowercase, dashes. It is what their marks refer to.
- `emphasis`: optional. One word or short phrase copied exactly from the title, set heavy on the page (in the
  example: `"emphasis": "no prices"`). Pick the word the proposal turns on. Leave it out when no word stands out.
- `file`: the skill file. Must be a `.md` inside a skills folder, and not a plugin's.
- `origin`: `user` (needs at least one source) or `assistant` (your own finding; say in `from`
  what you saw and when).
- `sources[].quote`: their exact words, copied from `file`. `about` is where you say what the
  remark was about and where your own reading begins. `date` is checked against the date in the
  file's name when it has one.
- Quote the person in double quotes everywhere, in the proposal and in a draft. Any quoted
  phrase of three words or more is checked against the sources, whichever quote marks it uses.
- `parts[].before`: copied from the skill file, character for character. It must appear there
  exactly once; quote a longer stretch if it does not. To add text without replacing any, leave
  `before` empty; the text goes at the end of the file, or right after `anchor` (a line that
  appears exactly once) if you give one.
- `parts[].after`: the proposed text. Write it as the skill will read, with the reason in it.
- `conflicts`: one line each, both corrections quoted with dates, then which the draft follows.
- `yes`, `no`: what happens next time they do this job. `no` must be honest about the cost of
  no, and about what you will do instead if anything.
- `pick`: your recommendation and why, in a line. "Yes." alone is fine when the case is plain.
  Recommend no when you would say no.

## A new skill

```json
{
  "id": "new-customer-replies",
  "kind": "new",
  "skill": "customer-replies",
  "draft_path": "drafts/customer-replies/SKILL.md",
  "title": "New skill: replying to customers",
  "what": "One place for how a reply to a customer is written. Today this is spread over five notes.",
  "from": "Five of your corrections between 20 October and 14 November. Every rule in the draft names the note it comes from.",
  "sources": [ { "quote": "...", "date": "...", "file": "...", "about": "..." } ],
  "points": [ "Delivery: the one sentence you gave me, and no day promised." ],
  "conflicts": [ "..." ],
  "yes": "I install it. Any reply to a customer starts from these rules together.",
  "no": "Nothing is installed. The rules stay as separate notes, as today.",
  "pick": "Yes."
}
```

- `skill`: the folder name it will be installed under. If a skill of that name exists, propose
  an edit to it instead.
- `draft_path`: the draft, inside the pass folder, in a folder of its own (supporting files
  beside it are installed with it). Write the draft exactly as it should be installed: no
  "proposal" or "draft" wording inside it. The page labels it as a draft.
- `points`: what the skill covers, five lines at most. The page also shows the full draft
  behind a "Read the full draft" control.
- `install_to`: optional; the skills folder to install into. Default `~/.claude/skills`.

On any proposal, `"raised_again_by_user": true` lets through something they declined in an
earlier pass. Set it only when they asked for it again in their own words, and say so in `from`.

## Marks

What comes back from the page, saved as `marks.json` in the pass folder:

```json
{
  "pass": "2026-11-23",
  "answers": { "newsletter-no-prices": "yes", "new-customer-replies": "no" },
  "comments": { "new-customer-replies": "not yet, I want to think about refunds" },
  "none": false,
  "overall": "",
  "savedAt": "2026-11-23T18:20:11.000Z"
}
```

An item missing from `answers` was not answered and is left alone. `none: true` means "None of
these work": nothing is applied whatever `answers` says.
