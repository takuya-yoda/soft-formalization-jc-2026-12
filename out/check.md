# 検査結果

`tools/depgraph.py` が作る．手で編集しない

- ブロック 13 個，線 14 本
- 誤り 0 件，警告 0 件

## 誤り

無い

## 警告

無い

## 情報

無い

## ブロックの一覧

| ブロック | 属性 | 確度 | 前提（ブロック） | 前提（地の文） | 使うブロックの数 |
|---|---|---|---|---|---|
| `bfss-common` | 共通認識 | 文献・定義との一致，機械検証 | 無い | 無い | 1 |
| `interpret-correlator-complex-pole` | 解釈 | 未検証 | `quartic-oscillator-analytic-continuation`，`quartic-oscillator-correlator` | 無い | 1 |
| `interpret-matrix-correlator` | 解釈 | 未検証 | `bfss-common`，`interpret-correlator-complex-pole`，`one-matrix-correlator-complex-pole`，`two-matrix-correlator-complex-pole` | 無い | 0 |
| `one-matrix-correlator` | 定義 | 文献・定義との一致，機械検証 | 無い | 量子統計力学の共通認識 | 1 |
| `one-matrix-correlator-complex-pole` | 結果 | 未検証 | `one-matrix-model`，`one-matrix-correlator` | 行列模型の共通認識 | 1 |
| `one-matrix-model` | 定義 | 文献・定義との一致，機械検証 | 無い | 行列模型の共通認識 | 1 |
| `quartic-oscillator` | 定義 | 文献・定義との一致，機械検証 | 無い | 無い | 1 |
| `quartic-oscillator-analytic-continuation` | 結果 | 手計算・数値計算 | `quartic-oscillator-solution`，`quartic-oscillator-correlator` | 複素解析の共通認識 | 1 |
| `quartic-oscillator-correlator` | 定義 | 文献・定義との一致，機械検証 | 無い | 古典統計力学の共通認識 | 2 |
| `quartic-oscillator-solution` | 結果 | 手計算・数値計算 | `quartic-oscillator` | 解析力学の共通認識 | 1 |
| `two-matrix-correlator` | 定義 | 文献・定義との一致，機械検証 | `two-matrix-model` | 量子統計力学の共通認識 | 1 |
| `two-matrix-correlator-complex-pole` | 結果 | 未検証 | `two-matrix-model`，`two-matrix-correlator` | 行列模型の共通認識 | 1 |
| `two-matrix-model` | 定義 | 文献・定義との一致，機械検証 | 無い | 行列模型の共通認識 | 2 |

## ブロックとして読まなかったフォルダ

- `tex_common/`

## 添付の節に書かれていないファイル

ブロックのフォルダにあるが，図からは引いていない

- `bfss-common/bfss-common-correnspondence-figure-draft.pdf`
- `bfss-common/bfss-common-correspondence-brief.tex`
- `bfss-common/bfss-common-correspondence-figure.tex`
- `interpret-correlator-complex-pole/interpret-correlator-complex-pole.tex`
- `interpret-matrix-correlator/interpret-matrix-correlator-notes.tex`
- `quartic-oscillator-analytic-continuation/quartic-oscillator-analytic-continuation.tex`
- `quartic-oscillator-solution/quartic-oscillator-solution.tex`
