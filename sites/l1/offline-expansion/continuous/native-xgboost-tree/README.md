# Native XGBoost numeric-tree prediction

Archived offline LX WASI ran the fixed numeric-tree route built with original XGBoost 3.0.2 `GetNextNode` and `RegTree::Node` primitives. All nine prediction scores matched the independently produced XGBoost oracle at binary32 precision; stdout was byte-identical to the host control. One clean call used 1,230 of 2,000,000 fuel, 7.849 ms inside the runner, exit 0 with no stderr/trap. [Attempt](guest1/attempt.json) and [terminal](guest1/terminal.json) are retained. The runner's `site-wasi-python` label describes the archived shim, not a Python XGBoost import.

This does not provide full XGBoost or Python compatibility, general model loading, training, distributed prediction, or a hosted result. The restricted numeric fixture does not link the distributed column-split route. Local artifacts are not redistributed. The [separate LightGBM trial](../native-lightgbm-tree/) is not part of this evidence.
