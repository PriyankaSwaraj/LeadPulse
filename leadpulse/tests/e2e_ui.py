"""End-to-end test: real browser -> real API -> real model. Needs the server running on :8000.
    pip install playwright && playwright install chromium
    python tests/e2e_ui.py
"""
import json, urllib.request
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:8000/"
SEED = [("Rohit Mehra","Real estate","Above ₹1Cr","Referral",2,0.82,14),("Anjali Verma","Finance","₹50L–1Cr","Website form",4,0.66,9),
 ("Suresh Iyer","Real estate","₹50L–1Cr","Property portal",9,0.4,6),("Neha Kapoor","Finance","₹20L–50L","Referral",6,0.55,7),
 ("Imran Sheikh","Real estate","₹20L–50L","Website form",15,0.3,4),("Pooja Nair","Finance","Under ₹20L","Cold campaign",24,0.12,2),
 ("Karan Malhotra","Finance","Above ₹1Cr","Website form",11,0.48,8),("Deepa Rao","Real estate","Under ₹20L","Cold campaign",31,0.05,1)]
def api(path, body):
    r = urllib.request.Request(BASE.rstrip("/") + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r))
leads = [dict(industry=i, budget=b, source=s, days=d, open=o, pages=p) for _, i, b, s, d, o, p in SEED]
truth = {n[0]: r["score"] for n, r in zip(SEED, api("/api/leads/score-batch", {"leads": leads})["results"])}
res = []
def T(id, desc, ok, detail=""): res.append((id, desc, bool(ok), detail))

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1360, "height": 820}); pg.goto(BASE); pg.wait_for_selector(".lead")
    names = pg.locator(".lead .nm").all_inner_texts(); shown = [int(x) for x in pg.locator(".lead .sc").all_inner_texts()]
    T("E1", "Ranked list loads 8 leads sorted by model score", len(shown) == 8 and shown == sorted(shown, reverse=True), str(shown))
    T("E2", "Every score on screen equals what the API returns for that lead", all(truth[n] == s for n, s in zip(names, shown)))
    hot = sum(s >= 70 for s in shown)
    T("E3", "Heading hot count matches scores of 70 or more", pg.locator(".queue h1").inner_text().startswith(f"{hot} hot lead"), pg.locator(".queue h1").inner_text())
    pg.locator(".lead").nth(1).click()
    T("E4", "Detail pane shows the six model factors", pg.locator(".factors li").count() == 6)
    pg.get_by_role("button", name="Hot", exact=False).first.click(); rows = pg.locator(".lead")
    T("E5", "Hot filter shows only hot leads", rows.count() == hot and all("t-hot" in rows.nth(i).get_attribute("class") for i in range(rows.count())))
    pg.get_by_role("button", name="All", exact=False).first.click(); pg.fill("input[type=search]", "rohit")
    T("E6", "Search narrows to one lead", pg.locator(".lead").count() == 1); pg.fill("input[type=search]", "")
    pg.get_by_role("button", name="Score a new lead").click(); pg.fill('input[placeholder="e.g. Aarav Singh"]', "Aarav Singh")
    pg.wait_for_function("document.querySelector('.preview .tag').textContent.includes('lead')")
    s1 = pg.locator(".preview .rn").text_content()
    pg.select_option("select >> nth=1", "Above ₹1Cr"); pg.select_option("select >> nth=2", "Referral")
    pg.wait_for_function("(v)=>document.querySelector('.preview .rn').textContent!==v", arg=s1); s2 = pg.locator(".preview .rn").text_content()
    T("E7", "Live preview score comes from the model and changes with inputs", s1 != s2, f"{s1} -> {s2}")
    expect = api("/api/leads/score", dict(industry="Real estate", budget="Above ₹1Cr", source="Referral", days=7, open=0.4, pages=5))["score"]
    T("E8", "Preview score equals the API score for the same inputs", int(s2) == expect, f"{s2} vs {expect}")
    pg.get_by_role("button", name="Add to ranked list").click(); pg.wait_for_selector(".lead")
    T("E9", "Added lead appears in the ranked list with a toast", pg.locator(".lead", has_text="Aarav Singh").count() == 1 and pg.locator(".toast").inner_text() == "Lead added")
    pg.get_by_role("button", name="Mark as contacted").click()
    T("E10", "Mark as contacted disables the button", pg.get_by_role("button", name="Contacted", exact=True).is_disabled())
    m = b.new_page(viewport={"width": 390, "height": 800}); m.goto(BASE); m.wait_for_selector(".lead")
    T("E11", "Mobile: detail hidden until a lead is tapped", not m.locator(".detail").is_visible())
    m.locator(".lead").first.click(); m.get_by_role("button", name="All leads").click()
    T("E12", "Mobile: back returns to the list", m.locator(".queue").is_visible())
    d = b.new_page(viewport={"width": 1360, "height": 820}); d.route("**/api/**", lambda r: r.abort()); d.goto(BASE); d.wait_for_timeout(1500)
    T("E13", "Service down: UI says so and shows no invented scores", "not reachable" in d.locator("h1").inner_text() and d.locator(".lead").count() == 0)
    pg.get_by_role("button", name="Ranked leads").click(); pg.locator(".lead").first.click(); pg.screenshot(path="/tmp/e2e_ranked.png")
    b.close()
for r in res: print(r[0], "PASS" if r[2] else "FAIL", r[1], r[3])
print(sum(r[2] for r in res), "/", len(res))
