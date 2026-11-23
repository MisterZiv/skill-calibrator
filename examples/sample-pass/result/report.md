# Skill calibration pass 2026-11-23: what was done

- Changed: 4 proposals applied to 2 skill files
- Installed: 1 new skills
- Declined (will not be offered again): 1
- Not answered (left alone): 1
- Could not be applied: 0

## Changed: …/skills/newsletter/SKILL.md

Proposals applied: Newsletter: open with the bread, not the weather (`newsletter-open-with-the-bread`), Newsletter: link to the shop, no prices in the email (`newsletter-no-prices`), Newsletter: short, except a recipe, which is written in full (`newsletter-length-and-recipes`)
Compared with the original: 3 lines added, 3 lines removed. The file on disk is exactly the reviewed change and nothing else.
Original kept in the pass folder: backup/f0aaaccc__skills__newsletter__SKILL.md

```diff
--- before
+++ after
@@ -10,6 +10,6 @@
 ## Shape
-- Open with a seasonal greeting: a line about the weather or the time of year.
+- Open with this week's main bake: name it in the first sentence. The first line is what shows in the inbox preview.
 - Then this week's bakes, one short paragraph each.
-- Put the price next to each product you mention.
-- Keep every issue under 200 words.
+- No prices in the email. Name the product and link to its page in the shop: prices change, and an email cannot be corrected once it is sent.
+- Keep every issue under 200 words, except a recipe: write the recipe in full, with every step, and keep everything around it short. A recipe with steps missing is useless.
 - Sign off "Warm regards, the bakery team".
```

## Changed: …/skills/product-photos/SKILL.md

Proposals applied: Product photos: leave the board and crumbs in the frame (`photos-room-around-the-loaf`)
Compared with the original: 1 lines added, 1 lines removed. The file on disk is exactly the reviewed change and nothing else.
Original kept in the pass folder: backup/ae024382__skills__product-photos__SKILL.md

```diff
--- before
+++ after
@@ -9,3 +9,3 @@
 1. Pick the sharpest frame of each bake.
-2. Crop tight on the product so it fills the frame.
+2. Crop with room around the bake: keep the board, the crumbs and some table in frame. They make it look baked that morning, not like a catalogue.
 3. Export square, 1200 pixels wide, as JPEG.
```

## Installed: …/skills/customer-replies/SKILL.md

New skill: replying to customers (`new-customer-replies`), 282 words. The installed file is identical to the draft you reviewed.

## Declined

- Product photos: export upright for the new shop theme (`photos-upright-4-5`): your note: let me look at the shop first

## Not answered

- Newsletter: signed by you, not the bakery team (`newsletter-sign-off`)

## Your notes

- Product photos: export upright for the new shop theme: let me look at the shop first

To put everything back: `python3 apply.py <this pass folder> --undo`
