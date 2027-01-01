# Owned writer inventory and post-reap release: source-only review model

This note describes two separate guard boundaries for a bounded native build. It is a review/reproduction specification, not a claim that a build, kernel capability, or release was actually verified.

## 1. Consistent writer snapshot

A live directory enumeration can see a name without obtaining the original inode descriptor. A missing, unobserved inode must remain a hold. Merely adding a physical allocation limit or scanning the final tree does not reproduce cumulative logical accounting of observed inode generations, maximum sizes, aliases, and open-unlinked files.

A possible alternative is a bounded quiescent snapshot of the exact selected writer family:

- Verify the owned root, descendant lineage, process start identity, cgroup, and retained PIDFDs. Require an unchanged baseline and independently exclusive generated-output ownership. Do not infer that other writers are absent merely from a cgroup listing.
- Stop only the exact selected identities, root before descendants. Bounded re-enumeration must establish that the complete selected process and thread roster is stopped, with no unapproved additions or unknown ownership. No global cgroup freeze or uncontrolled signal.
- Run the original descriptor-anchored inventory while quiescent. Preserve original regular inode identities, link checks, immutable directory generation, cumulative maximum size/alias charge, all byte/count/descriptor limits and sticky failures. Check resource guards under the original absolute sampling deadline.
- Resume only the verified stopped identities. A complete live identity and resource rejoin is required before a valid sample can be credited. Partial stop, exit, unknown caller, changed inventory, or late observation is a hold, not an accepted sample.

This is still sampled accounting, not a continuous kernel quota or a complete transient writer census. A physical allocation guard can supplement, not replace, the original logical invariant.

## 2. Passive post-reap group settlement

A direct root wait and an empty cgroup process list do not alone prove that its former process group has no remaining members: zombie tasks may be omitted from the process list. Keep the original owned root identity and pre-reap PIDFD observation. After a known direct wait, do not send a new signal, reopen a numeric PID, or assert that the already reaped PIDFD must still report the old PID.

Under one existing absolute cleanup deadline, perform only non-destructive group-absence observation (a zero signal). Require the exact original baseline each time. An observed present group may be checked again in the remaining budget; two absent observations with an intervening baseline rejoin complete the narrow passive check. Any identity uncertainty, permission error, baseline drift, or elapsed deadline is a hold.

This can establish only a newly observed cleanup release, not retroactively convert a failed inventory operation into a successful build.

## 3. Pure synthetic reproduction

The following predicate deliberately models already supplied observation rows only. No process, signal, filesystem, compiler, or network is accessed.

```python
def passive_release_model(root_proof, observations):
    if not (
        root_proof["captured"]
        and root_proof["pre_reap_pidfd_ready"]
        and root_proof["direct_wait_known"]
        and root_proof["same_held_descriptor"]
        and not root_proof["prior_unknown"]
    ):
        return False
    last = root_proof["start_ns"]
    due = root_proof["deadline_ns"]
    streak = 0
    for row in observations:
        now, baseline, group = row
        if not (last <= now <= due and baseline is True):
            return False
        if group not in ("present", "absent"):
            return False
        last = now
        streak = streak + 1 if group == "absent" else 0
        if streak == 2:
            return True
    return False
```

Positive cases: two immediate absent observations; one present followed by two absent; an initial absent followed by present then two absent. Negative cases: missing direct wait, unknown ownership, only one absent, permission error, baseline mismatch, or an observation after the original deadline. Actual signal/permission/identity behavior, sampling fit, and process release must be measured independently under the selected implementation and environment.
