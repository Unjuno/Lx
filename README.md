# Lx / L1 Research Runner

L1 v38 の実装と復元手順。ChatGPT Sites の本人限定 MCP で動かす短時間の研究用 Python ランナーです。MCP のジョブ管理、固定入力、依存 ZIP、エラー診断、CPython/WASI を含みます。モデルやデータセット、既存ジョブ・実験ログ、サイトの鍵や権限設定は保存していません。

## 復元

リポジトリをクローンし、新しい **本人限定** の Sites プロジェクトを用意します。実行コードそのものはアカウントの認証を実装しないので、公開 Worker として配布せず、Sites 側でアクセスを本人だけに限定してください。R2 の `PROBE_LOG` を新規にバインドします。

```sh
python3 recovery/restore.py --project-id YOUR_PRIVATE_SITES_PROJECT_ID
node scripts/validate-artifact.mjs
node recovery/smoke.mjs
```

`recovery/parts/` に復元用バイナリが揃っている必要があります。各パートと復元イメージ全体を SHA-256 で照合します。インストールや外部ダウンロードなしで当時の Worker を展開し、サイト ID のみを指定した値に差し替えます。旧サイトのジョブやストレージ内容は復元されません。確認後、Sites の公式手順で `dist/` を本人限定のままデプロイします。

JavaScript の修正後は `bash scripts/rebuild-from-baseline.sh` で既存の Python バイナリを再利用して Worker を組み立てられます。CPython やネイティブ依存そのものをソースからビルドする手順ではありません。パッケージ版は `fixtures/site-wasi/research-wheel-lock.json` と `BUILD-NOTES.md` を参照。既存のコードとライセンス表示はそのまま保持しています。

- 復元版：v38、CPython 3.15.2、WASI
- 主な操作：`runner_capabilities`、`runner_submit_site_wasi`、`runner_result`
- 主なライブラリ：NumPy、SciPy（一部）、SymPy、NetworkX、Autograd、opt_einsum、transforms3d
- PyTorch、1〜2 GB の入力、ネイティブ拡張の実行時インストールには未対応

復元イメージの第三者ライセンスは、復元後の `dist/server/wasi/`、バンドル内メタデータと `recovery/` を参照してください。
