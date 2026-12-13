"""学習した LoRA を ComfyUI 形式に変換して、Forge Neo の Lora フォルダに置く。

Qwen3（テキストエンコーダー）も学習した LoRA は、そのままでは Forge Neo / ComfyUI で読めない。
sd-scripts の networks/convert_anima_lora_to_comfy.py で変換する。

使い方：python scripts/convert_for_forge.py <プロジェクト> --name <学習の名前> --epochs 5,8,10 [--dry-run]
  出力：<forge_lora_dir>/<トリガー>/<name>_e05_comfy.safetensors など
  プロンプトでは <lora:<name>_e05_comfy:1> で呼ぶ（Forge Neo の画面で LoRA 一覧の更新が要ることがある）
  sd-scripts は最後の epoch だけ番号なし（<name>.safetensors）で保存する。最後が何 epoch かは、番号付きのファイルから
  自動で決める（短い学習で --epochs 1,2 でもよい）。--last で指定もできる。--dry-run はどのファイルを変換するかを出すだけ。
"""
import argparse
import glob
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", required=True)
ap.add_argument("--epochs", required=True, help="例 5,8,10。最後の epoch は <name>.safetensors")
ap.add_argument("--last", type=int, default=0, help="学習の epoch 数（0 なら番号付きのファイルから自動で決める）")
ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()
cfg = load_config()
P = Project(a.project)
SD = cfg["sd_scripts_dir"]
PY = cfg.get("sd_scripts_python") or os.path.join(SD, "venv", "Scripts", "python.exe")
out_dir = P.p("train", "out")
final = os.path.join(out_dir, f"{a.name}.safetensors")
nums = [int(m.group(1)) for p in glob.glob(os.path.join(out_dir, f"{glob.escape(a.name)}-*.safetensors"))
        if (m := re.fullmatch(re.escape(a.name) + r"-(\d{6})\.safetensors", os.path.basename(p)))]
last = a.last or ((max(nums) + 1 if nums else 1) if os.path.exists(final) else 0)
print(f"最後の epoch：{last}（番号付き {len(nums)} 個）" if last else "最後のファイル（番号なし）がまだ無い（学習が終わっていない）")
dst_dir = os.path.join(cfg["forge_lora_dir"], P.trigger)
if not a.dry_run:
    os.makedirs(dst_dir, exist_ok=True)
for e in (int(x) for x in a.epochs.split(",")):
    src = final if e == last else os.path.join(out_dir, f"{a.name}-{e:06d}.safetensors")
    dst = os.path.join(dst_dir, f"{a.name}_e{e:02d}_comfy.safetensors")
    if os.path.exists(dst):
        print("もうある：", dst)
        continue
    if not os.path.exists(src):
        sys.exit(f"見つからない：{src}")
    if a.dry_run:
        print(f"変換する：{os.path.basename(src)} → {dst}")
        continue
    subprocess.run([PY, os.path.join(SD, "networks", "convert_anima_lora_to_comfy.py"), src, dst], check=True, cwd=SD)
    print("変換：", dst, f"→ <lora:{a.name}_e{e:02d}_comfy:1>")
