---
name: anima-char-lora
description: Anima（anima-base）のキャラ LoRA を、学習画像の生成 → 選別 → キャプション → sd-scripts で学習 → Forge Neo で評価まで通しで作る手順。確認しながら進めるやり方と、寝ている間に動かす完全自動モードがある。「キャラ LoRA を作りたい」「このキャラの LoRA」「学習画像を作って」「キャプションを付けて」「LoRA を学習して」「どの epoch がいい？」「LoRA をテストして」「寝ている間に作って」と言われたら必ず使う。
---

# Anima キャラ LoRA を通しで作る

このリポジトリの `scripts/` を順に使う。どのスクリプトも先頭の説明に使い方がある。
キャラごとの作業フォルダは `projects/<トリガー>/`（git に入れない）。例は `examples/sunohara_saku/character.json`。

## 守ること（全工程）

- 返答と途中の一言は日本語。ファイル操作の前に「読み取り / 書き込み / 削除」を言う。リポジトリと projects/ の外に書くとき（Forge Neo の Lora フォルダ、sd-scripts の導入など）は先に許可を取る（完全自動では、始める前にまとめてもらった許可の範囲だけで動く）。
- **画像は必ず自分の目で見てから進む。** 一覧（`grid.py`・`eval_sheet.py`）で全体を見て、気になる候補は元の画像を等倍で切り出して見る（縮小だけで決めない）。
- 際どい絵（胸元・スカートの中・下着）は選ばない・見せない。品質タグに `safe` を入れても、服を書かないプロンプト（学習サンプル・LoRA なしの比較）では元のモデルのくせで下着姿が出ることがある。サンプルと評価のネガティブには際どいタグが自動で入るが、それでも出たら見せずに伏せる。
- 裏で動かした生成・学習は、完了の通知が来るまで「終わった」と言わない。
- 学習を止める・一時停止するのはユーザーが決める（sd-scripts の docs/agent_guide.md と同じ）。
- ユーザーが自分で開いたアプリ（Forge Neo・A1111 など）は、許可なく閉じない。
- 時間の数字（1枚15秒・1ステップ1.9秒）は作者の PC（VRAM 16GB）での参考。伝えるときは「1枚15秒なら約1時間」のように前提を付ける。

## 環境が違うとき（ComfyUI だけ・SDXL など別のモデル）

確かめたのは「Anima ＋ Forge Neo ＋ sd-scripts v0.13.1」だけ。違う環境なら、始める前にユーザーにそう伝え、進め方を聞く。

- 置き換える所は README の「ほかの環境で使う場合」の表のとおり。考え方（構図・選別・キャプション・評価）は使い、スクリプトは書き換える。
- **学習の設定値（dim 4・alpha 1・lr 1e-4・10 epoch・Qwen3・flow shift）を別のモデルに持ち込まない。** エラーにならずに似ない LoRA ができる。そのモデルでよく使われる値を調べて（出典つき）、ユーザーに見せてから決める。
- 書き換えたスクリプトは、本番の前に1件だけ動かして成果物（画像・LoRA のファイル）を見てから増やす。試していない組み合わせなので、結果の報告にもそう書く。
- 元の Stable Diffusion WebUI（A1111）は Anima に対応していない。Anima で作るなら Forge Neo か ComfyUI が要る。

## 0. 準備

