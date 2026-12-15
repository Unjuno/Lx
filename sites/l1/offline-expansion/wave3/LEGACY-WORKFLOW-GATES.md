# LX：旧Linuxの計算別の受入条件と作業順

基準はオフライン枝の `264763f76943dd7d9b805a05a9b2c4278458a63f`。判定対象は[旧 engineering-v1 の固定11検体](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L33)です。これは旧Linux全体の件数・移植率ではありません。公式ライブラリ、計算だけの代替、元の入出力形式まで通ることは別々に判定します。

| 旧計算 | 今使える範囲・証拠 | まだ必要な合格条件 |
| --- | --- | --- |
| Poisson有限要素法 | [v70の公式scikit-fem固定検体](../../examples/wasi_skfem_11_poisson.py)は289自由度のケースのみ | 元の81・289・1089自由度の3段すべて、最後のL²誤差 < .002、誤差比 > 3.3、相対残差 < 1e-9。ビルドごとに測り、最大サイズは未確認 |
| meshioのVTU往復 | [ASCII三角形の限定代替](../vtu/wasi-acceptance.json)は過去のローカル実WASI。座標・接続・対応スカラー値を保持 | 旧fixtureの既定バイナリVTUをそのまま扱うには、実際のヘッダと符号化を固定して別の合格が必要。ASCIIへの事前変換や他形式を混同しない |
| PyAMGの64×64 Poisson | [別作用素のscreened diffusion](../../examples/screened-diffusion/screened_cg_rhs.md)はv70で確認済み。PyAMGや旧Poissonとは別 | 同じDirichlet定義と64×64入力、4096未知数、元と同じ右辺で相対残差 < 1e-9、最大解誤差 < 1e-7。行列なしCG等なら代替、smoothed aggregationなら別途ネイティブ境界 |
| controlの一階ステップ応答 | [二状態・熱系ZOH代替](../../examples/thermal-zoh/offline-probe-evidence.json)はローカル実WASIで合格。公式control起動はfuelで停止 | 元の一次系と0〜5秒の101点で \(1-e^{-t}\) と最大誤差 < 1e-10。前者を満たしても公式control/APIは別。SciPy signal不足を再試行だけで解消しない |
| gmpy2の高精度計算 | 元のネイティブwheelはWASI非互換。現在の証拠に元の演算合格なし | sqrt(2)の二乗残差 < 2^-250、2^200も整数一致。純Python/mpmathなら同じ有理数オラクルで別ラベルにする |
| python-flintの計算・区間 | 元のネイティブwheelはWASI非互換 | 行列式3、分数和1/2、200 bit相当の有理境界で√2の二乗が2を含むこと。独立した有理数の検算を固定。Arb互換としない |
| NetCDF4の圧縮I/O | 元のNETCDF4/HDF5圧縮データの読書きは未検証 | 3×4整数、値0〜11、合計66、zlibフィルタを別読取器で確認。CSVや非圧縮の別形式は代替であって元契約ではない |
| RasterioのGeoTIFF | [公式Affine座標変換](../../examples/wasi_affine_legacy_raster_center.py)はv70で確認済み。GeoTIFF/Rasterioではない | 4×4 int16値、EPSG:4326、原点・解像度からの画素中心(10.25,19.75)と全画素・総和120を再取得して照合 |
| statsmodels OLS | 回帰計算の一般能力と、固定statsmodels検体を分ける。元のAPIは未検証 | x=0…5、y=1+2xで係数[1,2]（絶対誤差 ≤ 1e-12）、R²=1。NumPyなどで通せば範囲を限定した代替 |
| SALibの連続Sobol感度 | [二軸離散表の分散分解](../../examples/sobol-product-table/archived-readonly-evidence.json)はローカル実WASI。連続サンプリング、公式SALibは別 | 512基底、二変数、二次なし・直列（2048評価）の旧条件でS1とSTの[.2,.8]から各±.04。別サンプラーなら代替と明示。scipy.stats.qmc等の不足を個別記録 |
| Daskの分割合計 | [固定toolz CSV処理](../../examples/toolz-streaming/README.md)は別のローカル検体。旧Daskの同期グラフではない | 100,000件・8192件区切り・13区間・合計4,999,950,000。別の分割方式なら重複、欠落、短い末尾を拒否・保持し、1回計算と照合 |

## 次に実行するもの

1. **直近の配布可能な成果は、この計算別索引。** 既に記録があるものでも「ローカル限定」「部分的な本番確認」「未検証」を変えない。未出力・resource failure・準備のみの候補は合格にしない。
2. **最短の新しい計算合格は一次系の101点ステップ応答。** 元fixtureの時間範囲・応答ポイント・精度を固定し、依存なしで全点と終点を独立照合。境界検体とローカル実WASIを1件だけ実行・記録できたら、別パスの限定代替として追加できる。これは候補であり、基準コミットでは未実施。
3. **担当が空いたら、独立した分割集計を割り当てる。** 旧Dask出力と同じ件数・13区間・総和の算出に加え、各区間の境界と読戻しで欠落・重複を拒否する。別担当の最適化、ML、シンボリック計算と重ならない。I/O担当が空く場合は、旧バイナリVTUの実ファイル互換を独立タスクにする。現行ランナーには触らない。
4. **大きい阻害は後続の明示工程。** Poisson 1089自由度のfuel・メモリ、SALib連続QMC依存、GDAL/HDF5のバイナリ契約。過去WASIで通った小さい代替から元APIや現行Siteの合格を推論しない。

合格ごとにソース/入力/依存の固定ハッシュ、実行版・環境、事前に決めたオラクルと許容差、実出力長/ハッシュ・exit・停止・fuel、未確認範囲を残す。アップロード・再実行・配備は行わない。対象コミットのCIとローカル実行は別記録とし、`264763f` にGitHub Actions実行記録なし。旧114種の15/58/41は変更なし。
