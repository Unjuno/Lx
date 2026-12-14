#!/usr/bin/env bash
set -euo pipefail
LX_TEST_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$LX_TEST_ROOT/dispatch"
python3 -m unittest -v \
  test_native_jobs test_native_bundles test_native_lifecycle \
  test_native_cli test_native_setup test_workflow_plan test_workflow_journal test_native_stream test_linux_cpu test_linux_cpu_science test_linux_cpu_engineering test_lx_local test_lx_cpu_release test_linux_cpu_analysis
