# Lx / L1 Research Runner

**現行の正本はL1 v68です。** [GitHubからの複製と合格判定](recovery/replica/README.md)を参照。以下の旧版の手順も履歴として保持します。

ChatGPT Sites の本人限定 MCP で動かす短時間の研究用 CPU/Python ランナーです。MCP のジョブ管理、固定入力、依存 ZIP、エラー診断、CPython/WASI を含みます。モデルやデータセット、既存ジョブ・実験ログ、サイトの鍵や権限設定は保存していません。

## L1 v68: 実機で確認した範囲

- **依存ライブラリ。** [ジョブ単位の依存ZIP手順](dispatch/FLEET.md#verified-opt-in-profiles-on-l1-v68)に、cmaes 0.13.1の2変数・128評価と、`lx_bootstrap.percentile_mean` の固定入力での検証を掲載しています。後者は上限付きの平均パーセンタイル区間専用で、`scipy.stats` 全体ではありません。既定ランタイムには追加していません。
- **ジョブ間の小配列。** [L1のレシートから176 BのNPYを復元し、別のL1ジョブへ渡して計算](dispatch/evidence/l1-small-array-chain-20261213.json)しました。標準出力の完全性を確認して手元で変換・登録する経路です。サイトが任意形式のファイルを直接出力する機能や、自動パイプラインではありません。
- **外部MCPの転送。** [1 MiBを512 KiBから再開](dispatch/evidence/l1-one-mib-mcp-pause-resume-20261213.json)。先頭の再送なし、サーバーが検証した全体SHA-256と、境界32 Bの外部読戻しを照合しました。その後、同じ保存データを別の確認回で[全バイト読み戻し](dispatch/evidence/l1-one-mib-mcp-full-read-20261213.json)、独立計算のSHA-256と一致しました。1 MiBでの回線断や別プロセスからの再開は試験していません。

**まだ確認できていないこと。** 1 MiB超を扱う本人認証付きバイナリHTTPの外部転送、8 MiB超の索引付き範囲、GB級入力、長時間の単一ジョブ、PyTorchなどのネイティブ拡張の実行時導入。現在の上限はWASIメモリ96 MiB、650,000,000 fuel、標準出力4,000 Bです。複製は[合格判定](recovery/replica/README.md)に従い、L2〜L10を作るだけでCPU性能が増えるとはみなしません。

## 旧版 v41 の復元（履歴）

リポジトリをクローンし、新しい **本人限定** の Sites プロジェクトを用意します。実行コードそのものはアカウントの認証を実装しないので、公開 Worker として配布せず、Sites 側でアクセスを本人だけに限定してください。R2 の `PROBE_LOG` を新規にバインドします。

```sh
bash recovery/restore-v41.sh YOUR_PRIVATE_SITES_PROJECT_ID
```

v38の復元イメージとv39・v41の同梱差分を順に適用し、稼働版のWorkerとR2用ライブラリアーカイブを追加ダウンロードなしで再構成します。復元後は、[非公開R2への投入手順](recovery/seed-reference/README.md)に従って、復元されたアーカイブを本人限定サイトの保存先へ登録・照合してからデプロイします。元のSiteや元のR2は不要です。元のジョブやデータは含まれません。v39に戻す場合はコミット `876e124` にチェックアウトしてその手順を使ってください。

JavaScript の修正後は `bash scripts/rebuild-from-baseline.sh` で既存の Python バイナリを再利用して Worker を組み立てられます。CPython やネイティブ依存そのものをソースからビルドする手順ではありません。パッケージ版は `fixtures/site-wasi/research-wheel-lock.json` と `BUILD-NOTES.md` を参照。既存のコードとライセンス表示はそのまま保持しています。

- 復元版：v41、CPython 3.15.2、WASI
- 主な操作：`runner_capabilities`、`runner_submit_site_wasi`、`runner_result`
- 主なライブラリ：NumPy、pandas（CエンジンでのCSVとgroupbyを確認）、SciPy（一部、信号処理の窓関数9種を含む）、SymPy、NetworkX、Autograd、opt_einsum、transforms3d
- PyTorch、1〜2 GB の入力、ネイティブ拡張の実行時インストールには未対応

復元イメージの第三者ライセンスは、復元後の `dist/server/wasi/`、バンドル内メタデータと `recovery/` を参照してください。

## L1 v43: Matplotlib Agg

Recover the verified build without any objects from the original site:

```sh
bash recovery/restore-v43.sh YOUR_PRIVATE_SITES_PROJECT_ID NEW_EMPTY_DIRECTORY
```

This requires Git, Python 3.10+, Node 24+ and Zstandard CLI. It verifies and
reconstructs the same worker and three immutable runtime objects
(`recovered/v43/{zip-head,zip-tail,fonts}.bin`) in the new directory from a
fresh clone, then renders and decodes the representative PNG with the recovered
worker inputs. For an actual owner-private Sites deployment, seed those three
objects in the private runtime store before bringing the worker online. No
original R2, account identifiers, credentials, job records, or user datasets
are needed. The local recovery test is not a second hosted deployment.
The original v41 recovery command remains unchanged.

Matplotlib 3.11.2 Agg renders PNGs in guest memory. The v43 MCP result does
not export binary images, and Japanese fonts, desktop GUI and external TeX
are not supplied. See the v43 source overlay and bundled notices for details.

## L1 v45: more room for scientific packages

`bash recovery/restore-v45.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the exact worker. It uses the v43 basis without adding another copy
of any binaries to this repository. Two legacy data files now reside in
private, hash-pinned storage; the legacy Python and NumPy operations and the
WASI runtime retain their existing interfaces. See
[the v45 private storage steps](recovery/v45/PRIVATE-SITES.md).

## L1 v47: scikit-learn LinearRegression

`bash recovery/restore-v47.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the exact v47 Worker and verifies a default dense linear regression
(`fit` and `predict`). This is a limited scikit-learn 1.9.1 build, not the full
package. KMeans, score, sparse fitting and positive constraints are unverified.
For a restored owner-only deployment, use the
[v43 private R2 setup](recovery/v43/PRIVATE-SITES.md), replacing the Python
segments with `recovered/v47/{zip-head,zip-tail}.bin` and their v47 manifest
hashes. The v43 fonts and v45 legacy data objects are unchanged.

## L1 v49: scikit-learn decision tree classification

`bash recovery/restore-v49.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
recovers v49 from v47 with byte-checked deltas. This version also verifies
a small dense `DecisionTreeClassifier.fit/predict` workload. The scikit-learn
distribution is still a subset, not general KMeans, nearest neighbors or
the full tree API. For a private Sites restore follow the same procedures as
v47, using the pinned Python segments under `recovered/v49/`. Existing fonts
and legacy archives remain unchanged and can be reused.

## L1 v52: SciPy cKDTree for nearest-point queries

`bash recovery/restore-v52.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
recovers the exact native WASI binary, Worker, and both pinned Python archive
segments from the verified v49 build. The local smoke test uses mock private
storage and an actual WebAssembly guest; it checks serial nearest-neighbor
queries over a subdivided tree. No hosted storage, personal data, credentials,
or staging endpoints are required or included here.

The guest uses the genuine SciPy 1.18.1 `_ckdtree` extension from the pinned
wasi-python v0.1.7 build sources. The package initializer exposes
`from scipy.spatial import cKDTree`. The verified operation is
`cKDTree(...).query(..., workers=1)`; this is not the full spatial package or a
claim of threading support. Runtime limits and other package scopes are
unchanged.

## L1 v54: SciPy pairwise distances

`bash recovery/restore-v54.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the exact native binary, Worker, and pinned SciPy package data from the
verified v52 distribution. It checks both the cross-set matrix from
`scipy.spatial.distance.cdist` and the condensed within-set distances from
`pdist` using the genuine SciPy 1.18.1 implementation.

The tested scope is dense NumPy data and Euclidean distance. A dense `cdist`
result grows with the product of the two point counts; large arrays and other
metrics are not covered by the smoke test. The runtime limits are unchanged.
The runtime restoration contains no private Site state.

## L1 v56: SciPy k-means

`bash recovery/restore-v56.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the exact native WASI binary, Worker, and pinned SciPy package data
from v54. It tests the genuine SciPy 1.18.1 `scipy.cluster.vq.kmeans2` implementation
with fixed initial centers on four dense points and checks distances with `vq`.
It is not scikit-learn KMeans or the full SciPy clustering package. Random
initialization, larger datasets and other array backends are not covered by the
smoke test. The existing runtime limits are unchanged.

## L1 v57: MCP capability discovery

`bash recovery/restore-v57.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the exact v57 Worker and checks its catalog against the packaged
archive descriptor. SciPy spatial is a subset, not absent; use the explicit
API scope in `runner_capabilities`. Python gzip, Python ZIP and font archive
sizes and hashes are labeled separately. This is a metadata-only release:
v56's runtime binaries and private runtime objects are unchanged. No new
library, job size, or model capability is claimed.

## L1 v58: scikit-learn OneHotEncoder

`bash recovery/restore-v58.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores v58 and runs the representative dense OneHotEncoder canary.
The underlying scikit-learn 1.9.1 module comes from the v57 runtime.
The deployment adds a bounded, hash-checked compressed suffix and reuses
the existing immutable v56 R2 objects, with no upload endpoint or new
executable WASM. For a new private Site seed the recovered v56 Python parts,
the v43 fonts, and the required legacy objects as before, not new v58 parts.
This is not the full preprocessing namespace, Sparse OneHotEncoder has not
been verified, and scikit-learn KMeans remains out of scope.

## L1 v59: held-out classification evaluation

`bash recovery/restore-v59.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the v59 Worker and runs one classification job: dense OneHotEncoder,
DecisionTreeClassifier, and accuracy, confusion matrix and binary F1 from
scikit-learn 1.9.1. The synthetic held-out example reports 3/4 correct,
accuracy 0.75, confusion matrix [[1,0],[1,2]] and binary F1 0.8; these
are smoke-test expectations, not a quality benchmark. The deployment
reuses the same native WASM and pinned R2 objects as v58. No storage
uploads, package-wide compatibility or sparse/large-input claims.

## L1 v61: private PNG job artifact

`bash recovery/restore-v61.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`
restores the v61 Worker. It reuses v59's exact CPython archive and R2 objects.
For a Site-WASI job, pass `inputs: {"artifact":"png"}`, generate one PNG in
memory, and write its bytes with `os.write(int(os.environ["L1_ARTIFACT_FD"]), png)`.
The opt-in sink accepts at most 64 KiB. It does not enable normal file writes.
`runner_result` returns metadata and the authenticated embedded resource, and
`runner_artifact_read` returns the authenticated embedded resource; reads
do not execute the program. A result aged out of the job ledger is not
readable even if its underlying object has not been physically removed.
There is no public artifact URL. The visible tool list does not imply that
every client automatically materializes an embedded resource as a file.

## L1–L10 private fleet

[Private Sites restoration, dispatch, and live acceptance](dispatch/FLEET.md). Use `dispatch/fleet.py` with a verified Site registry and private local ledger. No shared CPU-throughput claim.
