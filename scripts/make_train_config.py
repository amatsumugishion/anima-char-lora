"""学習の設定ファイル（dataset.toml・sample_prompts.txt）を train/ に書く。

使い方：python scripts/make_train_config.py <プロジェクト> [--repeats 10]

sample_prompts.txt（学習中に epoch ごとに描くサンプル）：
  0 トリガーだけ（上半身）          キャラが出るか
  1 トリガー＋いつもの服の名前（全身） 服の名前タグが効くか
  2 トリガー＋ほかの服（全身）      服を替えられるか（alt1 の服のタグ）
  3 トリガー＋学習にない服（上半身） 学習にない服でも出るか（unseen_outfit）
  4 トリガーなし（0 と同じ seed）    キャラが漏れていないか
  ほかに --s 0 の予備（後ろ姿・alt3 の服・顔アップ）。Anima は学習中に新しいプロンプトを足せないので、後で見たいものは最初から入れておく。
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--repeats", type=int, default=10)
a = ap.parse_args()
P = Project(a.project)
T, H = P.trigger, P.head
OUT = P.p("train")
os.makedirs(OUT, exist_ok=True)
ds = P.p("dataset")
n = len([f for f in os.listdir(ds) if f.lower().endswith(".png")])

toml = f"""[general]
caption_extension = ".txt"
shuffle_caption = false
keep_tokens = 0

[[datasets]]
resolution = 1024
batch_size = 1
enable_bucket = true
min_bucket_reso = 256
max_bucket_reso = 2048
bucket_no_upscale = false

  [[datasets.subsets]]
  image_dir = '{ds}'
  num_repeats = {a.repeats}
"""
with open(os.path.join(OUT, "dataset.toml"), "w", encoding="utf-8", newline="\n") as f:
    f.write(toml)

alt1 = P.outfit("alt1") if "alt1" in P.char["outfits"] else None
alt3 = P.outfit("alt3") if "alt3" in P.char["outfits"] else alt1


def cap_tags(o, dist):
    t = o.get("caption", o["tags"])
    return t.get(dist) or t["upper"]


tail = f" --n {P.safe_negative}"  # 0・4 番は服を書かないので、際どいタグもネガティブに入れる
S = lambda w, h, d, s=30: f" --w {w} --h {h} --d {d} --s {s} --l 4"  # noqa: E731
lines = [
    f"{H}, {T}, upper body, looking at viewer, smile, white background" + tail + S(1024, 1024, 1111),
    f"{H}, {T}, {P.outfit_name_tag()}, full body, standing, looking at viewer, smile, white background" + tail + S(832, 1216, 2222),
]
if alt1:
    lines.append(f"{H}, {T}, full body, standing, looking at viewer, white background, {cap_tags(alt1, 'full')}" + tail + S(832, 1216, 3333))
lines += [
    f"{H}, {T}, upper body, looking at viewer, smile, white background, {P.char.get('unseen_outfit', 'white hoodie, hood down')}" + tail + S(1024, 1024, 4444),
    f"{H}, upper body, looking at viewer, smile, white background" + tail + S(1024, 1024, 1111),
    # 予備（--s 0：学習中は描かない。run_control の sample で後から描ける）
    f"{H}, {T}, {P.outfit_name_tag()}, full body, standing, from behind, facing away, white background" + tail + S(832, 1216, 5555, 0),
]
if alt3:
    lines.append(f"{H}, {T}, full body, standing, looking at viewer, white background, {cap_tags(alt3, 'full')}" + tail + S(832, 1216, 6666, 0))
lines.append(f"{H}, {T}, {P.outfit_name_tag()}, portrait, close-up, looking at viewer, smile, white background" + tail + S(1024, 1024, 7777, 0))
with open(os.path.join(OUT, "sample_prompts.txt"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print(f"{n} 枚 × repeats {a.repeats} = 1 epoch {n * a.repeats} ステップ（epoch 数は start_train.py の --epochs で決める。既定の10なら {n * a.repeats * 10}、2なら {n * a.repeats * 2} ステップ）")
print("書いた：", os.path.join(OUT, "dataset.toml"), os.path.join(OUT, "sample_prompts.txt"))
