# Lx CPU dispatcher

**ローカル実行系の新規セットアップ、project、ワークフロー、export、容量管理は [LX ローカルv1](NATIVE.md) を参照。** 以下は既存L1向けdispatcherの手順です。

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

すでに ChatGPT の L1 に接続済みでも、CLI 用のトークンを自動取得する機能はありません。検証には既存の認証済み MCP 接続を使いました。CLI の独立ログインは未検証です。本人限定 L1 を再作成した場合は、`LX_L1_URL` に新しい `https://…chatgpt.site/mcp` を指定し、新しいトークンと新しい DB を使用します。旧 DB は記録として保管してください。

- `example.json` の配列に複数ジョブを指定。一つの `id` は一つの依頼にだけ使い、内容を変えて再提出する場合は別の ID にする。
- 入力は短いインライン Python。必要なパッケージ・API・ゲストメモリを申告できる。判定は実行前の条件確認であって、インポートやメモリ収まりの保証ではない。既存 L1 のデータセット・ZIP 操作はこのクライアントからは未対応。PNG を指定した場合、バイナリの取得は L1 の `runner_result` で行う。
- 一つの DB に対し、未確定のジョブを同時に一件までとする。明示的な busy は待機。次の実行は一致する前ジョブの終了記録を回収してから。 `run` は呼び出し回数を制限し、残りは同じ DB から続けられる。
- `held` は不適合で未投入。 `sending` のままなら、通信断などで受付の有無が不明。別の ID で再投入したり DB を破棄したりしない。L1 の受付記録を確認するまではキューを停止する。自動再投入や別実行先への切替はしない。
- `active` で `reason=pinned_runtime_unavailable` の場合、受付済みジョブは保留のままです。新しいIDや通常の `run` で再実行しません。元の固定ビルドで同じジョブの終了を別途確認できた後、`python lx.py --db "$HOME/.lx-l1.sqlite" run --recover-pinned JOB_ID` で受付と結果を照合できます。この操作はサーバーでは読み取りだけで、ジョブを起動したり次の依頼を開始したりしません。元のビルドや停止を確認できない場合は保留を維持します。

## 検証

- 既存 L1 の本人限定 MCP に対し、このキューの実装を使って一括投入。CPU ジョブ2件を順番に実行し、出力 `30`・`[0, 1, 4, 9]` を受領。1件目の終了記録が2件目の起動確定より先で、PyTorch 指定1件は一度も送信せず保留。
- ローカルテスト6件。重複受付、応答喪失からの再開時の再送抑止、明示 busy、終了の証拠と実行試行の一致、入力条件を検証。負荷試験ではない。
- 独立した2台目の既存 CPU 実行先は未確認。複数の計算資源への配分は未実証。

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

### Linux CPU科学計算（独立・レビュー済みローカルコード限定）

`linux_cpu_setup.py` / `linux_cpu.py` はPyTorch CPU、JAX、CVXPY、PyArrow等を含む
固定wheel環境と明示的なローカル実行・結果回収を提供します。WASI・本番Siteとは
独立しており、任意の未レビューコード向けの隔離認定は行っていません。
[仕様・導入手順・実測](../recovery/linux-cpu/README.md)。

#### Linux CPU science-plus

既存51パッケージを維持して85パッケージへ拡張した別構成。PyMC・ArviZ・NumPyro・
QuTiP・ASE・PySCF・Shapely・pyproj・Zarrの実計算を検証しました。
共通Portable Jobから明示的にレビュー済みLinuxターゲットを実行する接続も追加しました。
[導入・実行・検証](../recovery/linux-cpu/SCIENCE-PLUS.md)。未レビューコードや自動選択は対象外です。

#### Linux CPU engineering-v1

45パッケージの独立工学構成で有限要素法・疎行列・制御・多倍長・netCDF・ラスタ・感度解析を
検証。既存85パッケージ構成と共有する23ピンは同一です。レビュー済み共通要求にも対応。
[仕様・導入・数値精度と実測](../recovery/linux-cpu/ENGINEERING.md)。

### ローカル環境の統合参照・結果再利用

`lx_local.py` は既存の私有DBを読み取り専用で登録し、資源・操作証拠・履歴を共通参照します。
明示した決定的計算の条件と一致する保存済み成果物を照合・回収できます。
[統合仕様・再現手順](../recovery/LOCAL-INTEGRATION.md)。自動実行や全体の資源予約は行いません。

### CPU研究計算の完成版入口

[CPU-RELEASE.md](../recovery/CPU-RELEASE.md) にCPU限定の受入条件・導入・共通実行・再開手順を固定。
`lx_cpu_release.py` はレビュー済みの4ローカル構成を1つの永続coordinatorから明示実行し、
同一要求の別実行先への再送を防ぎます。本番L1-L10の配備・全体資源隔離とは区別します。

### 機械学習解析拡張 analysis-v1

SHAP・UMAP・HDBSCANを含む20パッケージの独立構成。共通CPU実行入口にも明示登録可能。
[導入・精度・実測](../recovery/linux-cpu/ANALYSIS.md)。GPU不要、レビュー済みコード限定。
