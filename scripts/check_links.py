"""Weekly: reports links on real bills that are definitely gone (404 or 410).
Many sites refuse automated visits, so any other answer is not treated as broken."""
import json, sys, urllib.error, urllib.request
from pathlib import Path


def gone(url):
    try:
        urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 BillBrief link check"}), timeout=20).close()
    except urllib.error.HTTPError as e:
        return e.code in (404, 410)
    except OSError:
        pass
    return False


if __name__ == "__main__":
    bills = json.loads((Path(__file__).resolve().parent.parent / "bills.json").read_text())
    links = [(b["slug"], u) for b in bills if not b.get("is_sample")
             for u in [b.get("congress_gov_url"), b.get("legiscan_url"), *(s.get("url") for s in b.get("studies") or [])] if u]
    broken = [x for x in links if gone(x[1])]
    for slug, url in broken: print("BROKEN LINK", slug, url)
    print(f"Checked {len(links)} links, {len(broken)} broken.")
    sys.exit(bool(broken))
