"""dataset/ の画像とキャプションを並べた一覧を作る（ユーザーに見せて確かめてもらう用）。

使い方：python scripts/caption_sheet.py <プロジェクト> [<出力フォルダ>]
  5枚ずつ1枚の画像にする。どれにも共通の先頭（品質タグ, 1girl, solo,）は省いて表示する。
"""
import os
import sys
import textwrap

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, font  # noqa: E402

P = Project(sys.argv[1])
D = P.p("dataset")
out = sys.argv[2] if len(sys.argv) > 2 else P.p("caption_sheets")
os.makedirs(out, exist_ok=True)
f, fb = font(19, bold=False), font(24)
pngs = sorted(p for p in os.listdir(D) if p.lower().endswith(".png"))
TW, TH, CH = 420, 560, 300
head = P.head + ", "
for n in range(0, len(pngs), 5):
    chunk = pngs[n:n + 5]
    g = Image.new("RGB", (TW * len(chunk), TH + CH), "white")
    d = ImageDraw.Draw(g)
    for k, fn in enumerate(chunk):
        im = Image.open(os.path.join(D, fn)).convert("RGB")
        im.thumbnail((TW, TH))
        x = k * TW
        g.paste(im, (x + (TW - im.width) // 2, 0))
        with open(os.path.join(D, os.path.splitext(fn)[0] + ".txt"), encoding="utf-8") as fh:
            cap = fh.read().strip()
        body = cap[len(head):] if cap.startswith(head) else cap
        d.text((x + 6, TH + 4), os.path.splitext(fn)[0], fill=(200, 0, 0), font=fb)
        for j, line in enumerate(textwrap.wrap(body, 40)[:10]):
            d.text((x + 6, TH + 36 + j * 25), line, fill=(0, 0, 0), font=f)
        d.line([(x + TW - 1, 0), (x + TW - 1, TH + CH)], fill=(200, 200, 200))
    p = os.path.join(out, f"captions_{n // 5 + 1}.png")
    g.save(p)
    print(p)
