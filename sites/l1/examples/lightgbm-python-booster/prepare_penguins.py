#!/usr/bin/env python3
"""Verify and project the pinned public Palmer Penguins CSV. Standard library only."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
import io
from pathlib import Path

SOURCE_SHA="f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93"
TRAIN_SHA="edeea1d0f5666731ab73b834af203142665acacd82e4fa9715954e0d52665716"
HELD_SHA="1ec74c51fe42c11588c50adbefa907d5c7eca19a77bb8829ded85dbba9dfb885"
FIELDS=("bill_length_mm","bill_depth_mm","flipper_length_mm","body_mass_g")

def num(v):
    return str(v.numerator) if v.denominator==1 else format(float(v),".10g")

def project(raw):
    if sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("wrong original dataset")
    splits=([],[])
    for i,row in enumerate(csv.DictReader(io.StringIO(raw.decode("ascii")))):
        items=[row[f] for f in FIELDS]
        if all(x not in ("","NA") for x in items):
            splits[i%5==0].append(",".join(num(Fraction(x)) for x in items)+"\n")
    train,held=map(lambda lines: "".join(lines).encode("ascii"), splits)
    if (len(splits[0])!=273 or len(splits[1])!=69 or
            sha256(train).hexdigest()!=TRAIN_SHA or sha256(held).hexdigest()!=HELD_SHA):
        raise ValueError("unexpected projection")
    return train, held

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("official_csv",type=Path)
    p.add_argument("--fresh-output",type=Path)
    args=p.parse_args()
    train,held=project(args.official_csv.read_bytes())
    if args.fresh_output:
        args.fresh_output.mkdir()
        for f,data in [("penguins-train.csv",train),("penguins-heldout.csv",held)]:
            with (args.fresh_output/f).open("xb") as handle:
                handle.write(data)
    print("273 train and 69 held-out rows, both exact hashes")

if __name__=="__main__":
    main()
