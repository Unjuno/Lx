# 残差率理論：L1での固定線形化バッチ

[理論・実験コード・結果（固定コミット）](https://github.com/Unjuno/residual-free-loop-transformer/blob/732590e97f7b9191f474eaa6d7451ca8ae1c33bb/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_THEORY_JA.md)

- 一つの既存L1に、3種類×4シードの12ケースを一回のMCPジョブとして渡し、結果を終了後すぐ回収した。終了コード0、消費燃料 `204888779` / `650000000`、出力切れなし。記録の開始→終了は3.369秒（速度・スループットの計測ではない）。
- コードSHA-256 `6e2896e5796fd3663d97ad568d3b86e591000e5e88e4df8ed0ecfd3bd1bf0260`、runtime build `56dbb5ff8acfe7c9e526a461d56724b2680896101dc4107aa3e644316583c19b`、追加依存なし、同梱NumPy 2.5.4。専用サイトや外部実行先を追加していない。
- ジョブ受付と実行の識別は `runner_submit_site_wasi → runner_result`。応答が消失したら同一request IDに対する `runner_request_receipt` を照会し、未確認を理由に新規IDで再投入しない。
- 大きな研究では、シード・ケースIDを実行順序から分離して固定し、完了したまとまりの実体・ハッシュ・環境版を回収してから次へ。L1の実行履歴は最大24完了件・最大24時間で、受付の記録が残っても結果を取得できないことがある。ジョブIDのみで結果を納品しない。これは任意Pythonのメモリを復元するチェックポイントとは別。
- 今回のNumPy固定線形化に不足する機能は観測なし。L2〜L10は未使用。次の小規模な非線形再評価はまず既存L1で実施可能。公開RFLTのPyTorch学習コードの互換性は未達のまま。複製は依存ライブラリの代わりにならない。基盤コード・公開版の変更なし。

## 非線形の追加確認

[非線形の比較・反例・実行記録](https://github.com/Unjuno/residual-free-loop-transformer/blob/456460288655926d48c5c668d90be1c5e5d577a9/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_NONLINEAR_JA.md)。

- 3種類×6シードの再線形化比較と、凍結した近似が誤った方向を提案する二層の反例を、それぞれ一ジョブで実行。終了コード0、燃料269,621,203と41,336,819。いずれも650,000,000未満、出力を完了直後に回収。入力・コード・ランタイムは研究側に固定記録。
- 既存L1のNumPyで完結し、この検証のための拡張・複製なし。学習や長時間・並列容量は未検証。

## 学習タスクの追加確認

[同じ予算での学習比較・コード・結果](https://github.com/Unjuno/residual-free-loop-transformer/blob/7f289b5642639f3fe794f87c3ecfb01ffcdfe027/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_TRAINING_JA.md)。

- 3構造×4シード×3方式の学習バッチを既存L1で1ジョブ実行し、差分検算と終了コード0を確認。燃料215,857,920。追加依存や実行枠は使っていない。
- 初回の検証不一致は検証コードでデータ集合を取り違えた事例。L1はプログラムエラーと位置付きtracebackを返し、自動再実行しなかった。診断で原因を確認し、同一集合に揃えたコードを別request IDで投入した。元の失敗を成功として扱わない。
- 本バッチを理由とするL1拡張なし。Torchや長時間ジョブの対応を意味しない。

## 校正予算の再検証

[別シード・校正4/16件の結果](https://github.com/Unjuno/residual-free-loop-transformer/blob/b2fbcb8299aa6ba0d7e2478211a0802fc45df145/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_CALIBRATION_JA.md)。既存L1の一ジョブ、終了コード0、燃料256,740,581／650,000,000。追加依存なし。別件を混ぜず、実験ごとに出力・実行条件を回収してから次へ。L2〜L10拡張を要する待ち時間や容量不足はこの範囲では観測せず、Siteコードは変更していない。

## 公開RFLTの加算データを使った構造間移植

[構造間移植の結果、元コードとの差分、3ジョブの記録](https://github.com/Unjuno/residual-free-loop-transformer/blob/2faa85b01d367e85cf0e663ec85e0c512e07660e/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_PILOT_TRANSFER_JA.md)。

- 4構造を1シードずつ3ジョブに分けた。終了コード0、燃料171,766,651／171,637,465／171,844,582。各終了結果・コードハッシュ・試行IDを回収し、保存してから次を投入。既存L1だけで完了し、複製・ランタイム変更なし。
- NumPyの縮小モデルであり元のPyTorch訓練は未検証。次に分けたいのは残差係数と枝の尺度の影響で、これはまず実験設計側の問題。実測上の待ち時間やライブラリ不足が現れた場合に限り、拡張判断を再開する。

## 経路の尺度を固定した移植比較

[比較方法・結果・3ジョブの記録](https://github.com/Unjuno/residual-free-loop-transformer/blob/a5eaa799248001e313d7b8d3a9faf75f84f24539/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_PILOT_SCALE_JA.md)。3シードの独立バッチ、完了結果を1シードずつ保存。既存L1で終了0、燃料199,878,244／199,834,485／199,976,094。尺度補正はPythonの実験コードのみで、Siteは未変更。実装試験が通っても、構造間の未使用MSEが良くなるとは限らない。

## 枝を学習するNumPy加算実験

[実験・データ対照・実行記録](https://github.com/Unjuno/residual-free-loop-transformer/blob/932737bfde56281f9fe79719f7a4646a8cd919c8/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_PILOT_TRAIN_JA.md)。3シードを3ジョブに、ラベル・多数クラス対照を別ジョブに分けて回収。既存L1の同梱NumPyだけで全終了0。学習ジョブは最大318,139,366／650,000,000 fuel。小モデルが分布外課題を学習しきれなかったことを、CPU容量やライブラリの障害とは分類しない。元のTorch学習は未対応。

## 最悪値を抑える共通の率

[一座標の厳密解・未使用構造への比較](https://github.com/Unjuno/residual-free-loop-transformer/blob/1e3017df672b57823754a82feb5fae26e2a0ed7a/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_MINIMAX_JA.md)。既存L1、12条件・1ジョブ、終了0、219,593,898／650,000,000 fuel。動作上の不足は確認されず。元のTorch学習を動かせるという意味ではなく、比較はNumPyの固定線形化で完結した。

## 加算タスクの陽性対照

[事前条件、学習、未使用評価とL1ジョブ記録](https://github.com/Unjuno/residual-free-loop-transformer/blob/d1366ade5bc26388783f82f29101bb8f671fda40/results/l1_cpu_evaluation_20261211/RESIDUAL_RATE_POSITIVE_CONTROL_JA.md)。既存L1の同梱NumPyで3シードを一度に実行し終了0。燃料162,936,495／650,000,000、開始→終了の単発記録3.684秒。追加依存、新規サイト、L1変更なし。陽性対照の成功は元のTorch学習への対応や残差率の効果を意味しない。
