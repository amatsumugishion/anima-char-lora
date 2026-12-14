# Forge Neo（生成と評価に使う）

## 生成の条件

- API：`<forge_url>/sdapi/v1/txt2img`（A1111 互換。起動オプションに `--api` が要る。下の節）。
- ER SDE / Beta / 30 steps / CFG 4（config.json の `gen` で変えられる）。サイズは顔・上半身 1024×1024、全身 832×1216。
- 生成の前に `/sdapi/v1/options` の `sd_model_checkpoint` が Anima か確かめる。違うなら config.json の `forge_checkpoint` に `/sdapi/v1/sd-models` の `title`（例 `unet\Anima_Official\anima-base-v1.0.safetensors [bd43b7cffe]`）を書くと、生成ごとに切り替える。
- 同じ seed・同じ条件なら、同じ画像がバイト単位で再現する（2026-12-13 に確かめた）。

## LoRA を使う

- Qwen3（テキストエンコーダー）も学習した LoRA は、そのままでは読めない。`scripts/convert_for_forge.py` で ComfyUI 形式に変換する（中身は sd-scripts の `networks/convert_anima_lora_to_comfy.py`）。
- 置き場所は `config.json` の `forge_lora_dir`（普通の Forge Neo は `models/Lora`、かんたん導入版 EasyForgeNeo は `Model/Lora`。サブフォルダでもよい。`/sdapi/v1/loras` の `path` で本当の場所が分かる。EasyForgeNeo では `path` が `sd-webui-forge-neo/models/Lora/…` と出るが、`Model/Lora` とリンクでつながった同じフォルダなので、どちらを書いてもよい）。置いたら `POST /sdapi/v1/refresh-loras` → `GET /sdapi/v1/loras` で一覧に出たか確かめる。
- プロンプトに `<lora:<ファイル名>:1>`。効いたかは、生成の記録（log.jsonl の infotext）に `Lora hashes` があるかで確かめる。

## `--api` が要る（普通に起動しただけでは使えない）

このリポジトリは Forge Neo に API で生成を頼むので、起動オプションに **`--api`** が要る。付けずに起動すると、画面は普通に使えても `/sdapi/v1/...` が答えない（404 か接続できない）。

- 確かめ方：`curl -s <forge_url>/sdapi/v1/options` が JSON を返すか。ブラウザで `<forge_url>/docs` を開いて API の一覧が出るかでもよい。
- 足し方（起動用の bat の `COMMANDLINE_ARGS` に足す）：
  - 普通の Forge Neo：`webui-user.bat` の `set COMMANDLINE_ARGS=` を `set COMMANDLINE_ARGS=--api` にする。`webui-user.bat` を写して名前を変えた bat で起動している人も多いので、ユーザーがふだん起動に使っている bat を聞いて、その中の `COMMANDLINE_ARGS` を見る。
  - かんたん導入版（EasyForgeNeo）：`ForgeNeo.bat` の `set COMMANDLINE_ARGS=...` の行に `--api` を足す。
- 完全自動で閉じる・起動し直すなら、`--api-server-stop` も足す（`/sdapi/v1/server-kill` で閉じられるようになる）。これが無い起動では、`forge_ctl.py stop` に `--force`（窓ごと閉じる）が要る。`--force` はユーザーが開いた Forge Neo には許可を取ってから。
- ポート：普通は 7860、EasyForgeNeo の例は `--port 7861`。A1111 も 7860 を使うので、`config.json` の `forge_url` と合わせる。

## 起動・終了を Claude Code からする（scripts/forge_ctl.py）

`config.json` の `forge_start` に、cmd で実行する1行を書くと、`forge_ctl.py start` で起動（最小化）、`stop` で閉じられる。`status` で動いているか・モデル・API で閉じられるか・VRAM が分かる。

- 起動の1行は、**環境変数を設定して `webui.bat` をフルパスで呼ぶ**形にする。配布の `ForgeNeo.bat` をそのまま呼んだり `call webui.bat` と書いたりすると、新しい窓では `'webui.bat' is not recognized` で止まることがある。
- EasyForgeNeo（作者の PC で確かめた。`<forge>` は EasyForgeNeo のフォルダ。JSON に書くときは `\` を `\\`、`"` を `\"` にする）：
  ```
  chcp 65001 >NUL & set "COMMANDLINE_ARGS=--port 7861 --api --api-server-stop --uv" & set "PYTHON=<forge>\sd-webui-forge-neo\venv\Scripts\python.exe" & set "VENV_DIR=<forge>\sd-webui-forge-neo\venv" & set "PATH=<forge>\EasyTools\Uv\env;%PATH%" & cd /d <forge>\sd-webui-forge-neo & call <forge>\sd-webui-forge-neo\webui.bat
  ```
- 普通の Forge Neo（別の PC で確かめた。`<forge>` は `webui.bat` のあるフォルダ。ふだんの起動の bat にほかの引数（`--port 7861`・`--reserve-vram 2` など）があれば、そのまま写す）：
  ```
  set "COMMANDLINE_ARGS=--api --api-server-stop --port 7861" & cd /d "<forge>" & call "<forge>\webui.bat"
  ```
  - パスに空白があれば `"` で囲む（JSON では `\"`）。
- 起動は2回目以降20秒ほど（初回やモデルを替えた後は3分ほど）。起動中の llama-cpp-python の警告は本体に影響しない。
- `webui.bat` は Python が終わると `pause` で止まるので、`forge_ctl.py start` で開いた窓は `stop` のときに一緒に閉じる（記録は `.forge_ctl.pid`）。
- Forge Neo を閉じたり起動し直したりすると、開いていたブラウザのタブに「Connection to backend API service failed」（拡張機能 prompt-all-in-one）などが出る。サーバーが止まった・替わっただけなので、タブを再読み込みすれば直る。
- 学習の前には Forge Neo を閉じる（VRAM を空ける）。ユーザーが開いたものは許可を取ってから。
