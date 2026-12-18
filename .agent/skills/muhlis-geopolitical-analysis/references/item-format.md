# raw item format (`raw/DATE/<source>/<slug>.md`)

Original language only. One file per article. Required keys are checked by `verify_links.py`.

```markdown
---
id: brookings-2026-10-20-china-chips          # <source>-<date>-<slug>
source: brookings
url: https://www.brookings.edu/articles/...    # final canonical URL (no tracking params)
title: "Original title"
published: 2026-10-20                           # ISO, from the page, not from fetch time
fetched: 2026-10-21T08:14:00
author: "Jane Doe"                              # exactly as the byline; "Staff" only if truly unsigned
author_bio: "Senior fellow, Center for East Asia Policy Studies; ex-State Dept."  # 1 sentence, from author page
language: en
tier: 1                                         # copy from the agent's sources.md row
tags: [us-china, technology, export-controls]   # drives routing to analysts
image_url: https://.../hero.jpg                 # the article's own hero image, or the best relevant one
image_alt: "what it shows"
image_credit: "Photo: Reuters"
flags: []                                       # paywall | no-byline | updated | opinion
---
# Original title

**Abstract / lede (verbatim, quoted):** > ...

## Key points (neutral, in the original language, max ~150 words, NO opinions)
- ...

## Evidence extracted
- "short verbatim quote" — para/section ref
- figures: numbers with unit + where they come from

## Links
- primary documents cited by the article (reports, laws, datasets)
```

Rules
- Never invent author, date, bio or image. Unknown → leave key empty and add flag; the Verifier will `fix` or `drop`.
- Bio must come from an author page / org staff page you actually opened (put its URL as `author_bio_url:`).
- Image: prefer the article's og:image/hero. If none, a relevant, licensed or press-use image from the same organisation; record `image_credit`. Never use an unrelated stock image.
- Paywalled: record title, byline, date, abstract only, flag `paywall`; do not fabricate body.
- Save the dedupe mark only after the file is written: `gstate.py seen mark --source S --url U --title T`.
