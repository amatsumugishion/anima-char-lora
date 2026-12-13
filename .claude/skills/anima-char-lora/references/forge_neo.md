# Forge Neo（生成と評価に使う）

## 生成の条件

- API：`<forge_url>/sdapi/v1/txt2img`（A1111 互換。起動オプションに `--api`）。
- ER SDE / Beta / 30 steps / CFG 4（config.json の `gen` で変えられる）。サイズは顔・上半身 1024×1024、全身 832×1216。
- 生成の前に `/sdapi/v1/options` の `sd_model_checkpoint` が Anima か確かめる。違うなら config.json の `forge_checkpoint` にモデル名を書くと、生成ごとに切り替える。
- 同じ seed・同じ条件なら、同じ画像がバイト単位で再現する（2026-12-13 に確かめた）。

## LoRA を使う

- Qwen3（テキストエンコーダー）も学習した LoRA は、そのままでは読めない。`scripts/convert_for_forge.py` で ComfyUI 形式に変換する（中身は sd-scripts の `networks/convert_anima_lora_to_comfy.py`）。
- 置き場所は Forge Neo の `Model/Lora/` の下（サブフォルダでもよい）。置いたら `POST /sdapi/v1/refresh-loras` → `GET /sdapi/v1/loras` で一覧に出たか確かめる。
- プロンプトに `<lora:<ファイル名>:1>`。効いたかは、生成の記録（log.jsonl の infotext）に `Lora hashes` があるかで確かめる。

## 起動（Windows・Claude Code から裏で起動するとき）

- 配布の `ForgeNeo.bat` を Claude Code から起動すると `'webui.bat' is not recognized` で止まることがある。
- 環境変数を設定して `webui.bat` を直接呼ぶと動いた（作業フォルダは `sd-webui-forge-neo`、ウィンドウは最小化）。
  ```
  cmd /c "chcp 65001 >NUL & set "COMMANDLINE_ARGS=--port 7861 --api --uv" & set "PYTHON=<forge>\sd-webui-forge-neo\venv\Scripts\python.exe" & set "VENV_DIR=<forge>\sd-webui-forge-neo\venv" & set "PATH=<forge>\EasyTools\Uv\env;%PATH%" & call <forge>\sd-webui-forge-neo\webui.bat"
  ```
- 約3分で API が 200 を返す。起動中の llama-cpp-python の警告は本体に影響しない。
- 学習の前には Forge Neo を閉じてもらう（VRAM を空ける）。
