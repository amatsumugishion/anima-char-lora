# キャプションの調査（2026-12-12）

caption_policy.md の結論の根拠。一次資料は sd-scripts v0.13.1（2026-11-23）と Anima のモデルカード（2026-12-02 更新）。ほかの人の記事は要約し、引用は短くした。「（推測）」は確かめていない考え。

## 1. Anima 公式の推奨

- **形式**：モデルカードによると、Anima は Danbooru 風のタグ・自然文・両方の組み合わせで学習されている。学習用キャプションの形式を勧める公式の記述は、モデルカードにも sd-scripts の文書にも無い。
- **書き方**：タグは小文字・アンダースコアの代わりにスペース。アンダースコアを使うのはスコアのタグ（`score_7` など）だけ。
- **順番**：`[品質/メタ/年/安全] [1girl など] [キャラ] [作品] [作者] [一般タグ]`。区画の中の順番は自由。タグを落とす学習もしてあるので、全部のタグを書く必要はない。
- **品質タグ**：生成の推奨の前置きは `masterpiece, best quality, score_7, safe,`。学習のキャプションに入れるかは公式に書かれていない。
  - 入れる理由（推測）：学習画像は Anima 自身がこの前置き付きで描いた絵。同じ前置きを書けば、画風をトリガーに吸わせずに済む見込み。ほかの人の実験でも「全キャプションに入っている語はトリガーに行かない」という観察がある。
- **LLM Adapter は学習しない**（モデルカードの Finetuning Tips）。sd-scripts は既定で学習しない。

## 2. タガー（WD14）

- sd-scripts の `finetune/tag_images_by_wd14_tagger.py`。SmilingWolf の V2・V3 のモデルが使える。
- 便利なオプション：`--onnx`（推奨）、`--remove_underscore`（3文字以下のタグ＝顔文字は残る）、`--character_threshold 1.1`（キャラ名のタグを出さない。オリジナルキャラ向け）、`--undesired_tags`、`--tag_replacement`（全画像に効くので、服ごとの出し分けには向かない）。
- sd-scripts を入れただけでは動かない（onnx 系は requirements でコメントアウト）。`onnx`・`onnxruntime(-gpu)` と、モデル 0.4〜1.3GB が要る。
- このリポジトリでは使わない：生成プロンプトを下書きにし、Claude Code が画像を見て直せば足りる。

## 3. 何を消して何を残すか（Anima の実例）

- **civitai の実験記事**（2026-11、狐耳のオリジナルキャラ約40枚、Anima ほか）
  - 全部トリガーに任せた版：耳は半分、しっぽはたまにしか出ず、髪色もぶれた。
  - 全部を言葉で書いた版：特徴が言葉に結び付き、トリガーには何も残らなかった。
  - 「種類の言葉」（fox ears など）だけ書き、そのキャラらしい部分（色・形）を消した版が最もよかった。
  - 教訓：元のモデルに言葉がある物は名前で書き、キャラらしさはトリガーに任せ、画像ごとに変わる物を書く。キャプションは生成プロンプトでなく画像から書く。キャプションを変えたら学習フォルダを新しくする。
  - その base で作った画像は、base にとって新しいことが少ない（LoRA なしの全部書いたプロンプトに勝てないことがある）。
  - 記事自身が「1キャラ・少ない場面なので傾向として」と断っている。
- **lilting.ch の Anima キャラ LoRA**（日本語、2026-04〜06）
  - 髪色のタグを残すと、学習素材と違う色（base の色）に寄った。消すと戻った。→ 色・目はトリガーへ、服・表情・ポーズ・髪型の形は独立のタグ。
  - Anima で作った画像だけで学習した例：ep1 でほぼ乗り、ep10 と ep20 はほぼ同じ。服は残して固定しなかった。生成プロンプトから作ったキャプションのうち、full body の 22 枚が実際は cowboy shot だった（画像と照合して直した）。
  - Danbooru に無いタグは効かなかった。
- 作者の過去の検証（note「LoRAのキャプション、適当じゃダメ？」）とも同じ向き：固定したい特徴は消してトリガーへ、変えたい物は残す。

当てはめ（sunohara_saku）：
- 黒髪・ロング・毛先の色・紫の目・桜の瞳孔は消す。
- お面は「base に言葉がある部品」だが、トリガーだけで出したいので全枚数で消した。結果、e10 ではトリガーだけで 33/33 出た。出が悪いキャラなら `fox mask` のような種類の言葉を全枚数に残す（civitai のやり方）。
- いつもの服は `<トリガー> (yukata)` のように種類の言葉を入れた名前タグにする（sd-scripts の文書の `aira tsubase (uniform)` の例と同じ形）。

## 4. shuffle_caption・keep_tokens

- sd-scripts は、テキストエンコーダーの出力をキャッシュするとシャッフル・ドロップアウトを受け付けない。テキストエンコーダーを学習するならキャッシュできない。
- 使っている例：`shuffle_caption = true`・`keep_tokens = 2`（服ごとの2つ目のトリガーがあるなら3）。使わない例：自然文の順番を壊さないために false。
- このリポジトリは false（Anima は区画内の順番が自由で、タグを落とす学習もしてある。シャッフルを入れると TE の学習の選び方まで縛られる）。試すなら先頭の固定部分の後に `|||` を置き `keep_tokens_separator = "|||"`。

## 5. 自然文を足す場合

- 公式のコツ：自然文だけなら2文以上、タグと混ぜてよい、キャラ名を書いてから見た目を書く。
- sd-scripts は改行入りのキャプション（`enable_multiline_caption`）や1枚に複数候補を持てるが、Anima で複数候補を使えるのは TE を学習する（キャッシュなし）ときだけ。
- 効果の報告はまちまちで、タグだけとタグ＋文を同じ条件で比べた Anima の報告は見つからなかった。
- 試すなら2本目として、特徴に触れない構図の1文（例「A full-body side view of a girl walking in a park.」）を足す。特徴を説明する生成プロンプトの英文は入れない。

## 6. 学習側への申し送り

- 学習画像が Anima 自身の絵なので、早い epoch で乗る可能性がある。毎 epoch 保存し、LoRA なしの比較も置く。
- 確かめるサンプル：トリガーだけ／学習にない服／LoRA なしで全部書いたプロンプト／トリガーなし（漏れ）。make_train_config.py と build_eval.py はこの形。

## 出典

- Anima モデルカード：https://huggingface.co/circlestone-labs/Anima
- sd-scripts v0.13.1：`docs/anima_train_network.md`・`docs/agent_guide.md`・`docs/wd14_tagger_README-ja.md`・`docs/config_README-ja.md`・`finetune/tag_images_by_wd14_tagger.py`・`anima_train_network.py`・`networks/lora_anima.py`（https://github.com/kohya-ss/sd-scripts/tree/v0.13.1）
- civitai の実験記事：「Trigger-Only and Full-Description Captions Both Failed Our Character LoRA; Class Words Worked」（civarchive.com/articles/38061）
- civitai の設定記事（civarchive.com/articles/31972）
- lilting.ch の Anima キャラ LoRA の記事（kanachan・keichan）
- Anima の掲示板：https://huggingface.co/circlestone-labs/Anima/discussions/28 ・/60 ・/144
