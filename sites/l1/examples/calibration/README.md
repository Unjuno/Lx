# 2段の圧力センサー校正: 校正を再実行せず予測を検証

標準ライブラリだけの合成研究検体。既存 L1 MCP の名前付き入出力と
[既存のオフラインDAGプランナー](https://github.com/Unjuno/Lx/blob/90d6d7b/dispatch/workflow_plan.py)
だけを使う。新しい実行・保存機構、依存追加、外部通信はない。

## 数値計算と保存表

| 段階 | 入力 | 同じSiteの名前付き保存 |
|---|---|---|
| `fit` | 合成圧力・電圧12測定 `measurements`、137 B | 十分統計 `moments`（88 B）、係数・残差・出典 `fit`（305 B） |
| `predict` | 実際に確定した上記2出力と盲検入力 `blind`、54 B | 予測と不確かさ `validation`（808 B） |

`fit` は電圧を圧力の一次関数にあてはめる。切片0.999214286 V、
利得0.926214286 V/kPa、残差分散0.000396264286 V²、自由度10。
`predict` は元計測データを読み込まず、凍結した係数を十分統計の
正規方程式で検証し、平均応答と新しい1観測の区間を算出する。
平均区間と予測区間は別。直線性・独立・等分散の正規誤差を仮定した
両側95%の個別判定で、故障検出や多重検定の保証ではない。

| 圧力 / kPa | 実測 / V | 推定平均 / V | 個別95%予測の範囲 / V | 範囲内 |
|---:|---:|---:|---|---|
| 1.25 | 2.170 | 2.156982143 | 2.109875226–2.204089060 | はい |
| 2.75 | 3.547 | 3.546303571 | 3.500100227–3.592506916 | はい |
| 4.50 | 5.380 | 5.167178571 | 5.118639209–5.215717934 | いいえ |

固定出力SHA-256:
- `moments`: `5db4d6ab1ad2e0dfae436050079a46cd22074fd7244905befdd311d9cde675e2`
- `fit`: `71cffe632c4dcd08e14e4971539054f9cb4e4ab6aa2b9d4f7deb0a09f2e75930`
- `validation`: `a77ad35d28ee15cf713cf9d30184c170e1dfc891c93bbb7c6674664c24765ae8`

2段は別のソース末尾 `fit()`／`predict()` を付け、ソースSHA-256は
それぞれ `08e3b8792ecc867553438a1385e0a51d3c299259de8328aee99103d1515b764c`、
`03a54793d2ab1ee25a46f04a39fb21d7e200c261dc5502788346989ef6f2c0cb`。共通の読み取りコードを再利用するが、
予測段で校正を行わない。校正データのファイルも予測段には存在しない。

## Sites 本番での結果

v70（実行build `7ee6bae9`）で、校正1回・盲検予測1回を実行しました。校正の `moments` 88 B と `fit` 305 B を元の試行から全バイト取得・SHA-256照合してから、前者2点と盲検54 Bだけを第2段の入力に結び付けました。元計測は第2段に渡していません。出力 `validation` 808 B は上記の固定SHA-256に完全一致し、3件中1件（4.5 kPa / 5.380 V）を個別95%予測区間の外と判定しました。元の各受付の再照会は同じ試行を返し、再実行はありません。両試行とも停止確認・exit 0・標準出力の切り詰めなし。使用燃料はそれぞれ46,249,999、46,263,918です。

## 既存MCPに渡す再現手順

1. 本人限定のL1で稼働版と `inputs.datasets`、名前付き
   `inputs.outputs` の対応を確認。固定ファイル `measurements.csv` と
   `blind.csv` を正規の既存入力転送で登録し、返ったdataset_id・サイズと
   全バイトSHA-256を確認する。合成入力以外を混在させない。
2. `make_workflow.py` に事前に固定した一意のワークフローID、確認した
   MCPのorigin、現在の完全なランタイムビルドSHAを引き渡す。プランナーが
   最初の `fit` だけを ready とし、`predict` を blocked とする。
   受付は各段1回だけ。申請前にid・指紋・ソースを私的に保存する。
3. `fit` は元要求と試行、実際に停止した成功、完全な出力を読取り照合する。
   `runner_output_read` で両成果物の全バイトを読取り、所定のハッシュに
   一致した場合だけ元の受付と結果を `--records` に渡す。既存プランナーが
   実際の成果物の参照を使って次の計算を組む。固定期待値から結果を作らない。
4. `predict` のマニフェストは `moments`、`fit`、`blind` の3範囲だけ。
   終端と `validation` の全バイト照合を行う。停止が不明なら元の受付と
   結果の読取りだけで、IDを変えて再実行しない。既存計算の再現ではなく、
   保存済みの成果物の再利用を検証する。

```sh
python3 -B make_workflow.py --workflow-id "$WORKFLOW_ID" \
  --origin "$L1_MCP_URL" --build "$VERIFIED_RUNTIME_SHA" > private-spec.json
python3 -B /path/to/Lx/dispatch/workflow_plan.py private-spec.json
# 確認済みの実際の元受付/結果だけを含む私的レコード:
python3 -B /path/to/Lx/dispatch/workflow_plan.py private-spec.json --records private-records.json
```

## 独立参照のローカル検証

ホストCPythonの2別プロセスと、合成の内容アドレス付きメモリ保存域で
数値を実行。校正1回＋予測1回、校正の再実行0。違う内容・範囲・名前の
4参照をゲスト相当の開始前に拒否。別のホストSciPy 1.17.0のQR/Student-t
参照と、係数・3つの予測と平均区間／個別区間が5.01×10⁻¹⁰以下で一致。
6つの破損結果と、オフラインプランナーの3つの不整合な合成受付も拒否を確認。
ここでのローカル検証は、上記Sites本番の証拠とは別です。

```sh
set -o pipefail
python3 -B host_calibration.py | python3 -B check_reference.py
python3 -B check_reference.py < host-evidence.json
```
