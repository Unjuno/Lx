# 計算資源の振り分け：初期方針

目的は新しいランタイムを開発することではなく、手持ちの計算資源に処理を振り分け、追加費用と保守を抑えること。初期版は既存インターフェースを使う。中央の実行サーバーや課金されるワーカーを増やさない。

## 最初の構成

- ジョブに runtime（Python/必要ライブラリ/GPU）、入力サイズ、出力形式、時間枠、追加予算を付ける。各実行先は別途、対応機能とその根拠を宣言する。アカウント情報や認証情報はこの公開リポジトリに記録しない。
- まず必要条件と既存の利用権を満たす実行先だけ選ぶ。既定は追加費用ゼロ。費用不明、未接続、未検証、明示承認が必要な実行先は自動選択しない。適合先なし、または空きがなければ保留。サイト数や登録数を独立した資源数とみなさない。
- L1は確認済みの短いCPU/Pythonジョブだけを受け持つ。L2/L3の固定ベンチマークは汎用ワーカーと数えない。クラウド/GPUは接続と利用条件が確かめられてから別の候補とし、勝手に起動・購入・接続しない。
- 既存のsubmit/status/resultを利用。受付時に選択した実行先とジョブIDを固定し、照会を続ける。タイムアウトだけを理由に別の実行先で二重実行しない。
- まず判定だけを試す：短い対応済みCPUジョブ→L1候補、不足するPyTorch/GPU/大容量・費用不明→保留。二つの実用的な実行先で入出力が通るまでは、多資源への振り分けを実証したとは言わない。評価対象は振り分けと重複防止で、サンプルの研究結果ではない。

## 既存ソフトをどこに使うか

- 管理済みHPCを利用できるなら、既存の [Slurm](https://slurm.schedmd.com/overview.html) のキューと制約を使い、二重にスケジューラーを持たない。
- Pythonで複数の既存実行先を使い分ける段階なら [Parsl](https://parsl.readthedocs.io/en/stable/userguide/configuration/config.html) の executor labels を候補にする。ネイティブなMCPアダプターや料金選択を提供するとみなさない。
- 許可済みの複数クラウドにまたがって費用などを比較する必要が生じた段階で [SkyPilot](https://docs.skypilot.ai/en/latest/reference/yaml-spec.html) を再評価する。最初から導入・起動しない。
- [repo2docker](https://repo2docker.readthedocs.io/en/2024.07.0/usage.html) や [Cloudflare Sandbox snapshots](https://developers.cloudflare.com/sandbox/files/save-and-restore-a-workspace/) は再構成の参考。Sites内にDocker等を移植する前提にはしない。

## L1を消して使う場合

[OpenAIのSites仕様](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites)では削除済みサイトは復元できない。必要なら [Lxの復元手順](../recovery/restore-v61.sh) から**新規の本人限定サイト**へ再作成し、[新しいMCP接続](https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites) を確認する。削除が費用を下げるとはこの手順から言えない。実行停止で足りるなら削除しない。

v61のローカル復元と同じ構成を新規サイトで動かすには、非公開バケットへ、復元されたv56のPython分割2点とv43のフォント1点、およびv45のlegacyアーカイブ2点を置く。保存済み実体のサイズ・SHA-256を確認するまでは本番復元の合格としない。[v43の保管手順](../recovery/v43/PRIVATE-SITES.md)・[v45の追加オブジェクト](../recovery/v45/PRIVATE-SITES.md)参照。既存Siteの削除・サイト再作成・課金はこの文書を追加した時点では行っていない。
