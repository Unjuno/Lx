# Bounded f64 export: expected refusal

In one archived offline LX WASI run, a 65,536-byte finite float64 fixture would have required an 82,002-byte JSON/Base64 envelope. The configured stdout limit was 4,000 bytes. The guest refused it before the payload print: exit 1, captured stdout 0 bytes, 128,582,664 fuel, 6.239 s. See the frozen terminal receipt and independent oracle. This limit is for the tested path only; it is not a maximum named-artifact size or a deployed Sites limit. No guest replay or deployment.
