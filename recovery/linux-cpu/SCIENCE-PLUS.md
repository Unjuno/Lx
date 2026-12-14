# Linux CPU science-plus（追加科学計算環境）

既存 `linux-cpu-v1` の実行契約を維持し、別の固定wheel集合・インストール・build・DBを
利用する。従来51パッケージのピン、実行アダプター、環境、既存ジョブは変更しない。
新しい構成は85パッケージ（34個追加、うち直接指定9個）。全体2,439,470,285 B、29,863ファイル。
新旧は相互に暗黙切り替えしない。独立したローカルの、操作者がレビューした科学計算コード専用。

## 1. 固定環境の導入

前提は [既存Linux CPU契約](README.md) と同じ、Linux x86_64、CPython 3.12、
利用可能なbubblewrap名前空間分離とprlimit。まず固定wheelを確認した信頼できる操作者が導入する。
既存 `wheel-lock.json` / `pip-lock.json` と追加 `science-extra-lock.json` の全wheelを
サイズ・SHA-256で検証し、別ディレクトリにオフラインインストールする。
版・wheel名の衝突を拒否する。既存インストールの上書きはしない。

```sh
python3 dispatch/linux_cpu_science.py fetch --wheel-dir ./science-wheels --bootstrap-dir ./bootstrap
python3 dispatch/linux_cpu_science.py --home ./science-runtime prepare --wheel-dir ./science-wheels --bootstrap-dir ./bootstrap
python3 dispatch/linux_cpu_science.py --home ./science-runtime verify
python3 dispatch/linux_cpu_science.py --home ./science-runtime init ./science-runtime/jobs.db > ./science-runtime/identity.json
```

`fetch` は明示的な固定wheel取得だけを行い、既存ファイルの上書き・任意依存解決はしない。
`prepare` は既存のハッシュ固定pipとオフラインインストール手順を再利用する。
全インストール済みファイルとdistribution版を検証し、元のbuildと区別する。
既存Linux CPU版の `linux_cpu.py result/export` で新旧DBの保存結果を読める。
新規実行には、必ず該当する構成のアダプターとbuildを使う。

## 2. 共通計算要求との接続

`linux_cpu_portable.py` は既存の `lx.portable_job/v1` を、操作者が明示的に選んだ
Linux CPU版の1ターゲットに変換する。既存 `portable_plan.py` の自動選択範囲を広げる
ものではない。未レビューコードは対象外。申告された必要操作のAPI互換性を自動推論・保証しない。
計算コード・操作要件・入力ハッシュ・出力・ターゲット全体の正規化JSONのSHA-256を
レビュー識別子として提示し、実行時に一致を必須とする。レビュー識別子は人間のレビューを
暗号学的に証明するものではない。実際に内容を確認する責任は操作者にある。
同じrequest IDのソース・メタデータ変更は既存ジョブのidempotency conflictとなる。

要求は既存portable形式で、`allowed_targets` は1個のみ。WASIの線形メモリ・scratch要件は
Linuxの仮想アドレス空間・固定scratchと等価ではないため、両フィールドとも0のみ受け入れる。
入力は同形式の256 KiB以下の名前付き全ファイル（Linux直接APIの16 MiBとは区別）。
ターゲットは `identity.json` のorigin/buildと、明示したprofile/variantを指定する。

```json
{"id":"science-plus","profile":"linux-cpu-v1","variant":"science-plus","scope":"reviewed_local_linux","origin":"local-linux:ACTUAL_ID","runtime_build":"ACTUAL_BUILD"}
```

base構成も `variant: base` で明示選択できる。入力bindingは名前とローカルファイルパスだけを
指定したJSON配列（入力なしなら `[]`）。要求に記載した全長とハッシュを再照合し、
指定した内容だけを一時領域に複製して既存ランナーの読み取り専用入力にする。

