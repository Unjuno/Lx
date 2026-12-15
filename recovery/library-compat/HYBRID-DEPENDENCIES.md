# L1 混合依存プランと独立ネイティブ計算の補完

対象: `library-compat-wheel-bundles`。前版7e3633907c899d6edb057ef959b80d3c90100d3b。
既存L1 Worker、WASM、Python ZIP、稼働Site、main、保存データは変更しない。

## 混合依存プランナー

既存の `prepare_directory.py` は1束、`resolve_wheels.py` は最大3 ZIPを扱う。
新しい `dispatch/prepare_hybrid.py` は一つの閉じた固定wheel集合を解決して、
既存L1候補の以下のどちらかへ分配する。

- 最大3 ZIP（1 ZIP 256 KiB、128ファイル、展開後2 MiB）。
- 最大2 ZIP + 1ディレクトリ（コンテナ2 MiB、256ファイル、1024ノード）。

個別ファイル1 MiB制限、同一distributionを分割しない方針、純Python制約、
SHA-256・Python版・WASI環境マーカーの検証は維持する。ZIPに許可されない
拡張子を持つ束やZIP容量を超える束はディレクトリへ。通常ファイルを要求する
ライブラリは `--directory DISTRIBUTION` で明示する。自動判定は形式・容量の
判定であって、パッケージの全APIやファイルI/O要件を推測して保証しない。
まずZIPのみを試し、必要なら混合方式を使う。有界探索は20,000状態で打ち切り、
収まらない場合や探索打切りは失敗とする。最適配置の保証ではない。
`plan.json` の `inputs` は既存のL1候補オプション形で、各ファイルにdataset_id
(SHA-256)を与える。登録先のSiteでの実ファイル存在・互換性・認証は別途確認する。
旧プランナーの挙動は変えない。インストール・転送・実行はしない。

```sh
python3 dispatch/prepare_hybrid.py \
  --require periodictable==2.0.2 \
  --directory periodictable \
  --wheel REVIEWED_SHA256 PERIODICTABLE_WHEEL \
  --wheel REVIEWED_SHA256 PYPARSING_WHEEL \
  --base verified-base.json --output ./mixed
```

`verified-base.json` は利用先の確認済み同梱版を明示する。たとえばこの検証の
NumPyは2.5.4。上記のwheelの位置・ハッシュは実際の確認済み値に置換する。

## 実測 (ローカル、復元L1最終候補)

`hybrid-wheel-lock.json` の7公式wheelを同時にロードして計算した。
同じ入力は単一ディレクトリでは `directory container capacity` で拒否されたが、
混合方式では下記の3束に配置でき、入力順を逆転しても同じplanと全バイトになった。

| 形式 | 配置したdistribution | ファイル数 | コンテナbytes | 展開bytes |
|---|---|---:|---:|---:|
| ZIP | numpy-financial, pycparser, pyparsing | 47 | 241254 | 1098455 |
| ZIP | anytree, geographiclib, sqlparse | 78 | 125531 | 433792 |
| directory | periodictable | 117 | 2033360 | 2027402 |
| 合計 | 7 | 242 | 2400145 | 3559649 |

実WASI試験でCuのX線散乱、WGS84距離、金融NPV、構文解析、木構造の
各期待結果を検証した。2 ZIPおよびdirectoryからimportしたことを確認した。
331419150 L1 fuel（1試行）。既存の5件の契約試験も合格（不正入力の期待拒否を含む）。
3件の不正依存宣言はゲスト起動前に拒否。検証データは合成、R2はローカルmock。

- L1 build `a9b87adf13bd40c6cfded8b5fdfd5b3a53d0f691b58d48713952fc47b1f99ffa`
- guest CPython 3.15.2/WASI, 96 MiB, 650M fuel, 1 slot; Node v24.21.0
- Linux x86_64, AMD EPYC 9254, 4 visible logical CPUs, clock/contended load unknown
- `verification-hybrid-preparation.json`, `verification-hybrid.jsonl`

```sh
python3 recovery/library-compat/prepare_hybrid_canary.py --wheel-dir ./wheels --output ./hybrid-canary --download
node --expose-gc recovery/library-compat/verify_directory.mjs ./restored-outputs ./hybrid-canary/directory-cases.json
(cd dispatch && python3 -m unittest -v test_prepare_hybrid)
```

復元方法はNAMED-OUTPUTS-NATIVE.md。wheel変換は固定packaging 25.0を要する。

## SciPy API不足を独立したnative-local-v1で補完

旧L1での失敗記録は変更しない。同じ公式wheelを検証済みローカルnative-v1へ
readonly directory依存として供給し、次の操作を実行した。

| distribution | L1候補での既知の失敗 | native-local-v1の検証 | Wasmtime instruction fuel |
|---|---|---|---:|
| pyDOE3 1.0.4 | scipy.stats不足 | 全因子計画、8×3 Latin hypercube、正規CDF PASS | 9256864609 |
| numdifftools 0.9.41 | scipy.ndimage不足 | 二次関数の微分、Gaussian filter PASS | 4273947161 |

native build `aa2316dfebd07df18f8ce7357df8ef8a8899fd2140545b04d7b65da00a0d7bef`、
CPython 3.15.2、wasi-python 0.1.7、Wasmtime 51.0.0、512 MiB、30B instruction fuel、
30秒ゲスト期限。ホストCPython3.12.3、同上CPU、各1試行。L1 fuelとは別の尺度。
`verification-native-api-gaps.jsonl` に停止済み結果・manifest・wheelハッシュを記録。
同一IDの再呼出しは同一結果だった。native側のライブラリ全機能やHosted対応は未認定。

`dispatch/NATIVE.md` の固定runtimeと、既存extra/extended-wheel-lock.jsonの
該当2 wheelを同一wheel-dirに用意して実行する。新規テストDBのみ作成する。

```sh
PYTHONPATH=./state/runtime:PATH_TO_PINNED_PACKAGING_WHEEL python3 recovery/library-compat/verify_native_api_gaps.py --wheel-dir ./wheels --state-dir ./api-gap-test
```

## 判定

単体・回帰136件（dispatch）、既存overlay2件、混合実行1件+契約5件、
独立native実行2件を確認した。既存62追加distributionのL1カタログの数は
増やしていない（混合の7件は既に個別検証済み、native側の2件は別プロファイル）。
最大3枠・単一パッケージ容量制限は残る。native側もL1へ自動転送しない。
本番配備、全Site性能非劣化・本番受入、ネイティブL1 ABIは未認定。
