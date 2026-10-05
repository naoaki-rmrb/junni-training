/**
 * 英検トレーニング ランキング用 Apps Script
 * このスクリプトを紐づけたスプレッドシートに、成績を保存する。
 *   シート「scores」…1人（1端末）1行。ランキングの元データ
 *   シート「log」   …10問ごとの記録を1行ずつ追記（確認用）
 *   シート「answers」…1問ごとの記録（日時・名前・問題・正解・自分の答え・結果・秒数）
 *   シート「tags」  …1人1行。問題につけたタグ（⭐🔁❓📌💯）を JSON で保存。別の端末でも同じタグが見える（action: "tags"）
 * 同じニックネームを入れると、別の端末・別のファイルでも記録を引き継げる（action: "claim"）。
 * 不適切なニックネームは、scores シートでその行の nick を消すか、行ごと削除すればよい。
 */
const SCORES = "scores";
const LOG = "log";
const HEAD = ["uid","nick","totalOk","plays","sentPlays","sentOk","sentQ","sentBest","vocabPlays","vocabOk","vocabQ","vocabBest","updatedAt"];
const LOG_HEAD = ["at","uid","nick","mode","ok","n","avg"];
const ANSWERS = "answers";
const ANS_HEAD = ["日時","名前","モード","問題","正解","自分の答え","結果","秒数","uid"];
const RESULTS = ["正解","ヒントで正解","まちがい"];
const DATE_FMT = "yyyy/MM/dd HH:mm";
const TAGS = "tags";
const TAGS_HEAD = ["uid","json","updatedAt"];
const TOP = 50;

function sheet_(name, head){
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if(!sh){ sh = ss.insertSheet(name); sh.appendRow(head); sh.setFrozenRows(1); }
  return sh;
}
function out_(obj){
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
function int_(v){ const x = Math.floor(Number(v)); return isFinite(x) && x > 0 ? x : 0; }
function uid_(v){ const s = String(v || ""); return /^[A-Za-z0-9-]{8,64}$/.test(s) ? s : ""; }
// 制御文字を除いて16字まで。= + - @ で始まる名前は数式扱いされないよう ' を付ける
function nick_(v){
  let s = String(v || "").replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, 16);
  if(/^[=+\-@]/.test(s)) s = "'" + s;
  return s;
}

// 文字列を安全にシートへ（長さ制限・数式扱い防止）
function text_(v, max){
  let s = String(v == null ? "" : v).replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0, max || 200);
  if(/^[=+\-@]/.test(s)) s = "'" + s;
  return s;
}

function readAll_(sh){
  const last = sh.getLastRow();
  if(last < 2) return [];
  return sh.getRange(2, 1, last - 1, HEAD.length).getValues().map((r, i) => {
    const o = { row: i + 2 }; HEAD.forEach((h, j) => o[h] = r[j]); return o;
  }).filter(o => o.uid);
}

function ranking_(rows, me){
  const sorted = rows.slice().sort((a, b) => (Number(b.totalOk) || 0) - (Number(a.totalOk) || 0));
  let myRank = null;
  const list = sorted.map(o => {
    // 同点は同順位
    const rank = 1 + sorted.filter(x => (Number(x.totalOk) || 0) > (Number(o.totalOk) || 0)).length;
    if(me && o.uid === me) myRank = rank;
    return {
      rank: rank,
      nick: String(o.nick || ""),
      totalOk: Number(o.totalOk) || 0,
      plays: Number(o.plays) || 0,
      sent: { plays: Number(o.sentPlays) || 0, ok: Number(o.sentOk) || 0, q: Number(o.sentQ) || 0, bestAvg: o.sentBest === "" ? null : Number(o.sentBest) },
      vocab: { plays: Number(o.vocabPlays) || 0, ok: Number(o.vocabOk) || 0, q: Number(o.vocabQ) || 0, bestAvg: o.vocabBest === "" ? null : Number(o.vocabBest) },
      me: !!me && o.uid === me
    };
  });
  // 上位TOP件＋自分（圏外でも自分の行は返す）。uid は返さない
  const shown = list.filter((o, i) => i < TOP || o.me);
  return { ranking: shown, myRank: myRank };
}

