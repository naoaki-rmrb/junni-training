const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.cwd()+'/index.html');await p.waitForTimeout(500);
const out=await p.evaluate(()=>{
  const T=new Set(); const add=t=>{ if(t==null) return; const n=normEn(t); if(/[A-Za-z0-9]/.test(n)) T.add(n); };
  DATA.forEach(d=>{
    if(d.listen){ d.choices.forEach(c=>add(c)); return; }  // リスニングは audio/listen の音声を使う
    add(d.en);
    if(d.choices){ const [be,af]=d.ja.split("（　　）"); if(be.trim()) add(be.trim()); if(af && af.trim().replace(/[.?!]/g,"")) add(af.trim());
      d.choices.forEach((c,i)=>{add(String(i+1)); add(c);}); }
    else { splitJaEn(d.ja).filter(x=>x.lang==="en").forEach(x=>add(x.text));
      toWords(d.en).forEach(w=>{ if(/[A-Za-z0-9]/.test(w)) add(w.replace(/["“”]/g,"")); });
      if(d.extra) add(String(d.extra).replace(/["“”]/g,""));
      if(d.alt) d.alt.split("|").filter(Boolean).forEach(a=>toWords(a).forEach(w=>{ if(/[A-Za-z0-9]/.test(w)) add(w.replace(/["“”]/g,"")); }));
    }
  });
  VOCAB.forEach(v=>{ add(v.en); const d=DICT[v.en]; if(d && d[2]) add(d[2].replace(/\*/g,"")); });
  essayAllSentences().forEach(add);  // 英作文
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
  VOCAB.forEach(v=>add(jaText(v.ja)));
  add(jaText("こんにちは。日本語はこの声で読み上げます。")); add(jaText("ジェニーはティムの態度が気に入らなかった。"));
  return [...T].map(t=>({k:cyrb53(t), t}));
});
fs.writeFileSync('tools/tts/texts_ja.json', JSON.stringify(outJa));
console.log("ja", outJa.length, outJa.reduce((a,x)=>a+x.t.length,0));
const ks=new Set(out.map(x=>x.k)); console.log(out.length, ks.size, out.reduce((a,x)=>a+x.t.length,0));
console.log(out.filter(x=>x.t.split(" ").length>1).length, out.slice(0,5), out.filter(x=>/[^\x20-\x7e]/.test(x.t)).slice(0,15));
await b.close();})();
