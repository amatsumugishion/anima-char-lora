"""選んだ画像に、キャプションを付けて dataset/ に置く。

使い方：
  python scripts/make_dataset.py <プロジェクト> --draft
      general_tags.json の下書きを、構図表の構図タグから作る（すでにあれば何もしない）。
      下書きは生成プロンプトの写しなので、Claude が1枚ずつ画像を見て直す（実際の構図・表情・背景に合わせる）。
  python scripts/make_dataset.py <プロジェクト> [--src gen]
      selection.json の画像を <src>/ からコピーし、.txt を書く。captions_preview.json も書く。

入力：
  selection.json   [{"id": "顔01", "file": "顔01_s5004.png", "reason": "選んだ理由"}, ...]
  general_tags.json {"顔01": "portrait, close-up, looking at viewer, smile, ...", ...}（画像を見て書いた構図・表情・視線・背景）

キャプションの決まり（docs は SKILL の references/caption_policy.md）：
  品質タグ, 1girl, solo, トリガー, [トリガー (いつもの服の名前)], 一般タグ, [ほかの服のタグ]
  - キャラの特徴（髪・目・小物）は全枚数で書かない → トリガーが覚える
  - いつもの服（main）は服の名前タグだけ。服の中身は書かない → 服の名前タグが覚える
  - ほかの服は服のタグを書く（outfits の caption、無ければ tags）
"""
import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, load_json, save_json  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--draft", action="store_true")
ap.add_argument("--src", default="gen", help="画像のあるフォルダ（プロジェクトからの相対か絶対パス）")
a = ap.parse_args()
P = Project(a.project)
table = {t["id"]: t for t in load_json(P.p("table.json"))}

if a.draft:
    gp = P.p("general_tags.json")
    if os.path.exists(gp):
        sys.exit("general_tags.json はもうある（上書きしない）")
    sel = load_json(P.p("selection.json"))
    save_json({s["id"]: table[s["id"]]["comp"] for s in sel}, gp)
    print("下書きを書いた：", gp, "→ 画像を1枚ずつ見て直すこと")
    sys.exit(0)

sel = load_json(P.p("selection.json"))
todo = [s["id"] for s in sel if s.get("redo") or not s.get("file")]
if todo:
    sys.exit(f"まだ選んでいない・作り直しの構図がある：{', '.join(todo)}（作り直して選んでから実行する）")
gen = load_json(P.p("general_tags.json"))
src = a.src if os.path.isabs(a.src) else P.p(a.src)
out = P.p("dataset")
os.makedirs(out, exist_ok=True)
T = P.trigger
quality = set(x.strip() for x in P.char["quality"].split(","))


def check(cap):
    """アンダースコアは品質タグ・トリガー・顔文字（@_@ など）だけ。ほかは Anima の推奨どおりスペースにする。"""
    for tag in (x.strip() for x in cap.split(",")):
        if "_" not in tag or tag in quality or tag.startswith(T):
            continue
        if re.fullmatch(r"[^a-z0-9]*_[^a-z0-9]*", tag):
            continue
        raise SystemExit(f"アンダースコアの残ったタグ：{tag!r}（{cap}）")


rows = []
for s in sel:
    t = table[s["id"]]
    o = P.outfit(t["outfit"])
    parts = [P.head, T]
    if t["outfit"] == "main":
        parts.append(P.outfit_name_tag())
    parts.append(gen[s["id"]])
    if t["outfit"] != "main":
        cap_tags = o.get("caption", o["tags"])
        parts.append(cap_tags.get(t["dist"]) or cap_tags["upper"])
    cap = ", ".join(parts)
    check(cap)
    stem = os.path.splitext(s["file"])[0]
    shutil.copy2(os.path.join(src, s["file"]), os.path.join(out, s["file"]))
    with open(os.path.join(out, stem + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(cap + "\n")
    rows.append((s["file"], cap))
save_json(rows, P.p("captions_preview.json"))
print(len(rows), "枚を dataset/ に置いた")
