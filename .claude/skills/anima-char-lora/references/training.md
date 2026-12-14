# 学習（sd-scripts v0.13.1 以降）

## 入れ方

別の PC で通った並び（約3分・venv 7.6GB。`<sd>` は入れるフォルダ。Python 3.10 が要るので `py -0p` で入っているかを先に見る）。導入は大きな書き込みなので、ユーザーの許可を取ってから。clone の後、`git -C <sd> describe --tags` で v0.13.1 以降かを見る。`<-e . を外した requirements.txt>` は、`requirements.txt` から `-e .` の行を消して scratchpad などに書いたもの（下の落とし穴）。

```
git clone https://github.com/kohya-ss/sd-scripts <sd>
py -3.10 -m venv <sd>/venv
<sd>/venv/Scripts/python -m pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
<sd>/venv/Scripts/python -m pip install -r <-e . を外した requirements.txt>
<sd>/venv/Scripts/python -m pip install -e <sd>
```

## 入れ方の落とし穴

- `requirements.txt` の最後の `-e .` は「pip を実行したフォルダ」を指す。sd-scripts のフォルダに移らずに `pip install -r <フルパス>/requirements.txt` すると、今いるフォルダを入れようとして全部が失敗する（`does not appear to be a Python project`）。
  - 対処：`-e .` の行を外したファイルで入れてから、`pip install -e <sd-scripts のフルパス>` で本体を入れる。
- RTX 50 シリーズは PyTorch 2.8.0 ＋ CUDA 12.8 以降（sd-scripts の README）。確かめた組み合わせは Python 3.10.6・torch 2.8.0+cu128（合計 7.7GB）。
- `accelerate config` は要らない。単一 GPU なら `python anima_train_network.py` を直接起動すればよい。

## 既定の設定（start_train.py）

| 項目 | 値 | メモ |
|---|---|---|
| network_dim / alpha | 4 / 1 | 学習率 1e-4 は alpha 1 が前提。alpha を上げるなら学習率を下げる |
| 学習率・optimizer・scheduler | 1e-4・AdamW・constant | |
| timestep_sampling・discrete_flow_shift | sigmoid・1.0 | |
| repeats × epoch | 10 × 10 | 38枚で 3800 ステップ。毎 epoch 保存して比べる |
| 解像度 | 1024、バケット 256〜2048、batch 1 | batch を上げても速くならない（公式） |
| Qwen3 の学習 | する（重み 1428 個のうち 588 個が Qwen3） | `--te-off` で画像側だけ（公式の例はこちら） |
| Windows | `--max_data_loader_n_workers 2 --persistent_data_loader_workers` | 付けないと少ない枚数で数倍遅くなることがある（公式） |

## 見守り（--run_control）

- 状態は `train/out/<name>_run/`（status.json・events.jsonl・loss.jsonl）。
- `<python> <sd-scripts>/tools/run_control_cli.py <run> status`。`sample`・`save`・`stop` もあるが、止めるのはユーザーが決める。
- 起動から数分（モデルを読んでいる間）は status.json がまだ無く、`status` は「status.json is not found … --run_control?」と出る。`--run_control` は付いているので、学習が始まるまで待てばよい。
- Windows では status.json を開きっぱなしにしない。
- ログ（`train/out/<name>.log`）は進み具合を `\r` で上書きするので、`tail` だけでは何も出ないように見える。`tr '\r' '\n' < <log> | tail` で読む。
- 終わりを待つのは `start_train.py --wait`（裏の処理で動かすと、学習が終わったときに完了の通知が来る）か `wait_train.py`。終わると、保存できた LoRA・loss の NaN・ログの最後が出る。
- 学習中に描けるサンプルは、基本的に `sample_prompts.txt` のプロンプトだけ。プロンプトは学習の最初にまとめてエンコードされ、テキストエンコーダーの出力をキャッシュする設定（`--te-off`）ではテキストエンコーダーが手元に残らないため（sd-scripts の docs/agent_guide.md）。Qwen3 も学習する既定の設定で新しいプロンプトが描けるかは確かめていない。後で見たいものは最初から入れておく（`--s 0` で予備にできる。学習中にファイルを書き換えない）。新しいプロンプトは `tools/run_control_sample_prompt.py` でも描ける（同じ説明書）。
- loss は参考程度。サンプル画像を見て判断する。

## 過学習と学習不足

| | 学習不足 | 過学習 |
|---|---|---|
| 見た目 | キャラが似ない | プロンプトを変えても同じ絵、学習画像のポーズ・背景しか出ない、色のにじみ |
| 強さを変えると | 上げると良くなる | 下げると良くなる |
| 目安 | — | トリガーなしの `1girl` でキャラが出る（漏れ） |

## sunohara_saku v1 で見えた変化（参考）

- e01〜02：髪全体がピンクや水色に広がる。
- e06〜07：髪がボブに寄る。
- e08〜10：黒髪ロング＋毛先が水色→ピンクに戻り、お面も出る。e10 が最良だった。
- どの epoch でも、トリガーなしで毛先の色が漏れた。
