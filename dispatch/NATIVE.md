# LX ローカル v1：セットアップから成果物回収まで

対象は明示選択する `native-local-v1` です。新規セットアップ、単一ジョブ、
追加Pythonコードとデータ、ワークフロー、成果物の検証付きexport、保存容量管理を
一つのCLIで扱います。対応範囲の合格条件は末尾の「検証と完成範囲」に示します。

既存の本人限定L1／L1–L10 Sitesとは独立したローカル実行基盤です。
この版の追加で既存Siteが更新・配備されることはなく、Siteジョブがローカルへ
自動転送されることもありません。公開HTTPサービス、GPU、任意のネイティブ拡張の
実行時インストールは、このローカルv1のインターフェースに含みません。

## 1. 実装前提と上限

ホストは **Linux x86_64、Python 3.11以降**。ゲストはCPython 3.15.2／
`wasm32-wasip1-reactor`、ホスト実行系は固定した `wasi-python 0.1.7` と
`Wasmtime 51.0.0` です。実行前に固定ランタイムのハッシュを検査します。
ホストのPython、アダプター、DB、OSはローカル操作者が管理する信頼境界です。

| 項目 | ローカルv1の契約 |
|---|---|
| ゲスト線形メモリ | 最大512 MiB |
| ゲスト期限／fuel | 30秒／最大30,000,000,000 Wasmtime instruction fuel |
| ソース／通常ログ | 16 KiB／stdout 4000 B・stderr 2000 B。切詰めは失敗 |
| 名前付き入力／出力 | それぞれ最大4個、各256 KiB |
| 格納データ | 1オブジェクト16 MiB、合計128 MiBの論理blob容量 |
| 追加依存・project | 合計4束、圧縮・展開後それぞれ合計2 MiB、合計256ファイル |
| 束内の1ファイル | 最大1 MiB。通常Pythonと許可されたデータ形式のみ |
| scratch | opt-in、保存済みファイル合計最大8 MiB、ジョブごとに新規 |
| 待機／実行 | 1DBにつきqueued最大32件、running最大1件 |
| 履歴 | 詳細を保持するジョブ512件、purge済みを含む受付記録65,536件 |

MiB／KiBはそれぞれ1,048,576／1,024 Bです。ゲスト期限は初回のホスト側コンパイル
時間を含みません。`call_elapsed_s` はコンパイルを含む呼出し時間です。
scratchの8 MiBはproviderへの書戻し後の保存容量であり、開いているファイルの
stagingには別に最大512 MiBの上限があります。ホストプロセス全体のメモリ上限が
512 MiBになるという意味ではありません。L1のfuel値との性能比較もできません。

## 2. 新規セットアップ

以下はリポジトリのルートで実行します。`state` は存在しないディレクトリを指定します。

```sh
python3 dispatch/native_setup.py --home ./state --download
./state/lx status
./state/lx capabilities
```

`--download` はロックに記載された公式wheel2個だけを取得し、長さとSHA256を確認します。
確認済みwheelを既に持っている場合は、最初のコマンドを次に置き換えます。

```sh
python3 dispatch/native_setup.py --home ./state --wheel-dir ./reviewed-wheels
```

セットアップはゲストジョブを起動しません。`state/installation.json` にDBの
`origin`、`runtime_build`、実行系とソースの絶対パスを記録します。`state/lx` は
作成時のPythonをisolated／no-siteモードで使用し、どの作業ディレクトリからも
絶対パスで呼べます。既存のセットアップ先は上書きしません。

ランチャーはこのチェックアウトを参照します。利用中のソースやランタイムを
別版に差し替えると、build照合により新規実行を拒否します。別buildは新しい
セットアップ先を使い、旧DBは読出し用に保存してください。`state` のDB・結果を
公開リポジトリへ追加しないでください。

## 3. 1ジョブを実行し、結果を取り出す

同梱の固定データ例はNumPyとSciPyを使い、平均値と正規分布CDFを確認します。

```sh
./state/lx run dispatch/examples/native-summary.py --request-id summary-001 --inputs dispatch/examples/native-summary-inputs.json
```

応答の `job_id` を次の `JOB_ID` に置き換えます。

```sh
./state/lx result JOB_ID
./state/lx export JOB_ID ./state/summary.json --name summary
./state/lx receipt summary-001
```

`export` はチャンクごとと全体のSHA256を照合した後、新しいファイルとして
原子的に公開します。既存ファイルを上書きしません。`result`、`receipt`、
`export` はゲストを再実行しません。出力を再読するためのランタイム読込みも不要です。

同じrequest ID・同じコード・同じinputsで `run` を繰り返すと、既存の受付を使います。
queuedならその既存ジョブを続行し、runningなら保留、terminalなら既存結果を返します。
同じIDで内容を変更すると拒否されます。新しい計算には新しいIDを使います。

