const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.route('**/script.google.com/**', r=>r.abort()); await p.goto('file://'+process.cwd()+'/index.html');await p.waitForTimeout(500);
const out=await p.evaluate(()=>{
  const T=new Set(); const add=t=>{ if(t==null) return; const n=normEn(t); if(/[A-Za-z0-9]/.test(n)) T.add(n); };
  DATA.forEach(d=>{
    if(d.listen){ d.choices.forEach(c=>add(c)); return; }
    if(d.kata){ add(d.kata.en); d.kata.chunks.forEach(c=>add(c.en.replace(/^[AB]:\s*/,""))); return; }  // かたまり和訳（en は日本語なので読まない）  // リスニングは audio/listen の音声を使う
    if(d.usage){ add(d.en); d.choices.forEach((c,i)=>{ if(d.usage==="fill"){ add(String(i+1)); add(c); } });
      if(d.usage==="fill") d.ja.split("（　　）").forEach(part=>{ if(part.trim().replace(/[.?!"]/g,"")) add(part.trim()); }); return; }  // 中学の使い方問題
    add(d.en);
    if(d.choices){ const [be,af]=d.ja.split("（　　）"); if(be.trim()) add(be.trim()); if(af && af.trim().replace(/[.?!]/g,"")) add(af.trim());
      d.choices.forEach((c,i)=>{add(String(i+1)); add(c);}); }
    else { splitJaEn(d.ja).filter(x=>x.lang==="en").forEach(x=>add(x.text));
      toWords(d.en).forEach(w=>{ if(/[A-Za-z0-9]/.test(w)) add(w.replace(/["“”]/g,"")); });
      if(d.extra) add(String(d.extra).replace(/["“”]/g,""));
      if(d.alt) d.alt.split("|").filter(Boolean).forEach(a=>toWords(a).forEach(w=>{ if(/[A-Za-z0-9]/.test(w)) add(w.replace(/["“”]/g,"")); }));
    }
  });
  // 単語（級別で足した語は、低い級から順に作る）
  const LVO = {"中学":0,"3":1,"p2":2,"2":3,"p1":4,"1":5};
  VOCAB.slice().sort((a,b)=>(a.ext?1:0)-(b.ext?1:0) || (LVO[a.lv]??9)-(LVO[b.lv]??9)).forEach(v=>{ add(v.en); const d=DICT[v.en]; if(d && d[2]) add(d[2].replace(/\*/g,"")); });
  essayAllSentences().forEach(add);  // 英作文
  (window.WH_SITES||[]).forEach(w=>add(w.en.s));  // 世界遺産すごろくの「英語でひとこと」
  mailAllSentences().forEach(add);  // Eメール
  add("Hello. This is my voice for the English test."); add("Jenny didn't like Tim's attitude because he was very rude to the waiter.");
  return [...T].map(t=>({k:cyrb53(t), t}));
});
fs.writeFileSync('tools/tts/texts.json', JSON.stringify(out));
// 日本語：ならべかえの問題文の日本語部分、4択の「選択肢」、単語テスト（日本語→英語）の訳、声の試し
const outJa=await p.evaluate(()=>{
  const T=new Set(); const add=t=>{ if(t && /[ぁ-んァ-ン一-龯]/.test(t)) T.add(t); };
  DATA.forEach(d=>{ if(d.choices || d.listen) return; splitJaEn(d.ja).filter(x=>x.lang==="ja").forEach(x=>add(x.text)); });
  add("選択肢");
  const LVO = {"中学":0,"3":1,"p2":2,"2":3,"p1":4,"1":5};
  VOCAB.slice().sort((a,b)=>(a.ext?1:0)-(b.ext?1:0) || (LVO[a.lv]??9)-(LVO[b.lv]??9)).forEach(v=>add(jaText(v.ja)));
  add(jaText("こんにちは。日本語はこの声で読み上げます。")); add(jaText("ジェニーはティムの態度が気に入らなかった。"));
  return [...T].map(t=>({k:cyrb53(t), t}));
});
fs.writeFileSync('tools/tts/texts_ja.json', JSON.stringify(outJa));
console.log("ja", outJa.length, outJa.reduce((a,x)=>a+x.t.length,0));
const ks=new Set(out.map(x=>x.k)); console.log(out.length, ks.size, out.reduce((a,x)=>a+x.t.length,0));
console.log(out.filter(x=>x.t.split(" ").length>1).length, out.slice(0,5), out.filter(x=>/[^\x20-\x7e]/.test(x.t)).slice(0,15));
await b.close();})();
