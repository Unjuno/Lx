"""Opt-in, standard-runner-only orchestration for the fixed legacy PyWavelets 1D case."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import platform
import pwd
import re
import shutil
import signal
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import upstream_source

ROOT = HERE.parents[3]
HIGH = ROOT / "docs/lx-offline/scipy-highs-milp"
MIB = 1 << 20
GIB = 1 << 30
TRANSFER = 550 * MIB
HOSTS = {"api.github.com", "github.com", "codeload.github.com", "objects.githubusercontent.com",
         "release-assets.githubusercontent.com", "files.pythonhosted.org", "www.python.org"}
LABEL = "lx-pywt-old1d-cold-ci"
BASELINE_RESERVE = 360
PYWT_RESERVE = 420
GUEST_RESERVE = 30
APPROVAL_END = 1797768000  # 2026-12-20 21:00 JST, PR #206 v5 only.
COMMON_CUTOFF = 100
COLD_OBSERVED_WINDOW = 1475  # Previous slower cold: 1473.828s. Not a runtime guarantee.
COMMON_PRODUCT = "common-before-cold"
HISTORICAL_RECOVERY = HERE / "historical_recover_v38.py"
RECOVERY_MANIFEST = Path("recovery/manifest.json")
V43_LOADER = Path("recovery/v43/source/fixtures/site-wasi/site-wasi-runtime.mjs")
UV_NAME = "uv-0.13.15-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl"
UV_PIN = {
    "url": "https://files.pythonhosted.org/packages/3c/02/"
           "3b4eb5ec9e7fa1dc7d195a09e46dbc828ba671f728d7fe257ae6ec77c7b5/" + UV_NAME,
    "sha256": "58264a947daa2a6da71cd7d63542c0cb3369e70aec905fa13d936d7c67c93b28",
}
PINS = {
    "highs-metered.wasm": (31880986, "7109a7980aa3450683b28132254628c9957e6d28a7665448d95e8204692a07b6"),
    "highs-stdlib.zip": (15134095, "94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff"),
}
# Exact sizes of 17 original pins, the PyWavelets source and uv's official Linux wheel.
SIZES = {
    "wasi-sdk-34.0-x86_64-linux.tar.gz": 192383077,
    "cpython-3.15.2+20261026-x86_64-unknown-linux-gnu-install_only.tar.gz": 82941798,
    "Python-3.15.2.tar.xz": 27960396,
    "numpy-2.5.4.tar.gz": 20866315,
    "numpy-2.5.4-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl": 16718648,
    "cython-3.3.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl": 3454285,
    "ninja-1.13.2-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl": 183365,
    "pkgconf-3.0.7.post0-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl": 79309,
    "binaryen-version_133-x86_64-linux.tar.gz": 111200018,
    "meson-1.12.1-py3-none-any.whl": 1108668,
    "OpenBLAS-0.3.34.tar.gz": 25326686,
    "pybind11-3.1.0-py3-none-any.whl": 319402,
    "scipy-1.18.1.tar.gz": 30781235,
    "versioneer-0.29-py3-none-any.whl": 46785,
    "wabt-1.0.39-linux-x64.tar.gz": 4913212,
    "wasmtime-v51.0.0-x86_64-linux.tar.xz": 11912508,
    "zlib-1.3.2.tar.gz": 1502830,
    "pywavelets-1.8.0.tar.gz": 3935274,
    UV_NAME: 18220893,
}
UNKNOWN_SIZE = {"qhull-8.0.2.tar.gz", upstream_source.NAME}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def allowed(url):
    p = urlsplit(url)
    return (p.scheme == "https" and p.hostname in HOSTS and p.port in (None, 443)
            and p.username is None and p.password is None)


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        need(allowed(newurl), "release redirect outside the public HTTPS hosts")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class CommitArchiveRedirect(Redirect):
    max_repeats = 1
    max_redirections = 1

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        need(upstream_source.endpoint(newurl), "unexpected commit archive redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def copy_validated(source, output, allowance, size, validate):
    with output.open("xb") as stream:
        try:
            sha = sha256()
            count = 0
            while True:
                need(count < allowance, f"archive budget exceeded: {output.name}")
                chunk = source.read(min(1 << 16, allowance - count))
                if not chunk:
                    break
                stream.write(chunk)
                sha.update(chunk)
                count += len(chunk)
            need(count > 0 and (size is None or count == size), f"archive size differs: {output.name}")
            stream.flush()
            return count, validate(output, sha.hexdigest())
        except BaseException:
            output.unlink()
            raise


def copy_pinned(source, output, expected, allowance, size):
    def check(_path, actual):
        need(actual == expected, f"archive SHA-256 differs: {output.name}")
    return copy_validated(source, output, allowance, size, check)[0]


def copy_committed(source, output, allowance):
    def check(path, actual):
        receipt, _ = upstream_source.official(path)
        need(receipt["archive_sha256"] == actual, "upstream archive changed during verification")
        return receipt
    return copy_validated(source, output, allowance, None, check)


def public_inputs():
    lock_path = HIGH / "public-downloads.json"
    need(digest(lock_path) == "301ec5e88e402f7408ce62789b74fdaa1d98a7da06102616e9cb8dd39d48a34e",
         "changed source lock")
    lock = json.loads(lock_path.read_bytes())
    need(lock["upstream_commit"] == upstream_source.COMMIT, "changed upstream commit")
    sys.path.insert(0, str(ROOT / "docs/lx-offline/legacy-native-api-closure/pywt-ci"))
    from compile_one import subset
    pywt = "pywavelets-1.8.0.tar.gz"
    inputs = {**lock["archives"], upstream_source.NAME: {"url": upstream_source.URL},
              pywt: subset()[pywt], UV_NAME: UV_PIN}
    accounted = SIZES.keys() | UNKNOWN_SIZE
    unaccounted = sorted(inputs.keys() - accounted)
    unmatched = sorted(accounted - inputs.keys())
    need(len(lock["archives"]) == 18 and not unaccounted and not unmatched
         and sum(SIZES.values()) == 553854704,
         f"changed public input accounting: unaccounted={unaccounted}; unmatched={unmatched}")
    return inputs


def new_transfer_ledger():
    return {}


def common_asset_names():
    sys.path.insert(0, str(ROOT / "docs/lx-offline/legacy-native-api-closure/pywt-ci"))
    from compile_one import subset
    return frozenset(subset()) | {upstream_source.NAME}


def fetch(cache, selected=None, completed=None):
    inputs = public_inputs()
    selected = set(inputs if selected is None else selected)
    completed = new_transfer_ledger() if completed is None else completed
    need(selected and selected <= inputs.keys() and not selected & completed.keys()
         and completed.keys() <= inputs.keys() and upstream_source.NAME in selected | completed.keys()
         and all(type(v) is int and 0 < v < TRANSFER and
                 (n in UNKNOWN_SIZE or v == SIZES[n]) for n, v in completed.items()),
         "invalid or repeated public asset selection")
    # Reject a nonmatching Git tree before downloading any of the remaining assets.
    # The new transport replaces the old upstream tar in exactly one input slot.
    standard = build_opener(ProxyHandler({}), Redirect())
    canonical = build_opener(ProxyHandler({}), CommitArchiveRedirect())
    remaining = TRANSFER - sum(completed.values())
    waiting = sum(size for name, size in SIZES.items() if name not in completed)
    need(remaining > waiting, "no remaining transfer allowance")
    for name in sorted(selected, key=lambda n: (n != upstream_source.NAME, n not in UNKNOWN_SIZE, n)):
        pin = inputs[name]
        is_source = name == upstream_source.NAME
        opener, valid = ((canonical, upstream_source.endpoint) if is_source else (standard, allowed))
        known = SIZES.get(name)
        waiting -= known or 0
        allowance = remaining - waiting
        need(allowance > (known or 0) and valid(pin["url"]) and
             (is_source or re.fullmatch("[0-9a-f]{64}", pin["sha256"])),
             f"invalid transfer pin or budget for {name}")
        req = Request(pin["url"], headers={"User-Agent": "LX-PyWavelets-Cold-CI", "Accept-Encoding": "identity"})
        with opener.open(req, timeout=45) as r:
            need(r.status == 200 and valid(r.geturl()), f"invalid archive response: {name}")
            n = r.headers.get("Content-Length")
            if n is not None:
                need(n.isascii() and n.isdigit() and 0 < int(n) < allowance
                     and (known is None or int(n) == known), f"invalid archive length: {name}")
            if is_source:
                count, receipt = copy_committed(r, cache / name, allowance)
            else:
                count = copy_pinned(r, cache / name, pin["sha256"], allowance, known)
            if n is not None:
                need(count == int(n), f"archive length mismatch: {name}")
        remaining -= count
        if is_source:
            with (cache / upstream_source.RECEIPT).open("x") as ingress:
                json.dump(receipt, ingress, sort_keys=True)
            print(json.dumps(receipt, sort_keys=True), flush=True)
        else:
            print(f"public input {name} {count} bytes SHA-256 {pin['sha256']}", flush=True)
        completed[name] = count
    print(f"fixed build archives {len(completed)}/{len(inputs)}, "
          f"{TRANSFER-remaining}/{TRANSFER} body bytes; no retries", flush=True)


def fetch_guarded(cache, selected, ledger, deadline, network_left):
    limit = min(network_left, budget(deadline, BASELINE_RESERVE + PYWT_RESERVE))
    need(limit > 0, "cumulative transfer time exhausted")

    def alarm(_sig, _frame):
        raise TimeoutError("public archive acquisition exceeded its time limit")

    prior = signal.signal(signal.SIGALRM, alarm)
    started = time.monotonic()
    signal.setitimer(signal.ITIMER_REAL, limit)
    try:
        fetch(cache, selected, ledger)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)
    return network_left - (time.monotonic() - started)


def verify_common_product(product):
    object_file, record_file = (product / n for n in ("c-common.o", "common-receipt.json"))
    need(product.is_dir() and not product.is_symlink() and object_file.is_file()
         and not object_file.is_symlink() and record_file.is_file() and not record_file.is_symlink(),
         "missing preflight object or receipt")
    size = object_file.stat().st_size
    max_common_bytes = 128 * 1024  # Same as the dedicated fixed-object validator.
    need(0 < size <= max_common_bytes and 0 < record_file.stat().st_size <= max_common_bytes,
         "unbounded preflight output")
    with record_file.open("rb") as f:
        receipt = json.loads(f.read(max_common_bytes + 1))
    with object_file.open("rb") as f:
        data = f.read(size + 1)
    need(isinstance(receipt, dict) and receipt.get("schema") == "lx.pywt.common-object/v1"
         and receipt.get("state") == "one_pinned_c_common_object" and receipt.get("linking") is True
         and type(receipt.get("object_bytes")) is int and receipt["object_bytes"] == len(data) == size
         and receipt.get("object_sha256") == sha256(data).hexdigest(), "changed c-common preflight output")
    from preflight_common import require_receipt
    need(require_receipt(product) == receipt, "changed c-common receipt during verification")
    return receipt


def trial_ingress(root, env, deadline, initial, scoped_common):
    inputs = set(public_inputs())
    first = common_asset_names()
    need(upstream_source.NAME in first and len(first) == 9 and len(inputs - first) == 12
         and first < inputs, "unexpected common/remaining public asset partition")
    ledger = new_transfer_ledger()
    cache = root / "downloads"
    network_left = fetch_guarded(cache, first, ledger, deadline, 160)
    seconds = min(COMMON_CUTOFF, budget(deadline, BASELINE_RESERVE + PYWT_RESERVE))
    phase("preflight-c-common", scoped_common(seconds), root, env, seconds, initial)
    verify_common_product(root / COMMON_PRODUCT)
    # Refuse to begin the heavier remaining work if even the observed cold time
    # plus the existing reference/link/read reserve cannot fit.
    remaining_ingress_window = budget(deadline, BASELINE_RESERVE + PYWT_RESERVE + COLD_OBSERVED_WINDOW)
    need(remaining_ingress_window >= 12, "not enough time for the remaining fixed material and cold work")
    fetch_guarded(cache, inputs - first, ledger, deadline, min(network_left, remaining_ingress_window))
    need(ledger.keys() == inputs, "fixed public asset acquisition not complete")


def prepare_uv(wheel, dest):
    need(wheel.stat().st_size == SIZES[UV_NAME] and digest(wheel) == UV_PIN["sha256"], "changed official uv wheel")
    with ZipFile(wheel) as z:
        candidates = [x for x in z.infolist() if x.filename.endswith(".data/scripts/uv")]
        need(len(candidates) == 1 and 0 < candidates[0].file_size < 128 * MIB,
             "official wheel does not have one bounded uv executable")
        with z.open(candidates[0]) as source, dest.open("xb") as output:
            signature = source.read(20)
            need(signature.startswith(b"\x7fELF\x02\x01") and signature[18:20] == b"\x3e\x00",
                 "uv is not an x86-64 Linux ELF executable")
            output.write(signature)
            shutil.copyfileobj(source, output)
    dest.chmod(0o700)
    version = subprocess.check_output([dest, "--version"], text=True, timeout=8)
    need(version.split()[:2] == ["uv", "0.13.15"], "official uv version did not match")
    print(version.strip(), flush=True)


def approved_environment(env):
    expected = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": "Unjuno/Lx",
                "GITHUB_EVENT_NAME": "pull_request", "GITHUB_RUN_ATTEMPT": "1",
                "RUNNER_ENVIRONMENT": "github-hosted"}
    return all(env.get(k) == v for k, v in expected.items())


def memavailable():
    raw = Path("/proc/meminfo").read_text()
    return int(re.search(r"^MemAvailable:\s+([0-9]+)\s+kB$", raw, flags=re.M)[1]) * 1024


def space(root):
    return shutil.disk_usage(root).free


def check_space(root, initial, growth):
    now = space(root)
    need(now >= GIB and initial - now <= growth, "disk floor or growth limit reached")
    need(memavailable() >= 512 * MIB, "host RAM floor reached")


def budget(deadline, reserve=0):
    remaining = int(deadline - time.monotonic()) - reserve
    need(remaining > 0, "absolute CI deadline or downstream reserve exhausted")
    return remaining


def phase(name, args, root, env, seconds, initial, *, growth=8 * GIB):
    need(seconds > 0, f"{name}: no time left before launch")
    check_space(root, initial, growth)
    print(f"phase={name} wall_limit_s={seconds} free_bytes={space(root)}", flush=True)
    started = time.monotonic()
    with subprocess.Popen(list(map(str, args)), cwd=ROOT, env=env, start_new_session=True) as p:
        try:
            while True:
                check_space(root, initial, growth)
                left = seconds - (time.monotonic() - started)
                need(left > 0, f"{name}: phase time limit")
                try:
                    rc = p.wait(timeout=min(left, 2))
                except subprocess.TimeoutExpired:
                    continue
                need(rc == 0, f"{name}: exit {rc}")
                break
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
    print(f"phase={name} passed elapsed_s={time.monotonic()-started:.3f}", flush=True)


def verify_reference(out):
    for name, (size, sha) in PINS.items():
        f = out / name
        need(f.is_file() and f.stat().st_size == size and digest(f) == sha,
             f"baseline runtime differs or absent: {name}")


def checked_recovery_bytes(path, source_root, size, expected):
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(source_root.resolve()),
         f"missing or unsafe public recovery input: {path.name}")
    with path.open("rb") as stream:
        content = stream.read(size + 1)
    need(len(content) == size and sha256(content).hexdigest() == expected,
         f"changed public recovery input: {path.name}")
    return content


def make_public_ode_view(checkout, helper, view):
    """Copy only the tracked v38 material and the exact old recovery script."""
    original = checked_recovery_bytes(helper, helper.parent, 6_166, upstream_source.HISTORICAL_RECOVER_SHA)
    manifest = checked_recovery_bytes(checkout / RECOVERY_MANIFEST, checkout, 8_064,
        "4bed74173e37a69c2c0d631003db36817266df99b0187157421dda1a793098b0")
    loader = checked_recovery_bytes(checkout / V43_LOADER, checkout, 6_570,
        "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5")
    spec = json.loads(manifest)
    parts = spec["parts"]
    need((spec["schema"], spec["site_release"], len(parts)) == (1, "v38", 50),
         "wrong public ODE recovery manifest")
    view.mkdir(mode=0o700)
    def save(rel, content):
        dst = view / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("xb") as stream:
            stream.write(content)
    save(upstream_source.RECOVER_REL, original)
    save(RECOVERY_MANIFEST, manifest)
    save(V43_LOADER, loader)
    for i, pin in enumerate(parts):
        name = f"v38.tar.gz.part-{i:03}"
        size = pin["bytes"]
        need(pin["name"] == name and type(size) is int and 0 < size <= 720000,
             "wrong ordered public recovery part")
        relative = Path("recovery/parts") / name
        save(relative, checked_recovery_bytes(checkout / relative, checkout, size, pin["sha256"]))


def verify_public_ode_before_fetch(work, *, checkout=ROOT, helper=HISTORICAL_RECOVERY):
    view = work / upstream_source.ODE_RECOVERY_VIEW
    make_public_ode_view(checkout, helper, view)
    # Runs the original publication's exact ODE reconstruction and gzip pin,
    # in this runner's chosen Python/zlib, before the fixed build downloads.
    # No fresh-output argument: recovery runs in memory and emits only hashes.
    subprocess.run([sys.executable, "-IB", str(view / upstream_source.RECOVER_REL), str(view)],
                   check=True, timeout=35)
    print("public ODE preflight passed: exact script, 52 tracked files, raw ODE ZIP and gzip", flush=True)


def locked_scope(parent_netns):
    need(os.readlink("/proc/self/ns/net") != parent_netns, "network isolation was not applied")
    group = (line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines() if line.startswith("0::"))
    cgroup = Path("/sys/fs/cgroup") / next(group).lstrip("/")
    need((cgroup / "memory.max").read_text().strip() == str(8 * GIB) and
         (cgroup / "memory.swap.max").read_text().strip() == "0",
         "8 GiB build memory guard was not applied")


def offline(root, initial, node, env, deadline):
    cache = root / "downloads"
    common = root / COMMON_PRODUCT
    verify_common_product(common)
    prepare_uv(cache / UV_NAME, root / "bin/uv")
    py = sys.executable
    verified_view = root / upstream_source.ODE_RECOVERY_VIEW
    # Reject host compression or incomplete public checkout before committing to
    # the expensive cold stage, not after relinking. No relaxed ZIP admission.
    phase("early-baseline-python-zip", [py, "-IB", HIGH / "prepare_public_python.py", "--public-checkout", verified_view,
          "--scipy-source-tar", cache / "scipy-1.18.1.tar.gz"], root, env,
          min(90, budget(deadline, BASELINE_RESERVE + PYWT_RESERVE)), initial)
    bench, baseline = root / "workbench", root / "baseline"
    cpus = sorted(os.sched_getaffinity(0))[:2]
    need(len(cpus) == 2, "two logical CPUs required for the cold guard")
    scope_before = space(root)
    need(budget(deadline, BASELINE_RESERVE + PYWT_RESERVE) >= COLD_OBSERVED_WINDOW,
         "not enough time for the observed cold workbench window")
    phase("cold-workbench", ["taskset", "-c", ",".join(map(str, cpus)), py, "-IB", HERE / "upstream_source.py",
          cache / upstream_source.NAME, cache, ROOT, bench, "--public-recovery-view", verified_view],
          root, env, budget(deadline, BASELINE_RESERVE + PYWT_RESERVE), max(initial, scope_before + 3 * GIB))
    need(scope_before - space(root) <= 5 * GIB, "cold workbench grew beyond 5 GiB")
    # Correct only the known thin-member identity before the unchanged 315-path gate.
    phase("exact-fortranobject-identity", [py, "-IB", HERE / "repair_fortranobject_identity.py",
          bench, HIGH / "normalize_native.py"], root, env,
          min(30, budget(deadline, BASELINE_RESERVE + PYWT_RESERVE)), initial)
    # rebuild_cold.py runs the 315-path audit before its link; reuse it instead
    # of running the expensive audit/recovery twice.
    phase("exact-reference-link", [py, "-IB", HIGH / "rebuild_cold.py", bench, "--cold-pins", "--rebuild", baseline],
          root, env, budget(deadline, PYWT_RESERVE), initial)
    verify_reference(baseline)
    print("reference WASM and stdlib byte-identical; no scientific guest has started", flush=True)
    # These exact temp WATs are no longer inputs; retain the admitted baseline pair and log.
    for name in ("unmetered.wat", "metered.wat"):
        (baseline / name).unlink()
    product = root / "pywt"
    phase("pywt-static-link", [py, "-IB", HERE / "link_old1d.py", bench, baseline,
                              cache / "pywavelets-1.8.0.tar.gz", product, "--preflight-common", common],
          root, env, budget(deadline, GUEST_RESERVE), initial)
    phase("old-1d-wasi-then-archive-reads", [node, "--wasm-max-mem-pages=1536", HERE / "run_archived_old1d.mjs",
          "run", product, bench / "public-ode", root / "proof"], root, env,
          min(GUEST_RESERVE, budget(deadline)), initial)


def installed_python():
    cache = os.environ.get("RUNNER_TOOL_CACHE")
    choices = []
    if cache:
        choices.append(Path(cache) / "Python/3.12.16/x64/bin/python3.12")
    choices.append(Path(sys.executable))
    for p in choices:
        if not p.is_file():
            continue
        lib = str(p.parent.parent / "lib")
        status = subprocess.run([p, "-IB", "-c",
            "import sys,zlib; print('.'.join(map(str,sys.version_info[:3])), zlib.ZLIB_RUNTIME_VERSION)"],
            text=True, capture_output=True, timeout=8, env={**os.environ, "LD_LIBRARY_PATH": lib})
        if status.returncode == 0 and status.stdout.split()[0] == "3.12.16":
            print("reference compression host:", status.stdout.strip(), "(ZIP SHA remains decisive)", flush=True)
            return p, lib
    raise ValueError("CPython 3.12.16 is not preinstalled; no extra download")


def installed_node():
    choices = []
    x = shutil.which("node")
    if x:
        choices.append(Path(x))
    path = os.environ.get("RUNNER_TOOL_CACHE")
    if path:
        choices.extend(sorted(Path(path).glob("node/24.*/x64/bin/node"), reverse=True))
    for p in choices:
        if p.is_file() and subprocess.check_output([p, "--version"], text=True, timeout=5).startswith("v24."):
            return str(p.resolve())
    raise ValueError("Node 24 is not preinstalled; no extra download")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("--offline", metavar="PARENT_NETNS")
    p.add_argument("--check-scope", metavar="PARENT_NETNS")
    p.add_argument("--common-scope", metavar="PARENT_NETNS")
    p.add_argument("--initial-free", type=int)
    p.add_argument("--node")
    p.add_argument("--deadline", type=float)
    args = p.parse_args()
    root = args.work.resolve()
    need(" " not in str(root), "work path must be space-free")
    if args.check_scope:
        locked_scope(args.check_scope)
        verify_public_ode_before_fetch(root)
        return
    if args.common_scope:
        locked_scope(args.common_scope)
        cpus = sorted(os.sched_getaffinity(0))[:2]
        need(len(cpus) == 2, "two logical CPUs required for common preflight")
        subprocess.run(["taskset", "-c", ",".join(map(str, cpus)), sys.executable, "-IB",
                        HERE / "preflight_common.py", root / "downloads", root / COMMON_PRODUCT],
                       check=True)
        return
    if args.offline:
        locked_scope(args.offline)
        offline(root, args.initial_free, args.node, dict(os.environ), args.deadline)
        return
    need(approved_environment(os.environ) and platform.machine() == "x86_64", "not the selected public CI attempt")
    pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    need(pr["action"] == "labeled" and pr["label"]["name"] == LABEL and
         pr["pull_request"]["number"] == 206 and pr["pull_request"]["head"]["repo"]["full_name"] == "Unjuno/Lx",
         "not the same-repo explicit PyWavelets label")
    need(root.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()), "use an isolated runner temporary directory")
    wall_now = time.time()
    deadline = time.monotonic() + min(2380, min(APPROVAL_END,
        int(os.environ["LX_PYWT_DEADLINE_EPOCH"])) - wall_now)
    budget(deadline, BASELINE_RESERVE + PYWT_RESERVE)
    initial = space(root.parent)
    need(initial >= 9 * GIB and memavailable() >= 9 * GIB, "require 9 GiB available disk and RAM up front")
    for exe in ("sudo", "systemd-run", "unshare", "runuser", "taskset", "make", "patch", "tar", "shasum"):
        need(shutil.which(exe) is not None, f"missing preinstalled host tool: {exe}")
    node = installed_node()
    python, lib = installed_python()
    root.mkdir()
    for name in ("downloads", "home", "tmp", "bin"):
        (root / name).mkdir()
    ns = os.readlink("/proc/self/ns/net")
    env = {"PATH": os.pathsep.join((str(root / "bin"), str(python.parent), os.environ["PATH"])),
           "LD_LIBRARY_PATH": lib, "HOME": str(root / "home"), "TMPDIR": str(root / "tmp"),
           "LANG": "C", "LC_ALL": "C", "TZ": "UTC", "TERM": "dumb",
           "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "UV_OFFLINE": "1",
           "PIP_NO_INDEX": "1", "GIT_TERMINAL_PROMPT": "0"}
    def ci_scope(limit=None):
        cap = budget(deadline)
        if limit is not None:
            cap = min(cap, limit)
        return ["sudo", "-n", "systemd-run", "--scope", "--quiet", "-p", "MemoryMax=8589934592",
                "-p", "MemorySwapMax=0", "-p", f"RuntimeMaxSec={cap}", "unshare", "--net", "--",
                "runuser", "-u", pwd.getpwuid(os.getuid()).pw_name, "--preserve-environment", "--", "/usr/bin/env", "-i",
                *(f"{k}={v}" for k, v in env.items()), python, "-IB", __file__, root]
    # Verify isolation, input identities, and exact ODE compression before ingress.
    phase("sandbox-and-public-ode-preflight", [*ci_scope(), "--check-scope", ns], root, env,
          min(60, budget(deadline, BASELINE_RESERVE + PYWT_RESERVE)), initial)
    trial_ingress(root, env, deadline, initial, lambda cap: [*ci_scope(cap), "--common-scope", ns])
    phase("offline-build-and-proof", [*ci_scope(), "--offline", ns, "--node", node, "--initial-free", initial,
                                     "--deadline", deadline], root, env, budget(deadline), initial)


if __name__ == "__main__":
    main()
