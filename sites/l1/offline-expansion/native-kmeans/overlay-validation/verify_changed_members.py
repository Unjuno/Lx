import hashlib,json,sys
from pathlib import Path
from zipfile import ZipFile
a,b,c=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
known="7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3"
base=a.read_bytes(); first=b.read_bytes(); duplicate=c.read_bytes()
assert sha(base)==known
assert first==duplicate
assert len(first)<=32*2**20
replace={"sklearn/cluster/__init__.pyc","sklearn/metrics/__init__.py","sklearn/metrics/pairwise.pyc"}
fallback="sklearn/metrics/_lx_pairwise_full.pyc"
pair="sklearn/metrics/pairwise.pyc"
est="sklearn/cluster/_kmeans.pyc"
fields=("filename","header_offset","date_time","compress_type","CRC","compress_size","file_size",
        "create_system","create_version","extract_version","flag_bits","external_attr","internal_attr",
        "extra","comment","volume")
with ZipFile(a) as own, ZipFile(b) as over:
    old=set(own.namelist()); new=set(over.namelist())
    assert len(old)==len(own.infolist())==5486 and len(new)==len(over.infolist())==5487
    assert new-old=={fallback} and not old-new
    assert first[:own.start_dir]==base[:own.start_dir]
    modified={n:{"before":sha(own.read(n)),"after":sha(over.read(n))} for n in sorted(replace)}
    assert all(i["before"]!=i["after"] for i in modified.values())
    untouched=old-replace
    for name in sorted(untouched):
        q,r=own.getinfo(name),over.getinfo(name)
        assert all(getattr(q,k)==getattr(r,k) for k in fields),name
        assert own.read(name)==over.read(name),name
    assert over.read(fallback)==own.read(pair)
    assert over.testzip() is None
    assert sha(over.read(est))=="4eac941f6aee8df980f3cc9ed4a24d70a32da06d5be854383feaa06387e16cdb"
    print(json.dumps({"baseline_sha256":known,"overlay_sha256":sha(first),"overlay_bytes":len(first),
        "delta_bytes":len(first)-len(base),"byte_identical_independent_process_outputs":True,
        "present_original_names":len(old),"retained_unrelated_files_content_and_metadata_exact":len(untouched),
        "retained_raw_original_file_region_bytes":own.start_dir,"estimator_sha256":sha(over.read(est)),
        "changed_members":modified,"added_file":fallback,"added_member_sha256":sha(over.read(fallback)),
        "zip_crc":"all_pass","guest_starts":0,"wasm_changed":False,"production_action":False},indent=2,sort_keys=True))
