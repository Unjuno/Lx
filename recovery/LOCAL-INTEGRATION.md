# LX 統合ローカル参照・候補判定・結果再利用

前版dfddef56a8e1fd53de5be67c8605ac0d9b62037aの既存4ローカル実行環境を、読み取り専用の
`dispatch/lx_local.py` から扱う。既存ランタイム、source adapter、ジョブDBは変更しない。
L1復元候補は実SiteのDBとして扱えないため、この登録対象には含めない。本番L1-L10と
通信・データ移送・配備は行わない。新たな実行経路、スケジューラ、全体の資源予約、
自動再送・fallbackも追加しない。実行は従来の明示された各ローカル契約で行う。

## 登録

`lx.local_registry/v1` に最大16個の明示した私有DBを登録する。
各DBの実際のorigin/buildと一致する値を指定。既存ファイルのownerとmodeを検査し、
SQLite mode=roで開く。DBを新規作成・移行せず、一つのread snapshotで照合する。
以下の値は形式の例。ACTUAL_ID、ACTUAL_BUILD、パスは各既存DBの実際の値へ置換する。

```json
{
  "schema": "lx.local_registry/v1",
  "targets": [
    {"id":"wasi","profile":"native-local-v1","variant":"wasi","origin":"local:ACTUAL_ID","runtime_build":"ACTUAL_BUILD","db":"state/jobs.db"},
    {"id":"engineering","profile":"linux-cpu-v1","variant":"engineering-v1","origin":"local-linux:ACTUAL_ID","runtime_build":"ACTUAL_BUILD","db":"engineering-runtime/jobs.db"}
  ]
}
```

Linux variantは `base`、`science-plus`、`engineering-v1`。同一originや同一DBの重複登録は
拒否。登録情報は私有ファイルとして保持する。証拠は信頼するローカルDBとリポジトリの
固定記録に基づく。第三者認証、未レビューコードの安全性認定ではない。

## 共通CLI

```sh
python3 dispatch/lx_local.py registry.json inventory
python3 dispatch/lx_local.py registry.json operations
python3 dispatch/lx_local.py registry.json recommend requirements.json
python3 dispatch/lx_local.py registry.json history engineering --limit 10
python3 dispatch/lx_local.py registry.json result engineering JOB_ID
python3 dispatch/lx_local.py registry.json export engineering JOB_ID metrics ./metrics.json
```

- inventory: retained/queued/running件数、論理blob容量、DBファイル容量、ファイルシステム
  空き容量、参照契約上の上限。Linuxに全体blob quotaはないためnullを返す。複数DBが同一
  filesystem上にある場合、その空き容量を合算しない。既存実行slotの状況は瞬間値であり、
  予約やCPU/RSSの監視ではない。保存buildと照合するが稼働ランタイムの再attestはしない。
- operations: exact reference buildに紐付けた個別の実計算probe。未確認buildには操作証拠を
  提示しない。名前だけで全API、複数操作の同時計算、最新実行環境の能力を保証しない。
- recommend: 明示した対象と、操作、source/I/Oサイズ、資源条件を照合して各候補の理由を
  返す。自動選択しない。Linux候補にはレビューが必要。WASI既存の依存束認定は別途必要。
- history/result: 元のジョブIDで読み取る。historyは最大100行と次ページcursor。
  nativeのpurged receiptも履歴として扱うが、消えた成果物を再作成しない。
- export: 既存のバイト検証付き出力回収を再利用する。新規ファイルのみ。
  名前付き成果物を指定する。nativeの旧単一binary artifactは名前を `-` とする。

候補判定の要求例（計算は開始しない）：

```json
{
  "schema": "lx.local_requirements/v1",
  "allowed_targets": ["wasi", "engineering"],
  "operations": ["skfem.poisson"],
  "source_bytes": 1024,
  "input_sizes": [],
  "output_sizes": [4096],
  "memory": null,
  "scratch_bytes": 0
}
```

memoryはnullまたは `{"metric":"guest_linear_memory","minimum_bytes":268435456}` のように
型を明示する。Linuxの `per_process_address_space` はWASI線形メモリと比較しない。
scratch_bytesは合計の要求値でありLinuxのファイル別上限を緩めない。操作が未検証、
枠がheld、nativeのqueueに先行作業がある、保存上限や入力出力容量が不足する場合には
理由付きでheldにする。保守的な容量判定は既登録データの重複排除やDBオーバーヘッド、
将来の他プロセスの使用量を正確に予測しない。判定後も元の実行系の受付・資源・build確認が必要。

