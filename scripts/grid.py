"""フォルダの PNG を、ファイル名の ID 付きで一覧画像にする（選別で見比べる用）。

使い方：python scripts/grid.py <画像フォルダ> <出力.png> [--only 顔01] [--cols 6] [--height 420] [--crop x0,y0,x1,y1]
  --only：ファイル名がこの文字で始まる画像だけ。構図1つ（顔01）でも、距離ごと（顔・上・全）でもよい
  --crop：どの画像も同じ場所を元の大きさのまま切り出して並べる（等倍で見比べる。例 顔アップの目元 300,250,750,550）。
          --height を付けなければ縮めない
  ラベルは「ID_s<seed>」。出力先のフォルダが無ければ作る。
  例：1構図2枚なら --only 顔 --cols 8 で、同じ構図の2枚が隣に並ぶ
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import font, out_dir_for  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--only", default="")
ap.add_argument("--cols", type=int, default=6)
ap.add_argument("--height", type=int, default=0, help="1枚の高さ（既定 420。--crop のときは縮めない）")
ap.add_argument("--crop", default="", help="x0,y0,x1,y1（元の画像の座標）")
a = ap.parse_args()
box = tuple(int(v) for v in a.crop.split(",")) if a.crop else None
if box and len(box) != 4:
    sys.exit("--crop は x0,y0,x1,y1 の4つ")
fs = sorted(p for p in glob.glob(os.path.join(a.src, "*.png")) if os.path.basename(p).startswith(a.only))
if not fs:
    sys.exit("画像がない")
f = font(22)
ims = []
for p in fs:
    im = Image.open(p).convert("RGB")
    if box:
        im = im.crop(box)
    h = a.height or (im.height if box else 420)
    if h != im.height:
        im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    ims.append((os.path.basename(p)[:-4], im))
cw = max(i.width for _, i in ims)
ch = max(i.height for _, i in ims)
rows = (len(ims) + a.cols - 1) // a.cols
g = Image.new("RGB", (cw * min(a.cols, len(ims)), ch * rows), "white")
d = ImageDraw.Draw(g)
for k, (name, im) in enumerate(ims):
    x, y = (k % a.cols) * cw, (k // a.cols) * ch
    g.paste(im, (x + (cw - im.width) // 2, y))
    d.rectangle([x, y, x + d.textlength(name, font=f) + 10, y + 30], fill="white")
    d.text((x + 4, y + 2), name, fill=(220, 0, 0), font=f)
g.save(out_dir_for(a.out))
print(len(ims), "枚", g.size, a.out)
