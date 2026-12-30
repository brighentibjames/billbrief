"""Checks bills.json before it can go live. Compares each study's DOI with Crossref.
Run from the project folder: python3 scripts/check_bills.py"""
import json, re, sys, unicodedata, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from update_bills import STATUS, get_json, parse_number

ROOT = Path(__file__).resolve().parent.parent
TOPICS = {"health", "tax", "economy", "energy", "tech", "education", "immigration", "elections"}
TEXT = ["title", "one_sentence_summary", "summary_60s", "research_summary", "what_it_changes", "who_it_affects",
        "arguments_for", "arguments_against", "last_checked"]
STUDY = ["title", "author", "year", "source_type", "key_finding", "url"]


def words(text):
    text = re.sub("[\u2010-\u2015]", "-", re.sub(r"<[^>]+>", "", str(text)))   # special hyphens and dashes
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", plain.lower()).strip()


def crossref(doi):
    req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""), headers={"User-Agent": "BillBrief"})
    try:
        return get_json(req)["message"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def crossref_many(dois):
    """Looks up many DOIs in a few requests, because Crossref refuses rapid single ones."""
    found = {}
    for i in range(0, len(dois), 40):
        query = urllib.parse.urlencode({"rows": 100, "filter": ",".join("doi:" + d for d in dois[i:i + 40])})
        req = urllib.request.Request("https://api.crossref.org/works?" + query, headers={"User-Agent": "BillBrief"})
        found.update({w["DOI"].lower(): w for w in get_json(req)["message"]["items"]})
    return found


def study_problem(s, lookup):
    missing = [f for f in STUDY if not s.get(f)]
    if missing: return "is missing " + ", ".join(missing)
    if s.get("is_sample"): return "is a sample on a real bill"
    if not s["url"].startswith("https://") or "example.com" in s["url"]: return "has a placeholder link"
    m = re.match(r"https://(?:dx\.)?doi\.org/(.+)", s["url"])
    if not m: return None
    found = lookup(m[1])
    if not found: return "has a DOI that Crossref does not know"
    real, ours = words((found.get("title") or [""])[0]), words(s["title"])
    if not real or not (ours.startswith(real) or real.startswith(ours)): return f"does not match its DOI, which is titled {real!r}"
    years = {found[k]["date-parts"][0][0] for k in ("issued", "published-print", "published-online") if found.get(k, {}).get("date-parts")}
    if int(s["year"]) not in years: return f"has the wrong year; Crossref says {sorted(y for y in years if y)}"
    names = [words(a.get("family") or a.get("name") or "") for a in found.get("author", [])]
    if names and names[0] not in words(s["author"]): return f"has the wrong first author; Crossref says {names[0]!r}"


def evidence_problems(b):
    """Every argument must end with its evidence: "| bill", "| none", or "| Hilton 2020; Roberts 2020"."""
    keys = [f"{str(s.get('author')).split(',')[0].strip()} {s.get('year')}" for s in b.get("studies") or []]
    for k in sorted({k for k in keys if keys.count(k) > 1}): yield f"two studies are both called {k!r}, so labels cannot tell them apart"
    for field in ("arguments_for", "arguments_against"):
        for line in filter(None, map(str.strip, str(b.get(field) or "").split("\n"))):
            text, bar, source = line.rpartition("|")
            if not bar or not text.strip(): yield f"argument has no evidence label: {line!r}"
            elif source.strip() not in ("bill", "none"):
                for k in source.split(";"):
                    if k.strip() not in keys: yield f"argument points to a study that is not listed: {k.strip()!r}"


def check(bills, lookup):
    bad, slugs = [], [b.get("slug") for b in bills]
    for b in bills:
        say = lambda text: bad.append(f"{b.get('slug')}: {text}")
        if not re.fullmatch(r"[a-z0-9-]+", b.get("slug") or "") or slugs.count(b["slug"]) > 1: say("page name is missing, invalid or repeated")
        if b.get("topic") not in TOPICS: say("unknown topic")
        if b.get("stage") and b["stage"] not in STATUS: say("unknown stage")
        for s in str(b.get("similar_slugs") or "").split("\n"):
            if s.strip() and s.strip() not in slugs: say(f"similar bill {s!r} does not exist")
        if b.get("is_sample"): continue
        missing = [f for f in TEXT + ["congress", "introduced_year"] if not b.get(f)]
        if missing: say("missing " + ", ".join(missing))
        if not re.match(r"https://www\.congress\.gov/bill/\d+", b.get("congress_gov_url") or ""): say("official link must go to the bill's own Congress.gov page")
        try: parse_number(b.get("bill_number"))
        except ValueError as e: say(str(e))
        for p in evidence_problems(b): say(p)
        for s in b.get("studies") or []:
            problem = study_problem(s, lookup)
            if problem: say(f"study {s.get('title')!r} {problem}")
    return bad


if __name__ == "__main__":
    bills = json.loads((ROOT / "bills.json").read_text())
    links = [s.get("url") or "" for b in bills if not b.get("is_sample") for s in b.get("studies") or []]
    known = crossref_many(sorted({u.split("doi.org/")[1].lower() for u in links if "doi.org/" in u}))
    problems = check(bills, lambda doi: known.get(doi.lower()) or crossref(doi))
    for p in problems: print("PROBLEM", p)
    for b in bills:
        for s in [] if b.get("is_sample") else b.get("studies") or []:
            if "doi.org/" not in s.get("url", ""): print(f"CHECK BY HAND (no DOI): {b['slug']}: {s['title']} {s['url']}")
    print("Problems found." if problems else f"All {len(bills)} bills pass.")
    sys.exit(bool(problems))
