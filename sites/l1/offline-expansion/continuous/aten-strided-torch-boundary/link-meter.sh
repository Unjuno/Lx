#!/bin/sh
# Run only after scheduler GO. One static link + meter, no guest.
set -eu
sdk=$1; wabt=$2; meter_dir=$3; out=$4
here=$(CDPATH='' cd -- "$(dirname "$0")" && pwd)
check(){ printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check 061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea "$sdk/bin/clang++"
check da22cdb302e8e7ae2dd7ad04896fcd12d4ce2a12237dbb57098ddeb71de4caeb "$here/kernel.o"
check 2b19ddea4bc697e205f143e714c188d7d2e14bebaf3fe29ac4f26ce34d77cfbe "$here/probe.o"
check 38ac16d0773837c2bf5c9f9d2e90e76281da696883b2a7409c6eb3a2539a9741 "$meter_dir/meter.py"
check 975723a4cd09681dde2798d1ba63d52336813257ddb3fe599ef699e2ba58bb37 "$meter_dir/verify_meter.py"
mkdir -m 700 "$out"
printf '{"state":"pending_or_started","guest_calls":0}\n' > "$out/attempt.json"
trap 'rc=$?; printf "{\"stop_observed\":true,\"exit_code\":%s,\"guest_calls\":0}\n" "$rc" > "$out/terminal.tmp"; mv "$out/terminal.tmp" "$out/terminal.json"' EXIT
timeout -k 2s 12s "$sdk/bin/clang++" --target=wasm32-wasip1 "$here/kernel.o" "$here/probe.o" -Wl,--threads=1 -Wl,--strip-all -Wl,--max-memory=16777216 -Wl,--gc-sections -o "$out/raw.wasm"
sh "$meter_dir/meter-once.sh" "$wabt" "$out/raw.wasm" "$out/meter"
python -I -B "$meter_dir/verify_meter.py" "$out/meter" > "$out/meter-verification.json"
sha256sum "$out/raw.wasm" "$out/meter/tree.metered.wasm"
