# 共通計算要求（portable-job/v1）

> 現行の製品・配備対象は本人限定L1 Sitesのみです。以下のローカルWASIや他Siteの記録は検証用であり、導入依存関係・現行配備対象ではありません。

前版52e398fb2e65e4016a1f89595e951605ab5aceacのL1候補とnative-local-v1を
変更せず、オフラインの選択・変換・永続ジョブ記録を共通化する。

**対象はローカル受入済みの2 build。稼働Siteとの通信、配備、実行は行わない。**
軽量版は復元Worker+実WASI+mock R2の試験インターフェースのみ。
実運用のL1ではbuild・資源・履歴・性能の受入が必要。

## 選択契約

`dispatch/portable_plan.py REQUEST.json TARGETS.json` は候補を評価し、選択理由と
実行前の計画をJSONで返す。計画だけでは予約やデータ移送は行わない。

- 要求はコード、操作要件、入力範囲SHA-256と長さ、名前付き出力、必要ゲストメモリ、
  scratch容量、明示的に許可した実行先IDの順序を持つ。
- 対象は既知のbuildに限定する。通常のL1 URLはこのローカル試験契約では拒否する。
- L1の62追加distributionカタログ、native側の既存計算と2追加wheelの証拠から、
  明示したバージョン・操作・依存束を照合する。依存付き操作は実測時の束ベクトル
  と完全一致する場合だけ対象とする。一般の新しい組合せは未検証。
- Base操作キーは `numpy.ndarray`（両版の固定例）、`scipy.linalg.solve`（軽量例）、
  `scipy.stats.norm.cdf`、`scipy.interpolate.CubicSpline`、`statsmodels.OLS`、
  `sklearn.KMeans`（大型の固定例）。完全なAPI一覧や任意計算への適合保証ではない。
- メモリ・scratch・入力束が適合し、操作証拠が揃う先のうち、要求側が指定した順序で
  最初の候補を選ぶ。速度推定やfuel換算はしない。実行後の自動fallbackはしない。
- 未確認ならheld。選択後もデータの存在・内容と実際の数値計算結果は実行側で確認する。

`lx_emit(name, bytes)` を共通の名前付き出力とする。1名につき1回、空でないbytes、
宣言したサイズ以下。L1では既存FDへ変換し、大型では既存native emitを使う。
出力は各256 KiB、4名まで。両版の相違を隠すOS互換層ではない。コードはguest内のみで
実行され、共通wrapperもソース上限に数える。入力は既存の `/work/input-NAME.bin`。

## ローカルで使う

新規 native-local-v1 を `dispatch/NATIVE.md` に従ってセットアップする。
既存の状態ディレクトリを再利用してよいが、buildの一致を確認する。
以下は作成済みの `./state/installation.json` からローカル実行先だけを明示登録する例。
対象ファイルは新規の私有ディレクトリに保存すること。

```sh
python3 - <<'PY'
import json
from pathlib import Path
x=json.loads(Path('state/installation.json').read_text())
t=[dict(id='local-native',profile='native-local-v1',origin=x['origin'],
        runtime_build=x['runtime_build'],scope='local_native',datasets=[],bundles=[])]
with open('state/portable-targets.json','x') as f:json.dump(t,f)
PY
python3 dispatch/portable_plan.py dispatch/examples/portable-summary.json state/portable-targets.json
PYTHONPATH="$PWD/state/runtime" python3 dispatch/portable_run.py dispatch/examples/portable-summary.json state/portable-targets.json state/portable-summary.db run-native state/jobs.db
python3 dispatch/portable_run.py dispatch/examples/portable-summary.json state/portable-targets.json state/portable-summary.db result
```

上の実行は信頼するホストPythonとハッシュ検証済みruntimeを使用する。
実行側の既存DBのorigin/buildが一致することを検証する。
`run-native` は最大64回の明示的なローカル進行を行う（既定4回）。
`--max-actions 1` で予約/受付時点に停止でき、同じファイルを再開する。
`result` は保存された受付票・終了結果・出力ハッシュを読み返すだけ。
成果物本体は選択された元のDBから、既存 `state/lx export JOB_ID PATH --name summary`
で検証付き回収する。共通ジョブ記録とnative DBは別ファイル。

1つの共通要求につき1つのjournalを保持する。新規journalは0600で作成し、
別用途のDB・公開権限のDB・不一致の計画は拒否する。既存journalを別の実行先に
切り替えない。受付不明のとき再提出せず同じrequest IDを照会する。
異なるjournalを意図的に作った別要求や、外部で直接送信した要求まで重複排除する
グローバル分散schedulerではない。journalを破棄して再実行しない。

L1の `reserve-test`/`collect-test` は固定の `https://example.invalid/mcp` を
論理識別子とする復元Worker試験用。候補のJSON fingerprintと受付・終了manifestを
照合する。ローカル記録をリモートの認証証拠とはみなさない。

## 実測と再現

既存L1 build `a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa` と
native build `aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef`。
ホストLinux x86_64 / AMD EPYC 9254 / 可視4論理CPU / Python 3.12.3 / Node 24.21.0。
クロック・他負荷は不明、各1回。ゲストCPython 3.15.2。L1 fuelとWasmtime命令fuelは別尺度。

実WASI呼出し5件の期待結果が一致。

| 例 | 選択 | 結果 |
|---|---|---|
| 同一ソースとJSON入力 | L1候補 | sum=6 |
| 同一ソースとJSON入力 | native | sum=6 |
| SciPy.stats.norm.cdf | native（L1候補は不適合） | cdf=0.5 |
| 重複emit | L1候補 | 期待FAIL |
| 重複emit | native | 期待FAIL |

両版の同一出力 `{"sum":6}` SHA-256:
`05eda774847d8d5c156954c6a7a1e1f6101cb2af8993295d949d5426e35df36f`。
未知PyTorch機能はheld、追加guest起動0。nativeでは途中停止・再開後も同一受付、
両版で結果回収・重複要求による追加実行0。全journalのmode0600を確認。
`verification-portable.jsonl` に計画と実測受付・結果を記録。

```sh
PYTHONPATH=PATH_TO_VERIFIED_NATIVE_RUNTIME python3 recovery/library-compat/verify_portable.py --state-dir ./new-portable-acceptance --restored-l1 ./restored-outputs
(cd dispatch && python3 -m unittest -v test_portable_plan)
```

復元L1の手順はNAMED-OUTPUTS-NATIVE.md。全dispatch148件と既存overlay2件、
共通インターフェース単体12件（148件に含む）合格。実行中のSite、main、既存データ、
L1-L10のビルドは変更していない。現行Site受入、共有キュー、任意APIの判定、
GPU、跨実行先のデータ移送、全Site性能認定はこの版の完成範囲外。

## 新しい操作証拠の追加

次の拡張では、native-local-v1を対象に操作者が明示した検証の実行証拠を
再利用できる。[NATIVE-QUALIFICATION.md](NATIVE-QUALIFICATION.md)。
既存の固定カタログ、L1候補のローカル試験限定契約は変更しない。
