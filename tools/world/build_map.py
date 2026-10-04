# 世界地図（Natural Earth 110m の陸地、world-atlas パッケージ）を SVG の path 文字列にする
# 正距円筒図法：x = 経度+180、y = 85-緯度（南緯60度より南は切る）
import json, sys
t = json.load(open(sys.argv[1]))
sc, tr = t["transform"]["scale"], t["transform"]["translate"]
arcs = []
for a in t["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy
        pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
    arcs.append(pts)
def ring(r):
    pts = []
    for i in r:
        p = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts += p if not pts else p[1:]
    return pts
out = []
for g in t["objects"]["land"]["geometries"]:
    polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
    for poly in polys:
        for r in poly:
            pts = [(round(x + 180, 1), round(85 - y, 1)) for x, y in ring(r)]
            if all(p[1] > 145 for p in pts): continue  # 南極
            d = "M" + "L".join(f"{x},{y}" for x, y in pts) + "Z"
            out.append(d)
path = "".join(out)
open("data/worldmap.js", "w").write("// 世界地図（Natural Earth 110m 陸地。world-atlas より。パブリックドメイン）。viewBox 0 0 360 145\nwindow.WORLD_PATH = " + json.dumps(path) + ";\n")
print(len(path))
