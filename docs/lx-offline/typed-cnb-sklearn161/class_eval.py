from copy import deepcopy
from typed_classifier import decode,fit_predict,recover,score,digest
def evaluate(cls,ap,auc,raw):
    d=decode(raw)
    packet,pin=fit_predict(cls,d)
    artifact=recover(packet,pin)
    measured=score(ap,auc,artifact,d["truth"],d["positive"])
    alt=deepcopy(d)
    for t in alt["truth"]:
        if t["id"] in ("q1","q5"): t["y"]=2 if t["id"]=="q1" else 7
    other=score(ap,auc,artifact,alt["truth"],alt["positive"])
    unaffected=fit_predict(cls,alt)==(packet,pin)
    duplicate=deepcopy(d);duplicate["queries"][1]["id"]=duplicate["queries"][0]["id"]
    neg=deepcopy(d);neg["train"][0][0]=-1
    width=deepcopy(d);width["queries"][0]["x"].pop()
    unknown=deepcopy(d["truth"]);unknown[0]["y"]=-19
    miss=deepcopy(d["truth"]);miss[0]["id"]=miss[1]["id"]
    single=deepcopy(d["truth"])
    for t in single: t["y"]=d["positive"]
    rejected=[]
    for op in (lambda:fit_predict(cls,duplicate),lambda:fit_predict(cls,neg),lambda:fit_predict(cls,width),
               lambda:score(ap,auc,artifact,unknown,d["positive"]),lambda:score(ap,auc,artifact,miss,d["positive"]),
               lambda:score(ap,auc,artifact,single,d["positive"]),lambda:recover(packet+b" ",pin),
               lambda:recover(packet+b" ",digest(packet+b" "))):
        try: op()
        except ValueError: rejected.append(True)
        else: rejected.append(False)
    return dict(artifact=artifact,digest=pin,recovered=(recover(packet,pin)==artifact),score=measured,
                perturbed_score=other,unaffected=unaffected,rejected=rejected)
