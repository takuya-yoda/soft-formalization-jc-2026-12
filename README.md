# ジャーナル発表 及び「柔らかい形式化」構想の実験

2026-12-09 に京都大学素粒子論研究室で行うジャーナル発表（JC）の資料です．発表者は世田 拓也です

- 紹介する論文：M. Dodelson, H. W. Lin, H. Xie, J. Yeh, "Matrix scattering and the black hole interior", [arXiv:2610.31700](https://arxiv.org/abs/2610.31700)
- この資料は，「柔らかい形式化」という構想の実験の一環として作りました

## 見る

| 見たい物 | 場所 | 見方 |
|---|---|---|
| 発表スライド | [out/slides/slides.pdf](out/slides/slides.pdf) | GitHub 上でそのまま開ける |
| 依存図 | [https://takuya-yoda.github.io/soft-formalization-jc-2026-12/out/graph.html](https://takuya-yoda.github.io/soft-formalization-jc-2026-12/out/graph.html) | ブラウザでそのまま開ける（GitHub Pages）．正本は `out/graph.html` |
| このリポジトリへの QR コード | [qr.png](qr.png)（[SVG](qr.svg)） | 開いてスクリーンに映す |

依存図は，論文の内容を 13 個のブロックに分け，どのブロックがどのブロックを前提にするかを線で結んだ図です．ブロックの色は属性（共通認識・定義・結果・解釈）を，丸印の色は確度（未検証・手計算や数値計算・文献や定義との一致）を表します

手元で見る時は，クローンして `out/graph.html` をブラウザで開きます

```bash
git clone https://github.com/takuya-yoda/soft-formalization-jc-2026-12.git
cd soft-formalization-jc-2026-12
open out/graph.html        # macOS．他の OS ではブラウザで out/graph.html を開く
```

## 注意

- この資料は，紹介する論文の内容のうち，世田が理解できた範囲を発表用に整理し直した物です
- ブロック（モジュール）の切り分け方は世田の独断によります．論文の著者がこの分け方に同意している訳ではありません
- 確度の印は世田が付けました．「未検証」のブロックは，世田が確かめていない主張です

## 「柔らかい形式化」とは

### 提案

知的生産物の基本単位を，論文から**確度付き関数型モジュール**に変える

1 つのモジュールは，入力（前提）から出力（主張）を出す 1 つの塊で，その主張がどの程度確かめられているか（確度）を伴います

| 例 | 入力 | 出力 | 確度 |
|---|---|---|---|
| 運動方程式と初期条件を仮定し古典解を求める | 運動方程式，初期条件 | 古典軌道 | Lean 検証済み |
| 非収束級数の無限和を実行する | 形式的級数 | 有限の resum | 許容する総和法を指定した上での Lean 検証済み，Claude 自然言語推論，など |
| Toy model で言えたので一般にこうだろう | Toy model の定義，Toy model の結果 | 一般の模型での主張 | 著者の仮説的推論，要検証 |

### 意図

- AI によって生成のコストは大きく下がったのに，検証のコストは今までのままである
- そのため，どこを考えなくてよいのか，どこを考えるべきかが分からなくなっている
- Lean による形式化と自動検証は 1 つの解決方法であるが，物理は数学ほど厳密ではなく，厳密な議論と厳密でない議論が混ざる
- そこで，厳密でない議論も許しつつ（柔らかさ），自動で検証できる仕組みを作りたい

### 目的

- 自動で検証できる．人間のレビューが要る所は自動で振り分ける
- 主張の確度が一目で区別できる
- 結果の再利用・共有が容易である
- 各々が理解しやすい形（PDF，スライド，論理構成図など）に変換できる
- 検証済みの境界をモジュールまでと定めて，検証のコストが爆発しないようにする

### 望む未来

- 研究者は，論文ではなくモジュールを GitHub に蓄える
- 検証は，個々人がモジュールごとに自動で行う．検証の道具は合意の元で共有の物を使う
- 研究者は，GitHub のモジュールがどれほど使われたかで評価される
- AI Slop から解放され，考えなくてよい事と考えるべき事を区別し，自身での思考を取り戻す

図示やマルチモーダル化をせよ，人間の文章は不要だ，と主張したい訳ではありません．個々人が必要に応じて好きな形に変換できる余地と，人間の文章のモジュールも許す余地があるべきだ，という主張です．詳しくはスライドを見て下さい

### この実験でした事

論文の内容をモジュール（このリポジトリではブロックと呼ぶ）に分けて正本とし，そこから依存図とスライドを道具で自動生成しました．正本を直せば，誰でも同じ手順で作り直せます

## 構成

```
├── README.md                    この文書
├── .nojekyll                   GitHub Pages が Jekyll の変換をしないための空のファイル
├── qr.png, qr.svg               このリポジトリへの QR コード
├── summary/                     正本：論文のまとめ
│   ├── <ブロック名>/<ブロック名>.md   1 フォルダ 1 ブロック．添付（.png・.pdf・.tex）も同じフォルダに置く
│   ├── outline.md               骨子
│   └── tex_common/, latexmkrc   添付の .tex を組むための共通の設定
├── slides/
│   ├── slides.md                正本：発表スライド
│   └── README.md                スライドの記入形式
├── tools/                       正本から生成物を作る道具
│   ├── depgraph.py              summary/ → out/graph.html，out/check.md
│   ├── graph_template.html      依存図のページ（見た目・配置・操作）
│   ├── slides.py                slides/slides.md → out/slides/slides.pdf，out/slides/check.md
│   ├── slides_filter.lua, slides_style.tex   スライドの印の変換と体裁
│   └── vendor/katex/            KaTeX の写し（依存図の数式の組版）
└── out/                         生成物．手で編集しない
    ├── graph.html               依存図
    ├── check.md                 まとめの検査結果
    └── slides/slides.pdf, slides/check.md   スライドとその検査結果
```

## 正本から作り直す

### 要る物

| 物 | 使う所 | 備考 |
|---|---|---|
| python3 | 依存図，スライド | 標準ライブラリだけを使う |
| [pandoc](https://pandoc.org/) | 依存図，スライド | |
| lualatex（beamer，luatexja） | スライド | TeX Live に入っている |
| ヒラギノ角ゴ ProN | スライド | macOS に付属する．他の OS では下の「macOS 以外でスライドを組む」を行う |

依存図だけなら，python3 と pandoc があれば作れます

### 手順

リポジトリの根で打ちます

```bash
python3 tools/depgraph.py     # summary/ から out/graph.html と out/check.md を作る
python3 tools/slides.py       # slides/slides.md から out/slides/slides.pdf と out/slides/check.md を作る
```

- 終わると，端末に誤りと警告の件数が出ます．中身は `out/check.md` と `out/slides/check.md` にあります
- 誤りがあっても依存図は出ます．スライドは，組版に失敗すると PDF が出ません（ログは `out/slides/build/slides.log`）

### 正本を直す

1. `summary/<ブロック名>/<ブロック名>.md` または `slides/slides.md` を直す
2. 上の手順の命令を打つ
3. `out/check.md`・`out/slides/check.md` に誤りと警告が無い事を確かめる
4. `out/graph.html`・`out/slides/slides.pdf` を開いて見る

### Claude に頼む

手元に Claude（Claude Code など）があれば，このリポジトリのフォルダで次のように頼めます

```
README.md を読んで，要る物が揃っているかを確かめ，依存図とスライドを正本から作り直して．
誤りや警告が出たら内容を教えて
```

```
summary/quartic-oscillator-solution/quartic-oscillator-solution.md の検証の節を
「- <自分の名前>, 手計算」に変えて，依存図を作り直して
```

### macOS 以外でスライドを組む

`tools/slides_style.tex` の次の 2 行を変えます（変える先はどちらも TeX Live に入っています）

| 元 | 変える先 |
|---|---|
| `\usepackage[hiragino-pron,deluxe,match]{luatexja-preset}` | `\usepackage[haranoaji,deluxe,match]{luatexja-preset}` |
| `\setsansfont{HiraKakuProN-W3}[BoldFont=HiraKakuProN-W6]` | `\setsansfont{TeX Gyre Heros}[Scale=0.95]` |

## ブロックの書き方

1 ブロックは「前提から導出を経て主張を出す」1 つの塊です．ブロック名はフォルダ名で，見出し 1 にも同じ名前を書きます

```markdown
# <ブロック名>

## 属性
定義

## 要約
主張の一言まとめ．数式可

## 前提
- 行列模型の共通認識
- `one-matrix-model`

## 導出
- 高温領域での Monte Carlo 計算

## 主張
本文．箇条書き・地の文・数式（$...$，$$...$$）

## 検証
- Yoda, 標準的な文献との一致

## 添付
- 極の場所 `one-matrix-correlator-complex-pole.png`
```

| 節 | 書き方 | 依存図での扱い |
|---|---|---|
| 属性 | 「共通認識」「定義」「結果」「解釈」のどれか 1 つ | ブロックの色 |
| 要約 | 1 文．数式可 | ブロックに出る文 |
| 前提 | 箇条書き．無い時は「なし」 | バッククォートで囲んだ名前は他のブロックへの参照で，線になる．他の行は地の文で，詳細にだけ出る |
| 導出 | 自由．無い時は「なし」 | 詳細に出る |
| 主張 | 自由 | 詳細に出る |
| 検証 | 箇条書き「検証者, 方法」．無い時は「未検証」 | 確度の丸印の色 |
| 添付 | 箇条書き「説明 `` `ファイル名` ``」．無い時は「なし」 | 詳細にリンクが出る．画像はプレビューも出る |

確度は，検証の節に書いた方法で決まります．複数の行がある時は，最も高い段になります

| 段 | 確度 | 色 | 当たる方法 |
|---|---|---|---|
| 0 | 未検証 | 赤 | 検証の節が「未検証」 |
| 1 | 手計算・数値計算 | 黄 | 「手計算」「数値計算」 |
| 2 | 文献・定義との一致，機械検証 | 緑 | 「標準的な文献との一致」「標準的な定義との一致」「機械検証」 |

- 新しいブロックを足す時は，`summary/<ブロック名>/<ブロック名>.md` を作ります
- 書式に合わない所は，`out/check.md` に誤りか警告として出ます
- 添付の `.tex` は，そのフォルダで `latexmk -r ../latexmkrc <ファイル名>.tex` を打つと組めます（upLaTeX が要る）．道具は添付を組み直しません

スライドの書き方は [slides/README.md](slides/README.md) にあります

## ライセンスなど

- `tools/vendor/katex/` と `out/vendor/katex/` は [KaTeX](https://katex.org/) の写しで，ライセンスは同じフォルダの `LICENSE` にあります
