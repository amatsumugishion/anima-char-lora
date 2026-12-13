"""評価の画像を、行＝条件・列＝seed の一覧にする（build_eval.py の sheets.json どおり）。

使い方：python scripts/eval_sheet.py <eval の出力フォルダ（eval/epochs など）> [<一覧の出力フォルダ>]
  縦長・横長が混ざる行も、画像部分の幅を 1560px にそろえる。
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import font, load_json  # noqa: E402

E = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(E, "sheets")
os.makedirs(OUT, exist_ok=True)
spec = load_json(os.path.join(E, "sheets.json"))
G = os.path.join(E, "gen")
RH, LW = 520, 230
f = font(26)
for sheet, rows in spec["sheets"].items():
    tiles = []
    for name, label in rows:
        ims = []
        for s in spec["seeds"]:
            im = Image.open(os.path.join(G, f"{name}_s{s}.png")).convert("RGB")
            ims.append(im.resize((round(im.width * RH / im.height), RH)))
        scale = 3 * RH / sum(i.width for i in ims)
        tiles.append((label, [i.resize((round(i.width * scale), round(i.height * scale))) for i in ims]))
    hs = [ims[0].height for _, ims in tiles]
    W = LW + max(sum(i.width for i in ims) for _, ims in tiles)
    g = Image.new("RGB", (W, sum(hs)), "white")
    d = ImageDraw.Draw(g)
    for r, (label, ims) in enumerate(tiles):
        y = sum(hs[:r])
        d.multiline_text((10, y + hs[r] // 2 - 30), label, fill=(200, 0, 0), font=f, spacing=6)
        x = LW
        for im in ims:
            g.paste(im, (x, y))
            x += im.width
    p = os.path.join(OUT, f"{sheet}.png")
    g.save(p)
    print(p, g.size)
