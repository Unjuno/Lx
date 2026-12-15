"""Exact two-feature attribution for one binary tree, using a zero baseline."""
import json
import numpy as np
from sklearn.tree import DecisionTreeClassifier

train = np.array([[0., 0.], [1., 0.], [0., 1.], [1., 1.]])
tree = DecisionTreeClassifier(random_state=0).fit(train, np.array([0, 0, 0, 1]))
# Evaluate held-out values on both sides of both splits.
pred = tree.predict(np.array([[.1, .1], [.9, .2], [.2, .9], [.9, .9]])).tolist()
# Model output v(S) retains features in S and fills others with baseline 0.
b, x, y, xy = tree.predict(np.array([[0., 0.], [.9, 0.], [0., .9], [.9, .9]])).tolist()
phi = [(x - b + xy - y) / 2, (y - b + xy - x) / 2]
if pred != [0, 0, 0, 1] or phi != [0.5, 0.5] or b + sum(phi) != xy:
    raise ValueError("unexpected decision path or attribution")
print(json.dumps(dict(baseline=b, phi=phi, pred=pred), sort_keys=True, separators=(",", ":")))
