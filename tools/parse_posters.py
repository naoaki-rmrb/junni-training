import pymupdf, re, json, sys
def parse(fn):
    d=pymupdf.open(fn); en={}; ja={}
    for pg in d:
        ws0=pg.get_text("words"); ws=[]
        for w in ws0:
            m=re.fullmatch(r"(\d{4})(\D.*)",w[4])
            if m and not w[4].startswith("☑"):
                # 番号と語がくっついている（例：1041education）
                wn=len(m.group(1))/len(w[4])*(w[2]-w[0])
                ws.append((w[0],w[1]+5,w[0]+wn,w[1]+10,m.group(1)))
                ws.append((w[0]+wn+0.5,w[1],w[2],w[3],m.group(2)))
            else: ws.append(w)
        nums=[w for w in ws if re.fullmatch(r"\d+",w[4]) and (w[3]-w[1])<11]
        boxes=[w for w in ws if w[4] in ("□","☑")]
        for n in nums:
            cy=(n[1]+n[3])/2
            rights=[b[0] for b in boxes if b[0]>n[2] and abs((b[1]+b[3])/2-cy)<14]
            xr=min(rights) if rights else n[2]+150
            toks=[w for w in ws if w[0]>=n[2]-1 and w[2]<=xr+1 and abs((w[1]+w[3])/2-cy)<12 and w[4] not in("□","☑") and w is not n]
            toks.sort(key=lambda w:(round(w[1]/6),w[0]))
            txt=" ".join(t[4] for t in toks).strip()
            k=int(n[4])
            (en if n[0]<pg.rect.width/2 else ja)[k]=txt
    return [(k,en.get(k,""),ja.get(k,"")) for k in sorted(set(en)|set(ja))]
out={}
for lv,fn in [("3","2446a03c-eiken3poster.pdf"),("p2","b67a91ac-eikenjun2poster.pdf"),("2","8b4303ef-eiken2poster.pdf"),("p1","43ed27ff-eikenjun1poster.pdf"),("1","52a0ee16-eiken1poster.pdf")]:
    r=parse(fn); out[lv]=r
    print(lv,len(r),r[:3],r[-2:], sum(1 for x in r if not x[1] or not x[2]))
json.dump(out,open("/tmp/claude-0/vocab/posters.json","w"),ensure_ascii=False)
