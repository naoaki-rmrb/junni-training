# かたまり和訳の問題（out*.json）を検査して data/kata.js に書き出す
import json, glob, re, sys
items = []
pat = sys.argv[2] if len(sys.argv) > 2 else "out"
for f in sorted(glob.glob(sys.argv[1] + "/" + pat + "*.json")): items += json.load(open(f))
bad = []
for x in items:
    en = re.sub(r"[.?!]$", "", x["en"]); n = len(x["chunks"])
    if " ".join(c["en"] for c in x["chunks"]) != en: bad.append((x["id"], "join"))
    for c in x["chunks"]:
        opts = [c["ja"]] + [d[0] for d in c["dis"]]
        if len(c["dis"]) != 3 or len(set(opts)) != 4: bad.append((x["id"], "dis", c["en"]))
    for o in x["orders"]:
        if sorted(o) != list(range(n)): bad.append((x["id"], "order"))
    if any(not (0 <= s < n) for s in x["stops"]): bad.append((x["id"], "stops"))
ja = lambda x: "".join(x["chunks"][k]["ja"] + ("。" if k in x["stops"] else "") for k in x["orders"][0]) + "。"
seen = {}
for x in items:
    j = ja(x)
    if j in seen: bad.append((x["id"], "dup", seen[j]))
    seen[j] = x["id"]
print(len(items), "items;", bad or "OK")
out = [{k: x[k] for k in ("id","cat","en","chunks","orders","stops")} for x in items]
open("data/kata.js", "w").write("// かたまり和訳（tools/kata/build_kata.py で生成）\nwindow.KATA_Q = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