// その人の全部の記録（1問ごとの結果つき）を log／answers シートから組み立てる。端末側では、問題ごとの成績を作ったあと、1問ごとの結果は最近30日分だけ残す
function history_(uid){
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const log = ss.getSheetByName(LOG), ans = ss.getSheetByName(ANSWERS);
  if(!log || log.getLastRow() < 2) return [];
  const plays = log.getRange(2, 1, log.getLastRow() - 1, LOG_HEAD.length).getValues()
    .filter(r => r[1] === uid && r[0] instanceof Date);
  const items = {};
  if(ans && ans.getLastRow() >= 2){
    ans.getRange(2, 1, ans.getLastRow() - 1, ANS_HEAD.length).getValues().forEach(r => {
      if(r[8] !== uid || !(r[0] instanceof Date)) return;
      const k = r[0].getTime();
      (items[k] = items[k] || []).push({ qs: String(r[3]), cor: String(r[4]), ans: String(r[5]), res: String(r[6]), t: r[7] === "" ? null : Number(r[7]) });
    });
  }
  return plays.reverse().map(r => ({
    at: r[0] instanceof Date ? r[0].toISOString() : String(r[0]),
    mode: r[3] === "vocab" ? "vocab" : "sent", ok: Number(r[4]) || 0, n: Number(r[5]) || 0,
    avg: r[6] === "" ? null : Number(r[6]),
    items: r[0] instanceof Date ? (items[r[0].getTime()] || []) : []
  }));
}

// タグ：{問題のキー: {ids:[タグ], t:変更した時刻（ミリ秒）}}。キーごとに新しい方を残す（外したタグは ids:[] で残す）
function tagsRow_(uid){
  const sh = sheet_(TAGS, TAGS_HEAD), last = sh.getLastRow();
  const vals = last < 2 ? [] : sh.getRange(2, 1, last - 1, 2).getValues();
  for(let i = 0; i < vals.length; i++) if(vals[i][0] === uid){
    let o = {}; try{ o = JSON.parse(vals[i][1] || "{}"); }catch(err){}
    return { sh: sh, row: i + 2, tags: o };
  }
  return { sh: sh, row: 0, tags: {} };
}
function tags_(uid, incoming){
  const r = tagsRow_(uid), cur = r.tags;
  if(incoming && typeof incoming === "object"){
    Object.keys(incoming).slice(0, 5000).forEach(k => {
      const v = incoming[k]; if(!v || typeof v !== "object") return;
      const t = Number(v.t) || 0, ids = Array.isArray(v.ids) ? v.ids.filter(x => /^[a-z]{1,10}$/.test(String(x))).slice(0, 10) : [];
      if(String(k).length > 400) return;
      if(!cur[k] || t > (Number(cur[k].t) || 0)) cur[k] = { ids: ids, t: t };
    });
    let json = JSON.stringify(cur);
    // 1つのセルに入る大きさ（5万字）をこえるときは、外したタグの古いものから消す
    if(json.length > 45000){
      Object.keys(cur).filter(k => !cur[k].ids.length).sort((a, b) => cur[a].t - cur[b].t).forEach(k => { if(JSON.stringify(cur).length > 45000) delete cur[k]; });
      json = JSON.stringify(cur);
    }
    if(json.length <= 49000){
      if(r.row) r.sh.getRange(r.row, 2, 1, 2).setValues([[json, new Date()]]);
      else r.sh.appendRow([uid, json, new Date()]);
    }
  }
  return cur;
}

function doGet(e){
  const me = uid_(e && e.parameter && e.parameter.me);
  const r = ranking_(readAll_(sheet_(SCORES, HEAD)), me);
  return out_(Object.assign({ ok: true }, r));
}

