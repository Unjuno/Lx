## LXをオフラインで試す

### 一括照合

このスクリプトを含むブランチの全ファイルをチェックアウトした場合は、`sh sites/l1/offline-expansion/continuous/verify-public-results.sh` で、補間・XLSX・NetCDF4・GeoTIFFの保存結果をまとめて照合できます。Node.js、Python 3標準ライブラリ、POSIX系シェルの基本コマンドが必要です。ゲストは起動しません。

まず、**補間結果を別のLXプロファイルに渡した記録**を確かめます。SciPyで2系列を補間した225バイトを保存し、別のローカルWASIゲストが疎行列で積分しました。記録された合計は **[44, −72]** です。

必要なのは Git（sparse checkout対応）、Node.js 24、POSIXシェルです。初回取得後はネット接続、Sitesアカウント、大きなWASM/Python実行ファイルは不要です。

```sh
git clone -c core.autocrlf=false --filter=blob:none --sparse --branch lx-wasi-library-expansion-offline https://github.com/Unjuno/Lx.git
cd Lx
git checkout --detach 119bd399b07d8017bec8db77679e3d28c2aae2fa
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

### 保存済みのXLSXとNetCDF4を検算する

上の固定コミットから、2種類の科学データをPython 3.12の標準ライブラリだけで確認できます。以下では書き手も読み手も再実行しません。 必要なファイルを含む `git archive` の展開先なら、`git sparse-checkout add` は不要です。

```sh
LX=sites/l1/offline-expansion
N="$LX/netcdf4/writer-reader-handoff"
D="sites/l1/examples/legacy-netcdf"
git sparse-checkout add "$LX/xlsx" "$N" "$D"
python3 -I -B "$LX/xlsx/analysis-handoff/verify_saved_handoff.py"

python3 -I -B - "$D/legacy-array.nc" "$N/reader-terminal.json" <<'PY'
from hashlib import sha256
import json, struct, sys, zlib
from pathlib import Path

raw, receipt = (Path(p).read_bytes() for p in sys.argv[1:])
file_sha = "6a85047495da2aff70902b4b8e9ea93ee073a5ff6dbdc331f61117406b50f424"
assert (len(raw), sha256(raw).hexdigest()) == (8819, file_sha)
assert raw.startswith(b"\x89HDF\r\n\x1a\n\x02")
assert sha256(receipt).hexdigest() == "a632ec6ace4e8c9da18194a2c59ce0ce175687eba7111c131b209ee7e2fd5437"
saved = json.loads(receipt)
m = saved["compression_metadata"]
assert saved["verified"] and saved["transfer"]["file_sha256"] == file_sha
assert (m["dims"], m["shape"], m["dtype"], m["level"], m["shuffle"]) == (["x", "y"], [3, 4], "int32", 4, True)
assert m["chunk"] == {"compressed_bytes": 23, "expanded_bytes": 48, "filter_mask": 0}
chunk = raw[8760:8783]
assert sha256(chunk).hexdigest() == m["compressed_chunk_sha256"]
decoder = zlib.decompressobj()
lanes = decoder.decompress(chunk, 49)
assert len(lanes) == 48 and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
values = struct.unpack("<12i", bytes(b for i in range(12) for b in lanes[i::12]))
assert values == tuple(range(12)) and [list(values[i:i+4]) for i in (0, 4, 8)] == m["data"]
assert sum(values) == m["sum"] == 66
print(f"NetCDF4: {m['shape']} {m['dtype']}; values={values}; sum={sum(values)}")
PY
```

[XLSX](../xlsx/analysis-handoff/README.md)は3,080バイトの固定ブックから文字列4・整数8セルを読み直し、傾き2・切片0・残差平方和0を独立に検算します。[NetCDF4](../netcdf4/writer-reader-handoff/README.md)は固定ファイル内の23バイトの実チャンクを展開し、シャッフルを戻して値0〜11と合計66を再計算します。次元名と圧縮レベルは保存済み読取記録との照合です。任意のXLSXやNetCDF4に使える汎用リーダーではありません。

### GeoTIFFの領域を疎行列で解析した結果を検算する

上の固定コミットから、保存済みの4×4領域（EPSG:26711）について、Python標準ライブラリだけで検算できます。GeoTIFFの読み手も解析ゲストも起動しません。

```sh
G=sites/l1/offline-expansion/continuous/geotiff-sparse-handoff
git sparse-checkout add "$G"  # 必要なファイルを含む git archive では不要
tmp="$(mktemp)"
python3 -I -B "$G/oracle_native_xyz.py" "$G/native_roi.xyz" > "$tmp" &&
  cmp "$tmp" "$G/expected-result.json" &&
  python3 -I -c 'import hashlib,json,sys; from pathlib import Path; b=Path(sys.argv[1]).read_bytes(); r=Path(sys.argv[2]).read_bytes(); assert hashlib.sha256(r).hexdigest()=="4ae52bd29d7aa92ef021ee69ffad9274597bc16aa903c0d3185e2ed8f237e88a"; assert json.loads(r)["stdout"].encode()==b' "$tmp" "$G/downstream-one/terminal.json"
