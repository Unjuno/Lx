# L1 追加ライブラリ検証カタログ

## 対象と判定範囲

`library-catalog.json` は、最終のローカル復元L1候補（build
`a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa`）上の
**特定バージョン・特定操作・特定依存バンドル**の検証証拠を集約する。
本番Sitesのcapabilitiesや稼働状態、ライブラリ全APIの保証ではない。
同じ名前のベース同梱ライブラリもあるため、新規同梱数とは区別する。

- 62種類にPASS証拠（主要操作60、依存ライブラリの操作/インポート2）。
- 4件は実行FAIL、5件は準備拒否。これらは別の操作・ルートでのPASSと両立する。
- 追加試験は20種類を選定し、19種類が準備とWASI計算に合格。
  tqdm 4.67.1は付属 `completion.sh` が許可ファイル形式外のため準備拒否。
- 既存ZIP試験16件を同じ候補上で再実行し、期待された2件の失敗も再現。
  textdistanceはZIPでは失敗、directoryではPASS。pyDOE3はscipy.statsが不足。
- openpyxlのXLSX読込みはPASS、書込みは一時ファイル制約でFAIL。
  numdifftoolsはscipy.ndimageが不足。独立したnative-local-v1の結果とは混同しない。

新規19種類は、WGS84距離、色空間、SVG幾何、金融計算、有限オートマトン、
画像I/O、ポリゴン、木・トライ、JSON5/XML/TOML、スキーマ、C/SQL構文解析、
LRU、反復処理、翻字、色名変換の固定合成データ試験。
上流の公式wheelは `more-wheel-lock.json` の版・長さ・SHA-256で固定する。
ソース・バイナリ・既存実行時制限は変更していない。Node上の実WASIとmock R2で
確認したもので、実Siteの転送時間や性能は未測定。

## 使い方（オフライン、標準ライブラリのみ）

リポジトリのルートから：

```sh
python3 dispatch/library_catalog.py
python3 dispatch/library_catalog.py textdistance --version 4.6.3
python3 dispatch/library_catalog.py openpyxl --route directory
python3 dispatch/library_catalog.py imageio --build EXPECTED_BUILD_SHA256
python3 dispatch/library_catalog.py --check
```

各行は版、wheelハッシュ、ルート、検証操作、build、ソースハッシュ、依存ID、
実測fuel、証拠ファイルと行を持つ。準備拒否には実行時の値がない。
異なるbuildは `unverified_build`、未知の版/ルート/ライブラリは `not_tested`。
どちらも終了コード3。同じbuildでも `local_evidence_only` であり、
PASSのない操作を推測で許可しない。カタログは結果を提示するだけで、
ジョブの自動実行、インストール、経路変更はしない。

## 再現

`prepare_more_canaries.py` は公開wheelの固定入力からローカル検証用directory束を
生成する。既存 `verify_directory.mjs` は復元候補でそれらを実行し、
受付・停止・結果照合と5件の契約試験を行う。生成されるfixture、wheel、
データベースはこのコミットに含めない。

検証記録は `verification-more-libraries.jsonl`（新規19件と契約試験）、
`verification-outputs-extra-regression.jsonl`（以前のZIP試験）に固定した。
既存の3ファイルの検証記録もカタログ生成時に読み、buildとランタイムハッシュを
照合する。`--check` で記録に対してJSONの全項目を再計算して比較する。
証拠の整合性検査は独立した実行環境での再認証ではない。

Pythonの動作確認：

```sh
cd dispatch
python3 -m unittest -v test_library_catalog
```

本番L1、L2-L10、main、既存データ、ジョブ履歴は変更しない。

混合依存プランと独立native環境でのSciPy API補完試験: [HYBRID-DEPENDENCIES.md](HYBRID-DEPENDENCIES.md)。L1カタログの件数・判定は変更しない。
