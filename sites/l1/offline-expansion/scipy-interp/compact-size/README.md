# Compact metered interpolation candidate

The original 33,695,738-byte WASM was reduced to 33,461,406 bytes (93,026 bytes below the historical 32 MiB single-file threshold). The [static record](compact-static.json) confirms the full initial memory matches and all non-data sections are byte-exact, including code, imports, fuel, and memory limits. The only data removed represented zero-filled memory; there are no observable data-segment index references. This size/static evidence is not a numerical result from the compact bytes, packaging validation against a live service, or deployment.
