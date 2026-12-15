# Parse and round-trip a provenance URI

One local archived WASI call used genuine mdurl 0.1.2 to parse a fixed
synthetic URI as text. Eight parsed fields, UTF-8 percent encodings,
quotes, protected query characters, and raw and encoded round trips
matched the independent oracle. Three deliberately altered verifier
outputs were rejected. No URL was fetched or validated against a server.

Run `python3 -IB verify_receipt.py` to authenticate the records and check
the result without launching a guest. The pinned package bytes come from
the sibling `../rich-sensor/` projection and are not embedded here.
That sibling's projection receipt identifies the exact mdurl metadata
and package members. The exact native-host control matched byte-for-byte.
