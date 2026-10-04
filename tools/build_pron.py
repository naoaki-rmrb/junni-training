# 発音記号（米音）と音節区切り（アクセント付き）を作る：CMU 発音辞書＋pyphen。data/pron.js に出力
# 使い方：python3 tools/build_pron.py （index.html と data/vocab_ext.js の語すべて）
import json, re, os, cmudict, pyphen
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, "..")
CMU = cmudict.dict(); HY = pyphen.Pyphen(lang="en_US", left=1, right=2)
V = {"AA":"ɑ","AE":"æ","AH":"ʌ","AO":"ɔ","AW":"aʊ","AY":"aɪ","EH":"ɛ","ER":"ər","EY":"eɪ","IH":"ɪ","IY":"iː","OW":"oʊ","OY":"ɔɪ","UH":"ʊ","UW":"uː"}
C = {"B":"b","CH":"tʃ","D":"d","DH":"ð","F":"f","G":"g","HH":"h","JH":"dʒ","K":"k","L":"l","M":"m","N":"n","NG":"ŋ","P":"p","R":"r","S":"s","SH":"ʃ","T":"t","TH":"θ","V":"v","W":"w","Y":"j","Z":"z","ZH":"ʒ"}
VOW = "aeiouyɑæʌɔɛəɪʊ"
ACUTE = {c: (c + "\u0301") for c in VOW}; ACUTE.update({"a":"á","e":"é","i":"í","o":"ó","u":"ú","y":"ý","æ":"ǽ"})
GRAVE = {c: (c + "\u0300") for c in VOW}; GRAVE.update({"a":"à","e":"è","i":"ì","o":"ò","u":"ù","y":"ỳ"})
def mark(seg, table):
    for i, ch in enumerate(seg):
        if ch.lower() in table: return seg[:i] + table[ch.lower()] + seg[i+1:]
    return seg
def ipa(ph):
    out = []; nsyl = sum(1 for p in ph if p[-1].isdigit())
    for p in ph:
        if p[-1].isdigit():
            base, st = p[:-1], p[-1]
            v = "ə" if base == "AH" and st == "0" else V[base]
            if nsyl > 1 and st == "1": v = mark(v, ACUTE)
            elif nsyl > 1 and st == "2": v = mark(v, GRAVE)
            out.append(v)
        else: out.append(C.get(p, p.lower()))
    return "".join(out)
def vsplit(w):
    # pyphen で分けられないときの簡単な分け方：母音のまとまりごと（語末の e は数えない）。VCV は V-CV、VCCV は VC-CV
    lw = w.lower(); groups = [m.span() for m in re.finditer(r"[aeiouy]+", lw)]
    if len(groups) > 1 and lw.endswith("e") and groups[-1][0] == len(lw) - 1 and not lw.endswith(("le","ee","ie","ye")): groups = groups[:-1]
    cuts = []
    for (a1, b1), (a2, b2) in zip(groups, groups[1:]):
        n = a2 - b1
        mid = lw[b1:a2]
        # ch・sh・th・ph・wh・ck・ng・qu は1つの子音として扱う
        if n == 2 and mid in ("ch","sh","th","ph","wh","gh"): cuts.append(b1)
        elif n == 3 and mid[1:] in ("ch","sh","th","ph","wh"): cuts.append(b1 + 1)
        elif n == 2 and mid in ("ck","ng"): cuts.append(a2)
        else: cuts.append(b1 if n <= 1 else b1 + n // 2)
    out, prev = [], 0
    for c in cuts: out.append(w[prev:c]); prev = c
    out.append(w[prev:]); return [x for x in out if x]
def word_pron(w):
    k = w.lower().strip(".,!?\"'")
    if k not in CMU: return None, None
    ph = CMU[k][0]; stresses = [p[-1] for p in ph if p[-1].isdigit()]
    parts = HY.inserted(w).split("-")
    if len(parts) < len(stresses):
        alt = vsplit(w)
        if len(alt) == len(stresses): parts = alt
    syl = w
    if len(stresses) > 1:
        if len(parts) == len(stresses):
            parts = [mark(p, ACUTE) if s == "1" else p for p, s in zip(parts, stresses)]
        syl = "·".join(parts)
    return syl, ipa(ph)
def pron(en):
    if re.search(r"[.?!]$|\b(A|B|one's|oneself|do|doing)\b|[～〜…]|\.\.\.", en): return None   # 文や、A・B などを含む熟語は作らない
    # 熟語は語ごとに作ってつなぐ（～、A、B、one's、... は飛ばす）。1語でも辞書にない語があれば発音記号は作らない
    words = [x for x in re.split(r"\s+", re.sub(r"[～〜…]|\.\.\.|\([^)]*\)", " ", en)) if x and x not in ("A","B","～")]
    if not words: return None
    sy, ip = [], []
    for w in words:
        a, b = word_pron(w)
        if b is None: return None
        sy.append(a); ip.append(b)
    return [" ".join(sy), " ".join(ip)]
html = open(os.path.join(root, "index.html"), encoding="utf-8").read()
vb = html[html.index("const VOCAB = ["):html.index("].map(([pos,en,ja,syn])")]
words = re.findall(r'\["[^"]+","([^"]+)","[^"]*"', vb)
ext = open(os.path.join(root, "data", "vocab_ext.js"), encoding="utf-8").read()
E = json.loads(ext[ext.index("window.VOCAB_EXT = ")+19:ext.index(";\nwindow.VOCAB_LV")])
words += [x[0] for x in E]
P = {}; miss = 0
for en in dict.fromkeys(words):
    r = pron(en)
    if r: P[en] = r
    else: miss += 1
print("発音", len(P), "なし", miss)
open(os.path.join(root, "data", "pron.js"), "w", encoding="utf-8").write("// 発音記号と音節区切り（CMU 発音辞書・pyphen から機械的に作成）。tools/build_pron.py\nwindow.PRON = " + json.dumps(P, ensure_ascii=False, separators=(",",":")) + ";\n")
if 0:
  for w in ["postpone","achieve","customer","allow","decoration","look forward to","experience","aunt"]: print(w, P.get(w))
