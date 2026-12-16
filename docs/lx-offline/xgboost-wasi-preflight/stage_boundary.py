"""Build-tree preparation only, operating on a disposable verified source copy."""
import hashlib
from pathlib import Path
import sys

serial = Path(__file__).with_name("serial_comm.h")
base = Path(sys.argv[1]).resolve(strict=True)
originals = {
    "src/collective/comm.h": "efdad6b0e1b7193cf41d79a416ebc2498cf108f4",
    "src/collective/comm_group.cc": "6b4c03686a327d570f7242e5e271c4d76c67f955",
}
def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

for rel, expected in originals.items():
    data = (base / rel).read_bytes()
    if git_blob(data) != expected:
        raise SystemExit(f"unexpected repository source: {rel}")

group = base / "src/collective/comm_group.cc"
raw = group.read_text(encoding="utf-8")
start = raw.index("CommGroup::CommGroup()")
end = raw.index("std::unique_ptr<collective::CommGroup>& GlobalCommGroup()")
replacement = """CommGroup::CommGroup()
    : comm_{std::make_shared<HostComm>()}, backend_{std::make_shared<Coll>()} {}

[[nodiscard]] CommGroup* CommGroup::Create(Json config) {
  CHECK(IsA<Null>(config) || (IsA<Object>(config) && get<Object const>(config).empty()))
      << "Only an empty serial configuration is supported by WASI";
  return new CommGroup;
}

"""
# Keep all learner/predictor math, including the higher-level collective templates'
# original IsDistributed guards, unchanged. Omit these verified transport TUs from
# the separate build source list. Never overwrite the original source checkout.
omit = ("src/collective/comm.cc", "src/collective/loop.cc", "src/collective/socket.cc",
        "src/collective/tracker.cc", "src/collective/in_memory_handler.cc",
        "src/c_api/coll_c_api.cc")
for src in omit:
    if not (base / src).is_file():
        raise SystemExit(f"missing upstream transport source: {src}")
(base / "src/collective/comm.h").write_bytes(serial.read_bytes())
group.write_text(raw[:start] + replacement + raw[end:], encoding="utf-8")
print("\n".join(omit))