| 終了コード | 意味 |
|---|---|
| 0 | 操作成功。`run`／`workflow-run` では完了 |
| 1 | 計算またはステージが失敗 |
| 2 | 入力・整合性・操作の拒否。JSONのcode／detailを確認 |
| 3 | queued／running／held／paused、または結果が明示purge済み |

ライフサイクル操作が成功した場合、対象ジョブがfailedでも操作の終了コードは0です。
`reconcile` が保持するcode付き応答は2です。常にJSONのstate／codeも確認します。

## 4. 入力データ、追加ライブラリ、project、scratch

データを `put FILE` で登録すると、内容のSHA256をIDとして返します。
名前付き入力は `inputs.datasets` に `name, dataset_id, offset, length, sha256` を
指定し、選択範囲のSHA256を固定します。ゲストからは `/work/input-NAME.bin` で読めます。
入力は読取専用です。`offset`／`length` の単位はBです。

Pythonモジュールと許可されたデータファイルを置いたディレクトリは次の順で使います。
`pack` はホスト上で対象コードをimport／実行せず、symlinkや特殊ファイルも拒否します。

```sh
./state/lx pack ./my-project ./state/project.zip --format zip
./state/lx put ./state/project.zip > ./state/project-ref.json
```

`--format directory` は同じ内容をLXDIR形式にします。ZIPはzipimportに限定せず
読取専用のファイル木として提供されるので、パッケージ内データをopenできます。
以下でproject参照と1 MiB scratchを使うinputsを作れます。

```sh
python3 - <<'PY'
import json
from pathlib import Path
ref = json.loads(Path('state/project-ref.json').read_text())
inputs = {
    'project': {'dataset_id': ref['dataset_id'], 'sha256': ref['sha256'], 'format': 'zip'},
    'scratch_bytes': 1048576,
    'outputs': [{'name': 'result', 'max_bytes': 262144}],
}
Path('state/project-inputs.json').write_text(json.dumps(inputs, indent=2))
PY
./state/lx run ./my-entry.py --request-id project-001 --inputs ./state/project-inputs.json
```

`project` は `/project`、`dependencies` 配列は `/deps/bundle-0` 以降にマウントされます。
どちらも `sys.path` の標準ライブラリ・同梱パッケージの後ろに追加します。
追加束で同梱ライブラリを置き換える仕組みではありません。各参照は上例と同じ3項目で、
`dataset_id` と `sha256` は一致させます。インストールフック、ネットワーク取得、
`.so`等のホスト拡張は実行しません。生のinstaller wheelを直接登録する形式ではありません。
追加wheelは既存の `prepare_wheels.py`／`prepare_directory.py` で、固定ハッシュを
検査してimport用の束に変換します。ライセンス表示もその変換で保持します。
許可ファイル形式は [native_bundles.py](native_bundles.py) を参照。

scratchを指定すると `/scratch`、`TMPDIR`、`MPLCONFIGDIR` が利用できます。
書込みはdescriptorごとに保持され、close／sync／呼出し終了でproviderへ反映します。
別の読取ハンドルで読む前にはwriterをcloseするか `os.fsync()` を呼びます。
仮想ファイルの時刻はZIP互換のため2000年1月1日UTCに固定した合成メタデータです。
実際のファイル作成・変更時刻を表しません。
ジョブ終了後には引き継ぎません。残す成果物は、宣言した名前で
`lx_emit('result', data_bytes)` を呼びます。すべての宣言出力が必要です。
欠落・過大出力・過大scratchを捕捉して続行しても、そのジョブは失敗として扱います。

## 5. ワークフローを一括実行する

次はインストール先のoriginとbuildを読み、出力を次段の入力に渡す2段の例を作ります。
workflowの `code` はインラインPython、`needs` は先行ステージIDです。

```sh
python3 - <<'PY'
import json
from pathlib import Path
installation = json.loads(Path('state/installation.json').read_text())
spec = {
    'workflow_id': 'example-001',
    'execution_profile': installation['execution_profile'],
    'origin': installation['origin'], 'runtime_build': installation['runtime_build'],
    'steps': [
        {'id': 'make', 'code': "lx_emit('data', b'21')",
         'outputs': [{'name': 'data', 'max_bytes': 16}]},
        {'id': 'double', 'needs': ['make'],
         'datasets': [{'name': 'source', 'from_step': 'make', 'output': 'data'}],
         'code': "value = int(open('/work/input-source.bin', 'rb').read())\nassert value == 21\nlx_emit('answer', str(value * 2).encode())",
         'outputs': [{'name': 'answer', 'max_bytes': 16}]},
    ],
}
Path('state/workflow.json').write_text(json.dumps(spec, indent=2))
PY
./state/lx workflow-plan ./state/workflow.json
./state/lx workflow-run ./state/workflow.json --journal ./state/workflow.db
./state/lx workflow-plan ./state/workflow.json --journal ./state/workflow.db
```

workflow-runは受付意図をjournalへ永続化してから投入します。最大64アクション／呼出しで、
通常はsubmitとexecuteに各1アクションを使います。上限でpausedとなった場合は
同じコマンドで続けます。完了したステージは再実行しません。失敗・不明な受付・
不整合では停止し、結果が不明な要求を新たに投入し直しません。

