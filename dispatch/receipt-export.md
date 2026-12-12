# L1の完了結果を安全に取り出す

既に `fleet.py` が収集したジョブの結果を、SQLite台帳を読み取り専用で開いて取得します。外部サービスへの接続、ジョブ再送、DB更新は行いません。

```sh
cd dispatch
python export_result.py --db ./fleet.sqlite JOB_ID > stdout.txt
python export_result.py --db ./fleet.sqlite --stream receipt JOB_ID > receipt.json
```

JOB_ID はキュー投入時のローカルIDです。 `--stream stderr` も使えます。UTF-8を元のバイト列のまま出力し、改行は足しません。台帳の成功状態、SHA-256、ジョブと試行のID、コード・ビルド・依存の一致、実行停止、終了コード、出力の欠損有無をすべて検査します。失敗時は終了コード2で標準出力には何も書きません。シェルのリダイレクト自体は対象ファイルを先に開くため、既存の重要ファイルへ直接リダイレクトしないでください。

これは保存済み結果と台帳の照合です。台帳とハッシュを同時に変更できる相手に対する電子署名ではありません。また、出力を次のジョブへ自動転送しません。

検証：`python -m unittest -v` の19件（新規7件）と `python verify_text_result.py` の15ケース。既存のL1実機受領記録（1,770バイト）を新規ローカル台帳に再収集し、閉じてから読み取り専用で開き直した結果、標準出力は受領時と全バイト一致しました。L1サイトやランタイムに変更はありません。

### 小さな数値配列を .npy にする

L1から既存の標準出力で `lx-array-hex-v1` JSONを1件返すと、保存済みのレシートから小さな配列を `.npy` に復元できます。新しいSite機能や特別な成果物設定は不要です。

```sh
cd dispatch
python export_array.py --db ./fleet.sqlite JOB_ID > new-array.npy
```

JSONは `schema`, `dtype`, `shape`, `hex`, `sha256` の5項目のみ。型は `<f4`, `<f8`, `<i4`, `<i8`、形状は正の整数で1〜2次元。C順・リトルエンディアンの生バイトを小文字16進で入れ、生バイトのSHA-256を指定します。[L1で検証した生成例と結果](evidence/l1-small-array-export-20261213.json)を参照してください。上限は生バイト1,800 Bかつ標準出力4,000 Bです。出力には [NPY 1.0](https://numpy.org/doc/stable/reference/generated/numpy.lib.format.html#format-version-1-0) のヘッダーを付けます。pickle・オブジェクト型・圧縮は使いません。読み込み側は `numpy.load(..., allow_pickle=False)` を使ってください。

DBは読み取り専用。上の完全性検査を通ったあとで型・バイト長・ハッシュも検査し、拒否時はバイナリを標準出力に書きません。リダイレクト先には既存の重要ファイルを指定しないでください。値のビット列を保持する機能で、数値の妥当性や推定結果を検証するものではありません。PNG以外のSite内成果物一般や大きな配列を扱えるようになったわけではありません。
