# Source reconstruction change record

This is an explicit, finite ordinary H₂ WASIp1 source reconstruction recipe, not an upstream PySCF or libcint release. The target byte identities are preserved for the independently measured compile-only candidate. It changes only the named source roles below. The complete source trees, private source files, native objects and linked runtime are not distributed here.

## PySCF 2.8.0 (fixed upstream commit)

- `pyscf/__config__.py`: explicit owner-static/read-only profile, genuine synchronous behavior; no ambient writable temporary-file route for this profile.
- `pyscf/lib/misc.py`: explicit read-only/no-write route and genuine finite static library lookup; ordinary nonprofile behavior remains.
- `pyscf/lib/numpy_helper.py`: correct the measured finite static provider restype for the three selected routes; ordinary behavior retained.
- `pyscf/scf/_vhf.py`: use the actual finite static provider address in the explicit profile rather than unconditional dynamic `dlsym`.
- `pyscf/ao2mo/_ao2mo.py`, `pyscf/ao2mo/addons.py`: defer genuine unavailable optional native AO2MO loading until real use; no fabricated library or result.
- `pyscf/gto/ecp.py`: defer the actual optional native ECP cache-size lookup until use; ordinary pure core-configuration logic is retained.
- `pyscf/lib/gto/fill_int2e.c`: correct the genuine no-prescreen callback declaration to the actual four-argument type, preserving its return behavior.
- `pyscf/lib/config.h.in` → selected `config.h`: reproduce only the exact historical template substitution, not a new CMake configure.

The seven existing Apache opening copyright/license headers of the modified stock files are preserved. The original `__config__.py` does not contain a separate opening header; the upstream fixed-source repository's LICENSE and NOTICE are retained.

## libcint 6.1.1 (fixed upstream commit)

- `include/cint.h.in` → selected `include/cint.h`: reproduce only the four measured historical template substitutions.
- `src/config.h.in` → selected `build/src/config.h`: reproduce only the five measured historical template substitutions. The F12-OFF candidate compilation flags are a separate profile; this header is not proof that the prior full F12 configuration or project feature set was rebuilt.

## Rights and limitations

The original public PySCF Apache License 2.0 and NOTICE and the original libcint BSD-2-Clause license text accompany this source reconstruction recipe. These files retain their upstream contents. Do not remove applicable copyright or attribution. Exact private local reconstructed source bytes are not a release package. Any distribution of modified source files must prominently identify modifications as required by applicable licenses; additional third-party source and binary notice checks remain separate. The six remaining private authored/registry/CTS source prerequisites have not been included or licensed through this recipe. No source import, native compile, linking, scientific runtime or Sites activation is implied.
