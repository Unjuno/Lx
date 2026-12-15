# L1の正本v68を再構築して照合する

対象は既存の本人限定L1のみ。以下は空のディレクトリで復元し、配備候補を準備する手順です。元Siteの台帳、利用者データ、資格情報、公開範囲は復元物に含めません。

```sh
bash recovery/restore-v68.sh PRIVATE_PROJECT_ID NEW_EMPTY_DIRECTORY VERIFIED_SITE_SUFFIX
```

固定のWASIバイナリとコードを再構成します。再構築したWorkerの実行build
`a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf`
はL1 v68の実機MCP報告と一致しました。固定の数値計算の88バイトを[照合](../parity/README.md)済みです。別のSiteやダミーsuffixのビルドを本番L1と同一と扱いません。

## 配備前

```sh
node recovery/replica/check-ledger-compat.mjs OLD_CHECKOUT CANDIDATE_CHECKOUT
python3 -I -S -B recovery/replica/test_l1_checkpoint.py -v
```

上記は合成データを使う手順です。既存の受付票・状態・結果の読み取りで書込みも実行も起こさず、待機中の別ビルドのジョブを保留できることは [queued job guard](../library-compat/QUEUE-HOLD.md) で別に検証します。これは本番データのバックアップや復元を示しません。

本番で旧データが読めること、安定した受付停止、保存データの退避・復元、稼働版の実計算を分けて検証してください。[L1の受入基準](../../docs/L1-SITES.md)。
