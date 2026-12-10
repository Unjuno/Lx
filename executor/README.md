# L1 hosted job queue + external Python executor

The existing, owner-only L1 Site stores submissions and results. Submit with
`runner_submit(language="python")`; its dispatch is `external_python_runner`.
An authorized worker looks for a queued ID via `runner_next_python`, claims it
with `runner_claim_python`, passes the returned code and inputs to
`python3 executor/run_python.py` as JSON on stdin, and calls
`runner_finish_python` with the same job ID and short-lived result lease.
The user-facing `runner_status` and `runner_result` don't execute or modify jobs.

The adapter requires Linux user namespaces, Bubblewrap and libseccomp. It
clears environment, mounts only a curated read-only CPython/system-library
runtime and the individual job, limits time/output/temporary storage, and
blocks socket creation and subprocess creation. It fails closed if setup
fails. Packages must be installed in the trusted runtime image in advance;
not via job code. Test on the deployment environment before accepting
untrusted input. The Python code does not run inside Sites, and this source
tree does not provision or launch an always-on worker.
