# Second attempt: actual compile boundary

Adding the five pinned upstream provider translation units triggered compile failure before linking. The observed chain was `common.cc:14` → `random.h:22` → `collective/broadcast.h` → `comm.h` → `loop.h` → `socket.h:341`; the first diagnostic was undeclared `SO_ERROR`, followed by other unsupported socket constants/functions. No diagnostic from `logging.cc` established that file as the first blocker. Original compiler stderr SHA-256: `2ae1140d5767e7f105c8c2b141a55c846a7a498cc09b08d555228051cab023b4` (private build paths omitted here).

The linker never ran, so this does not resolve the previous nine missing symbols. No binary, guest or hosted claim.
