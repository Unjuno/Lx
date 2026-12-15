"""Reproduce a fixed synchronous Dask result without importing Dask."""
import json

LENGTH = 100_000
CHUNK_SIZE = 8_192
CHUNKS = (LENGTH + CHUNK_SIZE - 1) // CHUNK_SIZE
FIELDS = {"id", "start", "stop", "count", "sum"}


def _span(index):
    if type(index) is not int or not 0 <= index < CHUNKS:
        raise ValueError("invalid_chunk")
    start = index * CHUNK_SIZE
    return start, min(start + CHUNK_SIZE, LENGTH)


def make_chunk(index):
    start, stop = _span(index)
    return {"id": index, "start": start, "stop": stop,
            "count": stop - start, "sum": sum(range(start, stop))}


def recover_chunks(receipts):
    """Validate and aggregate only the bounded receipts, in any arrival order."""
    seen = set()
    count = total = 0
    for row in receipts:
        if (not isinstance(row, dict) or row.keys() != FIELDS
                or any(type(v) is not int for v in row.values())):
            raise ValueError("invalid_chunk")
        i = row["id"]
        start, stop = _span(i)
        if i in seen:
            raise ValueError("duplicate_chunk")
        size = stop - start
        expected_sum = size * (start + stop - 1) // 2
        if (row["start"], row["stop"], row["count"], row["sum"]) != (
            start, stop, size, expected_sum
        ):
            raise ValueError("invalid_chunk")
        seen.add(i)
        count += row["count"]
        total += row["sum"]
    if len(seen) != CHUNKS:
        raise ValueError("missing_chunk")
    return {"records": count, "chunks": len(seen), "sum": total}


def main():
    computed = [make_chunk(i) for i in range(CHUNKS)]
    handoff = json.dumps(computed[::-1], sort_keys=True, separators=(",", ":"))
    restored = json.loads(handoff)
    answer = recover_chunks(restored)
    if answer != {"records": 100_000, "chunks": 13, "sum": 4_999_950_000}:
        raise RuntimeError("legacy_sum_mismatch")

    rejected = []
    for invalid, reason in (
        (restored[:-1], "missing_chunk"),
        (restored[:-1] + [restored[0]], "duplicate_chunk"),
        ([{**restored[0], "sum": restored[0]["sum"] + 1}, *restored[1:]],
         "invalid_chunk"),
    ):
        try:
            recover_chunks(invalid)
        except ValueError as e:
            if str(e) != reason:
                raise
            rejected.append(reason)
        else:
            raise RuntimeError("accepted_" + reason)

    print(json.dumps({"summary": answer, "receipts": restored,
                      "dask_ran": False, "rejected": rejected},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
