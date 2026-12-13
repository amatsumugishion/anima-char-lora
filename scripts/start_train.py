"""sd-scripts（v0.13.1 以降）の anima_train_network.py で、キャラ LoRA の学習を裏で起動する。

使い方：
  python scripts/start_train.py <プロジェクト> --name <トリガー>_v1 --dry-run   コマンドを表示するだけ
  python scripts/start_train.py <プロジェクト> --name <トリガー>_v1             起動する（ログは train/out/<name>.log）
  python scripts/start_train.py <プロジェクト> --name <トリガー>_v1 --wait      起動して、終わるまで待つ
      Claude Code は --wait 付きを裏の処理（run_in_background）で動かす。学習が終わるとコマンドも終わり、完了の通知が来る。
      学習そのものは切り離して動くので、待つ側が途中で止まっても学習は続く。待ち直すのは scripts/wait_train.py。
      終わったら、保存できた LoRA・loss の NaN・ログの最後を表示する。

既定の条件（作者の前の LoRA と同じ。Anima LoRA Factory v2.3 の設定を safetensors のメタデータで確かめたもの）：
  dim 4・alpha 1・lr 1e-4・AdamW・constant・sigmoid・discrete_flow_shift 1.0・bf16・10 epoch・毎 epoch 保存
  Qwen3（テキストエンコーダー）も学習する（--te-off で画像側だけ）
見守り：sd-scripts の tools/run_control_cli.py <train/out/<name>_run> status
  学習を止める・一時停止するのはユーザーが決める（sd-scripts の docs/agent_guide.md）。
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, load_config, train_summary  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", required=True, help="出力の名前。毎回新しい名前にする（例 sunohara_saku_v1）")
ap.add_argument("--epochs", type=int, default=10)
ap.add_argument("--dim", type=int, default=4)
ap.add_argument("--alpha", type=float, default=1)
ap.add_argument("--lr", default="1e-4")
ap.add_argument("--te-off", action="store_true", help="テキストエンコーダーを学習しない（画像側だけ）")
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--wait", action="store_true", help="学習が終わるまで待ち、終わったら要約を出す")
a = ap.parse_args()

cfg = load_config()
P = Project(a.project)
SD = cfg["sd_scripts_dir"]
PY = cfg.get("sd_scripts_python") or os.path.join(SD, "venv", "Scripts", "python.exe")
TR = P.p("train")
OUT = os.path.join(TR, "out")

args = [
    PY, os.path.join(SD, "anima_train_network.py"),
    "--pretrained_model_name_or_path", cfg["anima_model"],
    "--qwen3", cfg["qwen3"],
    "--vae", cfg["vae"],
    "--dataset_config", os.path.join(TR, "dataset.toml"),
    "--output_dir", OUT, "--output_name", a.name, "--save_model_as", "safetensors",
    "--network_module", "networks.lora_anima", "--network_dim", str(a.dim), "--network_alpha", f"{a.alpha:g}",
    "--learning_rate", a.lr, "--optimizer_type", "AdamW", "--lr_scheduler", "constant",
    "--timestep_sampling", "sigmoid", "--discrete_flow_shift", "1.0",
    "--max_train_epochs", str(a.epochs), "--save_every_n_epochs", "1",
    "--mixed_precision", "bf16", "--gradient_checkpointing",
    "--cache_latents", "--qwen_image_vae_2d",
    "--max_data_loader_n_workers", "2", "--persistent_data_loader_workers",
    "--sample_prompts", os.path.join(TR, "sample_prompts.txt"),
    "--sample_every_n_epochs", "1", "--sample_at_first",
    "--seed", "42",
    "--run_control", "--console_log_simple",
]
if a.te_off:
    args += ["--network_train_unet_only", "--cache_text_encoder_outputs"]

for p in [PY, args[1], cfg["anima_model"], cfg["qwen3"], cfg["vae"],
          os.path.join(TR, "dataset.toml"), os.path.join(TR, "sample_prompts.txt")]:
    if not os.path.exists(p):
        sys.exit(f"見つからない：{p}")

if a.dry_run:
    print(subprocess.list2cmdline(args))
    sys.exit(0)

os.makedirs(OUT, exist_ok=True)
log = os.path.join(OUT, a.name + ".log")
run_dir = os.path.join(OUT, a.name + "_run")
if os.path.exists(run_dir):
    sys.exit(f"{run_dir} がもうある。--name を変えてから起動する")
env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
with open(log, "w", encoding="utf-8") as f:
    p = subprocess.Popen(args, cwd=SD, stdout=f, stderr=subprocess.STDOUT, env=env, creationflags=flags,
                         start_new_session=os.name != "nt")
with open(os.path.join(OUT, a.name + ".pid"), "w") as f:
    f.write(str(p.pid))
print("pid", p.pid)
print("log", log)
print("run", run_dir, "（status.json はモデルを読み終えて学習が始まってからできる。最初の数分は無い）", flush=True)
if a.wait:
    code = p.wait()
    print(f"学習のプロセスが終わった（終了コード {code}）")
    train_summary(OUT, a.name)
    sys.exit(code)
