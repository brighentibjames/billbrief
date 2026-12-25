# How BillBrief stays up to date (approved December 25, 2026)

**Goal:** real bills stay current at no cost, and nothing written by AI goes live without the owner's approval.

## Approaches considered
- **Program for facts, Claude for research (chosen).** Facts come straight from Congress.gov, so AI cannot get them wrong.
- **Claude does everything.** Fewer parts, but uses more of the owner's plan and can misreport basic facts.
- **Lovable.** Out of credits.

## Two files, two owners
| File | Who changes it | What it holds |
|---|---|---|
| `bills.json` | People, or Claude through a pull request the owner approves | Summaries, arguments, studies, `last_checked` |
| `status.json` | Only the daily program | Stage, status, timeline, official link, `status_checked` |

They are separate so the daily program cannot touch the writing, and so a pull request waiting for approval does not clash with daily updates.

## Rules
- If Congress.gov fails for a bill, its old facts and old `status_checked` date stay, and the run is marked failed so GitHub emails the owner.
- Samples are never looked up.
- A bill not yet law shows as expired once its Congress ends (January 3 of the next odd year). The page works this out itself. Bills that passed both chambers get 30 extra days, because a president can sign just after a Congress ends.
- A pull request cannot be merged with a green check if a real bill has missing fields, a placeholder link, or a study whose DOI does not match Crossref.
- `last_checked` means a person or Claude reviewed the brief. `status_checked` means the program checked the facts.

## Not included
Email signup, error-report inbox, online editor. These need a database.
