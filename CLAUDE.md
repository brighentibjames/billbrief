# BillBrief

A website that helps college students and policy staff understand U.S. legislation. The owner chose the name BillBrief on December 30, 2026.

Each bill page has a 60-second summary, a "What the research says" box, an evidence label on every argument, what it changes, who it affects, a timeline, the strongest arguments for and against, related studies, similar bills, official links, a last-checked date and citations (APA, MLA, Chicago).

The owner has no coding background. Explain choices in plain words, and say exactly what to click or type.

## Files
- `index.html`: the whole site (HTML, CSS and plain JavaScript, no build step)
- `bills.json`: the bills shown to every visitor. Entries with `is_sample: true` are fictional.
- `status.json`: official facts, written only by the daily program. Never edit it by hand
- `scripts/update_bills.py`: daily status check from Congress.gov. Needs the `CONGRESS_API_KEY` secret
- `scripts/check_bills.py`: checks bills and studies before they go live
- `scripts/check_links.py`: weekly broken-link check
- `.github/workflows/site.yml`: runs the checks and publishes the site
- `docs/design.md`: how updating works. `docs/daily-work.md`: Claude's daily instructions
- `tests/test_update.py`: updater tests. `tests/smoke_test.py`: browser test. Needs `pip install playwright` and `playwright install chromium`
- `LOVABLE_HANDOFF.md`: prompt for finishing the original Lovable version

## Run it
From this folder: `python3 -m http.server 8000`, then open http://localhost:8000. Opening `index.html` directly will not load the bills.

Test, from this folder: `python3 -m unittest discover tests`, `python3 scripts/check_bills.py` and `python3 tests/smoke_test.py`

## Known limits
- The bill editor saves through `window.claude` storage, which exists only on claude.ai. Anywhere else the editor opens but cannot save. Until a database is added, change bills in `bills.json`.
- "Report an error" shows the owner's email address. The owner asked for it to be public there.
- There is no email signup.

## Content rules
- New or changed writing and studies go through a pull request that the owner approves. Never push them straight to `main`.
- Never invent bills, studies, authors, findings or links. Fictional entries must have `is_sample: true`.
- Open every study link and confirm the author, year and finding before adding it. The owner checks each one before it goes live.
- Give both sides their strongest case, and include studies that disagree.
- Link to the official source, and update `last_checked` only after really checking the whole brief. `status_checked` is automatic.
- Good starting sources: Congress.gov, Congressional Research Service, Congressional Budget Office.
- Colors are white first, blue second. Always light: no dark mode. No red, so the site does not read as partisan or as a government site.

## Design rules
Modeled on legislative reference sites such as Congress.gov and LegiScan: search strip on every page, side filters with counts, dense tables, underlined links, a facts table and a progress bar on each bill. Square corners, one typeface, no cards, pills, gradients, icons or slogans. Do not copy those sites' logos, seals or names, and keep the "not a government website" line.

## Data format
`stage` is one of `introduced`, `committee`, `passed-one`, `passed-both`, `law`. Lists are one item per line inside a string. Timeline lines are `date | what happened`. For real bills, `stage`, `status`, `timeline` and the official link come from `status.json`, and a bill shows as expired once its Congress ends. Each argument line is `argument | evidence`, where evidence is `bill` (it states what the bill says), `none`, or listed studies by first author and year, such as `Hilton 2020; Roberts 2020`. `research_summary` fills the research box. `scripts/check_bills.py` rejects a bill without these. `similar_slugs` holds other bills' `slug` values.

## Likely next steps, in order
1. Test with five classmates who have a paper due.
2. Add a database for the editor and email signup.
