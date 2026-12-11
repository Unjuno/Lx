from pathlib import Path
import sys
target=Path(sys.argv[1]);route=Path(__file__).with_name('owner-jobs-route.mjs').read_text()
s=target.read_text();m=" const path=new URL(req.url).pathname;\n"
if s.count(m)!=1 or '/api/lx/jobs/v1' in s: raise SystemExit('unrecognized release source')
target.unlink()
target.write_text(s.replace(m,m+route))
