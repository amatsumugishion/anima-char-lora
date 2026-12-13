"""どのスクリプトでも使う共通の部品：設定（config.json）・キャラ（character.json）・フォント。"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAFE_NEG = ["nsfw", "nude", "underwear", "lingerie", "bra", "panties", "cleavage", "swimsuit"]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def load_config():
    """リポジトリ直下の config.json（PC ごとの場所）を読む。"""
    path = os.path.join(ROOT, "config.json")
    if not os.path.exists(path):
        sys.exit("config.json がありません。config.example.json をコピーして、この PC の場所に書き換えてください。")
    return load_json(path)


class Project:
    """projects/<キャラ>/ フォルダ。character.json がキャラの定義。"""

    def __init__(self, path):
        self.dir = os.path.abspath(path)
        cpath = os.path.join(self.dir, "character.json")
        if not os.path.exists(cpath):
            sys.exit(f"{cpath} がありません。templates/character.template.json をコピーして書き換えてください（書き方は .claude/skills/anima-char-lora/references/character_intake.md）。")
        self.char = load_json(cpath)
        self.trigger = self.char["trigger"]

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    # 生成・キャプションで共通の先頭とネガティブ
    @property
    def head(self):
        return f"{self.char['quality']}, 1girl, solo"

    @property
    def negative(self):
        return self.char["negative"]

    @property
    def safe_negative(self):
        """服を書かないプロンプト（学習サンプル・評価）用。safe だけでは下着姿が出たので際どいタグも消す。"""
        have = {t.strip() for t in self.negative.split(",")}
        add = [t for t in SAFE_NEG if t not in have]
        return self.negative + (", " + ", ".join(add) if add else "")

    def outfit(self, slot):
        return self.char["outfits"][slot]

    def outfit_name_tag(self):
        """いつもの服（main）の名前タグ。例：sunohara_saku (yukata)"""
        return f"{self.trigger} ({self.outfit('main')['name']})"

    def feature_tags(self):
        """評価で「特徴を足す」ときのタグ。character.json の feature_prompt があればそれ、無ければ features を全部つなげる。"""
        return self.char.get("feature_prompt") or ", ".join(f["tags"] for f in self.char["features"])


def font(size, bold=True):
    from PIL import ImageFont
    names = ["C:/Windows/Fonts/meiryob.ttc" if bold else "C:/Windows/Fonts/meiryo.ttc",
             "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size)
    return ImageFont.load_default(size)


def png_name(job):
    return f"{job['name']}_s{job['seed']}.png"
