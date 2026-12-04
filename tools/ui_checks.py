"""Browser checks. Needs:  pip install playwright  and  playwright install chromium.   Run: python3 tools/ui_checks.py"""
import random, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "tools"))
from verify import load, verify
URL = (ROOT / "index.html").as_uri(); results = []; errs = []
def check(name, ok, detail=""): results.append(ok); print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
def ignorable(m): return any(s in m for s in ("Failed to fetch", "net::", "ERR_FILE", "file:///api"))
P = load(str(ROOT / "data" / "dataset_v2.js")); py = [[[len(E), len(W)] for E, W in (verify(s, p["records"]) for s in p["summary"])] for p in P]
with sync_playwright() as pw:
    b = pw.chromium.launch(); ctx = b.new_context(viewport={"width": 1300, "height": 1000}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and not ignorable(m.text) else None)
    pg.goto(URL); pg.wait_for_selector("#svg")
    r = pg.evaluate("""(py)=>{let mism=0,total=0,fp=0;PATIENTS.forEach((p,i)=>{loadPatient(i);p.summary.forEach((s,j)=>{const v=verify(s);total++;if(v.E.length!==py[i][j][0]||v.W.length!==py[i][j][1])mism++;if(!s.seeded&&v.E.length)fp++})});return{mism,total,fp}}""", py)
    check("checker in the page agrees with tools/verify.py", r["mism"] == 0, f'{r["total"]} statements'); check("no true summary statement is flagged by the checker", r["fp"] == 0)
    n = pg.evaluate("()=>{let k=0;for(const v of ['T','C','L','H','B']){view=v;for(let i=0;i<PATIENTS.length;i++){loadPatient(i);render();k++}}view='T';loadPatient(8);render();return k}"); check("every patient renders in every view", n == 5 * len(P), f"{n} combinations")
    pg.select_option("#psel", index=8); pg.wait_for_selector("#svg"); bad = 0; tot = 0
    for i in range(len(P)):
        pg.select_option("#psel", index=i); pg.wait_for_selector("#svg")
        for id_ in [e.get_attribute("data-id") for e in pg.query_selector_all("#svg path[data-id*='-E']")][:3]:  # re-find by id: the chart re-renders after each click
            el = pg.query_selector(f"#svg path[data-id='{id_}']"); el.scroll_into_view_if_needed(); bx = el.bounding_box(); pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2); tot += 1; bad += id_ not in pg.inner_text("#det")
    check("clicking a visit triangle opens that record", bad == 0, f"{tot} clicks")
    pg.select_option("#psel", index=8); pg.wait_for_selector("#svg"); pg.evaluate("document.getElementById('svg').scrollIntoView({block:'center'})"); bx = pg.query_selector("#svg").bounding_box(); y = bx["y"] + 8
    pg.mouse.move(bx["x"] + bx["width"] * .4, y); pg.mouse.down(); pg.mouse.move(bx["x"] + bx["width"] * .65, y, steps=5); pg.mouse.up(); pg.wait_for_timeout(120)
    band = pg.query_selector("#svg rect[pointer-events='none']"); check("dragging a period draws the selection band and filters the summary", band is not None and "Selected period" in pg.inner_text("#sumP"))
    pg.click("#clrP"); pg.fill("#anT", "ui check annotation"); pg.click("#anAdd"); pg.wait_for_selector("[data-del]"); pg.reload(); pg.wait_for_selector("#svg"); pg.select_option("#psel", index=8); pg.wait_for_selector("#svg")
    check("an annotation survives a page reload", len(pg.query_selector_all("[data-del]")) >= 1)
    while pg.query_selector("[data-del]"): pg.click("[data-del]")
    check("annotations can be deleted", pg.query_selector("[data-del]") is None)
    rnd = random.Random(7); kinds = ["patient", "view", "marker", "brush", "summary", "check", "bn", "key"]
    for _ in range(150):
        k = rnd.choice(kinds)
        try:
            if k == "patient": pg.select_option("#psel", index=rnd.randrange(len(P)))
            elif k == "view": pg.click(rnd.choice(["#vT", "#vC", "#vL", "#vH", "#vB"]))
            elif k == "marker":
                els = pg.query_selector_all("#svg [data-id]")
                if els: el = rnd.choice(els); el.scroll_into_view_if_needed(); bx = el.bounding_box(); bx and pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
            elif k == "brush":
                svg = pg.query_selector("#svg")
                if svg:
                    pg.evaluate("document.getElementById('svg').scrollIntoView({block:'center'})"); bx = svg.bounding_box(); a = rnd.uniform(.2, .6); pg.mouse.move(bx["x"] + bx["width"] * a, bx["y"] + 8); pg.mouse.down(); pg.mouse.move(bx["x"] + bx["width"] * (a + .2), bx["y"] + 8, steps=3); pg.mouse.up()
            elif k == "summary":
                els = pg.query_selector_all("li.tl, [data-cite]")
                if els: rnd.choice(els).click(force=True)
            elif k == "check":
                els = pg.query_selector_all("input[type=checkbox]:visible")
                if els: rnd.choice(els).click(force=True)
            elif k == "bn":
                s = pg.query_selector_all("select[data-n]")
                if s: rnd.choice(s).select_option(rnd.choice(["auto", "1", "0", "u"]))
            else: pg.keyboard.press(rnd.choice(["Tab", "Enter", "Space"]))
        except Exception as ex:
            m = str(ex).split("\n")[0]
            if not any(s in m for s in ("Timeout", "detached", "not visible", "intercepts", "outside of the viewport")): errs.append(m[:120])
    check("150 random interactions leave no page or console errors", not errs, "; ".join(errs[:3])); b.close()
print(f"\n{sum(results)}/{len(results)} browser checks passed"); sys.exit(0 if all(results) else 1)
