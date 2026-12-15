# LXのライブラリと用途

スナップショット: **Sites v70 / CPython 3.15.2 (WASI)**、実行ビルド `7ee6bae9`。所有者限定の本番MCPが返した `runner_capabilities` に基づきます。「同梱」はすべての関数を本番で検証したという意味ではありません。作業前に、接続先の能力一覧と使うAPIを確認してください。

| 用途 | v70の同梱状況と範囲 |
| --- | --- |
| 数値計算、行列、検算 | **NumPy 2.5.4**。小さい内積を本番で確認。別の制限付き数値プロファイルは2.4.6で、汎用Pythonではありません。 |
| 数式、任意精度、単位と誤差 | **SymPy 1.14.0**、**mpmath 1.3.0**、**Pint 0.25.2**、**uncertainties 3.2.3**。Pintのディスクキャッシュ不可。 |
| 表データ、図、画像 | **pandas 3.1.0**：CSV・groupby、オプションI/Oエンジンやメモリマップなし。**matplotlib 3.11.2**：Agg、GUI・TeX・日本語フォントなし。**Pillow 13.0.0**：PNG/JPEG。**svgwrite 1.4.3**、**tabulate 0.10.0**。 |
| 数値積分、線形代数、根探索、最適化 | **SciPy 1.18.1の一部のみ**：`linalg`、`sparse`、`special`、`integrate`、`optimize`、一部の窓関数、`cKDTree`（1ワーカー）、一部距離計算、`cluster.vq`。例：`solve`、`spsolve`、`quad`、`solve_ivp`、`brentq`、`fminbound`。`minimize`、`linprog`、`stats`、`fft`は非同梱。 |
| 回帰、小さな分類、自動微分 | **scikit-learn 1.9.1の一部のみ**：密行列の `LinearRegression`、`DecisionTreeClassifier`、`OneHotEncoder`、`accuracy_score`、`confusion_matrix`、二値の `f1_score`。**Autograd 1.9.1** はNumPy向け。SciPy連携は未確認。 |
| グラフ、テンソル操作、補助 | **NetworkX 3.7**（コアのみ）、**einops 0.8.2**・**opt_einsum 3.4.0**（NumPy）、**transforms3d 0.4.2**、**portion 2.6.3**、**sortedcontainers 2.4.0**、**array_api_compat 1.16.0**（オプションのバックエンドなし）。 |

## 固定の追加ライブラリ：同梱とは別

現行v71の `runner_capabilities` に読み取り専用の `optional_verified_dependencies` が加わりました。[切り替えの検証記録](../sites/l1/production-acceptance-v71.md)。一覧はv70で試した固定検体の記録で、現在のSiteに依存が登録済みであることを自動判定しません。

所有者限定LX v70で、読み取り専用の依存データを明示して下の公式版を実行しました。ライブラリ全体の互換性を保証するものではありません。**この表を見ただけではインポートできません。** 接続先に同じ依存データが登録され、利用できることを確認してから、[各検体の再現手順](../sites/l1/examples/README.md)で指定された識別子を渡してください。別のSiteに自動で引き継がれるものではありません。

| ライブラリ | 実機で通った操作 | 依存の渡し方 |
| --- | --- | --- |
| Patsy 1.0.3 ＋ packaging 26.4 | 数式 `1+x` から列名つき3×2設計行列を生成 | ハッシュで固定した読取専用ZIP 2本 |
| multipledispatch 1.0.0 | 整数と文字列で実装を切り替える多重ディスパッチ | 固定ZIP |
| scikit-fem 11.0.0 | 2次元有限要素法。固定入力で289自由度の解を照合 | 読取専用の依存ディレクトリ |
| ASE 3.25.0 | Cuの固定結晶セルのEMTエネルギー・力・周期境界 | 該当操作の公式Pythonソースだけを含む読取専用ディレクトリ |

| Affine 3.0.1 ＋ attrs 26.1.0 | ラスタの固定座標変換と逆変換。Rasterio・GeoTIFFは対象外 | 固定ZIP |

[旧Linux版との対応表](lx-compatibility.md)では、同梱・固定実機試験・移植候補・代替を区別しています。Optuna本体の代替として試した有限グリッド探索など、**同じ計算結果が出ても公式ライブラリを使っていない例**は、ライブラリの対応として数えません。

**対象外・未確認:** GPU、PyTorch、任意のネイティブライブラリ、実行時のpip、外部ネットワーク。JAX、SHAP、UMAP、HDBSCANの公式パッケージや大きなモデルは本番で未認定です。一方で、固定Random ForestのShapley説明と、限定したUMAP・HDBSCANの計算は別実装でv70の実機結果を確認しました。[検体と適用範囲](../sites/l1/examples/README.md)。

[本番で何を実測したか](../sites/l1/production-acceptance-v70.md) · [エージェント向け運用手順](../AGENTS.md)
