#!/usr/bin/env bash
# Prepare independent source ZIPs. No source imports or network access.
set -euo pipefail
if [[ $# -ne 3 ]]; then
  printf 'usage: bash prepare.sh PINNED_LX_BUNDLER TAGGED_BARE_REPOS NEW_ARCHIVE_DIR\n' >&2
  exit 2
fi
source_dir="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
bundler="$1"
if [[ $(git hash-object -- "$bundler") != 7a8b80569a61f52a6c81b4934392379acf5bfa70 ]]; then
  printf 'LX bundle compiler differs from the pinned reader at 264763f\n' >&2
  exit 2
fi
if [[ -e "$3" || -L "$3" ]]; then
  printf 'output directory already exists\n' >&2
  exit 2
fi
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
cp -- "$bundler" "$scratch/build_sources.py"
cp -- "$source_dir/source-lock.json" "$scratch/source-lock.json"
GIT_NO_LAZY_FETCH=1 python3 -I -S -B "$scratch/build_sources.py" "$2" "$3"
