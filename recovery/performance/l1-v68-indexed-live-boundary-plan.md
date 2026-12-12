# L1 v68: hosted indexed transfer boundary test plan

Status: plan only, no hosted payload uploaded by this step. Compare simulated 256 MiB boundary coverage with the much smaller live test. No claim about 256 MiB hosted or larger inputs.

## Preconditions

- Open only the existing owner-only L1 with verified runtime build a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf. The actual L1 capability manifest advertises indexed transfer above 8,388,608 B, maximum 268,435,456 B, block 4,194,304 B and guest ranges up to 262,144 B. Native authenticated MCP was readable and the existing owner service credential is configured; raw HTTP acceptance hasn't been measured in this plan step.
- Use the **existing documented Sites owner service authorization** for the exact verified L1 origin; refuse redirects. Do not copy cookies, create/rotate a credential, use another origin or publish any authorization. The upload key is a fresh local secret independent of the Site credential. Pass only its SHA-256 in MCP; raw chunk calls carry the key as specified by the existing `recovery/v64/README.md` protocol.

## Fixed case and acceptance

1. Build exactly 8,388,625 B locally using Python's `hashlib.shake_256(b"Lx-v68-index-20261212-fixture-v1").digest(8388625)`. Record total and three different chunk SHA-256 values (4,194,304; 4,194,304; 17 bytes). This is synthetic, with no user inputs or manifests copied.
2. Start one `runner_transfer_stream_start` using a fresh stable request identifier, expected byte count and file digest. Require `transport=indexed`, block size as above, and confirmed position 0. Do not switch to an alternate Site, transport, or new reservation if something looks ambiguous.
3. Authorized binary PUT to `/api/dataset-chunk/UPLOAD_ID/OFFSET_BYTES` at offset 0. End the sending client after confirming the first PUT. A new client loads only the local reservation values and calls `runner_transfer_status`; it must see offset 4,194,304. Resume from that offset, then send the short final block. Keep a redacted list of sent offsets and validate the monotonic sequence. This is a client restart test, not an injected server fault nor a claim of a lost successful response.
4. Finish once, verify the content-addressed dataset ID, bytes and digest. Call authenticated `runner_transfer_read` for small ranges; compare one range straddling the 4 MiB boundary and the exact last 17 B with the local data. Also check a verified range through the guest if the native dataset-run contract is available, and treat that as a separate check.
5. Stop if possible authorization denial, hash mismatch, unexpected offset, unknown remote state, or another test is using the reservation. Do not print credentials, the upload key, signed URLs, or actual account identifiers. Report completion only with evidence; record any undecidable stage separately. No auto cleanup/deletion, no settings/deployment changes, and no inference about time or large model support.
