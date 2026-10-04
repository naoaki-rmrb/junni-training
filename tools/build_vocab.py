# 級別の語彙（中学教科書の単語一覧＋英検各級の「出た単語一覧」）から data/vocab_ext.js と data/usage.js を作る
# 使い方：python3 tools/build_vocab.py <素材のフォルダ>
import json, re, sys, glob, os, random
import openpyxl
SRC = sys.argv[1]
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, "..")
P = json.load(open(os.path.join(SRC, "posters.json"))) if os.path.exists(os.path.join(SRC, "posters.json")) else json.load(open("/tmp/claude-0/vocab/posters.json"))
LV = ["3","p2","2","p1","1"]; LVNAME = {"中学":"中学","3":"3級","p2":"準2級","2":"2級","p1":"準1級","1":"1級"}
def key(s): return re.sub(r"\s+"," ",str(s).replace("’","'").replace("‘","'").strip()).lower()
def cja(s):
    s = re.sub(r"(?<=[^\x00-\x7f])\s+(?=[^\x00-\x7f])", "", str(s)).replace("，","、").strip()
    return re.sub(r"\s+"," ",s)
# ---- 中学教科書の単語（V シート：1行＝1つの意味） ----
xl = sorted(glob.glob(os.path.join(SRC, "*.xlsx")))[0]
rows = list(openpyxl.load_workbook(xl, read_only=True)["V(修正１ 冊子)"].iter_rows(values_only=True))[1:]
POSMAP = {"名":"名詞","動":"動詞","形":"形容詞・副詞","副":"形容詞・副詞","前":"前置詞・接続詞など","接":"前置詞・接続詞など","代":"前置詞・接続詞など","助":"前置詞・接続詞など","冠":"前置詞・接続詞など","間":"前置詞・接続詞など"}
POSNAME = {"名":"名詞","動":"動詞","形":"形容詞","副":"副詞","前":"前置詞","接":"接続詞","代":"代名詞","助":"助動詞","冠":"冠詞","間":"間投詞"}
def lines(t):
    t = str(t or "").replace("\r","")
    ls = [x.strip() for x in t.split("\n") if x.strip()]
    if len(ls) == 1:
        ls = [x.strip() for x in re.split(r"\s{3,}|　{2,}", ls[0]) if x.strip()]
    return [re.sub(r"[ 　]+", " ", x) for x in ls]
def sense_clean(m):
    m = re.sub(r"^\s*\d+\s*[\.．]\s*", "", str(m or "").replace("\n"," ")).strip()
    return re.sub(r"[ 　]+", " ", m)
def short_ja(m):
    s = re.split(r"〔", m)[0] if not m.startswith("〔") else m   # 〔…の形で〕から先は使い方の補足なので、単語テストの訳には入れない
    s = re.sub(r"《[^》]*》|≪[^≫]*≫|〔[^〕]*〕", "", s)
    s = re.sub(r"\s+", " ", s).strip(" 　、")
    return s or m
JHS = {}   # key -> {en, pos(code), senses:[{pos, m, en[], ja[]}]}
# 例文の点検で見つかった誤りの修正（tools/usage_fixes.json：行番号 → 直した英文・和訳）
FIX = {}
if os.path.exists(os.path.join(here, "usage_fixes.json")):
    for f in json.load(open(os.path.join(here, "usage_fixes.json"), encoding="utf-8")): FIX[f["id"]] = f
for ri, r in enumerate(rows):
    if not r[1]: continue
    if ri in FIX:
        f = FIX[ri]; r = list(r)
        if f.get("fix_en"): r[5] = "\n".join(f["fix_en"])
        if f.get("fix_ja"): r[7] = "\n".join(f["fix_ja"])
        if f.get("sense_fix"): r[3] = f["sense_fix"]
        if f.get("pos_fix"): r[2] = f["pos_fix"]
    w = str(r[1]).strip(); pc = str(r[2] or "").strip()[:1]
    k = key(w)
    o = JHS.setdefault(k, {"en": w, "pos": pc, "senses": []})
    mnum = re.match(r"^\s*(\d+)\s*[\.．]", str(r[3] or ""))
    o["senses"].append({"pos": pc, "m": sense_clean(r[3]), "en": lines(r[5]), "ja": lines(r[7]), "n": int(mnum.group(1)) if mnum else 0, "i": len(o["senses"])})
