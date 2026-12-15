set -euo pipefail
umask 077
export GIT_NO_LAZY_FETCH=1 GIT_OPTIONAL_LOCKS=0
test "$#" -eq 5 || { echo 'usage: bash recover-worker.sh BARE_SOURCE_GIT V61_DIR NEW_OUTPUT_DIR PINS_JSON HISTORICAL_FLEET_SUFFIX' >&2; exit 2; }
source_git=$(realpath "$1"); v61=$(realpath "$2"); root=$(realpath -m "$3"); pins=$(realpath "$4")
suffix="$5"
[[ "$suffix" =~ ^[a-z0-9.-]+$ ]] || exit 2
mkdir "$root"
intake="$root/reviewed"; mkdir "$intake"
python3 -I - "$source_git" "$pins" "$intake" <<'PY'
import hashlib,json,pathlib,subprocess,sys
repo,pins,dst=sys.argv[1:]; dst=pathlib.Path(dst)
w=json.loads(pathlib.Path(pins).read_bytes())["worker"]
git=lambda *x: subprocess.check_output(["git","-C",repo,*x],stderr=subprocess.PIPE)
ref=git("rev-parse",w["source_ref"]+"^{commit}").decode().strip()
assert ref.startswith(w["source_ref"])
for f in w["source"]:
 p=pathlib.PurePosixPath(f["path"])
 assert p.parts[0]=="recovery" and ".." not in p.parts
 assert git("rev-parse",ref+":"+str(p)).decode().strip()==f["blob"],p
 b=git("cat-file","blob",f["blob"])
 assert len(b)==f["bytes"],p
 assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f["blob"],p
 t=dst.joinpath(*p.parts); t.parent.mkdir(exist_ok=True,parents=True)
 with t.open("xb") as out:out.write(b)
PY
w="$root/rebuilt-baseline"; mkdir "$w"
test "$(git -C "$v61" rev-parse HEAD)" = 02c626b3fcab2055c8bb7b53093c0b313e921882
test "$(sha256sum "$v61/dist/server/index.js" | cut -d' ' -f1)" = a5c3aa6a7e8109225207c6e704603cf113d1adb8e1f68927ace5dad604f4ac7b
test -z "$(find "$v61/dist/server" -type l -print -quit)"
git -C "$v61" archive --format=tar HEAD | tar -x --exclude=.openai --exclude=executor -C "$w"
mkdir -p "$w/.openai" "$w/dist/.openai"
cp -a "$v61/dist/server" "$w/dist/"
python3 -I - "$w" <<'PY'
import pathlib,json,sys
r=pathlib.Path(sys.argv[1]); host=(json.dumps({'project_id':'appgprj_'+'0'*32,'capabilities':['mcp'],'r2':'PROBE_LOG'},indent=2)+'\n')
for p in (r/'.openai/hosting.json',r/'dist/.openai/hosting.json'): p.write_text(host)
PY
cd "$w"
node scripts/stamp-runtime.mjs
test "$(sha256sum dist/server/index.js | cut -d' ' -f1)" = a5c3aa6a7e8109225207c6e704603cf113d1adb8e1f68927ace5dad604f4ac7b
apply(){ git apply --no-index --check "$1"; git apply --no-index "$1"; }
rebuild(){ bash scripts/build-worker.sh; cp fixtures/site-wasi/site-wasi-runtime.mjs dist/server/wasi/site-wasi-runtime.mjs; node scripts/stamp-runtime.mjs; }
stamp(){ grep -Fx "const l1BuildRuntimeDigest = \"$1\";" dist/server/index.js >/dev/null; }
for pair in \
 '62/receipt:c5e76379425c9eb6e517505190c197f136589e565b265f59fcaba642b0158bab' \
 '63/transfer:2d2146baa292f7430ee292fc36b3d40fee054634ec9e8141580086dbbb13f2c4' \
 '64/raw:cf5cf7ca34e8e8e6580e42867d01e5a1fb1e068d8af2fe7bc7bcc8920050a346' \
 '65/index:a7ad76387e94c963a02ad8cb5f9597218231132c4f2d4f99873c90232ae398de' \
 '66/auto-index:ee306d111138f4956c5a31c8a15018ba63f20a282bbbfa2fd3061e1eef1d90eb' \
 '67/import:56dbb5ff8acfe7c9e526a461d56724b2680896101dc4107aa3e644316583c19b'; do
 n="${pair%%:*}"; assert_stamp="${pair#*:}"
 apply "$intake/recovery/v$n.patch"
 if [[ "$n" = 65/index ]]; then mkdir -p vendor/stablelib; cp "$intake/recovery/v65/vendor/"* vendor/stablelib/; fi
 rebuild; stamp "$assert_stamp"
done
apply "$intake/recovery/v68/ops.patch"
cp -a "$intake/recovery/v68/source/." .
sed "s/@@LX_FLEET_SUFFIX@@/$suffix/g" ops-dashboard.html.in >ops-dashboard.html
rm ops-dashboard.html.in
rebuild; stamp a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf
compat="$intake/recovery/library-compat"
for patch in apply_resources apply_dataset_dependencies apply_general_execution apply_named_io apply_directory_dependencies apply_named_outputs; do
 python3 -I "$compat/$patch.py" "$w" --check
 python3 -I "$compat/$patch.py" "$w"
done
rebuild; stamp bd17fade4f7e0b63c50270d93974f03c8b7aec7e8470f3639dade80933a21725
apply "$compat/queue-hold.patch"
rebuild; stamp dd86577588a59b4e73d3e2d87f9919b59b3a50e5de6666977eeb0f9c5fd97090
node "$compat/sites-only-worker/prepare.mjs" "$w" "$root/final-named"
cd "$root/final-named"
rebuild; stamp 321c07b20d863b7ec01777e2d6ff5f96a50f9dbea2e9ade90b1ea113d333aa9f
test "$(sha256sum dist/server/index.js | cut -d' ' -f1)" = b6803a9ed5bffa2cd0e8b507f900bceb4bb444ab665d8ac5891735baeea2ffd8
python3 -I - "$root/final-named" <<'PY'
import hashlib,io,json,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1])
def files(d):
 for f in sorted(d.iterdir()):
  assert not f.is_symlink()
  if f.is_dir(): yield from files(f)
  else: assert f.is_file();yield f
class Digest:
 def __init__(self):self.h=hashlib.sha256();self.n=0
 def write(self,b):self.h.update(b);self.n+=len(b);return len(b)
out=Digest(); n=total=0
with tarfile.open(fileobj=out,mode='w|',format=tarfile.USTAR_FORMAT) as t:
 for p in files(root/'dist'):
  b=p.read_bytes(); info=tarfile.TarInfo(p.relative_to(root).as_posix());info.size=len(b)
  t.addfile(info,io.BytesIO(b));n+=1;total+=len(b)
assert (n,total,out.n,out.h.hexdigest())==(105,61891967,61982720,'c7f04ebc25253975d3de8fb295bf1042ea08500149c0ae2cbd3101fad836415a')
print(json.dumps({'status':'exact_reviewed_final_named_distribution','stamp':'321c07b20d863b7ec01777e2d6ff5f96a50f9dbea2e9ade90b1ea113d333aa9f',
 'file_count':n,'dist_bytes':total,'normalized_tar_bytes':out.n,'normalized_tar_sha256':out.h.hexdigest(),'wasi_guests':0}))
PY
