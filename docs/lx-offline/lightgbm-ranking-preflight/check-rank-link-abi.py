import json,re,sys
from pathlib import Path
def parse(f):
 t=Path(f).read_text(); lines=t.splitlines()
 types={int(a):b for a,b in re.findall(r"^ - type\[(\d+)\] (.+)$",t,re.M)}
 def get(name):
  found=[m for i,x in enumerate(lines) if (m:=re.fullmatch(name+r"\[(\d+)\]:",x))]
  assert len(found)==1,name
  i=lines.index(found[0][0]);n=int(found[0][1]);a=lines[i+1:i+1+n]
  assert len(a)==n and all(y.startswith(" - ") for y in a),name
  return a
 imports={}
 for x in get("Import"):
  m=re.fullmatch(r" - func\[\d+\] sig=(\d+).* <- (wasi_snapshot_preview1\.\w+)",x)
  assert m,x
  assert m[2] not in imports,x
  imports[m[2]]=types[int(m[1])]
 assert len(imports)==42
 assert get("Memory")==[" - memory[0] pages: initial=640 max=1536"]
 assert not re.search(r"^Start\[",t,re.M)
 exports={}
 for x in get("Export"):
  m=re.fullmatch(r' - (memory|func|global)\[\d+\](?: .*?)? -> "([^"]+)"',x)
  assert m,x
  assert m[2] not in exports,x
  exports[m[2]]=m[1]
 return imports,exports
old,e0=parse(sys.argv[1]); raw,e1=parse(sys.argv[2]); met,e2=parse(sys.argv[3])
direct={"memory":"memory","_start":"func"}
assert old==raw==met and direct==e0==e1 and e2==dict(direct,__l1_remaining="global")
print(json.dumps(dict(typed_import_count=len(met),import_module="wasi_snapshot_preview1",typed_imports=met,exports=e2,initial_pages=640,max_pages=1536,start_section=False),sort_keys=True))
