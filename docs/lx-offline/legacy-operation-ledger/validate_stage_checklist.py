#!/usr/bin/env python3
"""Read-only consistency check for the original 38-stage checklist; no guest/network."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
ledger = json.loads((root / "legacy_execution_ledger.json").read_text(encoding="utf-8"))
doc = json.loads((root / "stage-checklist.json").read_text(encoding="utf-8"))
required = {"original_fixture", "original_material", "migration_link", "local_original",
            "independent_result", "durable_and_github", "current_v72_site_execution",
            "current_v72_same_id_independent_read"}
old = {r["profile"] + "/" + r["case"]: r for r in ledger["rows"] if r["kind"] == "science"}
controls = {r["profile"] + "/" + r["case"] for r in ledger["rows"] if r["kind"] != "science"}
rows = doc["rows"]
assert len(rows) == len(old) == 38 and len(controls) == 3
assert len({r["id"] for r in rows}) == 38 and {r["id"] for r in rows} == set(old)
assert {r["id"] for r in doc["controls"]} == controls and not controls & set(old)
human = (root / "STAGE-CHECKLIST.md").read_text(encoding="utf-8")
human_ids = [line.split("`", 2)[1] for line in human.splitlines() if line.startswith("| `")]
assert human_ids == [r["id"] for r in rows] and len(human_ids) == 38
states = set(doc["states"])
for row in rows:
    src = old[row["id"]]
    assert row["legacy_fixture"] == src["legacy_fixture"]
    assert row["legacy_terminal"] == src["legacy_terminal"]
    assert row["selected_legacy_distribution_versions"] == src["selected_legacy_distribution_versions"]
    assert set(row["gates"]) == required
    for name, gate in row["gates"].items():
        fields = gate.values() if name == "durable_and_github" else [gate]
        for field in fields:
            assert field["state"] in states and isinstance(field["scope"], str) and field["scope"]
    assert row["next"] and isinstance(row["public_evidence"], dict)
    for attempt in row.get("attempt_history", []):
        assert attempt["state"] == "measured_failed" and attempt["scope"] and row["gates"]["current_v72_site_execution"]["state"] != "verified_scoped"
    assert row["gates"]["current_v72_site_execution"]["state"] in {"unknown", "blocked"}
    assert row["gates"]["current_v72_same_id_independent_read"]["state"] == "unknown"
    if row["historical_formal"]:
        assert row["historical_formal"]["state"] == "reported_historical_pass"
        assert row["historical_formal"]["job_id"] is None and row["historical_formal"]["result_sha256"] is None
        assert row["historical_formal"]["current_v72_reverified"] is False
historical = {r["id"] for r in rows if r["historical_formal"]}
assert historical == {"base/numpy-scipy-pandas", "base/sympy", "science-plus/ase", "engineering/poisson-fem"}
tally = doc["formal_tally"]
assert tally["science_denominator"] == 38 and tally["non_science_controls"] == 3
assert tally["historical_owner_reported_passes"] == len(historical) == 4
assert tally["current_v72_admitted_passes"] == 0 and "this checklist" in tally["current_v72_scope"]
# This snapshot has no current-v72 formal identities; don't silently convert old null fields.
assert all(r["current_v71_hosted_evidence"] is None for r in ledger["rows"])
for forbidden in ("/workspace/", "/agent_notes/", "libfile_", "file_000000", "siwc_bypass"):
    assert forbidden not in json.dumps(doc, ensure_ascii=False)
    assert forbidden not in (root / "STAGE-CHECKLIST.md").read_text(encoding="utf-8")
print("PASS: exact 38 scientific cases + 3 separate controls; historical reported 4/38; no current-v72 formal pass admitted; no guest/network.")
