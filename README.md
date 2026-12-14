# anima-char-lora

Claude Code に任せて、**Anima（anima-base）のキャラ LoRA** を作るための手順書とスクリプトです。
キャラの設定を1つ書くと、次の流れを Claude Code が順に進めます。

```
学習画像の生成（Forge Neo） → 選別 → キャプション → 学習（sd-scripts） → 変換 → 評価
```

作例：オリジナルキャラ「sunohara_saku」（黒髪ロング・毛先が水色→ピンク・紫の目に桜の瞳孔・狐のお面・黒い浴衣）を38枚で学習しました。設定は [examples/sunohara_saku/character.json](examples/sunohara_saku/character.json)。

## 必要なもの

| もの | 確かめた版 |
|---|---|
| Windows・NVIDIA GPU（VRAM 16GB で確かめた） | 学習のピーク VRAM 7GB |
| [Forge Neo](https://github.com/Haoming02/sd-webui-forge-classic/tree/neo)（**`--api` 付きで起動**。下の注意） | 生成と評価に使う |
| Anima のモデル一式（[circlestone-labs/Anima](https://huggingface.co/circlestone-labs/Anima) の `split_files/` の下。非商用ライセンス） | `diffusion_models/anima-base-v1.0`・`text_encoders/qwen_3_06b_base`・`vae/qwen_image_vae`（どれも .safetensors） |
| [kohya-ss/sd-scripts](https://github.com/kohya-ss/sd-scripts) | v0.13.1（`anima_train_network.py`・`--run_control`） |
| Python 3.10 以上と Pillow | スクリプトを動かす |
| Claude Code | 手順を進める |

**確かめたのは「Anima ＋ Forge Neo ＋ sd-scripts v0.13.1」の組み合わせだけです。**
ComfyUI だけの環境や、SDXL など別のモデルの LoRA は試していません。下の「ほかの環境で使う場合」を見てください。

## ほかの環境で使う場合（試していません）

考え方（構図・選別・キャプション・評価）はほかの環境でも使えます。スクリプトは Anima ＋ Forge Neo 向けに書いてあるので、次の所を置き換えます。

| 工程 | そのまま使える | 置き換えが要る |
|---|---|---|
| 構図とプロンプト | 38構図の表と狙い（intent）、「写っている物だけ書く」組み立て | 品質タグ・ネガティブ（`character.json` の `quality`・`negative`）をそのモデルのおすすめに |
| 生成（`gen_jobs.py`） | A1111 互換の API（`/sdapi/v1/txt2img`）がある WebUI（Forge・A1111 など）なら、そのまま送れるはず | サンプラー・steps・CFG（`config.json` の `gen`）。**ComfyUI は API の形が違うので動かない**（`/prompt` にワークフローを送る作りに書き直す） |
| 選別 | 選別ページ・選ぶ基準・全部弱いときに聞く流れ | なし |
| キャプション | 方針（特徴は消してトリガーに吸わせる、いつもの服は名前タグだけ）。Danbooru タグのモデル（Illustrious・NoobAI など）なら同じ考え方 | タグの並び順・アンダースコアの扱いをそのモデルの推奨に。自然文のモデルは方針から考え直す |
| 学習（`start_train.py`） | `dataset.toml`・サンプルのプロンプト作り | **学習スクリプトと設定を丸ごと**。SDXL なら `sdxl_train_network.py`、Qwen3・VAE・flow shift の引数は使わない |
| 変換（`convert_for_forge.py`） | — | Anima だけに要る工程。SDXL では要らない |
| 評価（`build_eval.py`） | 見るもの（トリガーだけで出るか・服を替えられるか・漏れ） | 生成と同じく、ComfyUI なら送り方を書き直す |

**学習の設定値に注意してください。** dim 4・alpha 1・lr 1e-4・10 epoch などは Anima で決めた値です。別のモデルに持ち込んでもエラーにならずに学習が終わり、「なんとなく似ない」結果になりやすいです。そのモデルでよく使われる値から決め直してください。

なお、元の Stable Diffusion WebUI（A1111）は Anima に対応していないので、Anima の画像は作れません（v1.10.1 で確かめた）。

## はじめ方

> **⚠ Forge Neo は `--api` を付けて起動してください。** このリポジトリは Forge Neo に API で生成を頼みます。普通に起動しただけでは画面は使えても API が無く、生成が始まりません。
> - 普通の Forge Neo：`webui-user.bat` の `set COMMANDLINE_ARGS=` を `set COMMANDLINE_ARGS=--api` にする（`webui-user.bat` を写して名前を変えた bat で起動しているなら、その bat の同じ行）
> - かんたん導入版（EasyForgeNeo）：`ForgeNeo.bat` の `set COMMANDLINE_ARGS=...` の行に `--api` を足す
> - 寝ている間に動かす（完全自動）なら、さらに `--api-server-stop` も足す（Claude Code が学習の前に閉じて、後で起動し直せるように）
> - 確かめ方：ブラウザで `http://127.0.0.1:<ポート>/docs` を開いて、API の一覧が出れば OK

1. このリポジトリを置き、`config.example.json` を `config.json` にコピーします。場所の書き換えは Claude Code に頼めます（Forge Neo が動いていれば、API からモデルの場所を読めます）。
2. Forge Neo を `--api` 付きで起動します（Anima のモデルを選んでおく）。
3. このフォルダで Claude Code を開き、「キャラ LoRA を作りたい」と話しかけます。
   - `.claude/skills/anima-char-lora/SKILL.md` が自動で読み込まれます。
   - 最初に聞かれるのは2つです：進め方（確認しながら／**完全自動**）と、トリガーを自分で決めるか Claude Code に決めてもらうか。
   - **確認しながら**なら、残りはその工程に入るときに聞かれます：
     - 本番の生成の前：1構図あたりの枚数（既定6枚。1枚15秒なら約1時間。PC で変わります）
     - 選別の前：画像を選ぶのが Claude Code か自分か（自分で選ぶなら、選別ページがブラウザで自動で開きます）
     - 学習の前：学習の長さ（本番か、手順を試すだけの短い学習か）と、途中経過（epoch ごとの変化）を見たいか
   - **完全自動**なら、既定値の表を最初に1回だけ見せられ、変えたい所だけ伝えます。そのあとは終わるまで何も聞かれません（下の節）。
   - キャラは**参考の絵・プロンプト・文章のどれでも**渡せます。決まっていなければ案を出してもらえます（絵は特徴を読み取るために使い、学習画像は Anima が描き直します）。
   - 本番の前に、基準の構図を数枚作って見た目を確かめます。
   - 途中経過を見ないなら、学習中は始まり・終わり・困ったときだけ知らせ、最後に使うファイルと呼び方を伝えます。
   - 確認しながらのときは、候補が全部弱い構図があると、作り直すか・今の中から選ぶか・構図を変えるかを聞かれます。

## 完全自動モード（寝ている間に動かす）

キャラ・トリガー・既定値の表の確認・見た目の確かめ・許可までを起きているうちに済ませれば、あとは Claude Code が選別・作り直し・キャプション・学習・評価・epoch 選びまで、**一度も聞かずに**決めて進めます（4時間ほど。PC で変わります）。決め方が表に無い場面でも、止まらずに先へ進む方を選び、何を決めたかを記録します。朝に、できた LoRA と「自動で決めたことの一覧」が届きます。

寝る前に、次を用意してください（詳しくは [.claude/skills/anima-char-lora/references/full_auto.md](.claude/skills/anima-char-lora/references/full_auto.md)）。

- Forge Neo を `--api --api-server-stop` 付きで起動できるようにする（Claude Code が `scripts/forge_ctl.py` で閉じたり起動し直したりします）。
- **Claude Code が許可を聞いて止まらないようにする。** 途中で許可の確認が出ると、朝まで進みません。Claude Code の権限の設定で、このフォルダでの Python などのコマンドを許可してください（どこまで許すかはご自身で決めてください）。
- PC がスリープしない・自動で再起動しない設定にする。ほかに VRAM を使うアプリ（A1111 など）は閉じておく。
- Claude Code の窓は閉じない。

## 自分で動かす場合

キャラごとの作業フォルダ `projects/<トリガー>/` に `character.json` を置いてから、順に実行します。各スクリプトの先頭に詳しい使い方があります。

```powershell
python scripts/build_jobs.py projects/my_char --name try1 --per 1 --step 1 --seed-base 3000   # 試し（各構図1枚）
python scripts/gen_jobs.py projects/my_char/jobs/try1.json projects/my_char/try1             # → 全部見て、崩れた構図を直す
python scripts/build_jobs.py projects/my_char --name gen --per 6        # 本番の生成ジョブ（38構図×6枚）
python scripts/gen_jobs.py projects/my_char/jobs/gen.json projects/my_char/gen
python scripts/selection_page.py projects/my_char                         # 選別ページ select.html で選ぶ → selection.json
python scripts/grid.py projects/my_char/gen sheet.png --only 顔01         # （Claude Code が選ぶときの一覧）
python scripts/make_dataset.py projects/my_char --draft                   # 一般タグの下書き → 画像を見て直す
python scripts/make_dataset.py projects/my_char                           # dataset/ に画像とキャプション
python scripts/make_train_config.py projects/my_char
python scripts/forge_ctl.py stop                                          # 学習の前に Forge Neo を閉じる（--api-server-stop 付きで起動したとき）
python scripts/start_train.py projects/my_char --name my_char_v1 --dry-run   # コマンドを見るだけ
python scripts/start_train.py projects/my_char --name my_char_v1 --wait      # 学習を始めて終わるまで待つ（ログは train/out/my_char_v1.log）
python scripts/forge_ctl.py start                                         # 学習の後に起動し直す（config.json の forge_start）
python scripts/convert_for_forge.py projects/my_char --name my_char_v1 --epochs 5,8,10
python scripts/build_eval.py projects/my_char --name my_char_v1 --epochs 5,8,10
python scripts/gen_jobs.py projects/my_char/eval/epochs/jobs.json projects/my_char/eval/epochs/gen
python scripts/eval_sheet.py projects/my_char/eval/epochs
```

## フォルダ

| 場所 | 中身 |
|---|---|
| `.claude/skills/anima-char-lora/SKILL.md` | Claude Code 用の手順 |
| `.claude/skills/anima-char-lora/references/` | 資料：キャラの受け取り方（character_intake）、学習画像の構図とプロンプトの意図（dataset_design）、キャプションの方針（caption_policy）と調査・出典（caption_research）、学習（training）、Forge Neo の `--api` と起動・終了（forge_neo）、評価（evaluation）、完全自動モード（full_auto） |
| `scripts/` | 生成・選別・キャプション・学習・変換・評価のスクリプト。`forge_ctl.py` は Forge Neo の起動・終了 |
| `templates/compositions_38.json` | 38構図（顔アップ8・上半身12・全身18、後ろ姿あり、いつもの服27）。各行に狙い（intent） |
| `templates/character.template.json` | キャラ設定のひな形 |
| `examples/` | 作例のキャラ設定 |
| `projects/` | キャラごとの作業フォルダ（git に入れない） |

## キャラの設定（character.json）

- `trigger`：トリガー（例 `sunohara_saku`）
- `quality` / `negative`：品質タグとネガティブ。生成とキャプションで同じものを使う
- `features`：特徴のタグ。`dists` でその距離でだけ書く（毛先は顔アップでは写らない）、`hide` で後ろ姿・真横では書かない
- `outfits`：`main`（いつもの服。学習画像の7割）と `alt1`〜（ほかの服）。距離ごとのタグと英文
- `unseen_outfit`：学習に入れない服（評価で使う）
- `feature_prompt`・`test_scenes`・`test_styles`：評価のプロンプトを変えたいとき（無くてもよい）

## キャプションの考え方

キャラの特徴（髪・目・小物）は**書かない**のでトリガーが覚え、いつもの服は**服の名前タグ**（`sunohara_saku (yukata)`）だけにするので服の名前で呼び出せます。ほかの服はタグを書くので、自由に替えられます。詳しくは [caption_policy.md](.claude/skills/anima-char-lora/references/caption_policy.md)。

## 出典

構図表とテストの形は、作者の note の記事をもとにしています。

- [キャラLoRA学習画像35枚分のプロンプト公開｜顔・上半身・全身の配分解説](https://note.com/sd1111sdxl_lab/n/n69331eb3197d)
- [【Anima】キャラLoRAは35枚でも作れる？実際に作って検証してみた](https://note.com/sd1111sdxl_lab/n/n8fce6bb6c869)
- [LoRAのキャプション、適当じゃダメ？｜実際に手を抜いて検証してみた](https://note.com/sd1111sdxl_lab/n/ne36233ecd800)

## ライセンス

- **このリポジトリ**（スクリプト・手順書・資料・テンプレート・作例）：[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（表示 - 非営利）。非営利の目的なら、コピー・再配布・改変ができます。作者名（amatsumugishion）とライセンスへのリンクを示し、改変したらそのことを書いてください。詳しくは [LICENSE](LICENSE)。
- **作った LoRA と画像**：Anima のモデルから作られるので、このリポジトリのライセンスではなく **Anima のライセンス**（[CircleStone Labs Non-Commercial License](https://huggingface.co/circlestone-labs/Anima/blob/main/LICENSE.md)）に従います。使う・配る前に本文を確かめてください。2026-12-13 に読んだ v1.2 では、おおよそ次のとおりでした（法律の助言ではありません）。
  - 生成した画像は商用にも使える（2(e)）
  - LoRA などの派生物は非商用が基本。ただし個人は、自分で作った LoRA の重みを売れる（2(c)）
  - LoRA を配るときは、ライセンスの写しと決まった表示（Attribution Notice）を付け、改変したことを書く（3条）
- Anima のモデル・sd-scripts・Forge Neo は、それぞれのライセンスに従います（このリポジトリには含みません）。
