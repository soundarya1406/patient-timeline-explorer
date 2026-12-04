"""Stronger checker + omission check for chart summaries (same logic as the page's verify()/coverage()).
Usage: python3 tools/verify.py data/dataset_v2.js
       python3 tools/verify.py data/dataset_v2.js --json   (machine-readable, used for testing)"""
import datetime as dt, json, re, sys
ISO = re.compile(r"\d{4}-\d{2}-\d{2}"); NUM = re.compile(r"\d+(?:\.\d+)?")
CAUSAL = re.compile(r"\b(caus\w*|due to|because|led to|leading to|resulted in|likely|probably|suggest\w*|indicat\w*)\b", re.I)
REL = re.compile(r"\b(overlap\w*|coincid\w*|after|before|following)\b", re.I)
STOP = set("the this that these those there latest most recent current currently active both between during since despite however patient overall compared january february march april may june july august september october november december monday tuesday wednesday thursday friday saturday sunday medications medication visit visits labs lab result results level levels value values test tests rose fell remained stayed returned peaked started stopped from with over after before following kidney function".split())
MON = r"(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)"
DMY = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+" + MON + r"\.?,?\s+(\d{4})\b", re.I); MDY = re.compile(r"\b" + MON + r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", re.I)
QUOTE = re.compile(r"[\u201c\"]([^\u201d\"]{12,}?)[\u201d\"]")
HI_RX = re.compile(r"\b(?:peaked at|peak of|highest(?: was| at| value was| result was)?)\s*(\d+(?:\.\d+)?)", re.I); LO_RX = re.compile(r"\b(?:was lowest at|lowest(?: was| at| value was| result was)?)\s*(\d+(?:\.\d+)?)", re.I)
def written_dates(t):
    """Dates written out ('1 July 2026', 'July 1, 2026', '1 Jul 2026') converted to ISO so they can be checked like ISO dates."""
    out = []
    def iso(y, mon, d):
        try: return dt.date(int(y), ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"].index(mon[:3].lower()) + 1, int(d)).isoformat()
        except ValueError: return None
    for m in DMY.finditer(t): out.append(iso(m.group(3), m.group(2), m.group(1)))
    for m in MDY.finditer(t): out.append(iso(m.group(3), m.group(1), m.group(2)))
    return [d for d in out if d]
def normq(s): return re.sub(r"\s+", " ", s.lower()).strip(" .,;:")
def ascii_alpha(c): return c.isascii() and c.isalpha()
def ascii_alnum(c): return c.isascii() and c.isalnum()
def load(path):
    s = open(path, encoding="utf-8").read(); return json.loads(s[s.index("["): s.rindex("]") + 1])
def has_range(r): return isinstance(r.get("lo"), (int, float)) and isinstance(r.get("hi"), (int, float))
def out(r): return r["type"] == "lab" and has_range(r) and (r["value"] < r["lo"] or r["value"] > r["hi"])
def is_cond(r): return r["type"] == "event" and "-D" in r["id"]
def key(r):
    if r["type"] == "lab": return r["name"].lower() if len(r["name"]) > 3 else None
    if r["type"] == "med":
        w = r["name"].lower().split(" ")[0]; return w if len(w) > 4 else None
def verify(s, R, v=2):  # v=1 is the original checker; v=2 adds the checks described in the README (identical to v1 until they are added)
    by = {r["id"]: r for r in R}; E, W, cr = [], [], []
    if not s["c"]: W.append(("no source", "No record is cited."))
    for c in s["c"]:
        r = by.get(c["id"])
        if not r: E.append(("invented record", f'{c["id"]} is not in the chart')); continue
        cr.append(r)
        if "v" in c and c["v"] != r.get("value"): E.append(("wrong value", f'cites {c["v"]}, but {c["id"]} is {r.get("value")}'))
    t = s["t"]; tl = re.sub(r"\s+", " ", t.lower())  # odd spacing or line breaks must not hide a name
    facts = " ".join(" ".join([r["name"], r.get("dose", ""), r.get("unit", ""), r.get("note", ""), r.get("text", ""), r.get("complaint", "")]) for r in cr); fn = NUM.findall(facts)
    for d in ISO.findall(t) + (written_dates(t) if v >= 2 else []):
        if not any(r["date"] == d or r.get("end") == d for r in cr): E.append(("unsupported detail", f"date {d} is not in a cited record"))
    for n in NUM.findall(ISO.sub("", MDY.sub("", DMY.sub("", t))) if v >= 2 else ISO.sub("", t)):
        if not any(r.get("value") == float(n) for r in cr) and not any(float(x) == float(n) for x in fn): E.append(("unsupported detail", f"number {n} is not in a cited record"))
    ft = " ".join(" ".join([r.get("dose") or "", r.get("note") or "", r.get("text") or "", r.get("complaint") or "", (r["name"] if v >= 2 and r["type"] != "lab" else "")]) for r in cr).lower(); tl2 = tl
    for k in sorted({key(r) for r in R if key(r)}, key=len, reverse=True):  # longest names first, so "hemoglobin a1c" is not read as "hemoglobin"
        if k in tl2:
            if not any(key(r) == k for r in cr) and k not in ft: E.append(("unsupported detail", f'"{k}" is mentioned but no cited record is about it'))
            tl2 = tl2.replace(k, " ")
    vocab = {w for r in R for w in re.findall(r"[a-z]{4,}", " ".join([r["name"], r.get("note") or "", r.get("text") or "", r.get("complaint") or "", r.get("dose") or "", r.get("unit") or ""]).lower())}
    flagged = set()
    for m in re.finditer(r"\b[A-Z][a-z]{3,}\b", t):
        w = m.group()
        if w in flagged or w.lower() in vocab or w.lower() in STOP: continue
        if v >= 2:  # a capitalised lead-in word followed by a comma ("Notably, ...") is not read as a drug name
            pre = t[:m.start()]
            if (not pre.strip() or re.search(r"[.!?;:]\s*$", pre)) and re.match(r"\s*,", t[m.end():m.end() + 5]): continue
        flagged.add(w); E.append(("unsupported detail", f'"{w}" does not appear in the chart'))
    labs = [r for r in cr if r["type"] == "lab" and has_range(r)]
    if re.search(r"\b(above|higher than|elevated)\b", t, re.I) and re.search(r"range|normal|limit", t, re.I) and labs and not any(r["value"] > r["hi"] for r in labs): E.append(("wrong claim", "says above range, but the cited result is not above range"))
    if re.search(r"\b(below|lower than)\b", t, re.I) and re.search(r"range|normal", t, re.I) and labs and not any(r["value"] < r["lo"] for r in labs): E.append(("wrong claim", "says below range, but the cited result is not below range"))
    if re.search(r"\bwithin\b", t, re.I) and re.search(r"range|normal", t, re.I) and any(out(r) for r in labs): E.append(("wrong claim", "says within range, but a cited result is outside range"))
    for n in {r["name"] for r in cr if r["type"] == "lab"}:
        al = sorted((q for q in R if q["name"] == n and q["type"] == "lab"), key=lambda q: q["date"]); mine = [r for r in cr if r["name"] == n]; vs = [q["value"] for q in al]
        if re.search(r"\b(peak\w*|highest|maximum|max)\b", t, re.I) and not any(r["value"] >= max(vs) for r in mine): E.append(("wrong claim", f"no cited {n} result is the highest"))
        if re.search(r"\b(lowest|minimum|nadir)\b", t, re.I) and not any(r["value"] <= min(vs) for r in mine): E.append(("wrong claim", f"no cited {n} result is the lowest"))
        if re.search(r"\b(latest|most recent|last|current)\b", t, re.I) and not any(r["id"] == al[-1]["id"] for r in mine): E.append(("wrong claim", f"no cited {n} result is the latest"))
    if v >= 2:
        done = set()  # "peaked at 2.3" / "the lowest was 3.1": the number named must really be the highest / lowest result of that lab
        for rx, which in ((HI_RX, "highest"), (LO_RX, "lowest")):
            for m in rx.finditer(t):
                val = float(m.group(1))
                for r in cr:
                    if r["type"] != "lab" or r["value"] != val or (which, val, r["name"]) in done: continue
                    done.add((which, val, r["name"])); vs = [q["value"] for q in R if q["type"] == "lab" and q["name"] == r["name"]]
                    if (val < max(vs)) if which == "highest" else (val > min(vs)): E.append(("wrong claim", f'{val} is not the {which} {r["name"]} result'))
        fl = facts.lower(); low = tl; seen_u = set()  # a unit named in the sentence must belong to a cited result
        for u in sorted({r["unit"] for r in R if r["type"] == "lab" and r.get("unit")}, key=len, reverse=True):
            ul = u.lower(); i = 0
            while True:
                j = low.find(ul, i)
                if j < 0: break
                pre = low[j - 1] if j > 0 else " "; post = low[j + len(ul)] if j + len(ul) < len(low) else " "
                if not ascii_alpha(pre) and not (ascii_alnum(post) or post == "/"):
                    if ul not in fl and ul not in seen_u: seen_u.add(ul); E.append(("unsupported detail", f"unit {u} is not in a cited record"))
                    low = low[:j] + " " * len(ul) + low[j + len(ul):]
                i = j + len(ul)
        blob = normq(" ".join(" ".join([r.get("text") or "", r.get("note") or "", r.get("complaint") or ""]) for r in cr))
        for q in QUOTE.findall(t):  # a quotation must appear word for word in a cited record
            if normq(q) not in blob: E.append(("altered quote", "quoted text does not appear in a cited record"))
    if CAUSAL.search(t): W.append(("interpretation", "Contains causal or interpretive wording that the record does not state."))
    if REL.search(t): W.append(("relationship", "Describes how events relate in time; check it against the dates."))
    return E, W
def coverage(R, ok):
    cited = {c["id"] for s in ok for c in s["c"]}; items = []
    for n in dict.fromkeys(r["name"] for r in R if r["type"] == "lab"):
        l = sorted((r for r in R if r["name"] == n), key=lambda r: r["date"])[-1]
        if out(l): items.append(dict(id=l["id"], t=f'Latest {n} {l["value"]} {l["unit"]} (outside {l["lo"]}-{l["hi"]})', any=[l["id"]]))
    act = [r for r in R if r["type"] == "med" and not r.get("end")]
    if act: items.append(dict(id=act[0]["id"], t=f"{len(act)} active medication(s)", any=[r["id"] for r in act]))
    ev = sorted((r for r in R if r["type"] == "event" and not is_cond(r)), key=lambda r: r["date"])
    if ev: items.append(dict(id=ev[-1]["id"], t=f'Most recent visit: {ev[-1]["name"]} ({ev[-1]["date"]})', any=[ev[-1]["id"]]))
    for i in items: i["hit"] = any(x in cited for x in i["any"])
    return items
def check_patient(p):
    res = [(s, *verify(s, p["records"])) for s in p["summary"]]; ok = [s for s, E, W in res if not E]
    return res, coverage(p["records"], ok)
if __name__ == "__main__":
    P = load(sys.argv[1]); tally = {}
    if "--json" in sys.argv:
        print(json.dumps([[[len(E), len(W)] for _, E, W in check_patient(p)[0]] for p in P])); sys.exit()
    for p in P:
        res, cov = check_patient(p); bad = [x for x in res if x[1]]
        for _, E, _w in res:
            for e in E: tally[e[0]] = tally.get(e[0], 0) + 1
        print(f'{p["id"]}: {len(bad)}/{len(res)} statements flagged | coverage {sum(i["hit"] for i in cov)}/{len(cov)}')
    print("failure types:", tally)
