"""学習中のサンプル（train/out/sample/）を一覧にする。

使い方：
  python scripts/train_samples_sheet.py <プロジェクト> --epoch 3 <出力.png>
      その epoch の5枚（0 トリガーだけ ～ 4 トリガーなし）を横に並べる
  python scripts/train_samples_sheet.py <プロジェクト> --progress 0,1 <出力.png>
      プロンプト 0 と 1 を、epoch 0（学習前）から最後まで縦に並べる（変化を追う）
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, font, out_dir_for  # noqa: E402

LAB = ["0 トリガーだけ", "1 ＋いつもの服", "2 ＋ほかの服", "3 ＋学習にない服", "4 トリガーなし"]
ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("out")
ap.add_argument("--epoch", type=int)
ap.add_argument("--progress", default="")
ap.add_argument("--height", type=int, default=480)
a = ap.parse_args()
P = Project(a.project)
D = P.p("train", "out", "sample")
f = font(24)


def load(ep, i):
    ps = sorted(glob.glob(os.path.join(D, f"*_e{ep:06d}_{i:02d}_*.png")))
    if not ps:
        return None
    im = Image.open(ps[-1]).convert("RGB")
    return im.resize((int(im.width * a.height / im.height), a.height))


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, d.textlength(text, font=f) + 10, 32], fill="white")
    d.text((4, 2), text, fill=(200, 0, 0), font=f)
    return im


if a.epoch is not None:
    ims = [label(im, LAB[i]) for i in range(5) if (im := load(a.epoch, i))]
    g = Image.new("RGB", (sum(x.width for x in ims), a.height), "white")
    x = 0
    for im in ims:
        g.paste(im, (x, 0))
        x += im.width
else:
    idx = [int(x) for x in a.progress.split(",")]
    eps = sorted({int(os.path.basename(p).split("_e")[-1][:6]) for p in glob.glob(os.path.join(D, "*_e??????_*.png"))})
    rows = []
    for ep in eps:
        ims = [label(im, f"ep{ep} {LAB[i]}") for i in idx if (im := load(ep, i))]
        if ims:
            rows.append(ims)
    W = max(sum(x.width for x in r) for r in rows)
    g = Image.new("RGB", (W, a.height * len(rows)), "white")
    for k, r in enumerate(rows):
        x = 0
        for im in r:
            g.paste(im, (x, k * a.height))
            x += im.width
g.save(out_dir_for(a.out))
print(a.out, g.size)