```

東・北の傾きはそれぞれ **13/480、17/800**（画素値/m）、60 mのセミバリアンスは **4453/12、5255/24** です。[実行記録と範囲](geotiff-sparse-handoff/README.md)。

解析だけを実WASIで再実行するには、保存済みの読取出力606 B、固定解析ソースに加え、アーカイブのSciPy WASM（`bb878c60…`）、Python ZIP（`1f9ebd36…`）、読み取り専用データ領域を提供するランナーとshimが別途必要です。GeoTIFFの再読取や本番接続は不要です。

**他の固定検体**は `node "$P/verify-profile.mjs" list` で確認できます。実WASIをローカルで再現するには、選んだ検体に対応する生のWASM、Python ZIP、ランナーとshim、固定ソースが別途必要です。[プロファイル手順](https://github.com/Unjuno/Lx/blob/2ca946818c1c72189f2b4efcb9fc0de801f4f358/sites/l1/offline-expansion/offline-profiles/README.md)の `describe` と `verify` で揃えたファイルを照合し、検体ごとの再現手順に進みます。大きな実行資材はこの手順では取得せず、一部の復旧には元のアーカイブが必要です。

[補間の記録](https://github.com/Unjuno/Lx/blob/6ff7b52e59a7d6ce3de91b5225141a2d4356054a/sites/l1/offline-expansion/scipy-interp/compact-linear-acceptance/guest-terminal.json) · [積分の記録](https://github.com/Unjuno/Lx/blob/5476285a6516bc69be31f5031b710b88d07b0781/sites/l1/offline-expansion/continuous/profile-handoff/consumer-terminal.json) · [対応表](https://github.com/Unjuno/Lx/blob/2ca946818c1c72189f2b4efcb9fc0de801f4f358/sites/l1/offline-expansion/continuous/EXACT-RUNTIME-MATRIX.md)

この例はローカルの固定検体です。Sitesへの配備やMCP接続は行わず、任意のPythonや古いライブラリ全体の動作を保証しません。[本人限定のLX v71の検証](https://github.com/Unjuno/Lx/blob/2ca946818c1c72189f2b4efcb9fc0de801f4f358/sites/l1/production-acceptance-v71.md)は別の記録です。

GeoTIFFの後段解析に渡す606バイトは、[固定コミットの読取記録](https://github.com/Unjuno/Lx/blob/119bd399b07d8017bec8db77679e3d28c2aae2fa/sites/l1/offline-expansion/continuous/geotiff-fixed/guest-terminal.json)の `stdout` です。末尾改行を含めてUTF-8のまま抽出し、SHA-256 `fbf1a99c40c5f0c207a295bebab1c8c6b78588174e7dc1e3599ae1b242c9ef01` を照合してください。
