"""Final local-v1 acceptance: resources, scratch, files, workflow and lifecycle.

All source and data are synthetic. The optional official spreadsheet fixture
uses the exact existing extended-wheel lock. No hosted endpoints are used.
"""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE=Path(__file__).resolve().parent
DISPATCH=HERE.parents[1]/"dispatch"
sys.path.insert(0,str(DISPATCH))
from native_engine import Engine,PROFILE
from native_bundles import pack_files
from native_jobs import Jobs,digest
from native_cli import run_job
from native_workflow_step import run_workflow
from workflow_journal import Journal

class Counted(Engine):
    def __init__(self):
        super().__init__();self.starts=0
    def run(self,*args,**kwargs):
        self.starts+=1
        return super().run(*args,**kwargs)

def log(value):
    print(json.dumps(value,sort_keys=True,ensure_ascii=False),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-dir",type=Path,required=True)
    p.add_argument("--extra-wheel-dir",type=Path,required=True)
    args=p.parse_args()
    root=args.state_dir;root.mkdir(mode=0o700)
    engine=Counted();db=root/"jobs.db";jobs=Jobs(db,engine,create=True)
    log({"kind":"environment","host_python":platform.python_version(),
         "host_platform":platform.platform(),"logical_cpus":os.cpu_count(),
         "clock_and_contention":"uncontrolled","batch":1,"trials_per_case":1,
         "cpu_model":next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),**jobs.capabilities()})
    requests={}
    def resource(files,fmt):
        raw=pack_files(files,fmt);m=jobs.put(raw)
        return {"dataset_id":m["dataset_id"],"sha256":m["sha256"],"format":fmt}
    dependency=resource({"lx_extra/__init__.py":b"def twice(x): return x*2\n"},"zip")
    project=resource({"lx_project/__init__.py":b"from importlib.resources import files\nimport json\ndef value(): return json.loads(files(__package__).joinpath('settings.json').read_text())['value']\n",
                      "lx_project/settings.json":b'{"value":21}'},"directory")
    def execute(name,code,inputs=None,expected="succeeded"):
        before=engine.starts
        options=inputs or {}
        request={"execution_profile":PROFILE,"origin":jobs.origin,"runtime_build":jobs.pinned_build,
                 "request_id":"release-"+name,"code":code,"inputs":options}
        requests[name]=request
        result=run_job(jobs,code,request["request_id"],options)
        assert result["state"]==expected and result["stop_observed"] is True,result
        assert engine.starts-before==1
        assert run_job(jobs,code,request["request_id"],options)==result
        assert engine.starts-before==1
        log({"kind":"case","name":name,"guest_starts":1,"repeat_extra_starts":0,**result})
        return result
    first=execute("project","import json,tempfile\nfrom pathlib import Path\nfrom lx_extra import twice\nfrom lx_project import value\nanswer=twice(value());assert answer==42\nwith tempfile.TemporaryDirectory() as d:\n p=Path(d)/'value.json';p.write_text(json.dumps({'answer':answer}));p.rename(Path(d)/'moved.json');data=(Path(d)/'moved.json').read_bytes()\nlx_emit('answer',data)\nprint('project and scratch ok')",
                  {"dependencies":[dependency],"project":project,"scratch_bytes":4096,
                   "outputs":[{"name":"answer","max_bytes":4096}]})
    execute("isolation","from pathlib import Path\nassert list(Path('/scratch').iterdir())==[]\nassert not Path('/project/lx_project/settings.json').exists()\ntry: import lx_project\nexcept ModuleNotFoundError: pass\nelse: raise AssertionError('project leaked')\nprint('fresh scratch and imports')",
            {"scratch_bytes":4096})
    limited=execute("scratch-quota","try:\n with open('/scratch/too-big','wb') as f:f.write(b'x'*65)\nexcept OSError:pass\nlx_emit('out',b'ignored')",
                    {"scratch_bytes":64,"outputs":[{"name":"out","max_bytes":32}]},"failed")
    assert limited["error"]=="scratch_limit" and "binary_outputs" not in limited["result"]
    plot=execute("plot","import io\nimport matplotlib\nmatplotlib.use('Agg')\nfrom matplotlib import pyplot as plt\nf,a=plt.subplots(figsize=(2,2),dpi=60);a.plot([0,1,2],[0,1,4]);b=io.BytesIO();f.savefig(b,format='png');plt.close(f)\nraw=b.getvalue();assert raw.startswith(b'\\x89PNG\\r\\n\\x1a\\n');lx_emit('plot',raw)\nprint('PNG ready')",
                 {"scratch_bytes":2*1024*1024,"outputs":[{"name":"plot","max_bytes":262144}]})

    from prepare_wheels import select_wheel
    wheels=json.loads((HERE/"extended-wheel-lock.json").read_text())
    files={};provenance=[]
    for name in ("openpyxl","et-xmlfile"):
        row=next(x for x in wheels if x["name"]==name)
        path=args.extra_wheel_dir/row["filename"]
        assert path.stat().st_size==row["bytes"]
        selected,metadata=select_wheel(path,row["sha256"],"directory")
        assert not (files.keys() & selected.keys())
        files.update(selected);provenance.append(metadata)
    sheet_bundle=resource(files,"directory")
    log({"kind":"spreadsheet_bundle","source_wheels":provenance,
         "resource":sheet_bundle,"files":len(files),"expanded_bytes":sum(map(len,files.values()))})
    sheet=execute("spreadsheet","import io\nfrom openpyxl import Workbook,load_workbook\nw=Workbook();s=w.active;s['A1']='LX';s['B1']=42;b=io.BytesIO();w.save(b);raw=b.getvalue()\nr=load_workbook(io.BytesIO(raw),read_only=True,data_only=True);assert r.active['A1'].value=='LX' and r.active['B1'].value==42;r.close()\nlx_emit('workbook',raw)\nprint('xlsx write and read ok')",
                  {"dependencies":[sheet_bundle],"scratch_bytes":2*1024*1024,
                   "outputs":[{"name":"workbook","max_bytes":262144}]})

    diagnostic=execute("diagnostics", "# padding 0123456789\n"*600+"raise ValueError('diagnostic_marker')",
                       {"project":project,"outputs":[{"name":"out","max_bytes":1}]},"failed")
    assert "diagnostic_marker" in diagnostic["result"]["stderr"] and not diagnostic["result"]["stderr_truncated"]

    first_meta=first["result"]["binary_outputs"][0]
    external={"name":"answer","dataset_id":first_meta["dataset_id"],"offset":0,
              "length":first_meta["bytes"],"sha256":first_meta["sha256"]}
    spec={"workflow_id":"release-workflow","origin":jobs.origin,"runtime_build":jobs.pinned_build,
          "execution_profile":PROFILE,"steps":[
        {"id":"read","code":"import json\nfrom lx_extra import twice\nfrom lx_project import value\nwith open('/work/input-answer.bin') as f:x=json.load(f)\nassert x['answer']==twice(value())==42\nlx_emit('checkpoint',b'42')",
         "datasets":[external],"dependencies":[dependency],"project":project,"scratch_bytes":4096,
         "outputs":[{"name":"checkpoint","max_bytes":32}]},
        {"id":"finish","needs":["read"],
         "datasets":[{"name":"checkpoint","from_step":"read","output":"checkpoint"}],
         "code":"with open('/work/input-checkpoint.bin','rb') as f: raw=f.read()\nassert raw==b'42'\nlx_emit('done',b'complete:42')",
         "outputs":[{"name":"done","max_bytes":32}]}]}
    (root/"workflow.json").write_text(json.dumps(spec,indent=2)+"\n")
    journal_path=root/"workflow.db"
    journal=Journal(journal_path,spec)
    before=engine.starts
    paused=run_workflow(jobs,journal,3);journal.close()
    assert paused["state"]=="paused" and paused["completed_stages"]==1
    assert engine.starts-before==1
    jobs.close();jobs=Jobs(db,engine)
    journal=Journal(journal_path,spec)
    complete=run_workflow(jobs,journal,64)
    assert complete["state"]=="completed" and complete["completed_stages"]==2
    assert engine.starts-before==2
    again=run_workflow(jobs,journal,64)
    assert again["state"]=="completed" and again["action_count"]==0 and engine.starts-before==2
    records=journal._records()
    journal.close()
    log({"kind":"workflow","paused":paused,"resumed":complete,
         "repeat_actions":again["action_count"],"guest_starts":2,"reopened_database":True})

    # Independent CLI children deliberately lack the native runtime sys.path.
    def cli(*parts,expected=0):
        entry="import sys;sys.path.insert(0,"+repr(str(DISPATCH))+");from native_cli import main;raise SystemExit(main())"
        proc=subprocess.run([sys.executable,"-I","-S","-c",entry,
                             "--db",str(db),*map(str,parts)],text=True,capture_output=True)
        assert proc.returncode==expected,(proc.returncode,proc.stdout,proc.stderr)
        return json.loads(proc.stdout or proc.stderr)
    read=cli("result",first["job_id"])
    assert read==jobs.result(first["job_id"])
    exports=[]
    for result,name,suffix in ((first,"answer",".json"),(plot,"plot",".png"),(sheet,"workbook",".xlsx")):
        out=cli("export",result["job_id"],root/(name+suffix),"--name",name)
        raw=(root/(name+suffix)).read_bytes()
        assert out["bytes"]==len(raw) and out["sha256"]==digest(raw)
        exports.append({k:out[k] for k in ("name","sha256","bytes","execution_started")})
    assert (root/"plot.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    from zipfile import ZipFile
    with ZipFile(root/"workbook.xlsx") as z:
        assert "[Content_Types].xml" in z.namelist() and "xl/worksheets/sheet1.xml" in z.namelist()
    assert engine.starts==8
    log({"kind":"independent_cli_read_export","exports":exports,"guest_starts":0,
         "runtime_not_on_child_path":True})

    jobs.purge(first["job_id"])
    retained=jobs.gc()
    # The accepted workflow consumer still references the first output.
    assert jobs._blob(first_meta["dataset_id"])==b'{"answer": 42}'
    for record in records.values():
        jobs.purge(record["receipt"]["job_id"])
    reclaimed=jobs.gc()
    assert not jobs.db.execute("SELECT 1 FROM blobs WHERE sha=?",(first_meta["dataset_id"],)).fetchone()
    assert jobs.submit(requests["project"])["retention"]=="purged" and engine.starts==8
    log({"kind":"lifecycle","retained_consumer_gc":retained,"after_consumer_purge_gc":reclaimed,
         "purged_request_extra_starts":0,"receipt_preserved":True,"stats":jobs.stats()})
    jobs.close()
    log({"kind":"summary","direct_cases":6,"workflow_stages":2,"guest_starts":engine.starts,
         "unexpected_failures":0,"independent_exports":3,"readback_extra_starts":0,
         "full_workflow_resume":True,"storage_reclaimed_without_replay":True})

if __name__=="__main__":
    main()
