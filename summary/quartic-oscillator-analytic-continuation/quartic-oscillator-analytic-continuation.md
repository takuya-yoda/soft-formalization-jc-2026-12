# quartic-oscillator-analytic-continuation


## 属性
結果


## 要約
$C(t)$ の極は，軌道の極の時刻の差 $t = \frac{T(E)}{2}(N+Mi)$ に現れる

## 前提
- 複素解析の共通認識
- `quartic-oscillator-solution`
- `quartic-oscillator-correlator`


## 導出
- 楕円積分の解析接続
- 相関関数を定義する積分の経路変更


## 主張
- 相関関数 $C(t)$ は $t$ について複素領域へと解析接続される
- 相関関数 $C(t)$ の特異部分は複素化された軌道 $q(E,t_\ast;t)$ を用いて次のように表示される
$$
C(t) = (\text{regular}) + \frac{2\pi i}{T(E)}
\sum_{n=0}^{1}\sum_{m=0}^{j-1} A_{n,m}\, q\bigl(E,0;\,t_{n,m}(0)-t\bigr),
\quad
\frac{T(E)}{4}(2j-1) < \mathrm{Im}\,t < \frac{T(E)}{4}(2j+1)
$$
ここで $j\geq 1$ は $\mathrm{Im}\,t>0$ の帯の番号，$(\text{regular})$ はこの帯の中で正則な項（相関関数を定義する積分をそのまま評価した物），$A_{n,m}$ は軌道の極 $t=t_{n,m}(t_\ast)$ での留数で
$$
A_{n,m} = \operatorname*{Res}_{t=t_{n,m}(t_\ast)} q(E,t_\ast;t) = -i\sqrt{2}\,(-1)^{n+m}
$$
である．$\mathrm{Im}\,t<0$ の側は $C(\bar t)=\overline{C(t)}$ から従う
- 複素軌道 $q(E,t_\ast; t)$ が無限遠へ向かう時刻 $t=t_{n,m}(t_\ast),\: n,m\in\mathbb{Z}$ に対して，相関関数 $C(t)$ の極は次のように表示される
$$
t = t_{n,m}(0)-t_{n',m'}(0) = \frac{T(E)}{2}\,(N+Mi)
$$
ここで
$$
N= n-n' \in\mathbb{Z},\quad M= m-m' \geq 1,\quad m\geq 0,\quad m'\leq -1
$$
である．すなわち，上半面の極 $t_{n,m}$ と下半面の極 $t_{n',m'}$ の対だけが $\mathrm{Im}\,t>0$ の極を作る．$\mathrm{Im}\,t<0$ の極は $M\leq -1$ で，実軸上（$M=0$）に極は無い．極は全て 1 位である


## 検証
- Claude, 手計算
- Claude, 数値計算


## 添付
- 手計算ノート `quartic-oscillator-analytic-continuation.pdf`
- 積分路 `quartic-oscillator-analytic-continuation-contour.png`

