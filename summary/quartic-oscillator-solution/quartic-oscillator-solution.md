# quartic-oscillator-solution

## 属性
結果

## 要約
古典解は楕円関数 $\mathrm{cn}$ で書け，複素時間に 1 位の極の格子を持つ

## 前提
- 解析力学の共通認識
- `quartic-oscillator`

## 導出
- 楕円関数の一般公式

## 主張
- Quartic Oscillator の古典解は楕円関数を用いて一般に以下のように表される
$$
q(E,t_\ast;t)
= (4E)^{1/4}\,\mathrm{cn}\Bigl((4E)^{1/4}(t-t_\ast)\,\Big|\,\tfrac12\Bigr)
$$
ここで $\mathrm{cn}(u\,|\,\tfrac12)$ は parameter $1/2$（modulus $1/\sqrt2$）の Jacobi の楕円関数，$E>0$ は保存エネルギー，$t_\ast$ は周期の位相で
$$
0\leq t_\ast < T(E), \quad
T(E) = \frac{4K}{(4E)^{1/4}}
= \frac{\Gamma(1/4)^2}{\sqrt{\pi}\,(4E)^{1/4}}
$$
を満たす．ただし $K\equiv K(\tfrac12)=\Gamma(1/4)^2/(4\sqrt{\pi})$ は parameter $1/2$ の第 1 種完全楕円積分である

- 古典解 $q(E,t_\ast;t)$ は $t$ について複素領域に解析接続が可能で，極は以下の領域に現れる
$$
t = t_{n,m}(t_\ast)
= t_\ast + \frac{T(E)}{2}\Bigl[n + \Bigl(m+\frac12\Bigr)i\Bigr],
\quad n,m\in\mathbb{Z}
$$
極は全て 1 位である


## 検証
- Claude, 手計算
- Claude, 数値計算


## 添付
- 手計算ノート `quartic-oscillator-solution.pdf`
- 極の場所 `quartic-oscillator-solution-poles.png`
