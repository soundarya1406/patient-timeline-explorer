"""Tests for the note extractor and the summarizer. Run: python3 tools/test_rulesum.py"""
import json, sys
sys.path.insert(0, "tools")
from rulesum import cue_sentences, summarize, BUDGET
from verify import verify
T = lambda s: [c for c, _ in cue_sentences(s)]
cases = [("Reports taking over-the-counter ibuprofen most days for knee pain.", ["otc"]), ("Takes OTC ibuprofen at night.", ["otc"]), ("Penicillin allergy (rash) noted.", ["allergy"]),
         ("No known drug allergies.", []), ("Allergies: none.", []), ("Denies over-the-counter medication use.", []), ("Patient is not allergic to latex.", []), ("Denies chest pain.", []),
         ("Feels well. Penicillin allergy noted. No fever.", ["allergy"]), ("Takes no over-the-counter drugs.", []), ("Allergic to sulfa drugs.", ["allergy"])]
bad = [(t, T(t), e) for t, e in cases if T(t) != e]
for t, got, exp in bad: print("FAIL:", t, "->", got, "expected", exp)
print(f"negation and cue tests: {len(cases)-len(bad)}/{len(cases)} pass")
P = json.load(open("data/dataset_v2.json")); errors = 0; n = 0; over = 0; nondet = 0
for p in P:
    S = summarize(p); n += len(S); over += len(S) > BUDGET; nondet += S != summarize(p)
    for s in S:
        E, W = verify(s, p["records"])
        if E: errors += 1; print("NOT VERIFIED:", p["id"], s["t"][:90], E[:2])
print(f"{n} statements across {len(P)} patients: {errors} fail the checker | over budget: {over} | not deterministic: {nondet}")
assert not bad and not errors and not over and not nondet; print("PASS")
