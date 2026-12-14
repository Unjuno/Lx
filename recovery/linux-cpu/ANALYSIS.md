# Linux CPU analysis-v1 — 機械学習の説明・探索的解析

CPU研究版の追加構成。SHAP 0.47.2、UMAP 0.5.7、HDBSCAN 0.8.40、Numba 0.61.2を
含む固定20パッケージ。従来3種類のLinux CPU構成とは別のインストール・build・DBを
使う。既存共有13パッケージのwheel/版は変更しない。新規7 distributionを加え、
Linux側の別構成全体では重複除外114 distribution（全APIの認定数ではない）。GPU不要。

## 導入と実行

既存の[Linux CPU実行契約](README.md)と同じ。信頼する操作者がレビュー済みの
ローカル科学計算コードだけを対象とする。任意の未レビューコードに対する安全性、
総プロセス資源上限、公開サービスへの適合は認定していない。

```sh
python3 dispatch/linux_cpu_analysis.py fetch --wheel-dir ./analysis-wheels --bootstrap-dir ./bootstrap
python3 dispatch/linux_cpu_analysis.py --home ./analysis-runtime prepare --wheel-dir ./analysis-wheels --bootstrap-dir ./bootstrap
python3 dispatch/linux_cpu_analysis.py --home ./analysis-runtime verify
python3 dispatch/linux_cpu_analysis.py --home ./analysis-runtime init ./analysis-runtime/jobs.db
```

`analysis-lock.json` の全wheelをサイズ・SHA-256照合し、固定pipでオフライン導入する。
既存ファイル・インストールは上書きしない。既存CPU共通入口にも明示ターゲットとして
登録できる。registryのprofileは `linux-cpu-v1`、variantは `analysis-v1`。
origin/buildは上記initの実際の値を使う。既存coordinatorの登録先を変更せず、新しい
登録一覧には新しい専用coordinatorを用意する。旧DBの実行中・受付不明の要求を
別coordinatorに移して再送してはならない。共通実行方法は[CPU-RELEASE.md](../CPU-RELEASE.md)。
Linuxのコードレビューと明示したdigestは引き続き必須。自動選択・fallbackなし。

UMAP/Numbaを使うレビュー済みソースでは、import前に以下を設定する。

```python
import os
os.environ['NUMBA_CACHE_DIR'] = '/tmp/numba-cache'
os.environ['NUMBA_NUM_THREADS'] = '1'
```

既存のfresh tmpfs内のキャッシュであり、永続JITキャッシュやホストへの書込みを追加しない。
初回コンパイルも90秒wall/60秒CPU softの制限に含まれる。大きなデータやパラメータでは
時間・メモリ不足になり得る。実測は以下の固定小規模合成データだけを対象とする。

## 実測

Linux x86_64、CPython 3.12.3、AMD EPYC 9254、可視4論理CPU、1ジョブ逐次、
BLAS/OMP/Numba等1スレッド設定、GPUなし、クロックと他負荷は不明。各1試行。

| 検証 | 期待値・合否条件 | 実測 |
|---|---|---|
| SHAP TreeExplainer | RandomForestRegressor 128行3特徴、16行の説明値。予測との最大加法整合誤差 <1e-8、主要特徴0 | 誤差6.217248937900877e-15、主要特徴0、3.879秒 |
| HDBSCAN | 固定seedの96点3群、調整ランド指数(ARI)>0.95 | 3群、ARI 1.0、ノイズ0、2.975秒 |
| UMAP+HDBSCAN | 96行6次元→2次元、trustworthiness>0.90、ARI>0.95 | trustworthiness 0.9500710227272727、3群、ARI 1.0、23.149秒（初回JIT込み） |

SHAPはモデル説明値と予測の整合検証であり因果性や説明手法全般の妥当性を証明しない。
ARIは既知の合成ラベルとの一致度。trustworthinessは局所近傍保持の指標。
任意の実データでの精度・汎化・性能保証ではない。HDBSCANのSyntaxWarningおよび
scikit-learnのforce_all_finite非推奨警告は記録に保持した。

20 wheelは133,191,188 B、導入後436,012,294 B、7,304ファイル。
固定build `cfbe46f3e70adeb3ec887d3cc9799aaf62e08e2d34b1eeaeaef00542e3c9bd06`。
`verification-analysis*.json*` に導入、全実測、停止結果、成果物hashを保存。

```sh
python3 recovery/linux-cpu/verify_analysis.py --home ./analysis-runtime --state-dir ./analysis-acceptance
(cd dispatch && python3 -m unittest -v test_linux_cpu_analysis)
```

## 共通入口の再受入

5環境、実行8件（成功7、期待停止失敗1）。SHAPとUMAP+HDBSCANも明示した共通要求で実行。
旧4受入DBのSHA-256は一致し、再取得・同一要求の追加実行0。旧CPU/WASI build変更なし。
現行の単体・回帰230件（dispatch 228、旧overlay 2）、新解析単体5件含む。
標準ライブラリ契約135件は部分集合。
`../verification-cpu-release-analysis.jsonl` が最新の5環境受入記録。
本番L1-L10とmainは変更しない。旧4環境の完成記録は前コミット8f5a6c3に保持。
