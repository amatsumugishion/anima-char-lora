"""ジョブの JSON を Forge Neo（A1111 互換 API）で1枚ずつ生成する。

使い方：python scripts/gen_jobs.py <jobs.json> <出力フォルダ> [--dry-run]
  jobs.json: [{"name", "prompt", "neg", "seed", "w", "h"}, ...]
  共通の条件：ER SDE / Beta / 30 steps / CFG 4（config.json の gen で変えられる）
  すでにある画像は飛ばす（途中で止めても、もう一度同じコマンドで続きから）。
  記録は <出力フォルダ>/log.jsonl に追記する（infotext に LoRA が効いたかが残る）。
"""
import base64
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_config, load_json, png_name  # noqa: E402

jobs_path, out = sys.argv[1], sys.argv[2]
dry = "--dry-run" in sys.argv
cfg = load_config()
url = cfg["forge_url"].rstrip("/") + "/sdapi/v1/txt2img"
g = {"steps": 30, "cfg_scale": 4, "sampler_name": "ER SDE", "scheduler": "beta", **cfg.get("gen", {})}
jobs = load_json(jobs_path)
if not dry:
    try:
        urllib.request.urlopen(cfg["forge_url"].rstrip("/") + "/sdapi/v1/options", timeout=30)
    except Exception as e:
        raise SystemExit(f"Forge Neo の API が答えない（{cfg['forge_url']}）：{e}\n"
                         "起動していないか、--api なしで起動した。forge_start を書いてあれば python scripts/forge_ctl.py start で起動できる")
os.makedirs(out, exist_ok=True)
done = 0
for j in jobs:
    p = os.path.join(out, png_name(j))
    if dry:
        print(p, j["w"], j["h"], j["prompt"][:120])
        continue
    if os.path.exists(p):
        continue
    body = {"prompt": j["prompt"], "negative_prompt": j["neg"], "seed": j["seed"],
            "width": j["w"], "height": j["h"], **g}
    if cfg.get("forge_checkpoint"):
        body["override_settings"] = {"sd_model_checkpoint": cfg["forge_checkpoint"]}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t = time.time()
    r = json.load(urllib.request.urlopen(req, timeout=900))
    with open(p, "wb") as f:
        f.write(base64.b64decode(r["images"][0]))
    info = json.loads(r["info"]).get("infotexts", [""])[0]
    rec = {**j, "file": p, "sec": round(time.time() - t, 1), "infotext": info}
    with open(os.path.join(out, "log.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    done += 1
    print(os.path.basename(p), rec["sec"], flush=True)
if not dry:
    print("done", done)
