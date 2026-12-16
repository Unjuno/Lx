# LX オフライン最適化ガイド

**線形で整数が必要なら HiGHS、凸二次なら OSQP、SOC・指数錐なら SCS。** LX では、問題に合う検証済みの WASI 実行環境を選びます。以下はそれぞれ実際に通った固定ケースです。公開リポジトリは手順・コード・記録のみを配布し、実行ファイルや Sites へのアクセス権は含みません。

| 解きたい問題 | プロファイル | 実測で確認したこと |
| --- | --- | --- |
| 整数を含む線形問題、または整数条件を外した緩和 | `highs-compact` | 純正 SciPy `milp` で整数解 −6、連続緩和 −20/3。同じ 31,880,986 B の WASM、1 スレッド |
| `linprog(method="highs")` の呼び出しや終了状態を使う連続 LP | `highs-linprog` | 最適値 3 の LP と、別の一試行で最適・実行不可能・非有界（0/2/3）。**別の 59,621,439 B のローカル版**。32 MiB 枠には入らない |
| 凸二次目的＋アフィン制約。式でモデルを書く | `cvxpy-qp` | CVXPY の SCIPY canonicalizer と純正 OSQP、最適値 5、双対 2 |
| 凸二次問題を疎行列で持っている | `osqp-matrices` | OSQP の Python API、最適値 26/5（定数項込み）。CVXPY 版と同じ WASM、異なる Python ZIP |
| ノルム制約、指数錐、疎な SOC キャリブレーション | `cvxpy-conic` | SCS の純正 direct AMD/QDLDL。別々の試験で SOC・指数錐・64パラメータ／191 SOC（正準行列 574×255） |
| 実対称 2×2 半正定値制約 | `cvxpy-psd2` | LAPACK 有効の別 SCS WASM、最適値 2。SOC 版に置き換えない |

## 最短手順

```sh
python3 profile.py list
python3 profile.py recommend integer-linear
python3 profile.py show highs-compact
python3 profile.py verify highs-compact \
  --wasm CANDIDATE.wasm --stdlib STDLIB.zip --loader-dir ARCHIVED_LOADER_DIR
```

`show` は SHA-256、個別の再現手順、合格記録を返します。`verify` は手元の WASM、Python ZIP、ローダーと shim の組み合わせを照合するだけです。WASM と Python ZIP の gzip 外装も照合できますが、確認する SHA は**展開後**のものです。OSQP と SCS はさらに `--project PROJECT.zip --assets ASSET_DIR` が必要です。`ASSET_DIR` には既定の `fonts.raw` と `runtime-archive.json` を置きます。部品が一つでも違う場合は停止します。自動ダウンロード、ゲスト起動、別ソルバーへの切り替えはしません。

新規に GitHub をクローンしただけで動くのは、プロファイルの選択・説明・ファイル照合です。**ソルバーの再実行は、表の試験と同じローカル資材が揃った場合のみ**可能です。MILP・連続緩和は保持済みの compact 実行物と [専用ランチャー](../scipy-highs-milp/README.md) で区別して再現できます。その他のプロファイルも、それぞれ元の WASI 実行記録がありますが、新規チェックアウトからの無条件の復元は確認していません。

実際に試す場合は、照合後に `show` が示す個別手順を使い、試験ごとに新しい受付・記録を使います。応答が途切れたら、同じ受付や記録を照会し、結果が不明なまま再実行しないでください。終了状態、実行したソルバー、結果と制約残差を確認し、可能なら独立の最適値や双対条件と照合します。

## 範囲

* 650M LX ticks と 96 MiB はゲストの上限で、計算量や実測メモリではありません。大規模な問題の性能は未確認です。
* CVXPY の SCIPY canonicalizer は変換器です。実際に解くソルバーとして OSQP または SCS を明示してください。
* 連続緩和は整数問題と同じではありません。上の試験でも同じ線形制約で最適値が異なりました。
* 異なる WASM／ZIP の検証結果を合算して、一つのランタイムや本番 LX に全部入っているとはみなしません。混合整数凸二次、混合整数錐、非凸問題、より大きい PSD はこの証拠の対象外です。