# 意味の番号順にならべる（シートでは 10. 11. … が 1. より前に来ている語がある）
for o in JHS.values(): o["senses"].sort(key=lambda x: (x["pos"]!=o["pos"], x["n"], x["i"]))
print("中学", len(JHS), "語", sum(len(o["senses"]) for o in JHS.values()), "意味")
# ---- 英検の級 ----
appear = {}; meaning = {}
for lv in LV:
    for n, en, ja in P[lv]:
        if not en: continue
        k = key(en)
        appear.setdefault(k, [])
        if lv not in appear[k]: appear[k].append(lv)
        meaning.setdefault(k, (en.strip(), cja(ja)))
def level(k):
    if k in JHS: return "中学"
    return appear[k][0] if k in appear else None
# ---- 既存の単語（index.html の VOCAB） ----
html = open(os.path.join(root, "index.html"), encoding="utf-8").read()
vb = html[html.index("const VOCAB = ["):html.index("].map(([pos,en,ja,syn])")]
existing = set(key(m) for m in re.findall(r'\["[^"]+","([^"]+)","[^"]*"', vb))
def guess_pos(en, ja):
    if re.search(r"[.?!]$", en): return "会話表現"
    if " " in en.strip(): return "熟語"
    j = re.split(r"[、，／/]", ja)[0].strip()
    if j.endswith("する") or j.startswith("を") or j.startswith("に") or re.search(r"(う|く|ぐ|す|つ|ぬ|ぶ|む|る)$", j) and not j.endswith("い"): return "動詞"
    if re.search(r"(な|の|い|的)$", j): return "形容詞・副詞"
    if re.search(r"(に|く|と)$", j): return "形容詞・副詞"
    return "名詞"
ext = []   # [en, ja, pos, lv, lvs]
LVMAP = {} # 既存語の級：key -> [lv, lvs]
for k in sorted(set(JHS) | set(appear)):
    lv = level(k); lvs = "".join({"3":"3","p2":"P","2":"2","p1":"Q","1":"1"}[x] for x in appear.get(k, []))
    if k in existing: LVMAP[k] = [lv, lvs]; continue
    if k in JHS:
        o = JHS[k]
        ja = short_ja(o["senses"][0]["m"])
        ext.append([o["en"], ja, POSMAP.get(o["pos"], "名詞"), lv, lvs])
    else:
        en, ja = meaning[k]
        ext.append([en, ja, guess_pos(en, ja), lv, lvs])
from collections import Counter
print("新しい語", len(ext), Counter(x[3] for x in ext), "既存語の級", Counter(v[0] for v in LVMAP.values()))
# ---- 中学の語の解説（DICT 形式：[品詞, [意味…], 例文, 和訳, "", ""]） ----
def mark(text, w):
    forms = [w] if " " in w else [w, w+"s", w+"es", w+"ed", w+"d", w+"ing", (w[:-1]+"ies") if w.endswith("y") else w, (w[:-1]+"ied") if w.endswith("y") else w, (w[:-1]+"ing") if w.endswith("e") else w]
    for f in sorted(set(forms), key=len, reverse=True):
        m = re.search(r"(?<![A-Za-z])" + re.escape(f) + r"(?![A-Za-z])", text, re.I)
        if m: return text[:m.start()] + "*" + m.group(0) + "*" + text[m.end():], m.group(0)
    return None, None
DICT_X = {}
for k, o in JHS.items():
    senses = [s["m"] for s in o["senses"]]
    ex = exja = ""
    for s in o["senses"]:
        if s["en"]:
            t = " / ".join(("A: " if i==0 else "B: ") + x for i, x in enumerate(s["en"][:2]))
            mt, _ = mark(t, o["en"])
            ex = mt or t; exja = " / ".join(s["ja"][:2]); break
    DICT_X[o["en"]] = [POSNAME.get(o["pos"], ""), senses, ex, exja, "", ""]