## 厳密な保存済み結果の再利用

元の実行先に対応した既存backend request JSONを渡す。WASIはnative_submit形式、Linuxは
直接CPU runner形式（source path/source SHA-256、inputs、outputs、origin、build、request ID）。
`key` はその時点での入力内容と実行契約を検証して照合キーを作成する。
`reuse` は要求ファイルを再読し、その場で同じ検証を行う。外部から申告したキーだけで
結果を再利用することはない。

```sh
python3 dispatch/lx_local.py registry.json key engineering request.json
python3 dispatch/lx_local.py registry.json reuse engineering request.json --reviewed-deterministic-reuse
```

対象は、明示的に再利用を許可した決定的な計算の保存済み成功結果のみ。操作者は乱数seed、
時刻、非決定的アルゴリズム、環境依存などを確認する必要がある。決定性の証明や完全な
ホストOSのattestationではない。同じorigin/build/variantの中で、元のrequest IDだけを
照合キーから除外する。nativeは元payload（コード、データ、依存束、fuel等）とmanifestを
再構成し、入力・依存のハッシュも検査する。Linuxは実際のsourceと入力ファイルを再ハッシュし
元manifestの全フィールドを照合する。Portable Linuxのreview digestがソースに埋め込まれる
場合、要求IDの変更によりソースハッシュも変わるため、元のレビューを正規化して再利用する
ことはしない。任意の別request IDを同一扱いするものではない。

成功結果の全出力バイトを元のDBから検証する。複数の同一キー候補の出力/ログに不一致が
あればconflicting_results、未保持ならmiss。改変した内容・出力上限・fuel・origin/buildを
無視しない。停止不明・失敗・purged結果はhitにならない。照合エラーは例外とし安全側に停止。
`hit` は元のjob ID、attempt ID、origin/build、result hash、出力hashを返すだけで、新しい
要求を受理したreceiptを発行したり、既存ジョブの状態を書き換えたりしない。
missも自動実行の許可ではない。最大512 retained jobsを読んで照合し、キャッシュ専用の
書込みインデックスや別DB間の転送を必要としない。

## 実測・再現

既存の合成データを用いた実計算4環境のDBをread-onlyで再照合した。
- 大型WASI 3件、Linux CPU base 17件、science-plus 9件、engineering 12件、計41件。
- 個別の証拠に対応するターゲット・操作の組はそれぞれ5/18/14/12（合計49組）。
- FEM、PySCF、JAX JIT gradient、SciPy正規CDFの4要求について、期待した候補のみ提示。
  異なるメモリ尺度と入力容量制限によるheld判定も確認した。
- 同じ実行条件で異なるrequest IDから、4件の元の停止済み成果物をhitとして再取得し、
  全出力のSHA-256を照合した。変更した出力条件/fuelは4件miss、別ターゲットの照合もmiss。
  各元DBの前後SHA-256が完全一致。新規計算/新規ジョブ/Hosted calls 0。
- CLIの8操作（inventory, operations, recommend, history, key, reuse, result, export）も
  別プロセスから検証。211件の単体・回帰試験（dispatch 209、既存source overlay 2）合格。
  新規ローカル参照単体13件、標準ライブラリ契約116件はその部分集合。

以下は既存合成受入DBとソースfixtureを参照する実測の再現手順。対応する4ディレクトリは
過去の実受入記録に対応するものが必要で、新しい別originの再現試験DBは同一証拠にならない。

```sh
python3 recovery/verify_lx_local.py --native-dir PATH_TO_PORTABLE_ACCEPTANCE --base-dir PATH_TO_CPU_ACCEPTANCE --science-dir PATH_TO_SCIENCE_ACCEPTANCE --engineering-dir PATH_TO_ENGINEERING_ACCEPTANCE --state-dir ./local-verification
(cd dispatch && python3 -m unittest -v test_lx_local)
```

`verification-lx-local.jsonl` に実測を保存。今回の受入は既に実計算で得られた結果の
独立した照合であり、新規数値計算試験ではない。CPU時刻、性能改善率、全プロセスの
同時資源管理を測定したものではない。Linuxはレビュー済みコード限定の既存契約。
GPU、実Site受付、L1-L10複製、全体資源管理、未レビューコードの隔離認定は未完了。
