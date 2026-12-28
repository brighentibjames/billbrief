"""Daily fact check: copies each real bill's status from Congress.gov into status.json.
Never edits bills.json. Run from the project folder: CONGRESS_API_KEY=... python3 scripts/update_bills.py"""
import datetime as dt, json, os, re, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = {"introduced": "Introduced", "committee": "In committee", "passed-one": "Passed one chamber",
          "passed-both": "Passed both chambers", "law": "Became law"}
# Congress.gov codes for the steps worth showing: introduced, reported, passed, sent to president, vetoed.
MILESTONES = {"1000", "10000", "1010", "5000", "14000", "8000", "17000", "28000", "31000"}


def parse_number(text):
    """'H.R. 1492' -> ('hr', '1492'). Only kinds of bill that can become law."""
    m = re.fullmatch(r"(hr|s|hjres|sjres)(\d+)", re.sub(r"[.\s]", "", str(text or "")).lower())
    if not m:
        raise ValueError(f"cannot look up bill number {text!r}")
    return m[1], m[2]


def stage_of(actions, laws):
    codes = {str(a.get("actionCode")) for a in actions}
    texts = [a.get("text", "") for a in actions]
    has = lambda pattern: any(re.search(pattern, t) for t in texts)
    if laws or "36000" in codes or has(r"^Became Public Law"):
        return "law"
    passed = ("8000" in codes or has(r"^Passed/agreed to in House")) + ("17000" in codes or has(r"^Passed/agreed to in Senate"))
    if passed:
        return "passed-both" if passed == 2 else "passed-one"
    return "committee" if has(r"(?i)\breferred to (the )?(.*\b)?committee") else "introduced"


def timeline(actions):
    """Main steps, oldest first, plus the latest action whatever it is."""
    ordered = sorted(reversed(actions), key=lambda a: a["actionDate"])  # Congress.gov lists newest first
    out = []
    for i, a in enumerate(ordered):
        text = re.sub(r"\s*\((text|consideration):.*", "", a["text"]).strip()
        if not (str(a.get("actionCode")) in MILESTONES or i == len(ordered) - 1
                or re.match(r"(Read twice and r|R)eferred to|Became Public Law|Vetoed", text)):
            continue
        d = dt.date.fromisoformat(a["actionDate"])
        line = f"{d:%B} {d.day}, {d.year} | {' '.join(text.split())}"
        if line not in out:
            out.append(line)
    return "\n".join(out)


def update(bills, old, fetch, today):
    """Returns (new status.json contents, list of problems). A failed bill keeps its old facts."""
    new, bad = {}, []
    for b in bills:
        if b.get("is_sample"):
            continue
        slug = b["slug"]
        try:
            kind, number = parse_number(b.get("bill_number"))
            path = f"bill/{int(b['congress'])}/{kind}/{number}"
            info, actions = fetch(path)["bill"], fetch(path + "/actions")["actions"]
            if not actions:
                raise ValueError("Congress.gov returned no actions")
            stage = stage_of(actions, info.get("laws"))
            new[slug] = {"stage": stage, "status": STATUS[stage], "timeline": timeline(actions),
                         "congress_gov_url": info["legislationUrl"], "status_checked": today}
        except Exception as e:
            if slug in old:
                new[slug] = old[slug]
            bad.append(f"{slug}: {type(e).__name__}: {re.sub(r'api_key=[^&]*', 'api_key=(hidden)', str(e))}")
    return new, bad


def get_json(req):
    """Reads a web address, trying again if the service is busy or unreachable."""
    for wait in (2, 3, 5, 8, 13, 21, None):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if wait is None or e.code not in (429, 500, 502, 503, 504):
                raise
        except OSError:
            if wait is None:
                raise
        time.sleep(wait)


def congress_api(path):
    key = os.environ.get("CONGRESS_API_KEY")
    if not key:
        raise RuntimeError("the CONGRESS_API_KEY secret is not set")
    items, offset = [], 0
    while True:
        req = urllib.request.Request(f"https://api.congress.gov/v3/{path}?format=json&limit=250&offset={offset}",
                                     headers={"X-Api-Key": key, "User-Agent": "BillBrief"})
        page = get_json(req)
        if "actions" not in page:
            return page
        items += page["actions"]
        offset += 250
        if not page["actions"] or not page.get("pagination", {}).get("next"):
            return {"actions": items}


def main():
    target = ROOT / "status.json"
    bills = json.loads((ROOT / "bills.json").read_text())
    old = json.loads(target.read_text()) if target.exists() else {}
    new, bad = update(bills, old, congress_api, dt.datetime.now(dt.timezone.utc).date().isoformat())
    target.write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n")
    changed = [s for s in new if {**new[s], "status_checked": 0} != {**old.get(s, {}), "status_checked": 0}]
    print(f"Checked {len(new)} real bills. New information: {', '.join(changed) or 'none'}")
    for problem in bad:
        print("PROBLEM", problem)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
