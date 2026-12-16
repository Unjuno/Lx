"""Host-only: verify stable ties using published model scores and reject missing before training."""
import json
import ranking_table as t
import ranking_stress as s
class NeverTrain:
    def train(self,*args,**kw):raise AssertionError("invalid data reached training")
n=s.check_missing(lambda x:t.fit(x,NeverTrain()))
_,_,held=t.work(t.wire(s.table()))
score={0.:.7590166107719611,1.:-.7073318187183188}
scores=[score[r[0]] for r in held[0]]; leaves=[[int(row[0])] for row in held[0]]
metrics=t.evaluated(held,scores,leaves)
s.check(metrics)
print(json.dumps(dict(invalid_before_train=n,mean_defined_ndcg=metrics["mean_ndcg"],zero_query=metrics["queries"][1]["ndcg"],host_only=True),sort_keys=True))
