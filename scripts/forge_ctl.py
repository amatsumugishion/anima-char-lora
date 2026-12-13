"""Forge Neo の様子を見る・起動する・閉じる（完全自動モードで、学習の前に閉じて後で起動し直すのに使う）。

使い方：
  python scripts/forge_ctl.py status          # 動いているか・選ばれているモデル・API で閉じられるか・VRAM
  python scripts/forge_ctl.py start           # config.json の forge_start で起動し、API が答えるまで待つ（約3分）
  python scripts/forge_ctl.py stop            # /sdapi/v1/server-kill で閉じ、止まるまで待つ
  python scripts/forge_ctl.py stop --force    # server-kill が無いとき（--api-server-stop なしで起動した）、ポートを使っているプロセスを終わらせる

- API で閉じるには、Forge Neo を `--api --api-server-stop` 付きで起動しておく（forge_start に入れる）。
- --force はユーザーが起動した Forge Neo も終わらせるので、ユーザーの許可があるときだけ使う。
- forge_start は cmd で実行する1行（例は .claude/skills/anima-char-lora/references/forge_neo.md）。
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_config  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("action", choices=["status", "start", "stop"])
ap.add_argument("--force", action="store_true")
ap.add_argument("--timeout", type=int, default=600, help="起動を待つ秒数")
a = ap.parse_args()
cfg = load_config()
url = cfg["forge_url"].rstrip("/")
port = urlparse(url).port or 7860
PIDFILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".forge_ctl.pid")


def get(path, timeout=5):
    try:
        with urllib.request.urlopen(url + path, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def up():
    return get("/sdapi/v1/options") is not None


def can_kill():
    spec = get("/openapi.json", timeout=10) or {}
    return "/sdapi/v1/server-kill" in spec.get("paths", {})


def vram():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
        used, total = [int(x) for x in out.split(",")]
        return f"VRAM {used / 1024:.1f} / {total / 1024:.1f} GB 使用中"
    except Exception:
        return "VRAM は読めなかった（nvidia-smi が無い）"


def pid_on_port():
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True).stdout.decode("mbcs", "replace")
    for line in out.splitlines():
        p = line.split()
        if len(p) >= 5 and p[3] == "LISTENING" and p[1].endswith(f":{port}"):
            return int(p[4])
    return None


def wait(cond, sec, label):
    t0 = time.time()
    while time.time() - t0 < sec:
        if cond():
            print(f"{label}（{time.time() - t0:.0f} 秒）")
            return True
        time.sleep(5)
    return False


if a.action == "status":
    o = get("/sdapi/v1/options")
    if o is None:
        print(f"止まっている（{url} が答えない。起動していないか、--api なしで起動した）")
    else:
        print(f"動いている：{url}")
        print("モデル：", o.get("sd_model_checkpoint"))
        print("API で閉じる：", "できる" if can_kill() else "できない（--api-server-stop なしで起動した。閉じるなら stop --force）")
    print(vram())

elif a.action == "start":
    if up():
        sys.exit(print(f"もう動いている：{url}"))
    cmd = cfg.get("forge_start", "").strip()
    if not cmd:
        sys.exit("config.json に forge_start が無い。起動の1行を書く（forge_neo.md の例）。")
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 7  # 最小化して前に出さない
    proc = subprocess.Popen("cmd /c " + cmd, startupinfo=si,
                            creationflags=subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP)
    with open(PIDFILE, "w") as f:
        f.write(str(proc.pid))
    print("起動した。API が答えるまで待つ…")
    if not wait(up, a.timeout, "API が答えた"):
        sys.exit(f"{a.timeout} 秒たっても答えない。Forge Neo の窓（最小化）にエラーが出ていないか見る。")
    print(vram())

else:  # stop
    if not up():
        sys.exit(print("もう止まっている。", vram()))
    if can_kill():
        try:
            urllib.request.urlopen(urllib.request.Request(url + "/sdapi/v1/server-kill", method="POST"), timeout=10)
        except Exception:
            pass  # 閉じる途中で接続が切れるのは普通
    elif a.force:
        pid = pid_on_port()
        if pid is None:
            sys.exit(f"ポート {port} を使っているプロセスが見つからない。")
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        print(f"プロセス {pid} を終わらせた。")
    else:
        sys.exit("API で閉じられない（--api-server-stop なしで起動した）。ユーザーに閉じてもらうか、許可があれば stop --force。")
    if not wait(lambda: not up() and pid_on_port() is None, 90, "止まった"):
        sys.exit("90 秒たっても止まらない。")
    if os.path.exists(PIDFILE):  # start で開いた窓は webui.bat の pause で残るので閉じる
        subprocess.run(["taskkill", "/PID", open(PIDFILE).read().strip(), "/T", "/F"], capture_output=True)
        os.remove(PIDFILE)
        print("start で開いた窓も閉じた。")
    time.sleep(5)
    print(vram())
