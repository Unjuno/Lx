# LX 新規操作・依存構成の実証による拡張

前版bd3ae533ec4f7bd340aca19c47a9b561407f22a3のPortable Jobは既存の固定カタログで
検証した操作・依存束に対象が限定されていた。この拡張では、信頼する操作者が明示した
検証コードと期待結果を native-local-v1 で実行し、元の永続ジョブ記録から証拠を
再導出することで、新しい操作・依存構成をローカルの選択対象にできる。

既存WASM、L1 Worker、nativeエンジンのビルドは変更しない。L1への新しい動的実行、
公開サーバ、依存の自動ダウンロード、インストール、GPU、任意APIの自動認定は対象外。
新しいnativeビルドは、その版で操作者が新たに合格証拠を作った場合に限り選択できる。

## 1. 検証契約

`dispatch/native_qualification.py` は明示的なローカル検証操作。
スキーマ `lx.native_qualification/v1` のJSONに次の4項目を指定する。

- schema: `lx.native_qualification/v1`
- request: 既存 `lx.portable_job/v1`。検証コード、操作要件の全組、入力ハッシュ、
  出力宣言、scratch条件を含む。allowed_targetsはnative実行先1個だけ。
- target: 既存Portable Target。現在のnative build、実DBのorigin、依存束、入力範囲。
- expected: 正確なstdout文字列（stderrは空を要求）と、全出力のname、bytes、sha256。
  少なくとも1個の非空バイナリ出力を必須とする。

この契約の実行は本番要求とは別の決定的request IDに紐付く。検証コード・期待値・
実行先が変わると別ID。検証結果を受け入れるには、永続受付・終了・試行・source・
manifest・依存・入力・出力・全チャンクと全体ハッシュの一致が必要。
停止不明・未実行・切詰め・失敗・期待値不一致は選択対象にならない。
単なるPASSと書いたJSONや、以前の版/別DBのレコードは受理しない。

この検証は操作者が吟味した具体的動作の証拠であり、任意コードの正しさ、実行性能、
パッケージ全API、未知の入力における数値精度を証明しない。検証コードの内容や
期待値自体が正しいかはレビューする必要がある。ローカルの信頼するDBが証拠源で、
暗号学的な第三者認証・悪意ある操作者への耐性を主張しない。

## 2. 使い方

`dispatch/NATIVE.md` に従い固定runtimeを用意し、`state/lx put` で検証済みの
import-only依存束や必要な入力を登録する。自分の信頼するホスト環境で次を実行する。
probe.jsonは上記契約、targets.jsonとrequest.jsonはPORTABLE-JOBS.mdの既存形式。

```sh
PYTHONPATH="$PWD/state/runtime" python3 dispatch/native_qualification.py probe.json state/jobs.db run state/probe.db
python3 dispatch/native_qualification.py probe.json state/jobs.db verify
python3 dispatch/portable_plan.py request.json targets.json --qualification probe.json state/jobs.db
PYTHONPATH="$PWD/state/runtime" python3 dispatch/portable_run.py request.json targets.json state/workload.db --qualification probe.json state/jobs.db run-native state/jobs.db
python3 dispatch/portable_run.py request.json targets.json state/workload.db --qualification probe.json state/jobs.db result
```

run は明示的な有限回の既存ワークフロー進行。`--max-actions 1` で受付後に中断可能。
同じprobeとjournalを再開し、同じjob IDのみ照会する。verify/plan/resultはゲストを
起動しない。最大16検証参照を明示できるが、いずれかの検証が失敗していれば拒否。

新しい要求を選択する際、1個の成功した検証が操作要件の全組、native DBのorigin、
build、依存束の順序を含む全ハッシュ、scratch条件と一致することを要求する。
別々の検証から未検証の組合せを推測して許可することはない。入力・コードが別の
後続計算であっても利用できるが、そこでの計算結果は別途検証する。

選択済みjournalには検証のSHA-256とjob ID、attempt IDも固定する。
検証証拠を削除・purge・変更すると同じ選択記録を再利用できない。元のジョブ結果は
従来のnative CLIから回収できる。検証の更新は新規の明示した計画で行う。
別実行先への自動fallback・再送はない。

## 3. 実測

同じ公式wheelのpyDOE3 1.0.4とnumdifftools 0.9.41を1個のreadonly directory束に
まとめた（411412 bytes、53ファイル）。依存の組合せは固定カタログでは未認定。

| 段階 | 期待結果 | 実測 |
|---|---|---|
| 検証前の選択 | held | held |
| 検証ジョブ | 全因子計画6行、二次関数の数値微分4 | PASS |
| 検証後の選択 | planned | planned |
| 後続ジョブ | 全因子計画12行、三次関数の数値微分12 | PASS |
| 期待ハッシュ変更 | 旧結果の流用拒否 | held |
| 同一検証・後続要求の再取得 | 追加ジョブなし | 0件 |

微分は検証コード内で絶対誤差1e-6未満を要求。さらに丸めた合成JSONの全バイトを
照合した。検証出力は `{"derivative":4.0,"rows":6}`、後続出力は
`{"derivative":12.0,"rows":12}`。別の微分点や誤差条件への一般化は行わない。

native build aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef。
実行環境: Linux x86_64、AMD EPYC 9254、可視4論理CPU、Python 3.12.3、
CPython 3.15.2/WASI、Wasmtime 51.0.0、512 MiB、30B instruction fuel、30秒ゲスト期限。
各1回の実行、クロック・他負荷不明。後続計算のfuelは9564406963（性能保証ではない）。
実行記録 `verification-native-qualification.jsonl`。新規DBのジョブ件数は2、
再取得・再選択の追加ジョブは0。本番通信0。

再現は確認済みのruntimeと既存extra/extended-wheel-lock.jsonの該当2 wheelを使う。

```sh
PYTHONPATH=PATH_TO_VERIFIED_NATIVE_RUNTIME:PATH_TO_PINNED_PACKAGING_WHEEL python3 recovery/library-compat/verify_native_qualification.py --wheel-dir ./wheels --state-dir ./new-qualification-acceptance
(cd dispatch && python3 -m unittest -v test_native_qualification test_portable_plan)
```

全dispatch160件、既存source overlay2件合格（追加qualification12件を含む）。
単体試験ではfixture engineを使う検査もあり、上記の2実行とは区別する。
実際の実行は固定合成科学計算のみ。現行Site、main、L2-L10、既存データは変更しない。
L1の62追加distributionカタログはそのまま。既存L1本番受入とfleet性能の認定は残る。

## 分割計算

後続のローカル拡張では固定長レコードの逐次処理とアプリケーションチェックポイントを
[分割計算契約](NATIVE-STREAM.md)で扱う。ネイティブビルドと実Siteは変更しない。
