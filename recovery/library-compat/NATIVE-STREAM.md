# LX 分割計算・永続チェックポイント (native-local-v1)

前版10776a0e14993aa5dab979ee2846161810abc500の既存nativeジョブ・ワークフロー管理を
再利用する。固定長レコードの逐次処理と、データ入力を伴わない反復計算を、明示的な
アプリケーションチェックポイントで区切る。既存のPython/WASM、fuel、メモリ、
実行枠、L1 Workerのビルドは変更しない。任意のPythonプログラムを自動分割したり、
WASMプロセス全体を透過的に復元する機能ではない。本番Siteとの通信・配備は行わない。

## 契約

- 1計画につき1–128段。固定長レコードの入力系列は0–3本。全系列のレコード数は一致。
- 1段につき1系列256 KiB以下、前段状態も256 KiB以下。各段最大4入力・4名前付き出力。
- 1系列の総バイト数は構造上最大32 MiB、3系列で最大96 MiB。実際の登録可能量は
  既存DBの128 MiB論理blob容量、先行データ、依存束、出力保持量に依存する。
- 分割元ファイルと初期状態は操作者指定のSHA-256と照合し、分割片をcontent addressで
  登録。全登録とpinは単一SQLite transaction内で行い、サイズ・ハッシュ・容量・
  プラン生成の不一致でrollback。計画保存はDB transaction後の別操作で、保存障害時に
  登録済みpinが残り得る。出力先は上書きしない。
- 元のファイルパスは生成済み計画に含めず、全入力を元ファイルなしで再検証できる。
  runの開始前には全分割片のハッシュ・順序・総量を監査し、各段の入力は従来のnative
  admissionでも照合する。inputと依存pinは操作者が解放するまで保持する。
- 各段の `state` 出力が次段の `/work/input-state.bin`。計算本体は明示された同一
  Pythonソースを使い、`LX_CHUNK_INDEX`（0始まり）、`LX_RECORD_START`（0始まり）、
  `LX_RECORD_COUNT`、`LX_TOTAL_RECORDS`、`LX_IS_LAST` を定数として渡す。各ソースの
  バイト列は `/work/input-NAME.bin`。形式・dtype・endiannessは操作者の契約。
- `lx_emit('state', bytes)` は非空かつstate_max_bytes以下。追加出力0–3名も各段で必須。
  最終状態・最新成功段の追加出力は `export` でハッシュ照合して回収できる。
- 依存束、scratch、fuelは明示値を使い、従来上限を超えない。入力なしでも段数・反復回数
  を指定可能。最大64進行操作/呼出し、既定8操作。1段の受付と実行は別の進行操作。
- 0600の私有journalが全計画を固定。途中再開時に同じIDの受付・結果を利用する。
  停止不明・不一致・失敗では自動再送しない。最後の成功状態を回収し、必要なら
  操作者が別の新しい計画を作る。過去の計算のpurgeやpin解放・GCは自動実行しない。

## 使用例

既存 `dispatch/NATIVE.md` の手順に従い、信頼済みローカルruntimeとDBを用意する。
以下は1 MiBの合成uint32入力を4段で加算する例。`state/stream-example` は新規の私有
ディレクトリであり、既存ファイルを上書きしない。Python CLIは標準ライブラリを用いる。
実際のrunのみ、ハッシュ検証済みnative runtimeをPYTHONPATHに指定する。

