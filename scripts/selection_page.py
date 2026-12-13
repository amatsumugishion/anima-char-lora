"""人が学習画像を選ぶためのページ（select.html）を作る。ブラウザで開いて、構図ごとに1枚クリックして選ぶ。

使い方：python scripts/selection_page.py <プロジェクト> [--src gen] [--no-open]
  <プロジェクト>/select.html を作り、既定のブラウザで開く（サーバーは要らない。--no-open なら作るだけ）。
  - 構図ごとに候補（gen/<ID>_s*.png）が並ぶ。クリックで選ぶ。画像の下の「等倍」で元の大きさを開ける。
  - 選んだ理由・気になる点を書ける。「作り直したい」に印を付けると、その構図は選ばずに作り直しの候補になる。
  - 「selection.json を保存」：Chrome・Edge は保存先を聞くのでプロジェクトのフォルダを選ぶ。聞かないブラウザはダウンロードフォルダに入る（Claude Code がプロジェクトへ移す）。
  - 別の画像に選び直すと、前の画像に書いた理由・気になる点は消える。
  - すでに selection.json があれば、その選び方を最初から表示する（Claude Code が選んだものを人が直すこともできる）。
保存した selection.json の形：[{"id", "file", "reason", "note"}, ...]、作り直したい構図は {"id", "file": null, "redo": true, "note"}。
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, load_json  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--src", default="gen")
ap.add_argument("--no-open", action="store_true", help="作るだけでブラウザを開かない")
a = ap.parse_args()
P = Project(a.project)
table = load_json(P.p("table.json"))
names = {k: v["name"] for k, v in P.char["outfits"].items()}
src = P.p(a.src)
rows = []
for t in table:
    files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, f"{t['id']}_s*.png")))
    if files:
        rows.append({"id": t["id"], "dist": t["dist"], "outfit": names[t["outfit"]], "comp": t["comp"],
                     "intent": t.get("intent", ""), "files": files})
prev = load_json(P.p("selection.json")) if os.path.exists(P.p("selection.json")) else []
rel = os.path.relpath(src, P.dir).replace(os.sep, "/")
data = json.dumps({"rows": rows, "prev": prev, "src": rel}, ensure_ascii=False).replace("</", "<\\/")

html = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>学習画像の選別</title>
<style>
body{font-family:"Meiryo","Hiragino Sans",sans-serif;margin:0;background:#f4f4f4;color:#222}
header{position:sticky;top:0;background:#fff;padding:10px 16px;border-bottom:1px solid #ccc;display:flex;gap:16px;align-items:center;z-index:2}
header button{font-size:15px;padding:6px 14px}
.row{background:#fff;margin:12px;padding:10px 14px;border-radius:8px}
.row h2{font-size:17px;margin:0 0 4px}
.meta{font-size:13px;color:#555;margin-bottom:6px}
.cands{display:flex;gap:8px;overflow-x:auto}
.c{flex:0 0 auto;text-align:center;font-size:12px}
.c img{height:260px;border:4px solid transparent;border-radius:4px;cursor:pointer;display:block}
.c.sel img{border-color:#e23}
.c a{color:#06c}
.inputs{display:flex;gap:10px;margin-top:6px;align-items:center;font-size:14px}
.inputs input[type=text]{flex:1;padding:4px}
.redo{color:#b60}
.done h2::after{content:" ✓";color:#2a2}
</style></head><body>
<header><b>学習画像の選別</b><span id="count"></span><button id="save">selection.json を保存</button>
<span style="font-size:13px;color:#555">保存先を聞かれたら、このページと同じフォルダ（プロジェクト）を選んで上書き。聞かれないブラウザではダウンロードフォルダに入る</span></header>
<div id="list"></div>
<script>
const D = __DATA__;
const state = {};
for (const p of D.prev) state[p.id] = {file: p.file || null, reason: p.reason || "", note: p.note || "", redo: !!p.redo};
const list = document.getElementById("list");
function count(){
  const n = D.rows.filter(r => state[r.id] && (state[r.id].file || state[r.id].redo)).length;
  const redo = D.rows.filter(r => state[r.id] && state[r.id].redo).length;
  document.getElementById("count").textContent = `決めた ${n} / ${D.rows.length}（作り直し ${redo}）`;
}
for (const r of D.rows){
  const s = state[r.id] = state[r.id] || {file: null, reason: "", note: "", redo: false};
  const div = document.createElement("div"); div.className = "row";
  div.innerHTML = `<h2>${r.id}（${r.outfit}）</h2><div class="meta">狙い：${r.intent || "-"}<br>構図：${r.comp}</div>`;
  const cands = document.createElement("div"); cands.className = "cands";
  for (const f of r.files){
    const c = document.createElement("div"); c.className = "c" + (s.file === f ? " sel" : "");
    const src = D.src + "/" + f;
    c.innerHTML = `<img src="${src}" title="${f}"><span>${f.replace(r.id + "_", "")}</span> <a href="${src}" target="_blank">等倍</a>`;
    c.querySelector("img").onclick = () => {
      const before = s.file;
      s.file = s.file === f ? null : f; s.redo = false;
      if (before && before !== s.file){  // 別の画像に替えたら、前の画像に書いた理由は消す
        s.reason = s.note = ""; div.querySelector(".rs").value = ""; div.querySelector(".nt").value = "";
      }
      cands.querySelectorAll(".c").forEach(x => x.classList.remove("sel"));
      if (s.file) c.classList.add("sel");
      div.querySelector(".rd").checked = false; mark();
    };
    cands.appendChild(c);
  }
  div.appendChild(cands);
  const inp = document.createElement("div"); inp.className = "inputs";
  inp.innerHTML = `選んだ理由 <input type="text" class="rs"> 気になる点 <input type="text" class="nt"> <label class="redo"><input type="checkbox" class="rd"> 作り直したい</label>`;
  div.appendChild(inp);
  const rs = inp.querySelector(".rs"), nt = inp.querySelector(".nt"), rd = inp.querySelector(".rd");
  rs.value = s.reason; nt.value = s.note; rd.checked = s.redo;
  rs.oninput = () => s.reason = rs.value; nt.oninput = () => s.note = nt.value;
  rd.onchange = () => { s.redo = rd.checked; if (s.redo){ s.file = null; cands.querySelectorAll(".c").forEach(x => x.classList.remove("sel")); } mark(); };
  function mark(){ div.classList.toggle("done", !!(s.file || s.redo)); count(); }
  mark(); list.appendChild(div);
}
document.getElementById("save").onclick = async () => {
  const out = [];
  for (const r of D.rows){
    const s = state[r.id];
    if (s.redo) out.push({id: r.id, file: null, redo: true, note: s.note});
    else if (s.file) out.push({id: r.id, file: s.file, reason: s.reason, note: s.note});
  }
  const left = D.rows.length - out.length;
  if (left && !confirm(`まだ決めていない構図が ${left} 個あります。このまま保存しますか？`)) return;
  const text = JSON.stringify(out, null, 1);
  if (window.showSaveFilePicker){  // Chrome・Edge：保存先を選べる（プロジェクトのフォルダを選ぶ）
    try {
      const h = await showSaveFilePicker({suggestedName: "selection.json", types: [{description: "JSON", accept: {"application/json": [".json"]}}]});
      const w = await h.createWritable(); await w.write(text); await w.close();
      alert("保存しました。Claude Code に「保存した」と伝えてください。"); return;
    } catch (e) { if (e.name === "AbortError") return; }
  }
  const b = new Blob([text], {type: "application/json"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "selection.json"; a.click();
  alert("ダウンロードフォルダに selection.json を保存しました。Claude Code に「保存した」と伝えてください（プロジェクトへ移してもらえます）。");
};
count();
</script></body></html>
"""
out = P.p("select.html")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(html.replace("__DATA__", data))
print(f"{len(rows)} 構図・{sum(len(r['files']) for r in rows)} 枚 →", out)
if not a.no_open:
    os.startfile(out)  # 既定のブラウザで開く（webbrowser.open の file:/// は既定と違うブラウザが開くことがある）
    print("既定のブラウザで開いた。")
