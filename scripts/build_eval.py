"""できた LoRA を Forge Neo で確かめる生成ジョブを書き出す。生成は gen_jobs.py、一覧は eval_sheet.py。

使い方：
  python scripts/build_eval.py <プロジェクト> --name <学習の名前> --epochs 5,8,10
      epoch 比べ：4つのプロンプト × {LoRA なし, 各 epoch} × seed 3つ → eval/epochs/
        P0trig   トリガーだけ（上半身）          キャラが出るか
        P1main   トリガー＋いつもの服の名前（全身） 服の名前タグが効くか
        P2unseen トリガー＋学習にない服          服を替えられるか
        P3notrig トリガーなし                   キャラが漏れていないか
  python scripts/build_eval.py <プロジェクト> --name <学習の名前> --epochs 10 --weights 0.6,0.8,1
      強さ比べ：同じ4つのプロンプトを強さごとに並べる → eval/weights/（epoch 比べの画像は上書きしない）
  python scripts/build_eval.py <プロジェクト> --name <学習の名前> --test-a --epoch 10
      作者の note「キャラLoRAは35枚でも作れる？」と同じ4つのテスト → eval/test_a/
        ② 基本再現：トリガーだけ／特徴タグを足す（LoRA あり・なし、上半身と全身）
        ③ 構図・服装・背景：場面3つ（character.json の test_scenes で変えられる）
        ④ 作風：画風タグ3つ（character.json の test_styles で変えられる）

書き出すもの：<出力>/jobs.json と sheets.json（どの行をどう並べるか）
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, save_json  # noqa: E402

SEEDS = (101, 202, 303)
DEFAULT_SCENES = [
    ["s1_main", "いつもの服＋河川敷\n＋手持ち花火", "{main}, {feat}, cowboy shot, holding sparkler, senkou hanabi, riverbank, night, smile, looking at viewer", 832, 1216],
    ["s2_beach", "Tシャツ＋海\n＋ジャンプ", "{feat}, white t-shirt, denim shorts, sneakers, full body, jumping, beach, ocean, blue sky, open mouth, smile", 832, 1216],
    ["s3_cafe", "パーカー＋カフェ\n＋横顔", "{feat}, grey hoodie, upper body, from side, sitting, cafe, indoors, holding cup, smile", 1216, 832],
]
DEFAULT_STYLES = [["watercolor", "水彩", "watercolor (medium)"], ["retro", "90年代風", "1990s (style), retro artstyle"], ["chibi", "ちびキャラ", "chibi"]]

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", required=True)
ap.add_argument("--epochs", default="")
ap.add_argument("--test-a", action="store_true")
ap.add_argument("--epoch", type=int, default=10)
ap.add_argument("--weights", default="1", help="LoRA の強さ（カンマ区切り）。1 以外を入れると eval/weights/ に出す")
a = ap.parse_args()
P = Project(a.project)
T, H, NEG = P.trigger, P.head, P.safe_negative  # LoRA なし・トリガーだけの行は服を書かないので際どいタグも消す
weights = [x.strip() for x in a.weights.split(",") if x.strip()]
lora = lambda e, w=weights[0]: f" <lora:{a.name}_e{e:02d}_comfy:{w}>"  # noqa: E731
wsfx = lambda w: "" if weights == ["1"] else f"_w{w}"  # noqa: E731  強さ比べのときだけ名前に強さを付ける
jobs, sheets = [], {}


def add(name, body, w=1024, h=1024, tag=""):
    for s in SEEDS:
        jobs.append({"name": name, "prompt": f"{H}, {body}" + tag, "neg": NEG, "seed": s, "w": w, "h": h})


if a.epochs:
    eps = [int(x) for x in a.epochs.split(",")]
    prompts = [
        ("P0trig", "トリガーだけ", f"{T}, upper body, looking at viewer, smile, white background", 1024, 1024),
        ("P1main", "＋いつもの服", f"{T}, {P.outfit_name_tag()}, full body, standing, looking at viewer, smile, white background", 832, 1216),
        ("P2unseen", "＋学習にない服", f"{T}, upper body, looking at viewer, smile, white background, {P.char.get('unseen_outfit', 'white hoodie, hood down')}", 1024, 1024),
        ("P3notrig", "トリガーなし", "upper body, looking at viewer, smile, white background", 1024, 1024),
    ]
    for key, title, body, w, h in prompts:
        add(f"{key}_none", body, w, h)
        rows = [[f"{key}_none", "LoRAなし"]]
        for e in eps:
            for wt in weights:
                add(f"{key}_e{e:02d}{wsfx(wt)}", body, w, h, lora(e, wt))
                rows.append([f"{key}_e{e:02d}{wsfx(wt)}", f"e{e:02d}" + (f" ×{wt}" if wsfx(wt) else "")])
        sheets[f"{key}_{title}"] = rows
    out = P.p("eval", "epochs" if weights == ["1"] else "weights")

if a.test_a:
    e, FEAT, M = a.epoch, P.feature_tags(), P.outfit_name_tag()
    L = lora(e)
    sfx = f"_e{e:02d}"
    add("b1_trig" + sfx, f"{T}, upper body, looking at viewer, smile, white background", tag=L)
    add("b2_feat" + sfx, f"{T}, {M}, {FEAT}, upper body, looking at viewer, smile, white background", tag=L)
    add("b2_feat_none", f"{T}, {M}, {FEAT}, upper body, looking at viewer, smile, white background")
    add("b3_full" + sfx, f"{T}, {M}, {FEAT}, full body, standing, looking at viewer, smile, white background", 832, 1216, L)
    add("b3_full_none", f"{T}, {M}, {FEAT}, full body, standing, looking at viewer, smile, white background", 832, 1216)
    scene_rows = []
    for key, label, body, w, h in P.char.get("test_scenes", DEFAULT_SCENES):
        add(key + sfx, f"{T}, " + body.format(main=M, feat=FEAT), w, h, L)
        scene_rows.append([key + sfx, label])
    style_rows = [["b2_feat" + sfx, "そのまま"]]
    for key, label, st in P.char.get("test_styles", DEFAULT_STYLES):
        add(f"st_{key}{sfx}", f"{T}, {M}, {FEAT}, {st}, upper body, looking at viewer, smile, white background", tag=L)
        style_rows.append([f"st_{key}{sfx}", label])
    sheets = {
        "A1_基本再現": [["b1_trig" + sfx, "トリガーだけ\n(LoRAあり)"], ["b2_feat" + sfx, "特徴を追加\n(LoRAあり)"], ["b2_feat_none", "特徴を追加\n(LoRAなし)"]],
        "A2_全身": [["b3_full" + sfx, "全身\n(LoRAあり)"], ["b3_full_none", "全身\n(LoRAなし)"]],
        "A3_場面": scene_rows,
        "A4_作風": style_rows,
    }
    out = P.p("eval", "test_a")

if not jobs:
    sys.exit("--epochs か --test-a を付ける")
save_json(jobs, os.path.join(out, "jobs.json"))
save_json({"seeds": list(SEEDS), "sheets": sheets}, os.path.join(out, "sheets.json"))
print(f"{len(jobs)} 枚 → {out}")
print(f"次：python scripts/gen_jobs.py {os.path.join(out, 'jobs.json')} {os.path.join(out, 'gen')}")