```sh
mkdir -m 700 state/stream-example
python3 - <<'PY'
import hashlib,json,struct
from pathlib import Path
p=Path('state/stream-example')
raw=b''.join(struct.pack('<I',i) for i in range(1,262145))
seed=b'0'
(p/'x.bin').write_bytes(raw)
(p/'seed.bin').write_bytes(seed)
h=lambda b:hashlib.sha256(b).hexdigest()
code="""import numpy as np
with open('/work/input-state.bin') as f: s=int(f.read())
with open('/work/input-x.bin','rb') as f: x=np.frombuffer(f.read(),dtype='<u4')
assert len(x)==LX_RECORD_COUNT
lx_emit('state',str(s+int(x.sum(dtype=np.int64))).encode())
"""
config=dict(schema='lx.native_stream/v1',workflow_id='array-sum',total_records=262144,
 records_per_chunk=65536,sources=[dict(name='x',path='x.bin',record_bytes=4,sha256=h(raw))],
 initial_state=dict(path='seed.bin',sha256=h(seed)),step_code=code,state_max_bytes=64,
 extra_outputs=[],dependencies=[],scratch_bytes=0,fuel=30000000000)
(p/'config.json').write_text(json.dumps(config,indent=2))
PY
python3 dispatch/native_stream.py prepare state/stream-example/config.json state/jobs.db state/stream-example/plan.json
python3 dispatch/native_stream.py verify state/stream-example/plan.json state/jobs.db
PYTHONPATH="$PWD/state/runtime" python3 dispatch/native_stream.py run state/stream-example/plan.json state/jobs.db state/stream-example/journal.db --max-actions 2 || test "$?" -eq 3
python3 dispatch/native_stream.py status state/stream-example/plan.json state/jobs.db state/stream-example/journal.db || test "$?" -eq 3
PYTHONPATH="$PWD/state/runtime" python3 dispatch/native_stream.py run state/stream-example/plan.json state/jobs.db state/stream-example/journal.db --max-actions 6
python3 dispatch/native_stream.py export state/stream-example/plan.json state/jobs.db state/stream-example/journal.db state/stream-example/final.txt
```

`run` は未完了・保留で終了コード3、失敗で1、全段完了で0を返す。入力準備後に
元のデータファイルが変わっても、固定した登録内容だけを用いる。初期状態の
レコード数・更新則、数値誤差、各段の停止条件はユーザーの科学計算コードが担う。
容量を圧迫する際は既存nativeのhistory・purge・release_blob・gc契約を確認し、
今後参照するチェックポイント・計画の入力を消さないこと。

## 実測

既存native build `aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef`。
ホスト Linux x86_64 AMD EPYC 9254、可視論理4 CPU、Python 3.12.3。
CPython 3.15.2/WASI、wasi-python 0.1.7、Wasmtime 51.0.0、ゲスト512 MiB、
30B instruction fuel、30秒ゲスト期限、1枠逐次、クロック・他負荷不明。

| 検証 | 実測 |
|---|---|
| 合成2系列・計2 MiB | 4段、262144行を全件処理 |
| 各段からの状態と追加metrics | バイト一致、最終metricsも確認 |
| 1段終了後のDB・journal再接続 | 完了済み65536行から再開 |
| 最終総和・加重総和 | 34359869440、137439739900（ホスト整数参照に一致） |
| チェックポイントのみ反復 | 200000反復、2段、整数参照結果3783823169に一致 |
| 17 MiB入力 | 68個の異なる分割片へ登録・全ハッシュ監査（実行せず） |
| 計算回数 | 実ゲスト6回、再取得・再進行の追加起動0 |

2 MiB試験で各段のinstruction fuelは1081062855–1082461752（各1回）。
初回call elapsed 41.275秒（cold compile含む）、後続0.309–0.373秒。
ホスト初回コンパイルとゲスト期限は別。性能保証やHosted L1とのfuel比較ではない。

`verification-native-stream.jsonl` に合成データの計画ハッシュ、受付・試行、manifest、
状態・出力ハッシュを記録。17 MiBは準備試験に限定。最大96 MiB・128段の全実行は未測定。
別PythonプロセスでruntimeをPYTHONPATHに含めずstatus/export/verifyを実行し、
262144行の完了状態、同一出力、17 MiBの監査、実行件数6の不変も確認した。

```sh
PYTHONPATH=PATH_TO_VERIFIED_NATIVE_RUNTIME python3 recovery/library-compat/verify_native_stream.py --state-dir ./new-stream-acceptance
(cd dispatch && python3 -m unittest -v test_native_stream)
```

全dispatch172件、既存overlay2件合格（新規stream単体12件はdispatchに含む）。
標準ライブラリCI契約79件はその部分集合。単体はfixture engineを用いるものを含み、
上記実WASI6回と区別する。既存62ライブラリのL1カタログはそのまま。
本番L1、L2-L10、main、既存ジョブ・データは変更しない。実Site受入は別途必要。
