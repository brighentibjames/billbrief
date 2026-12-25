# BillBrief

A website that helps college students and policy staff understand U.S. legislation. BillBrief is a placeholder name.

Each bill page has a 60-second summary, what it changes, who it affects, a timeline, the strongest arguments for and against, related studies, similar bills, official links, a last-checked date and citations (APA, MLA, Chicago).

The owner has no coding background. Explain choices in plain words, and say exactly what to click or type.

## Files
- `index.html`: the whole site (HTML, CSS and plain JavaScript, no build step)
- `bills.json`: the bills shown to every visitor. All five are fictional samples.
- `tests/smoke_test.py`: browser test. Needs `pip install playwright` and `playwright install chromium`
- `LOVABLE_HANDOFF.md`: prompt for finishing the original Lovable version

## Run it
From this folder: `python3 -m http.server 8000`, then open http://localhost:8000. Opening `index.html` directly will not load the bills.

Test, from this folder: `python3 tests/smoke_test.py`

## Known limits
- The bill editor saves through `window.claude` storage, which exists only on claude.ai. Anywhere else the editor opens but cannot save. Until a database is added, change bills in `bills.json`.
- "Report an error" copies text. It does not send anything.
- There is no email signup.

## Content rules
- Never invent bills, studies, authors, findings or links. Fictional entries must have `is_sample: true`.
- Open every study link and confirm the author, year and finding before adding it. The owner checks each one before it goes live.
- Give both sides their strongest case, and include studies that disagree.
- Link to the official source, and update `last_checked` only after really checking.
- Good starting sources: Congress.gov, Congressional Research Service, Congressional Budget Office.
- Colors are white first, blue second. Always light: no dark mode. No red, so the site does not read as partisan or as a government site.

## Design rules
Modeled on legislative reference sites such as Congress.gov and LegiScan: search strip on every page, side filters with counts, dense tables, underlined links, a facts table and a progress bar on each bill. Square corners, one typeface, no cards, pills, gradients, icons or slogans. Do not copy those sites' logos, seals or names, and keep the "not a government website" line.

## Data format
`stage` is one of `introduced`, `committee`, `passed-one`, `passed-both`, `law`. Lists are one item per line inside a string. Timeline lines are `date | what happened`. `similar_slugs` holds other bills' `slug` values.

## Likely next steps, in order
1. Replace the samples with 10 real bills, starting with the EPIC Act.
2. Test with five classmates who have a paper due.
3. Add hosting, then a database for the editor, email signup and error reports.
