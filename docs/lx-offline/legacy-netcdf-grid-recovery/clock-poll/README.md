# Bounded WASI Preview 1 clock polling (portable local helper)

This original helper implements only one clock subscription in `poll_oneoff`. It is not a general WASI poll implementation. It does not open, read, write or poll host file descriptors or sockets, and must not be used to grant additional rights. The caller's existing capability-denial function supplies the return code and diagnostic policy.

The Preview 1 ABI is a 48-byte subscription, 32-byte event and four-byte returned event count, using the clock subscription layout specified by the [WASI snapshot-01 documentation](https://raw.githubusercontent.com/WebAssembly/WASI/snapshot-01/phases/snapshot/docs.md#poll_oneoff) and [wasi-libc ABI header](https://raw.githubusercontent.com/WebAssembly/wasi-libc/main/libc-bottom-half/headers/public/wasi/wasip1.h). Only realtime and monotonic clock IDs and the absolute-time flag are supported. Non-overlapping naturally aligned guest-memory ranges are required. Events and the count are written only after the selected clock reaches its deadline; failures leave output untouched. The caller must provide a nonshared linear-memory ArrayBuffer.

The helper bounds each requested/monitored wait to 100 ms and cumulative requested/monitored waits to 500 ms; it also bounds attempts, iterations and pause requests. It may use a host-private four-byte Atomics.wait buffer when available, otherwise uses a finite monitored fallback. A clock rollback, stall or measured overshoot fails closed. OS scheduling can overshoot the monitored bound; a separate execution watchdog remains required. Neither guest memory nor host file descriptors are shared through the private wait buffer.

Integration sketch (adapt names to your own independently reviewed WASI host):

```js
import { makeL77ClockPoll, POLL_REASONS } from './l77-clock-poll.mjs';

const clockPoll = makeL77ClockPoll(
  () => wasi.inst.exports.memory.buffer,
  reason => deny('poll_oneoff', ERRNO_NOTCAPABLE, reason),
);
put('poll_oneoff', clockPoll);
```

Keep the original host's denial conditions, error code, failed-result policy, and all other import rights unchanged. If the host records denial reasons, join the finite `POLL_REASONS` enum without recording raw guest pointers, file descriptors, user data or paths. Remove only the prior always-denied `poll_oneoff` entry. This does not authorize FD polling or imply full WASI conformance.

Run the standalone source tests with a compatible Node runtime:

```sh
node --test test-clock-poll.mjs
```

They use synthetic guest-memory buffers and clock injection, plus measured short waits on the actual host monotonic clock. They do not instantiate WebAssembly or execute a scientific calculation. Existing runtime adapters, vendor shims, private assets, private receipt material and provider-specific code are not included. Publication is limited to this originally authored helper, tests and integration guidance; repository licensing is to be applied by the owner. No browser, hosted deployment, or formal Site execution is claimed by these tests.