function doPost(e){
  let p;
  try{ p = JSON.parse(e.postData.contents); }catch(err){ return out_({ ok: false, error: "bad_json" }); }
  const uid = uid_(p.uid);
  if(!uid) return out_({ ok: false, error: "bad_uid" });
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try{
    const sh = sheet_(SCORES, HEAD);
    const rows = readAll_(sh);
    let o = rows.find(x => x.uid === uid);
    const nick = nick_(p.nick);

    if(p.action === "claim"){
      // ニックネームから記録を探す（同じ名前が複数あれば最後に記録したもの）
      const want = String(p.nick || "").trim().toLowerCase();
      const hits = rows.filter(x => want && String(x.nick).trim().toLowerCase() === want)
        .sort((a, b) => new Date(b.updatedAt || 0) - new Date(a.updatedAt || 0));
      if(!hits.length) return out_({ ok: true, found: false });
      const h = hits[0];
      return out_({ ok: true, found: true, uid: h.uid, nick: String(h.nick), totalOk: Number(h.totalOk) || 0, plays: Number(h.plays) || 0, history: history_(h.uid), tags: tags_(h.uid) });
    }

    if(p.action === "history"){
      // 自分の全部の記録（この端末の記録が消えたり、30回より前が見たいとき用）
      return out_({ ok: true, history: history_(uid) });
    }

    if(p.action === "tags"){
      // この端末のタグとサーバーのタグを合わせて、合わせた結果を返す
      return out_({ ok: true, tags: tags_(uid, p.tags) });
    }

    if(p.action === "nick"){
      if(o){ sh.getRange(o.row, HEAD.indexOf("nick") + 1).setValue(nick); o.nick = nick.replace(/^'/, ""); }
      return out_(Object.assign({ ok: true, saved: !!o }, ranking_(rows, uid)));
    }
    if(p.action !== "score") return out_({ ok: false, error: "bad_action" });

    const mode = p.mode === "vocab" ? "vocab" : "sent";
    const n = int_(p.n), ok = int_(p.ok);
    const avg = p.avg == null || !isFinite(Number(p.avg)) ? null : Math.round(Number(p.avg) * 10) / 10;
    if(!o){
      o = { row: sh.getLastRow() + 1, uid: uid, nick: "", totalOk: 0, plays: 0,
            sentPlays: 0, sentOk: 0, sentQ: 0, sentBest: "", vocabPlays: 0, vocabOk: 0, vocabQ: 0, vocabBest: "" };
      rows.push(o);
    }
    if(nick) o.nick = nick;
    o.totalOk = (Number(o.totalOk) || 0) + ok;
    o.plays = (Number(o.plays) || 0) + 1;
    o[mode + "Plays"] = (Number(o[mode + "Plays"]) || 0) + 1;
    o[mode + "Ok"] = (Number(o[mode + "Ok"]) || 0) + ok;
    o[mode + "Q"] = (Number(o[mode + "Q"]) || 0) + n;
    // ベスト＝全問正解かつ5問以上の回の、正解した問題の平均秒数の最小
    const best = o[mode + "Best"];
    if(ok === n && n >= 5 && avg != null && (best === "" || best == null || avg < Number(best))) o[mode + "Best"] = avg;
    o.updatedAt = new Date();
    sh.getRange(o.row, 1, 1, HEAD.length).setValues([HEAD.map(h => o[h] === undefined ? "" : o[h])]);
    o.nick = String(o.nick).replace(/^'/, "");
    const now = new Date();
    const log = sheet_(LOG, LOG_HEAD);
    log.appendRow([now, uid, nick, mode, ok, n, avg == null ? "" : avg]);
    log.getRange(log.getLastRow(), 1).setNumberFormat(DATE_FMT);
    // 1問ごとの記録
    const items = Array.isArray(p.items) ? p.items.slice(0, 50) : [];
    if(items.length){
      const name = o.nick || "名無し";
      const modeJa = mode === "vocab" ? "単語" : "並べかえ";
      const ans = sheet_(ANSWERS, ANS_HEAD);
      const start = ans.getLastRow() + 1;
      ans.getRange(start, 1, items.length, ANS_HEAD.length).setValues(items.map(it => [
        now, text_(name, 20), modeJa, text_(it && it.qs), text_(it && it.cor), text_(it && it.ans),
        RESULTS.indexOf(it && it.res) >= 0 ? it.res : "まちがい",
        isFinite(Number(it && it.t)) ? Math.round(Number(it.t) * 10) / 10 : "", uid
      ]));
      ans.getRange(start, 1, items.length, 1).setNumberFormat(DATE_FMT);
    }
    return out_(Object.assign({ ok: true, totalOk: o.totalOk }, ranking_(rows, uid)));
  }finally{
    lock.releaseLock();
  }
}
