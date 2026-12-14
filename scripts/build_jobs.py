"""character.json と構図表から、学習画像を作る生成ジョブを書き出す。

使い方：
  python scripts/build_jobs.py <プロジェクト> --name try1 --per 1 --step 1 --seed-base 3000
      各構図1枚ずつの試し（本番の前に、どのプロンプトも1回は絵を見る）
  python scripts/build_jobs.py <プロジェクト> --name gen --per 6 --seed-base 5000
      本番：各構図 seed 違い6枚。seed = seed-base + 構図の番号×step + k
  python scripts/build_jobs.py <プロジェクト> --name redo --only 顔02,上06 --start-k 6 --per 12 --extra-neg "brown hair, grey hair"
      弱かった構図だけ seed を足して作り直す（同じ seed は出ない）

書き出すもの：<プロジェクト>/jobs/<name>.json、table.json（構図ごとのプロンプト）、構図表.md
構図表はプロジェクトの compositions.json、無ければ templates/compositions_38.json を使う。

プロンプトの組み立て（見えない物は書かない）：
  品質タグ, 1girl, solo, 特徴タグ（その距離・向きで見えるものだけ）, 服のタグ（距離ごと）, 構図タグ. 特徴と服の英文
  - feature の dists：その距離でだけ書く（例：毛先は顔アップでは写らない）
  - feature の hide：構図の flag がこれなら書かない（back＝後ろ姿で目を書かない、nopupil＝真横などで瞳孔の形を書かない）
  - 服の英文は sentence_<距離>（sentence_face・sentence_upper・sentence_full）があればそれ、無ければ sentence
  - 服のタグは、後ろ姿（flag back）で tags の <距離>_back（upper_back・full_back）があればそれを使う
"""
import argparse
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, Project, load_json, outfit_tags, save_json  # noqa: E402

SIZE = {"face": (1024, 1024), "upper": (1024, 1024), "full": (832, 1216)}
DJ = {"face": "顔アップ", "upper": "上半身", "full": "全身"}
FJ = {"": "", "nopupil": "瞳孔の形を書かない", "back": "目を書かない（後ろ姿）"}

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", required=True, help="jobs/<name>.json に書く")
ap.add_argument("--per", type=int, default=6, help="1構図あたりの枚数")
ap.add_argument("--seed-base", type=int, default=5000)
ap.add_argument("--step", type=int, default=100, help="構図ごとの seed の間隔")
ap.add_argument("--start-k", type=int, default=0, help="作り直しで、前の seed を飛ばす数")
ap.add_argument("--only", default="", help="この ID だけ（カンマ区切り）")
ap.add_argument("--extra-neg", default="", help="ネガティブに足すタグ")
a = ap.parse_args()

P = Project(a.project)
ch = P.char
cpath = P.p("compositions.json")
rows = load_json(cpath if os.path.exists(cpath) else os.path.join(ROOT, "templates", "compositions_38.json"))["rows"]
neg = P.negative + (", " + a.extra_neg if a.extra_neg else "")
only = set(x for x in a.only.split(",") if x)


def prompt_for(r):
    tags, sents = [], []
    for f in ch["features"]:
        if r["dist"] not in f.get("dists", ["face", "upper", "full"]):
            continue
        if r["flag"] and r["flag"] in f.get("hide", []):
            continue
        tags.append(f["tags"])
        if f.get("sentence"):
            sents.append(f["sentence"])
    o = P.outfit(r["outfit"])
    tags.append(outfit_tags(o["tags"], r))
    sents.append(o.get("sentence_" + r["dist"], o["sentence"]))
    return f"{P.head}, " + ", ".join(tags) + ", " + r["comp"] + ". " + " ".join(sents)


table, jobs = [], []
for i, r in enumerate(rows):
    w, h = SIZE[r["dist"]]
    pr = prompt_for(r)
    table.append({**r, "w": w, "h": h, "prompt": pr})
    if only and r["id"] not in only:
        continue
    for k in range(a.start_k, a.start_k + a.per):
        jobs.append({"name": r["id"], "prompt": pr, "neg": neg, "seed": a.seed_base + i * a.step + k, "w": w, "h": h})

save_json(jobs, P.p("jobs", a.name + ".json"))
save_json(table, P.p("table.json"))

names = {k: v["name"] for k, v in ch["outfits"].items()}
lines = ["| ID | 距離 | 服 | 構図 | 外すタグ |", "|---|---|---|---|---|"]
for t in table:
    lines.append(f"| {t['id']} | {DJ[t['dist']]} | {names[t['outfit']]} | {t['comp']} | {FJ[t['flag']]} |")
c = Counter(t["outfit"] for t in table)
lines += ["", "服の内訳：" + "、".join(f"{names[k]} {v}" for k, v in c.items()) + f"（計 {len(table)}）"]
with open(P.p("構図表.md"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print(f"jobs/{a.name}.json: {len(jobs)} 枚", dict(c))
