# Lx CPU dispatcher

**計算はL1 Sitesでのみ実行します。** 以下は既存L1に接続する任意のクライアントです。ローカルのSQLiteはクライアント側の控えで、ジョブの実行や本番の台帳には使いません。[開発用のWASI検証](NATIVE.md)は運用に不要です。

既存 L1 の CPU 枠に Python ジョブをまとめて送り、結果をローカルの SQLite に回収するクライアントです。サイト、計算環境、ストレージサービスを新設しません。実行先は L1 のみです。L2/L3 の固定ベンチ、GPU、外部の計算サービスには送りません。

## 使い方

Python 3.10 以降。 `enqueue` / `status` / テストは標準ライブラリのみ。 `run` の通信には [公式 MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) を利用します。

```sh
cd dispatch
python -m pip install -r requirements.txt
python lx.py --db "$HOME/.lx-l1.sqlite" enqueue example.json
# LX_L1_TOKEN は正規に発行された、この L1 向けのトークンを環境変数で渡す。
# DB、トークン、実験のコードや結果を公開リポジトリに追加しない。
python lx.py --db "$HOME/.lx-l1.sqlite" run
python lx.py --db "$HOME/.lx-l1.sqlite" status
python -m unittest -v
```

すでに ChatGPT の L1 に接続済みでも、CLI 用のトークンを自動取得する機能はありません。検証には既存の認証済み MCP 接続を使いました。CLI の独立ログインは未検証です。既定の接続先は L1 の `/mcp`。URL の形式チェックだけでは本人限定 L1 の確認にはならないため、`LX_L1_URL` を変える場合も、対象が同じ承認済みの Site であることとトークンの対象を別途確認します。混乱時は元の DB を保管し、接続先を切り替えて再送しません。

- `example.json` の配列に複数ジョブを指定。一つの `id` は一つの依頼にだけ使い、内容を変えて再提出する場合は別の ID にする。
- 入力は短いインライン Python。必要なパッケージ・API・ゲストメモリを申告できる。判定は実行前の条件確認であって、インポートやメモリ収まりの保証ではない。既存 L1 のデータセット・ZIP 操作はこのクライアントからは未対応。PNG を指定した場合、バイナリの取得は L1 の `runner_result` で行う。
- 一つの DB に対し、未確定のジョブを同時に一件までとする。明示的な busy は待機。次の実行は一致する前ジョブの終了記録を回収してから。 `run` は呼び出し回数を制限し、残りは同じ DB から続けられる。
- `held` は不適合で未投入。 `sending` のままなら、通信断などで受付の有無が不明。別の ID で再投入したり DB を破棄したりしない。L1 の受付記録を確認するまではキューを停止する。自動再投入や別実行先への切替はしない。
- `active` で `reason=pinned_runtime_unavailable` の場合、受付済みジョブは保留のままです。新しいIDや通常の `run` で再実行しません。元の固定ビルドで同じジョブの終了を別途確認できた後、`python lx.py --db "$HOME/.lx-l1.sqlite" run --recover-pinned JOB_ID` で受付と結果を照合できます。この操作はサーバーでは読み取りだけで、ジョブを起動したり次の依頼を開始したりしません。元のビルドや停止を確認できない場合は保留を維持します。

### 受付の照合だけをしたい場合

- `python lx.py --db "$HOME/.lx-l1.sqlite" status` はローカル控えを表示するだけで、L1には問い合わせません。未作成パスは空のDBになるため、元のDBを指定します。通常の `run` は新規投入や既存の待機処理の続行を行います（`--steps` は1〜30、既定12。ジョブ数ではありません）。
- 応答がなく `sending` のときは、元の `id` と保存済み `spec` JSONから `lx.py` の `request_id(row)` と `fingerprint(row)` で照合値を得ます。認証済みL1のMCPで `runner_request_receipt(request_id, expected_fingerprint)` → `runner_result(job_id)` の順に読み、元の試行・停止・結果を照合します。未登録・失効・停止不明でも再送しません。`--recover-pinned` は上記の保留済みケース専用で、値はローカルの `id` ではなく取得済みのL1 `job_id` です。終了コードだけで回収済みとせず、その行の状態と結果を確認します。
- 標準出力を使い回す前に `verify_text_result.complete_output(reply)` で成功、停止、UTF-8の完全なバイト数を確認します。PNG本体は `runner_artifact_read` または `runner_result` のMCP添付リソースです。このCLIはそのバイナリを回収・検証しません。
- 現行v68での小容量の[名前付き入出力](../recovery/parity/inline-named-io.md)は、ソース16 KiB・標準出力4,000 B内の別アダプターです。未配備候補のネイティブ4出力（各256 KiB以下、合計1 MiB以下）と `runner_output_read(job_id, name, offset, length)`（1回最大8 KiB）は、現在のバッチCLIでは使えません。

## 検証

- 既存 L1 の本人限定 MCP に対し、このキューの実装を使って一括投入。CPU ジョブ2件を順番に実行し、出力 `30`・`[0, 1, 4, 9]` を受領。1件目の終了記録が2件目の起動確定より先で、PyTorch 指定1件は一度も送信せず保留。
- ローカルテスト6件。重複受付、応答喪失からの再開時の再送抑止、明示 busy、終了の証拠と実行試行の一致、入力条件を検証。負荷試験ではない。
- 合格範囲は本人限定L1の実行・照合のみ。配備前のテストと実機の実行を分けます。

## 混合依存プラン（L1候補）

`prepare_hybrid.py` は固定wheelを最大3 ZIPまたはdirectory 1束 + ZIP 2束へ分配します。
[仕様・実測・再現手順](../recovery/library-compat/HYBRID-DEPENDENCIES.md)。
現行v68や実Siteへの自動送信は行いません。

## 共通計算要求（portable-job/v1）

明示した操作要件と実行先に基づいて、軽量L1復元候補とnative-local-v1を選択する
`portable_plan.py` / `portable_run.py` を追加しました。実Siteへの自動送信は行いません。
[共通要求仕様・使い方・実測](../recovery/library-compat/PORTABLE-JOBS.md)。

### 新しい依存構成を実証して利用する

固定カタログにないnative-local-v1の操作・依存構成は、明示した検証コードと期待出力を
実行し、永続記録から検証証拠を再導出することで選択対象に追加できます。
[検証契約と再現手順](../recovery/library-compat/NATIVE-QUALIFICATION.md)。

### 大容量・反復計算を分割実行する

`native_stream.py` は固定長レコードの最大3系列と初期チェックポイントをハッシュ固定し、
最大128段に分割して永続的に進行します。データ入力なしの反復計算も可能です。
[分割・再開・成果物回収の仕様と実測](../recovery/library-compat/NATIVE-STREAM.md)。
