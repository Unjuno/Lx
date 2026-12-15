(module
  ;; Wasmtime's --preload initializes the reactor before running this command.
  (import "guest" "run" (func $run (result i32)))
  (import "wasi_snapshot_preview1" "proc_exit" (func $exit (param i32)))
  (func (export "_start") call $run call $exit))
