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


def out_dir_for(path):
    """出力ファイルの置き場所のフォルダを作る（無いと保存で止まるため）。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return path


def load_config():
    """リポジトリ直下の config.json（PC ごとの場所）を読む。config.example.json にあって無い項目は知らせる。"""
    path = os.path.join(ROOT, "config.json")
    if not os.path.exists(path):
        sys.exit("config.json がありません。config.example.json をコピーして、この PC の場所に書き換えてください。")
    cfg = load_json(path)
    ex = os.path.join(ROOT, "config.example.json")
    if os.path.exists(ex):
        missing = [k for k in load_json(ex) if not k.startswith("_") and k not in cfg]
        if missing:
            print(f"（注意）config.json に無い項目：{', '.join(missing)}。config.example.json を見て足す",
                  file=sys.stderr)
    return cfg


def wait_pid(pid):
    """プロセスが終わるまで待つ。"""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not h:
            return  # もう終わっている
        k.WaitForSingleObject(h, 0xFFFFFFFF)
        k.CloseHandle(h)
    else:
        import time
        while True:
            try:
                os.kill(pid, 0)
            except OSError:
                return
            time.sleep(10)


def train_summary(out_dir, name):
    """学習が終わった後の要約：保存できた LoRA・loss の NaN・ログの最後。"""
    import glob
    saved = sorted(os.path.basename(p) for p in glob.glob(os.path.join(out_dir, glob.escape(name) + "*.safetensors")))
    print(f"保存できた LoRA：{len(saved)} 個", *saved, sep="\n  ")
    # sd-scripts の run_control は、loss が NaN・inf になると events.jsonl に anomaly（non_finite_loss）を1回書く
    events = os.path.join(out_dir, name + "_run", "events.jsonl")
    if os.path.exists(events):
        bad = None
        with open(events, encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if rec.get("kind") == "non_finite_loss":
                    bad = rec
                    break
        print("loss の NaN：" + (f"あり（step {bad.get('step')} から。その前の epoch の LoRA を使う）" if bad else "なし"))
    log = os.path.join(out_dir, name + ".log")
    if os.path.exists(log):
        with open(log, encoding="utf-8", errors="replace") as f:
            lines = [s for s in f.read().replace("\r", "\n").split("\n") if s.strip() and not s.startswith("Sampling")]
        print("ログの最後：", *lines[-8:], sep="\n  ")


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


def outfit_tags(tags, row):
    """服のタグ（距離ごと）から、その構図で使う1つを選ぶ。後ろ姿は <距離>_back があればそれ。無い距離は upper。"""
    if row.get("flag") == "back" and tags.get(row["dist"] + "_back"):
        return tags[row["dist"] + "_back"]
    return tags.get(row["dist"]) or tags["upper"]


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
