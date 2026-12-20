# 百人一首データ（data/hyakunin.js）を作る
# 本文・ふりがな：npm「ogura-hyakunin-isshu」(Unlicense) を元に、npm「hyakunin-isshu」(MIT) と突き合わせ
# 読み上げ用の現代かなは、歴史的かなを規則で直したうえで、1首ずつ見直した直しを YOMI_FIX に書く
import json, os
here = os.path.dirname(os.path.abspath(__file__))
A = json.load(open(f"{here}/src_ogura.json", encoding="utf-8"))
B = {b["no"]: b for b in json.load(open(f"{here}/src_hyakunin_isshu.json", encoding="utf-8"))}

AUTHOR_FIX = {18: ("藤原敏行朝臣", "ふじわらのとしゆきあそん"), 70: ("良暹法師", "りょうぜんほうし"),
              83: ("皇太后宮大夫俊成", "こうたいごうぐうのだいぶしゅんぜい")}
YOMI_FIX = {  # (歌番号, 句番号0-4): 読み
 (2,3):"ころもほすちょう",(4,4):"ゆきわふりつつ",(5,1):"もみじふみわけ",(6,1):"わたせるはしに",(6,4):"よぞふけにける",
 (7,0):"あまのはら",(9,3):"わがみよにふる",(10,4):"おうさかのせき",(11,0):"わたのはら",(15,4):"ゆきわふりつつ",
 (17,0):"ちはやぶる",(23,3):"わがみひとつの",(25,1):"おうさかやまの",(26,3):"いまひとたびの",(27,0):"みかのはら",
 (29,4):"しらぎくのはな",(33,2):"はるのひに",(34,1):"しるひとにせむ",(37,1):"かぜのふきしく",(39,1):"おののしのはら",
 (41,0):"こいすちょう",(44,0):"おうことの",(45,1):"いうべきひとわ",(46,1):"わたるふなびと",(49,1):"えじのたくひの",
 (53,3):"いかにひさしき",(54,3):"きょうおかぎりの",(55,1):"たえてひさしく",(56,1):"このよのほかの",(56,3):"いまひとたびの",
 (56,4):"おうこともがな",(58,1):"いなのささはら",(58,2):"かぜふけば",(58,3):"いでそよひとお",(59,2):"さよふけて",
 (60,3):"まだふみもみず",(60,4):"あまのはしだて",(61,3):"きょうここのえに",(62,3):"よにおうさかの",(66,3):"はなよりほかに",
 (66,4):"しるひともなし",(69,0):"あらしふく",(71,4):"あきかぜぞふく",(72,1):"たかしのはまの",(74,1):"ひとおはつせの",
 (76,0):"わたのはら",(77,0):"せおはやみ",(85,3):"ねやのひまさえ",(87,1):"つゆもまだひぬ",(87,2):"まきのはに",
 (92,1):"しおひにみえぬ",(94,2):"さよふけて",(97,0):"こぬひとお",(97,1):"まつほのうらの",
}
def conv(w):
    s = w.replace("ゐ","い").replace("ゑ","え").replace("を","お").replace("ぢ","じ").replace("づ","ず")
    return s[0] + "".join({"は":"わ","ひ":"い","ふ":"う","へ":"え","ほ":"お"}.get(c, c) for c in s[1:])

out = []
for a in A:
    n = a["n"]; b = B[n]
    text = [t.strip() for t in a["text"]]; kana = [r.strip() for r in a["ruby"]]
    assert len(text) == 5 and len(kana) == 5, n
    if n == 76: text[3] = "雲ゐにまがふ"
    name, nk = AUTHOR_FIX.get(n, (a["author"]["name"], a["author"]["ruby"]))
    yomi = [YOMI_FIX.get((n, i), conv(k)) for i, k in enumerate(kana)]
    out.append({"n": n, "t": text, "k": kana, "y": yomi, "a": name, "ak": nk, "kb": b["kimariji"].replace(" ", "")})

# 決まり字を音で計算（を＝お、ゐ＝い、長音「おう」「おお」は同じ音）して、hyakunin-isshu の決まり字と照合
def snd(p):
    s = "".join(p["y"])
    return s.replace("おう", "おー").replace("おお", "おー")
S = {p["n"]: snd(p) for p in out}
for p in out:
    s = S[p["n"]]; L = 1
    while any(m != p["n"] and t.startswith(s[:L]) for m, t in S.items()): L += 1
    p["km"] = L  # 決まり字の音の長さ
    kana = "".join(p["k"])
    # 表示用：歴史的かなの先頭から、同じ文字数（hyakunin-isshu の決まり字）
    if len(p["kb"]) != L: print("決まり字の長さが合わない", p["n"], s[:L], p["kb"])
    assert kana.startswith(p["kb"]), (p["n"], p["kb"])
    p["kimari"] = p.pop("kb"); p.pop("km")

# 現代語訳など（meaning.json）
mf = f"{here}/meaning.json"
if os.path.exists(mf):
    M = json.load(open(mf, encoding="utf-8"))
    for p in out: p["m"] = M[str(p["n"])]
# 語呂合わせ（goro.json）：[決まり字の音]{下の句の頭の音}。音が合っているかを確かめる
import re
gf = f"{here}/goro.json"
if os.path.exists(gf):
    G = json.load(open(gf, encoding="utf-8"))
    for p in out:
        g = G[str(p["n"])]; m = re.search(r"\[([^\]]+)\][^{]*\{([^}]+)\}", g)
        assert m, (p["n"], g)
        y = "".join(p["y"]); low = "".join(p["y"][3:])
        assert m.group(1) == y[:len(p["kimari"])], ("語呂の決まり字が合わない", p["n"], m.group(1), y[:len(p["kimari"])])
        assert low.startswith(m.group(2)), ("語呂の下の句が合わない", p["n"], m.group(2), low)
        p["g"] = g
js = "// 百人一首データ（tools/hyakunin/build.py で作成）\nconst HYAKU = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("},{", "},\n{") + ";\n"
open(os.path.join(here, "..", "..", "data", "hyakunin.js"), "w", encoding="utf-8").write(js)
from collections import Counter
print("OK", len(out), Counter(len(p["kimari"]) for p in out))
