# Bounded triangle-to-VTU application for LX

This application accepts numeric mesh JSON, uses the genuine pinned meshio 5.3.5
VTU-only code to write **and reopen** the mesh, and saves `mesh-vtu` as a named
artifact. The original Linux triangle and a changed four-vertex/two-cell
input use the same implementation. The format is compressed binary VTU; input
is never XML or Python code. Download the artifact as `mesh.vtu`.

The unchanged owner-only LX Project API already provides dataset storage,
execution, receipt lookup, and result retention. This folder adds the actual
mesh input/VTU application, one-command request preparation, and checked result
retrieval. It does not provide account credentials, a job-submission daemon,
or arbitrary package installation.

## Existing Project route; no new deployment needed for this interface

1. Obtain the 13 pinned source files of [meshio v5.3.5](https://github.com/nschloe/meshio/tree/b2ee99842e119901349fdeee06b5bf61e01f450a).
   Generate the original data-only [VTU source profile](../../../../docs/lx-offline/meshio-vtu/README.md)
   with the reviewed builder:
   `python3 -IB docs/lx-offline/meshio-vtu/build.py MESHIO_SOURCE PROFILE.zip`.
   The exact profile contains the upstream LICENSE and known VTU-only changes.
2. From the repository root, run
   `python3 -IB sites/l1/examples/mesh-vtu-app/prepare_project.py PROFILE.zip MESH.json NEW_LOCAL_DIR --request-id NEW_ORIGINAL_ID`.
   See [original](fixtures/legacy-triangle.json) and [changed](fixtures/two-triangles.json)
   inputs. The command writes no Site state and performs no network calls.
3. After verifying the target owner-only LX runtime and confirming a single
   authorized execution, use the existing `runner_dataset_put` twice with
   the generated numbered 01 and 02 argument files. Compare the returned
   SHA-256/dataset IDs with `manifest.json`. Send 03 to
   `runner_project_run` once. The data digest, length, and named input bind
   the exact submitted bytes.
4. Preserve the original job ID and acknowledgement's execution fingerprint.
   Use [the checked reader](read_named_vtu.mjs) with an authorized MCP adapter:
   `readNamedVtu(adapter, {jobId, expectedFingerprint, projectId})`.
   It checks the job, attempt, archival opt-in, named output and every range
   before returning complete bytes. Persist the returned `bytes` as
   `mesh.vtu`. When the acknowledgement is lost, read the same request
   receipt without dispatch or resend; automatic artifact recovery requires
   the original fingerprint. Missing or ambiguous identity is a stop, not
   permission to submit another job.

The schema is `lx.meshio.vtu/v1`; three to 64 vertices, one to 96 unique
nondegenerate triangles, and one finite temperature per vertex, with bounded
numeric components. An input or output above 64 KiB is refused. Preparation
checks actual inline request size against the current 104 KiB MCP envelope
with a 32-character request ID allowance. These are input bounds, not a
guarantee of resource usage for every mesh. The old Linux scratch path is
replaced by in-memory XML and the ordinary named output channel, not a
general writable filesystem.

## Optional direct owner Tool candidate

The existing Project route above does not rely on this addition. An optional
local add-on registers `runner_meshio_vtu` so a caller can send the same
numeric JSON **without** building and uploading a project independently.
[The adapter](mesh-vtu-route.mjs) validates typed input and creates an immutable
Project, then calls the existing dataset/project methods once each with the
same request ID, standard fuel limits, and archival mode. Authorization, job
slots, old receipts, storage binding and result APIs are unchanged. It does
not add a login, credentials, external network request, or resend logic.

This is a portable example adapter, not a Site installer. A separate
owner-only integration and release review is required before it can become
an available Site tool. No deployed-L1 success or real object-store
retention is implied here.

## Independent file check

The standard-library [file oracle](verify_vtu_result.py) checks the named
output against all submitted geometry, connectivity and temperatures:
`python3 -IB sites/l1/examples/mesh-vtu-app/verify_vtu_result.py MESH.json < mesh.vtu`.
Use the small outputs produced by this application, not untrusted arbitrary
VTU XML. A separate local evidence record distinguishes actual WASI operations
from simulated storage and the unchanged production Site.

## Observed local feature checks

With the existing Project API, both mesh inputs ran on real local metered
WASI and produced the artifacts below. The optional owner-tool candidate
produced byte-identical files through the same Project receiver. The old
receiver does not expose that optional direct tool.

| Input | Artifact | Checked |
| --- | --- | --- |
| Original 3 points / 1 triangle | 955 bytes | 17 values; temperature sum 6 |
| Changed 4 points / 2 triangles | 983 bytes | 26 values; temperature sum 13.5 |

In each recorded local job, a second request after a **simulated** 24-hour
advance returned the same job/attempt and complete result, with no new
execution or read-side writes. The acknowledgement had been captured; no
production fault was induced. See [verification evidence](functional-evidence.json)
and [the changed input on the existing Project route](project-changed-evidence.json).
These are local proofs, not new deployed LX or separate authenticated-client
observations. The existing Project route does not require the optional add-on.