# ---- 中学の使い方問題 ----
POOL = {
 "前": ["in","on","at","for","to","with","from","of","by","about","during","until","into","over","under","after","before","like","without","through"],
 "接": ["and","but","or","so","because","when","if","though","that","while","until","after","before","as"],
 "助": ["can","will","must","should","may","could","would","shall","might"],
 "代": ["it","they","them","this","that","these","those","something","anything","nothing","everyone","someone","one","all","each","both","another","other","mine","yours"],
 "動": ["get","take","make","have","go","come","give","keep","put","look","see","turn","run","call","leave","bring","hold","find","set","stand"],
}
usage = []
for k, o in JHS.items():
    w = o["en"]
    multi = len([s for s in o["senses"] if s["en"]]) >= 2
    for si, s in enumerate(o["senses"]):
        if len(s["en"]) < 1: continue
        en = " ".join(("A: " if i==0 else "B: ") + x for i, x in enumerate(s["en"][:2])) if len(s["en"])>=2 else s["en"][0]
        ja = "　".join(("A：" if i==0 else "B：") + x for i, x in enumerate(s["ja"][:2])) if len(s["ja"])>=2 else (s["ja"][0] if s["ja"] else "")
        pc = s["pos"]
        # ① 空所に入る語（同じ品詞のよく使う語から3つ）
        if pc in POOL and " " not in w:
            m = re.search(r"(?<![A-Za-z'])" + re.escape(w) + r"(?![A-Za-z'])", en, re.I)
            if m:
                cand = [x for x in POOL[pc] if x.lower() != w.lower() and not re.search(r"(?<![A-Za-z'])" + re.escape(x) + r"(?![A-Za-z'])", en, re.I)]
                random.seed(k + str(si)); ds = random.sample(cand, 3) if len(cand) >= 3 else cand
                word = m.group(0)
                fix = (lambda x: x[0].upper()+x[1:]) if word[0].isupper() else (lambda x: x)
                ch = [fix(word)] + [fix(x) for x in ds]; random.shuffle(ch)
                # 同じ語が2回出てくるときは両方とも空所にする（答えが見えてしまわないように）
                qq = re.sub(r"(?<![A-Za-z'])" + re.escape(w) + r"(?![A-Za-z'])", "（　　）", en, flags=re.I)
                usage.append({"t":"fill", "pc":pc, "w":w, "sense":s["m"], "q":qq, "en":en, "ja":ja, "ch":ch, "a":ch.index(fix(word))})
        # ② この語の意味はどれ？（同じ語のほかの意味から3つ）
        if multi:
            mt, form = mark(en, w)
            if mt:
                others = [x["m"] for j, x in enumerate(o["senses"]) if j != si and x["m"] != s["m"]]
                random.seed(k + "m" + str(si)); ds = random.sample(others, min(3, len(others)))
                ch = [s["m"]] + ds; random.shuffle(ch)
                usage.append({"t":"mean", "pc":pc, "w":w, "form":form, "sense":s["m"], "q":mt, "en":en, "ja":ja, "ch":ch, "a":ch.index(s["m"])})
print("使い方問題", len(usage), Counter((u["t"], u["pc"]) for u in usage))
os.makedirs(os.path.join(root, "data"), exist_ok=True)
with open(os.path.join(root, "data", "vocab_ext.js"), "w", encoding="utf-8") as f:
    f.write("// 級別の語彙（中学教科書の単語＋英検各級の出た単語）。tools/build_vocab.py で作る\n")
    f.write("// [英語, 日本語, 品詞, 級（いちばん低い段）, 出た英検の級（3=3級 P=準2級 2=2級 Q=準1級 1=1級）]\n")
    f.write("window.VOCAB_EXT = " + json.dumps(ext, ensure_ascii=False, separators=(",",":")) + ";\n")
    f.write("window.VOCAB_LV = " + json.dumps(LVMAP, ensure_ascii=False, separators=(",",":")) + ";\n")
    f.write("window.DICT_EXT = " + json.dumps(DICT_X, ensure_ascii=False, separators=(",",":")) + ";\n")
with open(os.path.join(root, "data", "usage.js"), "w", encoding="utf-8") as f:
    f.write("// 中学の単語の使い方問題（意味ごとの会話例文から）。tools/build_vocab.py で作る\n")
    f.write("window.USAGE_Q = " + json.dumps(usage, ensure_ascii=False, separators=(",",":")) + ";\n")
