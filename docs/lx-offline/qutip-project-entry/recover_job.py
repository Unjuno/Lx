"""Match a read-only runner_result response to its immutable submission."""
import hashlib,json,sys

def verify(submitted,current,manifest):
    def need(ok):
        if not ok:
            raise ValueError("job, project, or result identity mismatch")
    s=submitted["submission"]
    model=submitted["request"]
    project=model["request"]
    need(s["job_id"]==current["job_id"] and
         s["execution_manifest"]==current["execution_manifest"] and
         current["execution_manifest"]["project"]=={
             "project_id":project["project_id"],"entry_module":"main","argv":[model["model_sha256"]]})
    need(current["state"]=="succeeded" and current["result"]["exit_code"]==0)
    raw=current["result"]["stdout"].encode("utf-8")
    need(0<len(raw)<=3900)
    value=json.loads(raw)
    need(value["model_sha256"]==model["model_sha256"] and
         value["format"]=={"dynamics":"lx-qutip-result-v1","bipartite":"lx-qutip-bipartite-result-v1"}[model["mode"]])
    result={"job_id":s["job_id"],"project_id":project["project_id"],"model_sha256":model["model_sha256"],
            "stdout_sha256":hashlib.sha256(raw).hexdigest(),"stdout_bytes":len(raw)}
    if manifest is not None:
        need(result==manifest)
    return result
if __name__=="__main__":
    files=[json.load(open(p)) for p in sys.argv[1:]]
    print(json.dumps(verify(*files, *([None] if len(files)==2 else [])),sort_keys=True))
