---
name: anima-char-lora
description: Anima（anima-base）のキャラ LoRA を、学習画像の生成 → 選別 → キャプション → sd-scripts で学習 → Forge Neo で評価まで通しで作る手順。「キャラ LoRA を作りたい」「このキャラの LoRA」「学習画像を作って」「キャプションを付けて」「LoRA を学習して」「どの epoch がいい？」「LoRA をテストして」と言われたら必ず使う。
---

# Anima キャラ LoRA を通しで作る

このリポジトリの `scripts/` を順に使う。どのスクリプトも先頭の説明に使い方がある。
キャラごとの作業フォルダは `projects/<トリガー>/`（git に入れない）。例は `examples/sunohara_saku/character.json`。

## 守ること（全工程）

- 返答と途中の一言は日本語。ファイル操作の前に「読み取り / 書き込み / 削除」を言う。リポジトリと projects/ の外に書くとき（Forge Neo の Lora フォルダ、sd-scripts の導入など）は先に許可を取る。
- **画像は必ず自分の目で見てから進む。** 一覧（`grid.py`・`eval_sheet.py`）で全体を見て、気になる候補は元の画像を等倍で切り出して見る（縮小だけで決めない）。
- 公開する記事に使う前提で、際どい絵（胸元・スカートの中・太もも）は選ばない・載せない。品質タグに `safe` を入れる。LoRA なしの比較は元のモデルのくせで際どくなることがあるので、見てから出す。
- 裏で動かした生成・学習は、完了の通知が来るまで「終わった」と言わない。
- 学習を止める・一時停止するのはユーザーが決める（sd-scripts の docs/agent_guide.md と同じ）。

## 環境が違うとき（ComfyUI だけ・SDXL など別のモデル）

確かめたのは「Anima ＋ Forge Neo ＋ sd-scripts v0.13.1」だけ。違う環境なら、始める前にユーザーにそう伝え、進め方を聞く。

- 置き換える所は README の「ほかの環境で使う場合」の表のとおり。考え方（構図・選別・キャプション・評価）は使い、スクリプトは書き換える。
- **学習の設定値（dim 4・alpha 1・lr 1e-4・10 epoch・Qwen3・flow shift）を別のモデルに持ち込まない。** エラーにならずに似ない LoRA ができる。そのモデルでよく使われる値を調べて（出典つき）、ユーザーに見せてから決める。
- 書き換えたスクリプトは、本番の前に1件だけ動かして成果物（画像・LoRA のファイル）を見てから増やす。試していない組み合わせなので、結果の報告にもそう書く。
- 元の Stable Diffusion WebUI（A1111）は Anima に対応していない。Anima で作るなら Forge Neo か ComfyUI が要る。

## 0. 準備

1. `config.json` があるか（無ければ `config.example.json` をコピーしてユーザーと一緒に書く）。
2. Forge Neo が動いているか：`curl -s <forge_url>/sdapi/v1/sd-models`。7860 は A1111 のことがあるので、Anima が選ばれているか中身で見る。起動のしかたは [references/forge_neo.md](references/forge_neo.md)。
3. sd-scripts v0.13.1 以降が入っているか（`anima_train_network.py` と `--run_control` がある版）。入れ方の落とし穴は [references/training.md](references/training.md)。
4. キャラを受け取って `projects/<トリガー>/character.json` を作る（`templates/character.template.json` を写して埋める）。受け取り方と聞くことは [references/character_intake.md](references/character_intake.md)。
   - **参考の絵・プロンプト・文章のどれでも受け取れる。** 絵は開いて特徴をタグに直し、絵で分からない所（左右・色の順番）だけ聞く。プロンプトは特徴・いつもの服・構図・品質に仕分ける。
   - `features` は見える範囲ごとに分ける（`dists`：その距離でだけ書く、`hide`：後ろ姿 `back`・真横 `nopupil` で書かない）。
   - `outfits`：`main`（いつもの服。学習画像の7割以上）と `alt1`〜（ほかの服）。服ごとに距離別のタグと英文。
   - `unseen_outfit`：学習に入れない服（評価で「服を替えられるか」に使う）。
