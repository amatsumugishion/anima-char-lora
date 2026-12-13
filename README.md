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
| [Forge Neo](https://github.com/Haoming02/sd-webui-forge-classic/tree/neo)（`--api` で起動） | 生成と評価に使う |
| Anima のモデル一式 | anima-base-v1.0・qwen_3_06b_base・qwen_image_vae |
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

1. このリポジトリを置き、`config.example.json` を `config.json` にコピーして、Forge Neo・sd-scripts・モデルの場所を書き換えます。
2. Forge Neo を `--api` 付きで起動します（Anima のモデルを選んでおく）。
3. このフォルダで Claude Code を開き、「キャラ LoRA を作りたい」と話しかけます。
   - `.claude/skills/anima-char-lora/SKILL.md` が自動で読み込まれ、キャラを受け取るところから始まります。
   - キャラは**参考の絵・プロンプト・文章のどれでも**渡せます（絵は特徴を読み取るために使い、学習画像は Anima が描き直します）。
   - 本番の前に、基準の構図を数枚作って見た目を確かめます。
   - 最初に3つ聞かれます：目的（LoRA が欲しいだけ／記事・検証にしたい）、1構図あたりの枚数（既定6枚）、画像を選ぶのが Claude Code か自分か。
   - 「LoRA が欲しいだけ」なら、学習中は始まり・終わり・困ったときだけ知らせ、最後に使うファイルと呼び方を伝えます。epoch ごとの途中経過や比較の一覧は、聞いたときだけ出します。
   - 候補が全部弱い構図があると、作り直すか・今の中から選ぶか・構図を変えるかを聞かれます。

## 自分で動かす場合

キャラごとの作業フォルダ `projects/<トリガー>/` に `character.json` を置いてから、順に実行します。各スクリプトの先頭に詳しい使い方があります。

```powershell
python scripts/build_jobs.py projects/my_char --name gen --per 6        # 生成ジョブ（38構図×6枚）
python scripts/gen_jobs.py projects/my_char/jobs/gen.json projects/my_char/gen
python scripts/selection_page.py projects/my_char                         # 選別ページ select.html で選ぶ → selection.json
python scripts/grid.py projects/my_char/gen sheet.png --only 顔01         # （Claude Code が選ぶときの一覧）
python scripts/make_dataset.py projects/my_char --draft                   # 一般タグの下書き → 画像を見て直す
python scripts/make_dataset.py projects/my_char                           # dataset/ に画像とキャプション
python scripts/make_train_config.py projects/my_char
python scripts/start_train.py projects/my_char --name my_char_v1 --dry-run
python scripts/convert_for_forge.py projects/my_char --name my_char_v1 --epochs 5,8,10
python scripts/build_eval.py projects/my_char --name my_char_v1 --epochs 5,8,10
python scripts/eval_sheet.py projects/my_char/eval/epochs
```

## フォルダ

| 場所 | 中身 |
|---|---|
| `.claude/skills/anima-char-lora/SKILL.md` | Claude Code 用の手順 |
| `.claude/skills/anima-char-lora/references/` | 資料：キャラの受け取り方（character_intake）、学習画像の構図とプロンプトの意図（dataset_design）、キャプションの方針（caption_policy）と調査・出典（caption_research）、学習（training）、Forge Neo（forge_neo）、評価（evaluation） |
| `scripts/` | 生成・選別・キャプション・学習・変換・評価のスクリプト |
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
