# LX / L1

LXは、**ChatGPT SitesのL1内で完結する、本人限定の科学計算ランナー**です。エージェントがMCPから計算を依頼し、同じL1で結果を取得できます。別の実行サーバー、常駐プロセス、外部の計算環境は製品の前提にしません。

## 使う

1. 本人限定の [L1](https://l1.unjuno.chatgpt.site) に接続し、MCPの `runner_capabilities` で稼働版と制約を確認する。
2. `runner_submit_site_wasi` に固有の `request_id` とPythonソースを渡す。
3. `runner_request_receipt` と `runner_result` で、同じ要求とジョブの停止・出力を照合する。状態が不明なら読み取りだけで確認し、別IDで再送しない。

入出力、既知の制約、配備前と本番での合格条件は [L1 Sitesの仕様](docs/L1-SITES.md)。小容量の[名前付き入出力](recovery/parity/inline-named-io.md)も使えます。

## 開発・検証

- `worker.mjs` と関連モジュール：Sites WorkerとWASIの実装と復元の元になるソース。
- `recovery/`：[正本v68の再構築](recovery/replica/README.md)、[固定計算での出力照合](recovery/parity/README.md)、候補の検証。
- `dispatch/`：MCPを使うクライアント側の補助と、配備前に再現するためのWASI検証ツール。運用時にローカル計算サーバーは不要。
- `scripts/test-native.sh`：配備前のWASIとクライアント契約試験。CI合格は本番配備の合格ではありません。

ここには個人データ、Siteの認証情報、実ジョブの台帳やバックアップを含めません。固定ランタイムのライセンスは `recovery/` と復元物に同梱されています。