5. **見た目の確かめ**：基準の4構図を2枚ずつ作ってユーザーに見せ、イメージと合ってから先へ進む（character_intake.md の最後）。
6. **最初に3つ聞いておく**（後で変えてもよい）。
   - 目的：「LoRA が欲しいだけ」（既定）か「記事・検証にしたい（途中経過や比べた画像も欲しい）」か。**LoRA が欲しいだけの人に、epoch ごとの変化や比較の一覧を見せない。** 4〜6章は目的で出すものが変わる。
   - 1構図あたり何枚作るか：既定6枚（38構図×6＝228枚、1枚15秒ほどで約1時間）。少ないと全部弱い構図が増え、多いと選ぶ手間が増える。
   - 選ぶのは誰か：「Claude Code が選ぶ」「自分で選ぶ（選別ページ）」「Claude Code が選んで自分が直す」。

## 1. 構図表と試しの生成

- 構図は `templates/compositions_38.json`（顔アップ8・上半身12・全身18、後ろ姿あり、いつもの服27。各行の `intent` が狙い）。プロンプトの組み立て（見えない物は書かない）の理由は [references/dataset_design.md](references/dataset_design.md)。変えるときは `projects/<トリガー>/compositions.json` にコピーして直す。
- `python scripts/build_jobs.py projects/<T> --name try1 --per 1 --step 1 --seed-base 3000` → `gen_jobs.py` で38枚。
- **全部見る。** 構図どおりか、見えない特徴を描こうとして構図が崩れていないか（後ろ姿が振り返る等）。崩れたら構図タグか `hide`/`dists` を直して試し直す。

## 2. 本番の生成と選別

構図ごとの狙いは構図表の `intent`、配分の考え方は [references/dataset_design.md](references/dataset_design.md)。

- `build_jobs.py --name gen --per <枚数> --seed-base 5000` → `gen_jobs.py`。
- **Claude Code が選ぶとき**：構図ごとに `grid.py gen <出力> --only <ID>` で候補を並べ、1枚選ぶ。基準：
  - 特徴がそろっている（色の順番・形・小物）。学習させたくない物（設定にない髪飾り・八重歯・別の色の混ざり）が無い
  - 顔と手が崩れていない、構図・表情が狙い（intent）どおり、際どくない（候補は等倍で確かめる）
  - 選んだものを `selection.json`（`id`・`file`・`reason`・`note`）に書き、理由と気になる点を `選別.md` の表にする。
- **人が選ぶとき**：`python scripts/selection_page.py projects/<T>` で `select.html` を作り、ユーザーに開いてもらう。構図ごとに1枚クリック、理由・気になる点を書き、「作り直したい」に印を付けられる。保存した `selection.json` をプロジェクトに置いてもらう。Claude Code が先に選んだ `selection.json` があれば、それが最初から表示される（直すだけで済む）。
- **全部弱い構図があったら、勝手に妥協も作り直しもせず聞く。** 構図の ID・弱い理由（例：毛先の色が出ない）・候補の一覧を見せて、次から選んでもらう。おすすめは作り直し（学習素材の質を優先）。
  1. seed を足して作り直す（何枚足すか。既定12枚）：`build_jobs.py --name redo --only <ID,...> --start-k <前の枚数> --per 12`。色が混ざるなら `--extra-neg "brown hair, grey hair"` なども提案する。
  2. 今の候補から一番ましなものを選ぶ（気になる点を記録に残す）。
  3. 構図を変える（compositions.json を直す）。
- 人が「作り直したい」に印を付けた構図（`redo: true`）も同じ。make_dataset.py は、選んでいない・作り直しの構図が残っていると止まる。

## 3. キャプション

方針は [references/caption_policy.md](references/caption_policy.md)、調べた内容と出典は [references/caption_research.md](references/caption_research.md)。

