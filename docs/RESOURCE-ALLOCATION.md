# L1: 既存Sites内のCPU実験基盤

現在の目的は、**既存のL1サイト内のCPUで、MCPから研究用Pythonを動かし、結果を回収できるようにすること**です。別の実行先の調達や、複数資源への振り分けはL1の完成条件ではありません。MCPはL1を使う窓口であって、別の計算機を選ぶためのものではありません。既存の [バッチクライアント](../dispatch/README.md) は任意であり、L1の利用に必須ではありません。

- MCPでPythonを投入し、ジョブIDで状態・結果を取得します。投入時のコード、入力、環境の版は実行記録で確認します。
- 受付応答が失われた場合、元の要求IDの受付記録を照会します。再投入による復旧はしません。
- 実行予算・対応ライブラリ・データ容量は、L1の `runner_capabilities` と実機検証で区別します。未検証の規模や機能まで動作するとは見なしません。

## L1の保存と再構成

[OpenAIのSites仕様](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites) 上、削除済みサイトは復元できません。現行の正本は L1 v68 です。[正本の復元・照合手順](../recovery/replica/README.md) を参照してください。[v64の復元スクリプト](../recovery/restore-v64.sh) は旧版の再構成用です。復元手順の対象はコードとビルドであり、過去の受付票・結果・入力データは別に保存してください。新規の本人限定サイトへの公開と [MCPの再接続](https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites) は別です。既存のサイトは消していません。

互換構成には、非公開バケットへのv56のPython分割2点、v43のフォント1点、v45のlegacyアーカイブ2点の配置と、サイズ・SHA-256の照合も必要です。[v43の保管手順](../recovery/v43/PRIVATE-SITES.md)・[v45の追加オブジェクト](../recovery/v45/PRIVATE-SITES.md)参照。
