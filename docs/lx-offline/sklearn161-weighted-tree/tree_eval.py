"""Observe original fitted tree decisions without exporting executable objects."""
import numpy as np
def measure(Tree,f):
    x=np.array(f["train"],dtype=np.float64)
    y=np.array(f["labels"],dtype=np.int64)
    h=np.array(f["heldout"],dtype=np.float64)
    sw=np.array(f["weights"],dtype=np.float64)
    w=Tree(max_depth=2,criterion="gini",splitter="best",random_state=0)
    u=Tree(max_depth=1,criterion="gini",splitter="best",random_state=0)
    w.fit(x,y,sample_weight=sw)
    u.fit(x,y)
    t=w.tree_
    paths=w.decision_path(h).tocsr()
    return dict(classes=w.classes_.tolist(),feature=t.feature.tolist(),threshold=t.threshold.tolist(),
                children_left=t.children_left.tolist(),children_right=t.children_right.tolist(),
                value=t.value[:,0,:].tolist(),counts=t.n_node_samples.tolist(),
                mass=t.weighted_n_node_samples.tolist(),impurity=t.impurity.tolist(),
                importances=w.feature_importances_.tolist(),unweighted_root=[int(u.tree_.feature[0]),float(u.tree_.threshold[0])],
                leaves=w.apply(h).tolist(),pred=w.predict(h).tolist(),proba=w.predict_proba(h).tolist(),
                paths=[paths.indices[paths.indptr[i]:paths.indptr[i+1]].tolist() for i in range(len(h))])
