"""Check ordinary batch output and malformed two-lane payloads in host scientific stack."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
from batch_job import analyze
from oracle import audit

R=Path(__file__).resolve().parent


def modified(source,name,value):
    stream=BytesIO()
    with ZipFile(stream,"w") as t:
        for k,b in source.items():
            if k==name:
                if value is None:
                    continue
                b=value
            t.writestr(k,b)
    return ZipFile(stream)


if __name__=="__main__":
    with ZipFile(R/"ordinary/project.zip") as z:
        result=analyze(z)
        source={k:z.read(k) for k in z.namelist()}
    sample=audit(result)
    rejected=0
    for name,value in (("input/alignment/left.json",None),
                       ("input/alignment/right.json",b'{"netcdf_base64":"!!!="}'),
                       ("input/alignment/right.json",b'{"netcdf_base64":"eB=="}'),
                       ("input/weighted/data.json",b" "*87501),
                       ("input/weighted/request.json",b'{"weights":[]}'),
                       ("input/alignment/request.json",b'{"row":"station","column":"station","variable":"flux"}')):
        with modified(source,name,value) as z:
            try:
                analyze(z)
            except (ValueError,KeyError):
                rejected+=1
            else:
                raise AssertionError(name)
    for lane,key,loc,value in (("alignment","combined",(0,1),99),
                              ("alignment","left_state",(0,),"VVAA"),
                              ("weighted","mean",(0,),0.0),
                              ("weighted","count",(0,),False)):
        a=deepcopy(result)
        item=a[lane][key]
        for k in loc[:-1]:
            item=item[k]
        item[loc[-1]]=value
        try:
            audit(a)
        except (ValueError,AssertionError):
            rejected+=1
        else:
            raise AssertionError(key)
    print(json.dumps(dict(rejects=rejected,audit=sample,output=result),sort_keys=True))
