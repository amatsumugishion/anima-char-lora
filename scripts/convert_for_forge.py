"""学習した LoRA を ComfyUI 形式に変換して、Forge Neo の Lora フォルダに置く。

Qwen3（テキストエンコーダー）も学習した LoRA は、そのままでは Forge Neo / ComfyUI で読めない。
sd-scripts の networks/convert_anima_lora_to_comfy.py で変換する。

使い方：python scripts/convert_for_forge.py <プロジェクト> --name <学習の名前> --epochs 5,8,10
  出力：<forge_lora_dir>/<トリガー>/<name>_e05_comfy.safetensors など
  プロンプトでは <lora:<name>_e05_comfy:1> で呼ぶ（Forge Neo の画面で LoRA 一覧の更新が要ることがある）
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", required=True)
ap.add_argument("--epochs", required=True, help="例 5,8,10。最後の epoch は <name>.safetensors")
ap.add_argument("--last", type=int, default=10, help="学習の epoch 数（最後のファイルに番号が付かないため）")
a = ap.parse_args()
cfg = load_config()
P = Project(a.project)
SD = cfg["sd_scripts_dir"]
PY = cfg.get("sd_scripts_python") or os.path.join(SD, "venv", "Scripts", "python.exe")
out_dir = P.p("train", "out")
dst_dir = os.path.join(cfg["forge_lora_dir"], P.trigger)
os.makedirs(dst_dir, exist_ok=True)
for e in (int(x) for x in a.epochs.split(",")):
    src = os.path.join(out_dir, f"{a.name}.safetensors" if e == a.last else f"{a.name}-{e:06d}.safetensors")
    dst = os.path.join(dst_dir, f"{a.name}_e{e:02d}_comfy.safetensors")
    if os.path.exists(dst):
        print("もうある：", dst)
        continue
    if not os.path.exists(src):
        sys.exit(f"見つからない：{src}")
    subprocess.run([PY, os.path.join(SD, "networks", "convert_anima_lora_to_comfy.py"), src, dst], check=True, cwd=SD)
    print("変換：", dst, f"→ <lora:{a.name}_e{e:02d}_comfy:1>")
