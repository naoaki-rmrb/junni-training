# 世界遺産すごろくの説明データ（/tmp/claude-0/wh/*.json）を data/heritage.js にまとめる
import json, sys, glob
sites = []
for f in sys.argv[1:]: sites += json.load(open(f))
keys = ["id","name","nameEn","country","flag","region","lat","lon","year","type","icon","catch","trivia","history","en","src"]
ids = set()
for s in sites:
    assert all(k in s for k in keys), s.get("name"); assert s["id"] not in ids; ids.add(s["id"])
    assert len(s["trivia"]) == 3 and s["type"] in ("文化","自然","複合")
out = [{k: s[k] for k in keys} for s in sites]
open("data/heritage.js","w").write("// 世界遺産すごろくの説明（出典：UNESCO 世界遺産センター https://whc.unesco.org/ ）。tools/world/build_heritage.py で生成\nwindow.WH_SITES = " + json.dumps(out, ensure_ascii=False, separators=(",",":")) + ";\n")
from collections import Counter; print(len(out), Counter(s["region"] for s in out))
