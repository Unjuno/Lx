"""Second fixed add-on catalog using the established wheel admission code."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE=Path(__file__).resolve().parent
parent=HERE.parent/'pack_public.py'
if sha256(parent.read_bytes()).hexdigest()!='c7852f7b8ca0a9473ae1f3ba0cb9e96b06c6726b848213a87cc31bf6fe57667d':
    raise SystemExit("anchor packer bytes differ")
spec=spec_from_file_location("lx_audited_pure_port_pack",parent)
pack=module_from_spec(spec)
spec.loader.exec_module(pack)
pack.HERE=HERE
pack.BASE='972a1a418d9f5043d47c928103ef931614635aa3'
pack.BRANCH='refs/heads/lx-v8-pure-ports-c-20261220'

if __name__=='__main__':
    pack.main()
