## LXをオフラインで試す

まず、**補間結果を別のLXプロファイルに渡した記録**を確かめます。SciPyで2系列を補間した225バイトを保存し、別のローカルWASIゲストが疎行列で積分しました。記録された合計は **[44, −72]** です。

必要なのは Git（sparse checkout対応）、Node.js 24、POSIXシェルです。初回取得後はネット接続、Sitesアカウント、大きなWASM/Python実行ファイルは不要です。

```sh
git clone --filter=blob:none --sparse --branch lx-wasi-library-expansion-offline https://github.com/Unjuno/Lx.git
cd Lx
git checkout --detach 2ca946818c1c72189f2b4efcb9fc0de801f4f358
LX=sites/l1/offline-expansion
C="$LX/scipy-interp/compact-linear-acceptance"
H="$LX/continuous/profile-handoff"
P="$LX/offline-profiles"
git sparse-checkout set "$C" "$H" "$P"

node "$P/verify-profile.mjs" verify-handoff compact-interp-axis1-to-sparse-trapezoid \
  "$H/handoff.bin" "$C/guest-terminal.json" "$H/consumer-terminal.json"
```

成功時は `verified_saved_handoff_identities_only`、入力225バイト、`guest_execution: false` が返ります。保存データと2件の実行記録をSHA-256で照合した結果です。書き換えられたファイルは拒否されます。

**合計を独立に検算する**なら、Python 3.12の標準ライブラリだけで同じ2ファイルを再現できます。

```sh
tmp="$(mktemp -d)"
python3 -I "$H/oracle_handoff.py" "$C" "$tmp"
cmp "$tmp/handoff.bin" "$H/handoff.bin"
cmp "$tmp/expected-consumer.json" "$H/expected-consumer.json"
python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["total_areas"])' \
  "$tmp/expected-consumer.json"  # [44.0, -72.0]
```

**他の固定検体**は `node "$P/verify-profile.mjs" list` で確認できます。実WASIをローカルで再現するには、選んだ検体に対応する生のWASM、Python ZIP、ランナーとshim、固定ソースが別途必要です。[プロファイル手順](https://github.com/Unjuno/Lx/blob/2ca946818c1c72189f2b4efcb9fc0de801f4f358/sites/l1/offline-expansion/offline-profiles/README.md)の `describe` と `verify` で揃えたファイルを照合し、検体ごとの再現手順に進みます。大きな実行資材はこの手順では取得せず、一部の復旧には元のアーカイブが必要です。

[補間の記録](https://github.com/Unjuno/Lx/blob/6ff7b52e59a7d6ce3de91b5225141a2d4356054a/sites/l1/offline-expansion/scipy-interp/compact-linear-acceptance/guest-terminal.json) · [積分の記録](https://github.com/Unjuno/Lx/blob/5476285a6516bc69be31f5031b710b88d07b0781/sites/l1/offline-expansion/continuous/profile-handoff/consumer-terminal.json) · [対応表](https://github.com/Unjuno/Lx/blob/2ca946818c1c72189f2b4efcb9fc0de801f4f358/sites/l1/offline-expansion/continuous/EXACT-RUNTIME-MATRIX.md)

この例はローカルの固定検体です。Sitesへの配備やMCP接続は行わず、任意のPythonや古いライブラリ全体の動作を保証しません。[本人限定のLX v71の検証](https://github.com/Unjuno/Lx/blob/2ca946818c1c72189f2b4efcb9fc0de801f4f358/sites/l1/production-acceptance-v71.md)は別の記録です。
