"""Independent host proof for the pinned merged user-data rank fixture."""
import argparse,base64,hashlib,json,math,zlib
from pathlib import Path
from oracle_rank import expected, HELD
from check_model_rank import stump
p=argparse.ArgumentParser()
p.add_argument("table",type=Path)
p.add_argument("terminal",type=Path)
p.add_argument("dest",type=Path)
a=p.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
table=a.table.read_bytes()
assert sha(table)=="79d3aac4cbe342086e6455f4ddb094b70b704f801184741ca09d027080184379"
terminal=json.loads(a.terminal.read_bytes())
assert terminal['exit_code']==0 and terminal['termination'] is None and terminal['stderr']=='' and 0<terminal['fuel_used']<=130000000
g=json.loads(terminal['stdout'])
assert set(g)=={'model','manifest','metrics'}
z=zlib.decompressobj()
model=z.decompress(base64.b64decode(g['model'],validate=True),8193)
assert z.eof and not z.unused_data and not z.unconsumed_tail and 0<len(model)<=8192
manifest=g['manifest']
assert manifest==dict(schema="lx-lightgbm-lambdarank-model-v1",objective="lambdarank",source_table_sha256=sha(table),columns=["x"],model_sha256=sha(model),model_bytes=len(model))
rows=json.loads(table)['holdout']
want=expected()['merged']
obs=g['metrics']
assert set(obs)=={'k','queries','mean_ndcg','undefined_queries'} and obs['k']==4 and obs['undefined_queries']==0
assert len(obs['queries'])==len(HELD)==3
assert obs['mean_ndcg']==math.fsum(want["ndcg_heldout"])/3
for q,(input_group,legacy,ndcg) in enumerate(zip(rows,HELD,want['ndcg_heldout'],strict=True)):
 result=obs['queries'][q]
 f=[x for x,y in legacy]; docs=[r['doc'] for r in input_group['rows']]
 assert result['id']==input_group['id']
 actual=[stump(model.decode('ascii'),x) for x in f]
 assert actual==result['scores'] and result['leaves']==[[x] for x in f]
 assert all(math.isclose(v,want['scores'][x],rel_tol=0,abs_tol=5e-4) for x,v in zip(f,actual,strict=True))
 assert result['rank']==[docs[i] for i in sorted(range(len(f)),key=lambda i:(-actual[i],i))]
 assert result['ndcg']==ndcg
a.dest.mkdir(mode=0o700)
for name,body in [('rank-model.txt',model),('rank-model.json',(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n').encode('ascii'))]:
 with (a.dest/name).open('xb') as f:f.write(body)
print(json.dumps(dict(model_sha256=sha(model),manifest_sha256=sha((a.dest/'rank-model.json').read_bytes()),fit_terminal_sha256=sha(a.terminal.read_bytes()),ndcg=want['ndcg_heldout']),sort_keys=True))
