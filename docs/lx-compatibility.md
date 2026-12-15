# LX L1：旧Linux版114種との対応表

対象は旧Linuxの4つの固定wheel一覧の和集合です。**パッケージ名の比較であって、旧Linux相当の動作、全API、版、性能、OS互換性を保証する表ではありません。** すべての判定を `lx-compatibility.json` と `lx-compatibility.csv` に記載しています。

| 判定 | 種類 | 証拠と限界 |
|---|---:|---|
| 現行 | 15 | v70の能力一覧に同名で同梱と表示されたもの10（うち部分版2）と、依存ZIPの実機検証に合格した multipledispatch 1.0.0、依存ディレクトリで合格した scikit-fem 11.0.0 と ASE 3.25.0、旧Linuxと同じ公式Patsy 1.0.3とAffine 3.0.1。これら依存束5種は組み込みではありません。 |
| 移植候補 | 58 | 過去のローカルWASIで同一wheelの合格記録1（mdurl、他ライブラリの依存としての確認）、別版の合格記録10、汎用wheelを持つが合格証拠のないもの47。いずれもこの表で本番合格とは数えません。 |
| 再ビルド要 | 41 | 旧固定wheelがプラットフォーム・ABI依存のみ。旧wheelのままではL1で利用できません。WASI向け実装、純Python版への切替、対象操作の代替はそれぞれ別途検証が必要です。 |

同梱表示の10種：matplotlib、mpmath、networkx、numpy、opt-einsum、pandas、pillow、scikit-learn（一部）、scipy（一部）、sympy。同名でも版や提供APIが異なります。例えば SciPy と scikit-learn は部分版で、NumPy は旧2.2.6に対しL1は2.5.4です。

汎用wheelというだけでは移植できません。JAXはjaxlib、NumPyroはJAX、UMAPはNumba等に依存します。過去のローカルWASIで拒否された検体も候補から合格扱いに変更していません。旧ライブラリの結果を別実装で再現できても、元ライブラリの移植とは数えません。

## v70で既存と同じ検体を再実行した証拠

| 対象 | 実機で確認した操作 | 旧Linux114種への計上 |
|---|---|---|
| multipledispatch 1.0.0 | 旧Linuxと同じ公式wheel・固定ZIPで整数と文字列の多重ディスパッチ。標準出力20 B完全一致、94,155,529 fuel。 | 現行の「依存ZIPで実機合格」1種。全機能合格ではありません。 |
| scikit-fem 11.0.0 | 旧Linuxと同じ公式wheelを読み取り専用ディレクトリで使用。旧2D有限要素APIの検体が期待JSON 34 Bと完全一致、461,334,416 fuel。 | 現行の「依存ディレクトリで実機合格」1種。全APIは未認定。 |
| ASE 3.25.0 | 公式ソース71ファイルを含む読み取り専用の限定束で旧bulk+EMT Cu固定検体に合格。E −0.02675507 eV、力0、周期境界を確認。 | 現行の「依存ディレクトリで実機合格」1種。完全ASE/APIは未認定。 |
| Patsy 1.0.3 | 旧Linuxと同じ公式wheelをpackaging 26.4と読み取り専用ZIPで使用。`dmatrix('1+x', …)` の列名と3×2行列、標準出力70 Bが完全一致。342,892,910 fuel。 | 現行1種。packagingは単体API試験がないため別に計上せず、Patsy全APIの保証でもありません。 |
| Affine 3.0.1 | 旧Linuxと同じ公式Affineとattrsの固定ZIPで、画素中心と逆変換を確認。標準出力101 B完全一致、171,761,138 fuel。 | Affineのみ現行に計上。Rasterioやattrsの全APIを検証したわけではありません。 |
| Munkres 1.1.4 | 過去のL1ローカルと同じ固定ZIPで最小割当費用9。標準出力11 B完全一致、81,341,733 fuel。 | 旧Linux114種には含まれません。追加の実機操作証拠です。 |

上の6件とも本人限定L1 v70、ビルド `7ee6bae93b78e5ec4d94c942667564f0a4999235dc835d7adcc55ca6de77be84`。実行結果と元の受付票を読み取りだけで再照合し、同じ要求、ジョブ、試行、指紋、正常停止を確認しました。ローカル合格62種は別の旧ビルドの証拠で、この実機検体を根拠に一括昇格しません。[実機検体と再現手順](https://github.com/Unjuno/Lx/blob/3744ee2e928ad9366bdabb289a62190869edcc01/sites/l1/examples/README.md)。

## 根拠

- 旧固定一覧：[wheel-lock.json](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/wheel-lock.json)、[science-extra-lock.json](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/science-extra-lock.json)、[engineering-lock.json](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/engineering-lock.json)、[analysis-lock.json](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/analysis-lock.json)。名前を小文字にして `-`・`_`・`.` の連続を統一し、114種を重複除外。インストール済み数ではありません。
- [旧L1操作カタログ](https://github.com/Unjuno/Lx/blob/8d11ceb4b185d2c7d15546c32a34d74b8d568ec7/recovery/library-compat/LIBRARY-CATALOG.md)。各候補のローカル検証版・操作・適合条件はJSONに記載。
- PR #1 の `8d11ceb4`：[push CI](https://github.com/Unjuno/Lx/actions/runs/49504948275)・[PR CI](https://github.com/Unjuno/Lx/actions/runs/49504957814) 成功。CIは本番ジョブの代わりではありません。
