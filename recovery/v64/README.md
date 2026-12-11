# L1 v64: raw binary ingress, same private Site

Run `bash recovery/restore-v64.sh PRIVATE_SITE_PROJECT_ID EMPTY_DIRECTORY`.
This rebuilds the source and artifact on top of v63. It does not publish the
Site, reattach the MCP app, or restore private R2 objects or job data. Keep
the same owner-only policy.

1. Generate a 256-bit random upload key and encode it as 64 lowercase hex
   characters. Hash that ASCII string, not the decoded bytes.
2. Call `runner_transfer_stream_start` with a unique request ID, whole
   byte count, whole SHA-256 and the SHA-256 of the upload key. Never submit
   the actual upload key into MCP or put it in a URL or version control.
3. With existing Sites owner authorization, PUT raw `application/octet-stream`
   to `/api/dataset-chunk/UPLOAD_ID/OFFSET_BYTES`. Set `X-L1-Upload-Key` and
   `X-L1-Chunk-SHA256`; send one 1 MiB block at a time, sequentially, allowing
   a shorter last block. Use the documented Sites service header for a
   trusted CLI; do not copy credentials from a browser or expose them.
4. After any uncertain response, call `runner_transfer_status`. Resume
   exactly from the confirmed offset. The upload key expires with the
   upload reservation; do not print or share it.
5. Call `runner_transfer_finish`. The completed object is checked against
   the full SHA-256 during a bounded stream commit and exposed as a
   content-addressed dataset ID only after confirmation. Select up to
   256 KiB per `runner_dataset_run` execution.

The raw path allows up to 8 MiB and the original small Base64 MCP path
remains available. The raw limit is enforced; it is not a claim of
1–2 GB support. R2 source and finalized object bytes are stored separately
from the GitHub code; automatic cleanup of the staging copies is not
implemented. Do not widen the Site audience or store credentials here.
