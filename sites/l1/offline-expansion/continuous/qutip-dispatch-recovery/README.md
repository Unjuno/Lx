# QuTiP dispatch object-only reconstruction

Fresh attempt identifier: `lx-qutip-dispatch-recovery-journal-1`. This was a new reconstruction, not proof the lost historical object was reproduced. [Recovery source pins](../OFFLINE-RECOVERY-CHECKPOINT.md) identify unchanged QuTiP 5.2.0 inputs from `d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077`.

The worker recorded one exclusive, synchronized start and a terminal result. Cython, Clang and the symbol check each exited 0. The resulting WASI relocatable object was 337,144 bytes, SHA-256 `97173929635c4d631e3b4bb6102219b78f5c949531a0cc81988b667619d60d79`. It defines `PyInit_dispatch` and contains the `linking`, `reloc.CODE`, and `reloc.DATA` sections. The Cython depfile contained four resolved and hashed entries (original `dispatch.pyx`, original `base.pxd`, and genuine Cython libc/libcpp declarations); the original integer dtype header was pinned separately.

This is a text summary of object-only evidence. `convert` did not run. No native link, guest execution, Python import, public Qobj operation or Sites deployment took place. Object bytes are not distributed with this note.