ステージには `dependencies`、`project`、`scratch_bytes` も指定できます。
`workflow-plan` は実行せず、既存journalの参照も読出し専用です。

## 6. 履歴と容量を管理する

| コマンド | 動作 |
|---|---|
| `status`／`list` | 容量、状態、保持件数、受付履歴、ページ付き一覧 |
| `cancel JOB_ID` | queuedだけを実行前キャンセル。runningは解除しない |
| `purge JOB_ID` | terminalのコード・詳細結果を破棄し、重複実行を防ぐ受付記録を残す |
| `blob-release DATASET_ID` | putで付いた保持pinを外す。この操作だけでは削除しない |
| `gc` | pinも保持ジョブからの参照もないblobだけを削除 |
| `reconcile JOB_ID` | 同一boot／PID namespace内で実行所有プロセスの終了証拠を確認 |
| `migrate` | 旧DBにライフサイクル用schemaを明示追加。origin／buildは変更しない |

purge後に同じ要求を出しても、結果が失われた既存受付として返り、再実行しません。
残るジョブが参照する入力・出力・束はGCから保護します。ただし、まだsubmitしていない
将来ステージはJobs DBの参照を持ちません。ワークフロー途中の先行成果物をpurgeして
GCすると、その後の入力が失われます。必要な成果物をexportし、ワークフロー完了を
確認してからpurgeしてください。GCは論理容量を解放し、SQLiteファイルの縮小や
安全消去を保証する操作ではありません。受付履歴は自動削除しません。

reconcileはタイムアウトや操作者の申告だけでrunningを解除しません。記録したLinux
プロセスが存在しないか、同じPIDの開始時刻が変わったことを同じboot／namespaceで
確認できた場合にfailedとして確定します。プロセスが生存、証拠なし、環境が異なる
場合は保持します。既存の実行を再開・再送する操作ではありません。

## 7. 検証と完成範囲

ローカルv1の合格条件は、新規セットアップからジョブ・ワークフロー・exportまでを
実際の固定WASIで通し、再読・再開時の不要な起動がなく、失敗と容量制約を保てることです。
固定データの成功は、任意のライブラリ全APIや大規模実験の成功を保証しません。

- 実装と条件：[native_engine.py](native_engine.py)、[native_jobs.py](native_jobs.py)、[native_cli.py](native_cli.py)。
- 新規セットアップ・CLI・project・scratch・ライフサイクルの実測：[verification-native-release.jsonl](../recovery/library-compat/verification-native-release.jsonl)。
- 数値ワークフローと既存契約の再検証：[verification-native-jobs-v2.jsonl](../recovery/library-compat/verification-native-jobs-v2.jsonl)。
- 以前のbuildの測定は [NATIVE-LOCAL-JOBS.md](../recovery/library-compat/NATIVE-LOCAL-JOBS.md) に履歴として保存。

各証拠のbuild、ホスト、実行条件、期待結果を併せて確認してください。
測定時間はそのホストの単回値であり、性能保証やL1に対する速度比較ではありません。

## 8. この実装版の合格記録

2026年12月14日JSTの検証では、Python単体・回帰123件が合格しました。
CI用の標準ライブラリだけの契約テスト67件はその内数です。固定WASI実行は、
既存契約13件、新しい資源・ファイル・ワークフロー8件、新規インストール例1件の
計22呼出しが期待結果に一致しました。失敗を期待する上限・例外テストも含みます。
JSON・PNG・XLSXの独立プロセスexport、1 MiBの全チャンク読戻し、途中再開、
purge後の依頼ID保持も確認しました。処理プロセス消滅を確認した2件は、
再実行せずfailedに確定しました。

ランタイムbuildは
`aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef`。
条件・件数・証拠ファイルSHA256は
[native-release-verification.json](../recovery/library-compat/native-release-verification.json)、
新規取得・セットアップ・同梱例の結果は
[verification-native-installation.json](../recovery/library-compat/verification-native-installation.json)
に保存しています。ホストはAMD EPYC 9254、可視論理CPU4個、Python3.12.3です。

契約テストを実行するには、リポジトリのルートで次を使います。

```sh
bash scripts/test-native.sh
PYTHONPATH="$PWD/state/runtime:$PWD/dispatch" python3 recovery/library-compat/verify_native_jobs.py --state-dir ./verify-jobs
```

追加資源・XLSXを含む検証は `verify_native_release.py` の
`--state-dir NEW_DIR --extra-wheel-dir REVIEWED_EXTRA_WHEELS` を使います。
検証ホストには `dispatch/requirements-wheel-tools.txt` の固定packagingを用意し、
同じPYTHONPATHで実行します。追加wheelは `extended-wheel-lock.json` の
openpyxl 3.1.5とet-xmlfile 2.0.0の2個で、検証内でも固定ハッシュを照合します。
各state-dirは新しいディレクトリを指定してください。
