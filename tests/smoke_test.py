"""Opens the site in a real browser. Run from the project folder: python3 tests/smoke_test.py"""
import functools, http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/"
MOCK = """const D={};let cb;const snap=()=>cb&&cb({docs:Object.values(D).map(v=>({data:()=>v}))});
window.claude={use:async n=>({doc:p=>({set:async v=>{D[p]=v;snap()}}),collection:()=>({onSnapshot:f=>{cb=f;snap()}})})}"""

def same(got, want, what):
    assert got == want, f"{what}: expected {want!r}, got {got!r}"
    print("ok", what)

real = {"slug": "t", "title": "Test Act", "bill_number": "S. 832", "congress": 119, "introduced_year": 2025, "topic": "health",
        "one_sentence_summary": "x", "congress_gov_url": "https://www.congress.gov/", "last_checked": "2026-12-01", "studies": []}
def facts(stage): return {"t": {"stage": stage, "status": stage, "timeline": "March 4, 2025 | Did <b>something</b>", "status_checked": "2026-12-25"}}

with sync_playwright() as p:
    exe = "/opt/pw-browsers/chromium"
    b = p.chromium.launch(executable_path=exe if os.path.exists(exe) else None)
    errors = []
    def page(**kw):
        c = b.new_page(viewport={"width": 1000, "height": 900}, **kw); c.on("pageerror", lambda e: errors.append(str(e))); return c
    # The shipped site
    c = page(); c.add_init_script(MOCK); rows = c.locator("table.list tbody tr")
    bills = json.loads((ROOT / "bills.json").read_text())
    c.goto(URL); rows.first.wait_for()
    same(rows.count(), len(bills), "all bills listed")
    c.fill("#q", bills[0]["title"]); same(rows.count(), 1, "search"); c.fill("#q", "")
    c.click("[data-f=topic][data-v=tax]"); same(rows.count(), sum(x["topic"] == "tax" for x in bills), "topic filter")
    c.goto(URL + "#bill-" + bills[0]["slug"]); c.wait_for_selector("#cites"); c.click("[data-style=mla]")
    same(c.inner_text("#cites").startswith("United States, Congress."), True, "MLA citation")
    n = sum(len(bills[0][k].split("\n")) for k in ("arguments_for", "arguments_against"))
    same(c.locator(".ev").count(), n, "every argument has an evidence label")
    same("What the research says" in c.inner_text("main") and "|" not in c.inner_text("main"), True, "research box shown, label codes hidden")
    c.locator("[data-study]").first.click(); same(c.evaluate("document.activeElement.id").startswith("study"), True, "label jumps to its study")
    c.set_viewport_size({"width": 360, "height": 740})
    same(c.evaluate("document.documentElement.scrollWidth"), 360, "bill page fits a phone")
    c.goto(URL + "#home"); rows.first.wait_for()
    same(c.evaluate("document.documentElement.scrollWidth"), 360, "home page fits a phone")
    c.goto(URL + "#report"); same(c.locator("main a[href^='mailto:']").count(), 1, "error page shows an email link")
    c.goto(URL + "#editor"); c.click("#new")
    for k, v in {"title": "My <b>Test</b> Act", "bill_number": "H.R. 9", "introduced_year": "2025", "one_sentence_summary": "x", "congress_gov_url": "https://www.congress.gov/"}.items(): c.fill("#f-" + k, v)
    c.click("#save"); c.wait_for_url("**#bill-*"); c.wait_for_selector("#cites")
    same(c.inner_text("main h1"), "H.R. 9: My <b>Test</b> Act", "editor saves, and shows typed code as text")
    # Automatic facts and expiry, on made-up data at chosen dates
    def at(day, stage, status_ok=True):
        c = page(); c.clock.set_fixed_time(day)
        c.route("**/bills.json", lambda r: r.fulfill(json=[real]))
        c.route("**/status.json", lambda r: r.fulfill(json=facts(stage)) if status_ok else r.fulfill(status=404))
        c.goto(URL + "#bill-t"); c.wait_for_selector("#cites"); return c
    c = at("2026-12-26T12:00:00Z", "committee"); t = c.inner_text("main")
    same("Did <b>something</b>" in t and "December 25, 2026" in t and "Expired" not in t, True, "automatic facts shown")
    same(c.locator("#edlink").is_visible(), False, "editor link hidden where it cannot save")
    c = at("2027-01-04T12:00:00Z", "committee")
    same("ended on January 3, 2027" in c.inner_text("main"), True, "expired notice")
    c.goto(URL + "#home"); c.click("[data-v=expired]"); same(c.locator("table.list tbody tr").count(), 1, "expired filter")
    same("Expired." in at("2027-01-04T12:00:00Z", "passed-both").inner_text("main"), False, "bill awaiting signature not expired")
    same("Expired." in at("2028-01-04T12:00:00Z", "law").inner_text("main"), False, "law never expires")
    same("Test Act" in at("2026-12-26T12:00:00Z", "law", False).inner_text("main"), True, "works if status.json is missing")
    same(errors, [], "no page errors")
    b.close()