1. `python scripts/make_dataset.py projects/<T> --draft` で `general_tags.json` の下書き（構図タグの写し）を作る。
2. **1枚ずつ画像を見て直す。** 実際の距離（portrait / upper body / cowboy shot / full body）・向き・表情・視線・ポーズ・手・背景を書く。生成で頼んだが出なかったもの（from above など）は消し、出たもの（head tilt・petals など）は足す。キャラの特徴と服の中身は書かない。
3. `python scripts/make_dataset.py projects/<T>` → `dataset/` に画像と .txt。
4. `python scripts/caption_sheet.py projects/<T>` の一覧をユーザーに送って確かめてもらう。

## 4. 学習

1. `python scripts/make_train_config.py projects/<T>`（dataset.toml・sample_prompts.txt）。
2. `python scripts/start_train.py projects/<T> --name <T>_v1 --dry-run` でコマンドを見せ、Forge Neo を閉じてもらってから（VRAM を空ける）起動する。38枚×repeats 10×10 epoch（3800 ステップ）で、VRAM 16GB の GPU（RTX 50 シリーズ）だと約1.9秒/ステップ・ピーク VRAM 7GB、サンプル込みで約2時間15分。
3. 見守り：`<sd_scripts_python> <sd_scripts_dir>/tools/run_control_cli.py projects/<T>/train/out/<name>_run status`。Claude Code は epoch ごとに `train_samples_sheet.py --epoch N` で5枚を見ておく（序盤は色が全体に広がる・中盤で髪型が揺れる、などは普通に起きる）。
   - **LoRA が欲しいだけ**：ユーザーに伝えるのは「始めた（終わる見込みの時刻）」「終わった」と、困ったときだけ（エラーで止まった・loss が NaN・最後まで似ない）。epoch ごとの報告や画像は出さない。
   - **記事・検証**：epoch ごとに変化を短く報告し、終わったら `train_samples_sheet.py --progress 0,1` で学習前から最後までの変化を1枚にする。

## 5. 変換と epoch の選び方

1. Forge Neo を起動し直し、`python scripts/convert_for_forge.py projects/<T> --name <T>_v1 --epochs 5,8,10`（Forge Neo の Lora フォルダへ書くので許可を取る）。
2. `python scripts/build_eval.py projects/<T> --name <T>_v1 --epochs 5,8,10` → `gen_jobs.py` → `eval_sheet.py`。
3. 判定の見方は [references/evaluation.md](references/evaluation.md)。トリガーだけで小物まで出るか、いつもの服が服の名前タグで出るか、学習にない服に替えられるか、トリガーなしで漏れていないか。
4. 伝え方は目的で分ける。
   - **LoRA が欲しいだけ**：Claude Code が epoch を選び、「どのファイルを・どう呼ぶか（`<lora:…:1>`、トリガー、服の名前タグ）」と、選んだ epoch の絵（トリガーだけ・いつもの服の数枚）と、使うときの注意（漏れがあるなら「ほかのキャラと混ぜるときは強さを下げる」など）を短く伝える。epoch ごとの比較の一覧は、聞かれたら出す。
   - **記事・検証**：比較の一覧（行＝LoRA なし・各 epoch）を全部送り、epoch ごとの違いと選んだ理由を書く。

## 6. 記事向けのテスト（作者の note「キャラLoRAは35枚でも作れる？」と同じ形）

目的が「記事・検証」のとき、または頼まれたときだけ行う（LoRA が欲しいだけの人には出さない）。

`python scripts/build_eval.py projects/<T> --name <T>_v1 --test-a --epoch 10` → `gen_jobs.py` → `eval_sheet.py`。
②基本再現（トリガーだけ・特徴を足す・LoRA あり/なし・全身）、③場面3つ、④作風。最後に ✅/❌ の表でまとめる。
場面や画風タグは character.json の `test_scenes`・`test_styles` で変えられる（水着など際どくなる場面は避ける）。
