"""start_train.py で起動した学習が終わるまで待ち、終わったら要約を出す。

使い方：python scripts/wait_train.py <プロジェクト> --name <学習の名前>
  start_train.py --wait の待つ側が途中で止まったとき（Claude Code を開き直した等）に、待ち直す。
  Claude Code は裏の処理（run_in_background）で動かす。学習が終わるとコマンドも終わり、完了の通知が来る。
  学習の pid は train/out/<name>.pid（start_train.py が書く）。
  終わったら、保存できた LoRA・loss の NaN・ログの最後を表示する（終了コードは start_train.py --wait でしか分からない）。
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Project, train_summary, wait_pid  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", required=True)
a = ap.parse_args()
P = Project(a.project)
OUT = P.p("train", "out")
pidfile = os.path.join(OUT, a.name + ".pid")
if not os.path.exists(pidfile):
    sys.exit(f"見つからない：{pidfile}（start_train.py で起動した学習か、--name を確かめる）")
with open(pidfile) as f:
    pid = int(f.read().strip())
print("待つ：pid", pid, flush=True)
wait_pid(pid)
print("学習のプロセスが終わった")
train_summary(OUT, a.name)
