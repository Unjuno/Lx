# A4: disconnected, native terminal unresolved

A4 started once after explicit exclusive GO and verified remote start `aa200e967f1c7f39b75f39fdb54b062757ce67f8`. The source-staging, compiler and inspector pins matched, and the initial memory/scratch gates admitted. The last positively read native order showed units 000–070 completed and TU 071 (`src/metric/elementwise_metric.cc`) current. The corrected allgather/span TU was among those completed.

The environment subsequently disconnected. The same command session reported failed recovery after 45 seconds. A read-only journal query returned environment_offline 409. When a new mount was reachable, neither the A4 exact journal directory nor its exact scratch path was visible. No terminal, result artifact, or compiler/linker exit status was recovered; the tool transport failure is not a native terminal. The 720 s cap was configured, but exit or cancellation was not observed independently.

Disposition: **UNCERTAIN; do not retry, do not claim ABI or completion, do not instantiate a guest**. Investigate the original executor/journal read-only, or obtain a separately authorized and distinguishable future attempt only after work termination can be established.
