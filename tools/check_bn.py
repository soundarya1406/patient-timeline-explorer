"""Independent check of bn.js: brute-force the FULL joint distribution (all nodes, 2^20 states) with numpy and compare marginals.
Usage: python3 tools/check_bn.py"""
import json, os, random, subprocess, tempfile, numpy as np
s = open("data/bn_model.js").read(); M = json.loads(s[s.index("{"): s.rindex("}") + 1]); nodes = M["nodes"]; ids = [n["id"] for n in nodes]; k = len(ids); ix = {i: j for j, i in enumerate(ids)}
def joint():
    J = np.ones((2,) * k)
    for j, n in enumerate(nodes):
        if "parents" not in n: t = np.full((1,) * k, n["prior"])
        else:
            q = np.full((1,) * k, 1 - n["leak"])
            for p in n["parents"]:
                a = [1] * k; a[ix[p]] = 2; v = np.array([1.0, 1 - n["p"][p]]).reshape(a); q = q * v
            t = 1 - q
        tt = np.broadcast_to(t, (2,) * k)
        J = J * np.where(np.indices((2,) * k)[j] == 1, tt, 1 - tt)
    return J
J = joint(); print("joint sums to", round(float(J.sum()), 12))
def brute(ev):
    A = J
    for i, v in ev.items():
        idx = [slice(None)] * k; idx[ix[i]] = 1 - int(v); A = A.copy(); A[tuple(idx)] = 0
    Z = A.sum(); return {i: float(A.sum(axis=tuple(a for a in range(k) if a != ix[i]))[1] / Z) for i in ids}
rnd = random.Random(1); cases = []
for _ in range(80):
    pick = rnd.sample(ids, rnd.randint(0, 12)); cases.append({i: rnd.random() < .5 for i in pick})
with tempfile.TemporaryDirectory() as d:  # portable: no fixed /tmp path
    cf = os.path.join(d, "cases.json"); json.dump(cases, open(cf, "w"))
    js = json.loads(subprocess.check_output(["node", "-e", "const fs=require('fs');const M=new Function(fs.readFileSync('data/bn_model.js','utf8')+';return BN_MODEL')();const {bnInfer}=require('./bn.js');console.log(JSON.stringify(JSON.parse(fs.readFileSync(process.argv[1],'utf8')).map(e=>bnInfer(M,e))))", cf]))
worst = max(abs(js[c][i] - brute(cases[c])[i]) for c in range(len(cases)) for i in ids)
print(f"{len(cases)} random evidence sets x {k} nodes: largest difference between bn.js and brute force = {worst:.2e}"); assert worst < 1e-9; print("PASS")
