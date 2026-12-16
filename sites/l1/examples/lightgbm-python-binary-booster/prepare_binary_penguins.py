"""Preserve natural measurement gaps and keep each sampled nest in one fold."""
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import sys

SOURCE_REF = "8957207b78d6ccd1b4654a9dd9c9041b657478ab"
SOURCE_SHA256 = "144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd"
FEATURES = ("Flipper Length (mm)", "Body Mass (g)", "Delta 15 N (o/oo)", "Delta 13 C (o/oo)")
LABELS = {"MALE": "0", "FEMALE": "1"}
NEST = re.compile(r"(N\d+)A\d+")
KEYS = ("studyName", "Species", "Island")
HOLDOUT = 1

def prepare(raw):
    assert sha256(raw).hexdigest() == SOURCE_SHA256
    buf = [[], []]
    counts = [Counter(), Counter()]
    groups = [set(), set()]
    skipped = 0
    data = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    assert len(data) == 344
    for row in data:
        label = LABELS.get(row["Sex"])
        if label is None:
            skipped += 1
            continue
        prefix = NEST.fullmatch(row["Individual ID"])
        assert prefix is not None
        key = "|".join([*(row[k] for k in KEYS), prefix[1]])
        part = int(int.from_bytes(sha256(key.encode()).digest()[:8], "big") % 5 == HOLDOUT)
        values = tuple("" if row[k] == "NA" else row[k] for k in FEATURES)
        groups[part].add(key)
        buf[part].append((*values, label))
        counts[part]["rows"] += 1
        counts[part]["positive"] += int(label)
        counts[part]["missing_rows"] += "" in values
        counts[part]["missing_cells"] += values.count("")
    assert skipped == 11 and len(groups[0] | groups[1]) == 170 and not (groups[0] & groups[1])
    assert [dict(c) for c in counts] == [
        {"rows": 256, "positive": 127, "missing_rows": 4, "missing_cells": 7},
        {"rows": 77, "positive": 38, "missing_rows": 5, "missing_cells": 10},
    ]
    def csv_bytes(rows):
        f = StringIO(newline="")
        csv.writer(f, lineterminator="\n").writerows(rows)
        return f.getvalue().encode("ascii")
    train, holdout = map(csv_bytes, buf)
    assert 0 < len(train) <= 8192 and 0 < len(holdout) <= 8192
    info = {
        "source_ref": SOURCE_REF, "source_sha256": SOURCE_SHA256,
        "source_url": f"https://raw.githubusercontent.com/allisonhorst/palmerpenguins/{SOURCE_REF}/inst/extdata/penguins_raw.csv",
        "attribution": "Allison Horst, Alison Hill, Kristen Gorman; palmerpenguins (CC0)",
        "publication": "https://allisonhorst.github.io/palmerpenguins/",
        "source_rows": 344, "excluded_unknown_label_rows": skipped, "features": FEATURES,
        "positive_label": "FEMALE", "negative_label": "MALE",
        "split": "sha256(studyName|Species|Island|nest prefix), first 64 bits big-endian modulo five; holdout 1",
        "holdout_choice": "fold 1 selected for containing original measurement gaps, before fitting",
        "missing_encoding": "original NA becomes an empty CSV field, no added missing values or imputation",
        "partition_groups": list(map(len, groups)), "train": dict(counts[0]), "holdout": dict(counts[1]),
        "train_sha256": sha256(train).hexdigest(), "holdout_sha256": sha256(holdout).hexdigest(),
    }
    return train, holdout, info

def main():
    raw = Path(sys.argv[1]).read_bytes()
    out = Path(sys.argv[2])
    train, holdout, info = prepare(raw)
    for name, data in [("binary-train.csv", train), ("binary-holdout.csv", holdout),
                       ("binary-penguins-source.json", (json.dumps(info, indent=2) + "\n").encode("ascii"))]:
        with (out / name).open("xb") as f:
            f.write(data)
    print(json.dumps(info))

if __name__ == "__main__":
    main()
