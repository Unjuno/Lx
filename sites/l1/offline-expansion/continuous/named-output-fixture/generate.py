"""Generate the pinned synthetic 128x64 f64LE named-output fixture.
Usage: python3 -I -B generate.py NEW_FILE
No guest, network, runtime admission, or readback is performed.
"""
import hashlib
import struct
import sys

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 generate.py NEW_FILE")
    data = bytearray()
    for i in range(8192):
        n = int.from_bytes(hashlib.sha256(b"lx-bounded-export-counter-v1\x00" + struct.pack("<Q", i)).digest()[:8], "little")
        data.extend(struct.pack("<Q", 0x3ff0000000000000 | (n & ((1 << 52) - 1))))
    expected = [
        "f5ca3582084bd63fc6f85f7c928ce8a396923ec1cb18ad9a1743bd4aab1e882d",
        "d82434707854ab6245cb9501e61a72be702b00e2b23aec39e9690c9606e00341",
        "8d57347a585477589823eddac0593bc08f3b1b7752adc9c44ed8747dd2d04b22",
        "d838405183f1fcea29a9351d1852a2f1398159f33313e6e479f429296828d6ae",
        "d5bd708bac3ac906d833133e52c9492bf98d34df80d10b47a5f3a961d4119733",
        "9d1c5368ed91cd3985cd675a151d15bfa307b8eb4155688c105b08d505d1fb36",
        "4bc80458c2b3bea881947c52f0bed05ab45019aae6b8b75147e7ae197eb6aa6b",
        "f3d161edd1a70b6dda07a3c75977c9ce278d415afa4b6f625f585151003e4db0",
    ]
    if len(data) != 65536 or sha(data) != "67456183f8bf1939f3abca01c1ea96fd80d69f4e58f9caaf0579d9ea25ea54d8" or [sha(data[i:i + 8192]) for i in range(0, len(data), 8192)] != expected:
        raise SystemExit("Fixture hash mismatch; not writing output")
    with open(sys.argv[1], "xb") as dst:
        dst.write(data)
    print(sha(data))

if __name__ == "__main__":
    main()
