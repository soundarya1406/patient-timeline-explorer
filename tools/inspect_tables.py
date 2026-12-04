"""Describes a folder of CSV files so you can judge whether it fits this project. Standard library only.
Usage: python3 tools/inspect_tables.py path/to/folder     (paste the output back to me)"""
import csv, re, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path
csv.field_size_limit(10**7); ISO = re.compile(r"^\d{4}-\d{2}-\d{2}")
def kind(v):
    if v == "": return None
    if ISO.match(v): return "date"
    try: float(v); return "number"
    except ValueError: return "text"
def main(folder):
    tables = {}
    for f in sorted(Path(folder).glob("*.csv")):
        rows = list(csv.DictReader(open(f, encoding="utf-8-sig", newline=""))); tables[f.name] = rows
        print(f"\n=== {f.name}: {len(rows):,} rows, {len(rows[0]) if rows else 0} columns")
        for c in (rows[0].keys() if rows else []):
            vals = [r[c] for r in rows]; ks = Counter(k for k in map(kind, vals[:5000]) if k); k = ks.most_common(1)[0][0] if ks else "empty"; nn = sum(v == "" for v in vals) / len(vals)
            extra = ""
            if k == "number":
                nums = [float(v) for v in vals if kind(v) == "number"]; extra = f"min {min(nums):g}, median {st.median(nums):g}, max {max(nums):g}"
            elif k == "date":
                d = sorted(v[:10] for v in vals if v); extra = f"{d[0]} to {d[-1]}"
            else:
                cnt = Counter(vals); extra = f"{len(cnt):,} distinct" + (": " + ", ".join(f"{a} ({b:,})" for a, b in cnt.most_common(8)) if len(cnt) <= 40 else f"; e.g. {', '.join(list(cnt)[:3])}")
            print(f"  {c:28s} {k:7s} missing {nn*100:4.1f}%  {extra[:150]}")
    ids = defaultdict(list)
    for t, rows in tables.items():
        for c in (rows[0].keys() if rows else []): ids[c].append(t)
    print("\n=== Columns shared between files (likely keys):", {c: ts for c, ts in ids.items() if len(ts) > 1 and re.search(r"id|key|code", c, re.I)})
    for t, rows in tables.items():
        pc = next((c for c in (rows[0].keys() if rows else []) if re.fullmatch(r"(patient|pat|subject)[_ ]?id|id_patient", c, re.I)), None)
        if pc and len(set(r[pc] for r in rows)) > 1:
            n = Counter(r[pc] for r in rows).values(); print(f"{t}: {len(n):,} patients, records per patient min {min(n)}, median {st.median(n):g}, max {max(n)}")
if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else ".")