```sh
python3 dispatch/linux_cpu_portable.py request.json target.json plan
python3 dispatch/linux_cpu_portable.py request.json target.json run --home ./science-runtime --db ./science-runtime/jobs.db --bindings bindings.json --reviewed-request-sha256 REVIEWED_DIGEST
python3 dispatch/linux_cpu.py --db ./science-runtime/jobs.db result JOB_ID
python3 dispatch/linux_cpu.py --db ./science-runtime/jobs.db export JOB_ID answer answer.json
```

`run` は操作者が確認したレビューdigestを指定する明示的な起動であり、自動実行・
別環境へのfallback・ネットワーク転送はしない。既存CPUランナーと同じ権限、90秒wall期限、
4 GiBプロセス別仮想アドレス空間、60秒ソフトCPU時間、64 MiB tmpfs、出力各256 KiB、
永続ジョブ枠512件。総RSSや全子プロセスを合わせた資源制限・敵対コード隔離の認定はない。

## 3. 実測・既知の問題

- 追加9直接指定：PyMC 5.23.0、ArviZ 0.21.0、NumPyro 0.18.0、QuTiP 5.2.0、
  ASE 3.25.0、PySCF 2.8.0、Shapely 2.1.1、pyproj 3.7.1、Zarr 3.0.8。
- 初回のMatplotlib 3.11.2ではArviZの `matplotlib.style.core` 参照が失敗した。
  3.10.3に変更して新規環境を構成し、成功。旧版の失敗記録を
  `verification-science-compatibility.json` に残す。Zarr系のcrc32c非推奨警告も残る。
- PyMCは `PYTENSOR_FLAGS=cxx=,mode=FAST_COMPILE`、1チェーン、20 tune/20 drawsの
  小規模Metropolis、有限の出力とlogpを検証。収束や十分なESSは未認定。
- NumPyroはCPU、JAX 0.5.3、固定seedの10ステップSVIで有限lossを確認。
- QuTiPの2準位時間発展、ASEのCu結晶とEMT、PySCF RHF水素分子（STO-3G、0.74 Å）、
  Shapelyの面積、pyprojのEPSG:4326→3857、Zarrの分割配列保存・読戻しを確認。
- 既存PyTorch CPU/JAX/CVXPY/OSQP/PyArrow/DuckDBを新環境で組み合わせて再検証。
- 共通要求の入力JSON→ASE原子配置→PySCF RHF→JSON出力を検証。
  エネルギー -1.11675931 Hartree。絶対誤差1e-6 Hartree未満。
- Linux x86_64、CPython 3.12.3、glibc 2.39、AMD EPYC 9254、可視4論理CPU。
  各1試行、冷たいPythonプロセス、逐次1枠、CPUクロック・他負荷不明。
  最終9ケース9件合格、再取得・同一要求の追加ジョブ0。
- 旧Linux CPU build `288271775a95193fd399ac203d6635f90a989f6846cf09bf3c9844e1b38e8af0`
  と保存済みJAX結果、17件のジョブ数を再照合した。新規実行はしていない。
- 全dispatch190件、旧overlay2件合格（新規8件を含む）。標準ライブラリ契約97件は部分集合。

新build `6bc000a9a111ee267518ebb90f2ecaa1da19998fd6f7313ed8a271e6d8e7bc5e`。
`verification-science-installation.json` / `verification-science-plus.jsonl` に実測を保存。

```sh
python3 recovery/linux-cpu/verify_science_plus.py --home ./science-runtime --state-dir ./new-science-acceptance
(cd dispatch && python3 -m unittest -v test_linux_cpu_science test_linux_cpu)
```

固定版・具体的な小規模計算の検証であり、全API・性能・収束・セキュリティ認定ではない。
GPU、未レビューコード、独立した強固な総資源制限、汎用portable自動選択、実Site配備は対象外。
本番L1-L10、main、既存WASI、元のLinux CPUコードとDBは変更しない。

## 工学特化の別構成

[ENGINEERING.md](ENGINEERING.md) の45パッケージ構成を追加した。既存85個のピンと
インストールは変更しない。共通要求のレビュー済みターゲットに `engineering-v1` を
明示できるが、既存の自動選択・隔離契約は変更しない。
