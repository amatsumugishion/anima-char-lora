"""フォルダの PNG を、ファイル名の ID 付きで一覧画像にする（選別で見比べる用）。

使い方：python scripts/grid.py <画像フォルダ> <出力.png> [--only 顔01] [--cols 6] [--height 420]
  --only：ファイル名がこの ID で始まる画像だけ（1構図の候補を並べるとき）
  ラベルは「ID_s<seed>」。選別では、気になる候補を元の画像で等倍に拡大して確かめる。
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import font  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--only", default="")
ap.add_argument("--cols", type=int, default=6)
ap.add_argument("--height", type=int, default=420)
a = ap.parse_args()
fs = sorted(p for p in glob.glob(os.path.join(a.src, "*.png")) if os.path.basename(p).startswith(a.only))
if not fs:
    sys.exit("画像がない")
f = font(22)
ims = []
for p in fs:
    im = Image.open(p).convert("RGB")
    ims.append((os.path.basename(p)[:-4], im.resize((int(im.width * a.height / im.height), a.height), Image.LANCZOS)))
cw = max(i.width for _, i in ims)
rows = (len(ims) + a.cols - 1) // a.cols
g = Image.new("RGB", (cw * min(a.cols, len(ims)), a.height * rows), "white")
d = ImageDraw.Draw(g)
for k, (name, im) in enumerate(ims):
    x, y = (k % a.cols) * cw, (k // a.cols) * a.height
    g.paste(im, (x + (cw - im.width) // 2, y))
    d.rectangle([x, y, x + d.textlength(name, font=f) + 10, y + 30], fill="white")
    d.text((x + 4, y + 2), name, fill=(220, 0, 0), font=f)
g.save(a.out)
print(len(ims), "枚", g.size, a.out)
