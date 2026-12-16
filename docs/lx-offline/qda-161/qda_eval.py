"""Use genuine QDA public APIs for multiclass and binary posteriors."""
import numpy as np


def compute(cls,data):
    training=np.asarray(data["training"],dtype=np.float64)
    labels=np.asarray(data["labels"],dtype=np.int64)
    query=np.asarray(data["queries"],dtype=np.float64)
    def evaluate(mask,priors):
        model=cls(priors=np.asarray(priors,dtype=np.float64),reg_param=data["reg_param"],
                  store_covariance=True).fit(training[mask],labels[mask])
        return dict(classes=model.classes_.tolist(),predicted=model.predict(query).tolist(),
                    cov=np.asarray(model.covariance_).tolist(),
                    scores=model.decision_function(query).tolist(),prob=model.predict_proba(query).tolist(),
                    log_prob=model.predict_log_proba(query).tolist())
    return dict(multi=evaluate(labels==labels,data["multiclass_priors"]),
                binary=evaluate(labels!=12,data["binary_priors"]))