1. **`config.json`**（無ければ `config.example.json` をコピーして、ユーザーに確かめながら書く。あれば `config.example.json` の項目がそろっているか見る。足りない項目はスクリプトも「注意」で知らせる）。場所の探し方：
   - Forge Neo が動いていれば API から読める：モデルは `/sdapi/v1/sd-models` の `filename`、Qwen3 と VAE は `/sdapi/v1/options` の `forge_additional_modules`、Lora フォルダは `/sdapi/v1/loras` の `path`（LoRA が1つもなければ Forge Neo のフォルダの `models/Lora`。かんたん導入版 EasyForgeNeo は `Model/Lora`）。
   - sd-scripts は `anima_train_network.py` のあるフォルダ。版は `git -C <sd-scripts> describe --tags` で `v0.13.1` 以降、かつ `library/run_control.py` があること。無ければ入れ方を [references/training.md](references/training.md) で確かめてユーザーに聞く。
   - モデルが無ければ、入手先は Hugging Face の [circlestone-labs/Anima](https://huggingface.co/circlestone-labs/Anima)（`split_files/` の下：`diffusion_models/anima-base-v1.0.safetensors`・`text_encoders/qwen_3_06b_base.safetensors`・`vae/qwen_image_vae.safetensors`）。非商用ライセンスなので、ダウンロードの前にユーザーに伝えて許可を取る。
2. **Forge Neo が `--api` 付きで動いているか**：`curl -s <forge_url>/sdapi/v1/options`。答えなければ「起動していない」か「`--api` なしで起動した」のどちらか（普通に起動しただけでは API が無い）。足し方は [references/forge_neo.md](references/forge_neo.md)。
   - 選ばれているモデルは `/sdapi/v1/options` の `sd_model_checkpoint`。Anima でなければ `config.json` の `forge_checkpoint` に `/sdapi/v1/sd-models` の `title` を書く。7860 は A1111 のことがあるので、ポートでなく中身で見る。
   - `nvidia-smi` で VRAM を見る。ほかの WebUI（A1111 など）が VRAM を使っていたら、閉じてもらうよう頼む（こちらでは閉じない）。閉じてもらった後、Forge Neo が一緒に閉じていないか確かめ直す。
   - 下の3で完全自動を選んだら、`forge_start`（起動の1行）も書き、`python scripts/forge_ctl.py stop` → `start` を一度通して確かめる（full_auto.md の3章）。
3. **最初に聞くのは2つだけ**。
   - **進め方**：「確認しながら」か「**完全自動**」（キャラだけ決めて、あとは Claude Code が決める。寝ている間に動かせる）か。
   - **トリガー**：自分で決めるか、Claude Code に決めてもらうか。決めてもらうなら、キャラの名前から小文字・アンダースコア区切りの1語（例 `sunohara_saku`）を作り、既存のタグ・作品名と重ならないものにして伝える。重ならないかは Danbooru のタグ検索 `https://danbooru.donmai.us/tags.json?search[name_matches]=<トリガー>` が空（`[]`）かで確かめる（`<名字>*`・`*<名前>*` も見て、似た名前があれば伝える）。curl で引くときは `-g` を付ける（付けないと `[ ]` が URL の連番として扱われて何も返らない。重なりなしは、空の出力でなく `[]` の2文字が返る）。
   - **確認しながら**：下の「その工程で聞くこと」は、最初にまとめて聞かず、その工程に入るときに聞く（そのときの結果を見て決められるように）。
   - **完全自動**：[references/full_auto.md](references/full_auto.md) に従う。そこの「既定値の表」をここで1回だけ見せて、変えたい所だけ聞き、許可もまとめてもらう。**自動に入ったら、終わるまでユーザーに質問しない**（決め方が無い場面も full_auto.md で決める）。

   **その工程で聞くこと**（確認しながらのとき。完全自動は既定値の表で決まる）
   | いつ | 聞くこと |
   |---|---|
   | 本番の生成の前（2章） | 1構図あたりの枚数：既定6枚（38構図×6＝228枚。1枚15秒なら約1時間、PC で変わる）。少ないと全部弱い構図が増え、多いと選ぶ手間が増える。1枚なら選ぶ工程は無くなる |
   | 選別の前（2章） | 選ぶ人：「Claude Code が選ぶ」「自分で選ぶ（選別ページ）」「Claude Code が選んで自分が直す」 |
   | 全部弱い構図が出たとき（2章） | 作り直すか・今の中から選ぶか・構図を変えるか |
   | キャプションの後（3章） | 一覧を見て直す所があるか |
   | 学習の前（4章） | 学習の長さ（本番の10 epoch、1ステップ1.9秒なら約2時間15分／手順を試すだけの短い学習）、Forge Neo を閉じてよいか、**途中経過を見たいか**（epoch ごとの変化・比較の一覧。既定：LoRA ができればよい。見たくない人には epoch ごとの報告や比較の一覧を出さない） |
   | 変換の前（5章） | Forge Neo の Lora フォルダに書いてよいか |
4. **キャラを受け取って** `projects/<トリガー>/character.json` を作る（`templates/character.template.json` を写して埋める）。受け取り方は [references/character_intake.md](references/character_intake.md)。
   - **参考の絵・プロンプト・文章のどれでも受け取れる。キャラが決まっていなければ案を出す。** 絵は開いて特徴をタグに直し、絵で分からない所（左右・色の順番）だけ聞く。
   - `features` は見える範囲ごとに分ける（`dists`：その距離でだけ書く、`hide`：後ろ姿 `back`・真横 `nopupil` で書かない）。
   - `outfits`：`main`（いつもの服。学習画像の7割以上）と `alt1`〜（ほかの服）。服ごとに距離別のタグと英文。`unseen_outfit`：学習に入れない服（評価で使う）。
5. **見た目の確かめ**：基準の4構図を2枚ずつ作ってユーザーに見せ、イメージと合ってから先へ進む（character_intake.md の最後）。完全自動でも、ここまでは起きているうちに済ませるのをすすめる。

## 1. 構図表と試しの生成

- 構図は `templates/compositions_38.json`（顔アップ8・上半身12・全身18、後ろ姿あり、いつもの服27。各行の `intent` が狙い）。プロンプトの組み立て（見えない物は書かない）の理由は [references/dataset_design.md](references/dataset_design.md)。変えるときは `projects/<トリガー>/compositions.json` にコピーして直す。
- **キャラが変わったら構図表を見直す**（作例のキャラ向けの物が残っている）。見る所：季節・服に結び付いた小物と場面（全12 うちわ・全18 提灯は浴衣向け）、ほかの服を割り振った構図の場所（顔02・上08・全07・全11 は教室＝制服向け）、頭・顔の小物と手のポーズ（メガネ・お面・動物の耳があると、手を上げる構図で手が頭へ行く。[dataset_design.md](references/dataset_design.md) の4章）。
- `python scripts/build_jobs.py projects/<T> --name try1 --per 1 --step 1 --seed-base 3000` → `python scripts/gen_jobs.py projects/<T>/jobs/try1.json projects/<T>/try1` で38枚。
- **全部見る。** 一覧は距離ごとに `python scripts/grid.py projects/<T>/try1 projects/<T>/sheets/try1_顔.png --only 顔`（`上`・`全` も）。構図どおりか、見えない特徴を描こうとして構図が崩れていないか（後ろ姿が振り返る等）。
  - **構図の崩れ**（プロンプトのせいで狙いが出ない：後ろ姿が振り返る、手を上げる構図で手が顔へ行く）は、構図タグか `hide`/`dists` を直して試し直す。
  - **seed の崩れ**（その1枚だけの色・形の乱れ）は直さない。本番で別の seed から選べばよい。見分けがつかなければ、同じ構図を seed を変えて2〜3枚作って見る。

## 2. 本番の生成と選別

構図ごとの狙いは構図表の `intent`、配分の考え方は [references/dataset_design.md](references/dataset_design.md)。

- `build_jobs.py --name gen --per <枚数> --seed-base 5000` → `gen_jobs.py`。
- **1構図1枚のとき**は選ぶ工程が無い。全部見て、弱い構図だけ下の「全部弱い」と同じように扱う（seed を変えて作り直す）。2枚以上なら選べる。
- **Claude Code が選ぶとき**：構図ごとに `python scripts/grid.py projects/<T>/gen projects/<T>/sheets/<ID>.png --only <ID>` で候補を並べ、1枚選ぶ（1構図2〜3枚なら、距離ごとに `--only 顔 --cols 8` などにすると同じ構図の候補が隣に並び、一覧が少なくて済む）。基準：
  - 特徴がそろっている（色の順番・形・小物）。学習させたくない物（設定にない髪飾り・八重歯・別の色の混ざり）が無い
  - 顔と手が崩れていない、構図・表情が狙い（intent）どおり、際どくない
  - 気になる所は等倍で見る：`grid.py ... --only <ID> --crop x0,y0,x1,y1` で、どの候補も同じ場所を元の大きさで並べる（メガネのずれ・髪色の違いは縮小では見えない）
  - **背景だけ狙いと違う**（公園のはずが白背景）は弱いと数えない。キャプションに実際の背景を書く（3章）
  - 選んだものを `selection.json`（`id`・`file`・`reason`・`note`）に書き、理由と気になる点を `選別.md` の表にする。
- **人が選ぶとき**：`python scripts/selection_page.py projects/<T>` で `select.html` を作ると、既定のブラウザで自動で開く。構図ごとに1枚クリック、理由・気になる点を書き、「作り直したい」に印を付けられる。Claude Code が先に選んだ `selection.json` があれば、それが最初から表示される（直すだけで済む）。
  - 保存：Chrome・Edge は保存先を聞くので、プロジェクトのフォルダを選んで上書きしてもらう。ほかのブラウザはダウンロードフォルダに入る。
  - ユーザーが「保存した」と言ったら、`projects/<T>/selection.json` の更新時刻を見る。古いままなら、ダウンロードフォルダの一番新しい `selection*.json`（同じ名前があると `selection (1).json` になる）を探し、中の `id` が構図表と合うか確かめてからプロジェクトへ移す。
- **全部弱い構図があったら、確認しながらのときは勝手に妥協も作り直しもせず聞く**（完全自動は full_auto.md の決め方）。構図の ID・弱い理由（例：毛先の色が出ない）・候補の一覧を見せて、次から選んでもらう。おすすめは作り直し（学習素材の質を優先）。
  1. seed を足して作り直す（何枚足すか。既定12枚）：`build_jobs.py --name redo --only <ID,...> --start-k <前の枚数> --per 12` → `gen_jobs.py projects/<T>/jobs/redo.json projects/<T>/gen`（本番と同じ `gen/` に足す。seed が違うので名前はぶつからない。make_dataset.py は `gen/` から写す）。色が混ざるなら `--extra-neg "brown hair, grey hair"` なども提案する。
  2. 今の候補から一番ましなものを選ぶ（気になる点を記録に残す）。
  3. 構図を変える（compositions.json を直す）。
- 人が「作り直したい」に印を付けた構図（`redo: true`）も同じ。make_dataset.py は、選んでいない・作り直しの構図が残っていると止まる。

## 3. キャプション

方針は [references/caption_policy.md](references/caption_policy.md)、調べた内容と出典は [references/caption_research.md](references/caption_research.md)。

1. `python scripts/make_dataset.py projects/<T> --draft` で `general_tags.json` の下書き（構図タグの写し）を作る。
2. **1枚ずつ画像を見て直す。** 実際の距離（portrait / upper body / cowboy shot / full body）・向き・表情・視線・ポーズ・手・背景を書く。生成で頼んだが出なかったもの（from above・公園の背景など）は消し、出たもの（head tilt・petals・white background など）は足す。キャラの特徴と服の中身は書かない。
   - 特徴に無いのに何枚かに出た物（髪ゴム・リボンなど）は、色や形がばらばらなら書く（書かないとトリガーが覚えてしまう）。毎回同じなら、キャラの特徴に足すかを決める（確認しながらなら聞く。完全自動は書く方にして朝の報告に書く）。
3. `python scripts/make_dataset.py projects/<T>` → `dataset/` に画像と .txt。
4. `python scripts/caption_sheet.py projects/<T>` の一覧をユーザーに送って確かめてもらう（完全自動は朝の報告に付ける）。

## 4. 学習

1. `python scripts/make_train_config.py projects/<T>`（dataset.toml・sample_prompts.txt）。
2. `python scripts/start_train.py projects/<T> --name <T>_v1 --dry-run` でコマンドを見せる。
3. **Forge Neo を閉じて VRAM を空ける。** 確認しながらのときは、閉じてよいか聞いてから `python scripts/forge_ctl.py stop`（ユーザーが `--api-server-stop` なしで開いたものは、閉じてもらうか、許可をもらって `stop --force`）。止まったら `forge_ctl.py status` で VRAM が空いたのを見てから、`python scripts/start_train.py projects/<T> --name <T>_v1 --wait` を**裏の処理（run_in_background）で**起動する。学習が終わるとこのコマンドも終わり、完了の通知が来る（`--wait` が無いと終わりが分からず、完全自動はそこで止まる）。終わったら、保存できた LoRA・loss の NaN・ログの最後が出る。待つ側が途中で切れたら `python scripts/wait_train.py projects/<T> --name <T>_v1` で待ち直す（学習そのものは続いている）。ログは `train/out/<name>.log`。名前は毎回新しくする（同じ名前の出力があると止まる）。
4. 目安：38枚×repeats 10×10 epoch（3800 ステップ）。作者の PC（VRAM 16GB・RTX 50 シリーズ）では約1.9秒/ステップ・ピーク VRAM 7GB で、サンプル込み約2時間15分（PC で変わる）。
   - **手順を試すだけの短い学習**：`make_train_config.py --repeats 1` と `start_train.py --epochs 2`（38枚なら76ステップ。準備とサンプル込みで10分ほど）。変換と評価は `--epochs 1,2` にする。キャラはまだほとんど出ないので、似ていなくても手順の確かめと割り切る。
5. 見守り：`<sd_scripts_python> <sd_scripts_dir>/tools/run_control_cli.py projects/<T>/train/out/<name>_run status`（起動から数分は、モデルを読んでいて status.json がまだ無い。「not found」と出ても待てばよい）。ログは進み具合を上書きで書くので、読むときは `tr '\r' '\n'` を通す。Claude Code は epoch ごとに `python scripts/train_samples_sheet.py projects/<T> projects/<T>/sheets/samples_e<N>.png --epoch N` で5枚を見ておく（序盤は色が全体に広がる・中盤で髪型が揺れる、などは普通に起きる）。際どいサンプルが出ていたら見せない。
   - **途中経過を見たくない人**（既定）：伝えるのは「始めた（終わる見込みの時刻）」「終わった」と、困ったときだけ（エラーで止まった・loss が NaN・最後まで似ない）。
   - **途中経過を見たい人**：epoch ごとに変化を短く報告し、終わったら `train_samples_sheet.py projects/<T> projects/<T>/sheets/samples_progress.png --progress 0,1` で学習前から最後までの変化を1枚にする。

## 5. 変換と epoch の選び方

1. `python scripts/forge_ctl.py start` で Forge Neo を起動し直す（`forge_start` が無ければユーザーに起動してもらう。完全自動では始める前に `forge_start` を確かめてある）。
2. `python scripts/convert_for_forge.py projects/<T> --name <T>_v1 --epochs 5,8,10`（Forge Neo の Lora フォルダへ書くので許可を取る。完全自動は始める前にもらった許可で）。先に `--dry-run` で、どのファイルをどの名前にするかを見られる。最後の epoch（番号なしのファイル）は自動で見分ける。短い学習なら `--epochs 1,2`。
3. 評価の画像を作って一覧にする（出力先は決まっている。スクリプトが表示する「次：」の案内どおりにする）：
   ```
   python scripts/build_eval.py projects/<T> --name <T>_v1 --epochs 5,8,10
   python scripts/gen_jobs.py projects/<T>/eval/epochs/jobs.json projects/<T>/eval/epochs/gen
   python scripts/eval_sheet.py projects/<T>/eval/epochs
   ```
4. 判定の見方は [references/evaluation.md](references/evaluation.md)。トリガーだけで小物まで出るか、いつもの服が服の名前タグで出るか、学習にない服に替えられるか、トリガーなしで漏れていないか。短い学習で決め手が無いときは、最後の epoch にする。漏れがどの epoch でも出るときは、選んだ epoch で強さ比べ（`--weights 0.6,0.8,1`、出力は `eval/weights`）をして、混ぜるときの強さを決める。
5. 伝え方は途中経過を見たいかで分ける。
   - **見たくない人**：Claude Code が epoch を選び、「どのファイルを・どう呼ぶか（`<lora:…:1>`、トリガー、服の名前タグ）」と、選んだ epoch の絵（トリガーだけ・いつもの服の数枚）と、使うときの注意（漏れがあるなら「ほかのキャラと混ぜるときは強さを下げる」など）を短く伝える。比較の一覧は、聞かれたら出す。
   - **見たい人**：比較の一覧（行＝LoRA なし・各 epoch）を全部送り、epoch ごとの違いと選んだ理由を書く。

## 6. 記事向けのテスト（作者の note「キャラLoRAは35枚でも作れる？」と同じ形）

頼まれたときだけ行う。

`python scripts/build_eval.py projects/<T> --name <T>_v1 --test-a --epoch 10` → `gen_jobs.py projects/<T>/eval/test_a/jobs.json projects/<T>/eval/test_a/gen` → `eval_sheet.py projects/<T>/eval/test_a`。
②基本再現（トリガーだけ・特徴を足す・LoRA あり/なし・全身）、③場面3つ、④作風。最後に ✅/❌ の表でまとめる。
場面や画風タグは character.json の `test_scenes`・`test_styles` で変えられる（水着など際どくなる場面は避ける）。
