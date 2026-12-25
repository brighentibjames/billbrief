# Lovable handoff

Send this to the existing project "BillBrief: Civic Clarity", with `bills.json` and `index.html` attached. Do not start a new project. It uses Lovable credits.

---

The pages for this site are built, but the database tables were never created, so the home page shows "This page didn't load." Please finish the setup, and restyle the site to match the attached `index.html`: its layout, colors, side filters, bill tables, facts table and progress bar.

1. Create every table the existing code expects: `bills`, `studies`, `email_signups` and `error_reports`, plus any table the admin sign-in uses to limit password attempts. Take the exact columns from the current code (`src/lib/bills.ts`, `src/lib/admin.functions.ts`, `src/lib/admin.server.ts`, `src/lib/public.server.ts`). Each study belongs to a bill through `bill_id`. Make `slug` and signup `email` unique.
2. Security: anyone can read bills and studies. Only the admin can add, edit or delete them. Email signups and error reports must never be publicly readable.
3. Load the attached `bills.json`. Each bill's `studies` list goes in the `studies` table. Keep every entry's sample flag as it is in the file.
4. Add each bill's `stage` (introduced, committee, passed-one, passed-both or law), which drives the progress bar and status filter. Also add the `congress` number (for example, 119) and include it in the citations, such as "H.R. 1, 119th Cong. (2025)".
5. Finish the password-protected admin page. Ask me to set the password through a secure form. Do not put it in the code.
6. Do not invent any bills, studies or citations.

Then check that the home page, search, topic filters, a bill page, email signup, error report and admin editing all work.
