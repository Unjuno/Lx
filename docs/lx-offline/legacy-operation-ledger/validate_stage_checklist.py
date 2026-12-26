#!/usr/bin/env python3
"""Version-aware legacy LX checklist validator. No guest, network, or live Site access."""
import argparse
import hashlib
import json
from pathlib import Path

PREVIOUS_SHA256 = "710f6c5e15eb689d11b3e7f5637bae1dd8b0c19af1cfbb02967dfdf85a583ce3"
LEDGER_SHA256 = "0858222a6a6aabff2eeb39b14d7fbebd2f763b93cf952fe665a6944ae7a49e13"
HISTORICAL = {"base/numpy-scipy-pandas", "base/sympy", "science-plus/ase", "engineering/poisson-fem"}
REQUIRED = {"original_fixture", "original_material", "migration_link", "local_original",
            "independent_result", "durable_and_github", "current_v72_site_execution",
            "current_v72_same_id_independent_read"}
VERIFIED = {"verified_scoped", "reported_verified_scoped"}
FORBIDDEN = ("/workspace/", "/agent_notes/", "libfile_", "file_000000", "siwc_bypass",
             "appgprj_", "appgver_", "appgdep_", "Bearer ")
STATE_LABEL = {"verified_reference":"Reference","verified_scoped":"Verified scoped",
               "reported_verified_scoped":"Reported verified","reported_scoped":"Reported scoped",
               "partial":"Partial","blocked":"Blocked","unknown":"Unknown","measured_failed":"Measured failed"}
def require(value, reason):
    if not value:
        raise ValueError(reason)
def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result
def reject_constant(value):
    raise ValueError("nonfinite JSON constant")
def read_json(path, expected=None, cap=262144):
    with Path(path).open("rb") as fd:
        raw = fd.read(cap + 1)
    require(len(raw) <= cap, "JSON input exceeds cap")
    if expected is not None:
        require(hashlib.sha256(raw).hexdigest() == expected, "pinned input digest mismatch")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)
def read_human(path):
    with Path(path).open("rb") as fd:
        raw = fd.read(65537)
    require(len(raw) <= 65536, "human input exceeds cap")
    return raw.decode("utf-8")
def state_gate(gate, states, additional=()):
    require(type(gate) is dict and set(gate) == {"state", "scope", *additional}, "gate shape")
    require(gate["state"] in states and type(gate["scope"]) is str and bool(gate["scope"].strip()), "gate state/scope")
def tristate(x):
    return x is None or type(x) is bool
LOCAL_CASES = {"base/cvxpy-osqp":"prior_archived_original_pass","base/highs":"prior_archived_original_pass","base/wavelets":"original_assertion_pass","base/scikit-image":"prior_archived_original_pass","science-plus/shapely-pyproj":"prior_reported_original_pass","engineering/gmpy2":"semantic_new_wrapper_pass","engineering/statsmodels":"prior_reported_original_pass","engineering/portable-fem":"original_numerical_science_pass"}
LOCAL_STAGE_RESULTS = {"base/cvxpy-osqp":[["prior_reported_local_guest","numerical_pass"]],"base/wavelets":[["local_guest","science_hold"],["local_guest","assertion_pass"]],"engineering/gmpy2":[["local_guest","semantic_pass"]],"engineering/statsmodels":[["prior_reported_local_guest","numerical_pass"]],"engineering/portable-fem":[["preflight_protocol","not_run"],["local_guest","candidate_only"],["same_result_observer","science_hold"],["same_result_observer","numerical_pass"]],"base/highs":[["prior_reported_local_guest","numerical_pass"]],"base/scikit-image":[["prior_reported_local_guest","numerical_pass"]],"science-plus/shapely-pyproj":[["prior_reported_local_guest","numerical_pass"]]}
LOCAL_CLASS = {
    "original_assertion_pass": ("same_attempt_independent", "assertion_pass", "assertion_marker_only", "Original assertion PASS"),
    "semantic_new_wrapper_pass": ("same_attempt_independent", "semantic_pass", "same_attempt_independent_numeric", "New-wrapper semantic PASS"),
    "original_numerical_science_pass": ("same_attempt_independent", "numerical_pass", "same_attempt_independent_numeric", "Original numerical science PASS"),
    "prior_reported_original_pass": ("prior_owner_index_reported_independent", "numerical_pass", "prior_owner_index_reports_independent_numeric", "Prior independently reported original PASS"),
    "prior_archived_original_pass": ("prior_archive_selected_projection_independent", "numerical_pass", "archived_receipt_fields_independently_projected", "Prior archived original PASS"),
}
LOCAL_ORIGIN_LABEL = {
    "same_attempt_independent": "same-attempt independent local evidence",
    "prior_owner_index_reported_independent": "pre-existing owner index reports independent local evidence; no new execution",
    "prior_archive_selected_projection_independent": "prior archived receipt and current independent selected projection; historical reviewer unknown; no new execution",
}
LOCAL_ATTEMPT_STAGES = {"local_guest", "preflight_protocol", "same_result_observer", "prior_reported_local_guest"}
def local_line(ident, e):
    return "- Local evidence `" + ident + "`: **" + LOCAL_CLASS[e["classification"]][3] + "** (" + LOCAL_ORIGIN_LABEL[e["origin"]] + "); " + e["scope"]
def check_local_evidence(ident, e):
    require(type(e) is dict and set(e) == {"classification","origin","historical_submitted_wrapper_identity","numeric_evidence_scope","scope","attempts"}, "local evidence shape")
    require(e["classification"] == LOCAL_CASES[ident] and e["classification"] in LOCAL_CLASS, "local classification")
    origin, result, numeric, _ = LOCAL_CLASS[e["classification"]]
    require(e["origin"] == origin, "local evidence origin")
    require(type(e["numeric_evidence_scope"]) is str and e["numeric_evidence_scope"] == numeric, "local numerical evidence")
    require(e["historical_submitted_wrapper_identity"] is (False if e["classification"]=="semantic_new_wrapper_pass" else None), "local wrapper identity")
    require(type(e["scope"]) is str and bool(e["scope"].strip()), "local evidence scope")
    attempts=e["attempts"]
    require(type(attempts) is list and 1<=len(attempts)<=16, "local attempt history")
    for a in attempts:
        require(type(a) is dict and set(a)=={"stage","receipt_start_observed","independent_fixed_branch_excludes_start","result","scope"}, "local attempt shape")
        stage=a["stage"];start=a["receipt_start_observed"];excluded=a["independent_fixed_branch_excludes_start"]
        require(stage in LOCAL_ATTEMPT_STAGES and tristate(start) and type(excluded) is bool and type(a["scope"]) is str and bool(a["scope"].strip()), "local attempt types")
        if stage=="preflight_protocol":
            require(start is None and excluded is True and a["result"]=="not_run", "local fixed preflight exclusion")
        elif stage=="same_result_observer":
            require(start is None and excluded is False and a["result"] in {"science_hold","numerical_pass"}, "local observer was not a guest")
        elif stage=="prior_reported_local_guest":
            require(start is (None if ident=="science-plus/shapely-pyproj" else True) and excluded is False and a["result"]=="numerical_pass", "local prior guest evidence")
        else:
            require(start is True and excluded is False and a["result"] in {"science_hold","candidate_only","assertion_pass","semantic_pass","numerical_pass"}, "local actual guest evidence")
    stages=[a["stage"] for a in attempts]
    if origin in {"prior_owner_index_reported_independent","prior_archive_selected_projection_independent"}:
        require(stages==["prior_reported_local_guest"], "local prior evidence is not a new guest")
    else:
        require("local_guest" in stages and "prior_reported_local_guest" not in stages, "local actual evidence")
    require([[a["stage"],a["result"]] for a in attempts]==LOCAL_STAGE_RESULTS[ident], "local exact stage history")
    require(attempts[-1]["result"]==result, "local final disposition")
    return local_line(ident,e)
HISTORICAL_LINUX_EXPECTED = {
    "classification":"exact_historical_linux_submitted_source",
    "fixture_bytes":272,
    "fixture_sha256":"92a8e63e4018a46b8a2f2b5202a5d2d82b058525f0133df8a2e4401cbba9ca4b",
    "submitted_source_bytes":313,
    "submitted_source_sha256":"64626b2d80bf0e58f86a9eea9a154208ac105127034789e5ef7b81ebcc532985",
    "source_terminal_digest_match":True,
    "exit":0,"stop_observed":True,"answer_bytes":6,
    "answer_sha256":"284d1e8c4918248233df17642bbb940c001e1fa856c18aab86ba6dbe7813eb13",
    "fresh_readonly_reopen_in_source":True,
    "prior_writer_explicit_close_in_source":False,
    "historical_wasm_submitted_source_bound":None,
    "current_wasm_compile_measured":True,
    "new_local_wasm_guest_this_snapshot":True,
}
def check_historical_linux(row):
    require(row["id"]=="science-plus/zarr","historical Linux case")
    e=row["historical_linux_evidence"]
    require(type(e) is dict and set(e)==set(HISTORICAL_LINUX_EXPECTED)|{"scope"},"historical Linux evidence shape")
    for key,value in HISTORICAL_LINUX_EXPECTED.items():
        require(type(e[key]) is type(value) and e[key]==value,"historical Linux evidence field: "+key)
    require(type(e["scope"]) is str and bool(e["scope"].strip()),"historical Linux scope")
    require("local_evidence" not in row,"historical Linux is not Wasm acceptance")
    require(e["scope"] == "Exact public historical Linux source and terminal digest join only; fresh read-only reopen is explicit in Linux source, no writer close. The historical archived Wasm submitted-source identity remains unknown. The separately recorded current local Wasm workflow has independent successful create/write/close/fresh read-only reopen and all 12 values agreeing; this is not a historical byte-identity claim.","historical Linux scope exact")
    return "- Historical Linux reference \x60science-plus/zarr\x60: **Exact submitted source** (313 bytes, terminal digest match); "+e["scope"]
# Fixed finite evidence set for this public snapshot. Exact types and values matter:
# a compiled object is not a linked provider or a scientific result.
PORT_BUILD_EVIDENCE = json.loads("{\"base/xgboost\":{\"stage\":\"compile_only_relocatable_wasm32_wasip1\",\"provider_link\":false,\"guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"independent_same_object\":true,\"source\":\"sites/l1/gpt-sites-runtime/recipes/native-consumer-wasip1/xgboost-fixed.c\",\"object\":{\"bytes\":6745,\"sha256\":\"7d991d51f7d21eaa68faccf1b936ce1fb828c986e428b479b0a69ec6ac1f36de\"},\"observations\":{\"native_api_undefined\":16,\"code_frames\":4,\"other_callable_undefined\":3},\"scope\":\"Fixed native C API semantic fixture and reversed-label control compiled only; stock Python API, native provider, final link and scientific result unverified.\"},\"base/lightgbm\":{\"stage\":\"compile_only_relocatable_wasm32_wasip1\",\"provider_link\":false,\"guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"independent_same_object\":true,\"source\":\"sites/l1/gpt-sites-runtime/recipes/native-consumer-wasip1/lightgbm-dense-native-closure.cc\",\"object\":{\"bytes\":1581,\"sha256\":\"9f4e0a371e7bf1c27704a3d969955e059c5bc50d9a76a8cedcfaada890e6dfda\"},\"observations\":{\"native_api_undefined\":20,\"typed_data_relocations\":20,\"pointer_carrier_bytes\":80,\"code_frames\":1},\"scope\":\"Typed native API reference object only; no actual provider, static resolver, ctypes callback, training or prediction.\"},\"science-plus/pyscf\":{\"stage\":\"compile_only_relocatable_wasm32_wasip1\",\"provider_link\":false,\"guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"independent_same_object\":true,\"source\":\"sites/l1/gpt-sites-runtime/recipes/native-consumer-wasip1/pyscf-typed-new.S\",\"object\":{\"bytes\":2774,\"sha256\":\"2d0e43e05ab49ee08394bab30817834da2cbbc202bba8b28203c1f05218c04d6\"},\"observations\":{\"strong_definitions\":27,\"indirect_calls\":27,\"exact_local_forwarding\":27,\"callable_undefined\":0},\"scope\":\"New standalone finite typed trampoline object, not historical private object; dispatcher, PySCF native closure, RHF and portable-materials guest unverified.\"},\"base/hdf5\":{\"stage\":\"source_generation_only\",\"provider_link\":false,\"guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"independent_same_object\":false,\"upstream\":\"h5py 3.13.0\",\"upstream_commit\":\"c96b93d9ca3a92741c0b2476554f9026cdd47e00\",\"candidate_hdf5\":\"1.14.6\",\"generated\":[{\"name\":\"_hdf5.pxd\",\"bytes\":29424,\"sha256\":\"2be6b0d82b8374e957bbed153a44f0d59ac99263a50ef1df0d2ce2390b0de572\"},{\"name\":\"defs.pxd\",\"bytes\":36312,\"sha256\":\"f0245998576165276f631e99f4c3e4152681508eb99c888252e243b6cf43ece0\"},{\"name\":\"defs.pyx\",\"bytes\":151541,\"sha256\":\"050008cb253856a5b7822221dcb166d3114e04d388a3d8687238ad551e5813c5\"}],\"observations\":{\"selected_signatures\":392,\"excluded_signatures\":15,\"independent_same_generated_files\":true},\"scope\":\"Unmodified upstream API generator with explicit prospective HDF5 version and MPI/ROS3/direct VFD disabled; no Cython extension build, native HDF5 provider or original h5py guest.\",\"source_custody\":{\"version\":\"HDF5 1.14.6\",\"official_commit\":\"7bf340440909d468dbb3cf41f0ea0d87f5050cea\",\"tree\":\"550b47a3c62d5d29073a95a8a865c39459723608\",\"independent_current_git_identity\":true,\"build\":false,\"guest\":false}},\"base/arrow-polars-duckdb\":{\"stage\":\"compile_only_relocatable_wasm32_wasip1\",\"provider_link\":false,\"guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"independent_same_object\":true,\"source\":\"Apache Arrow 20.0.0, cpp/src/arrow/builder.cc, unchanged official source\",\"object\":{\"bytes\":1976032,\"sha256\":\"eb6546c738bc7661cfcce27e5b85098a1f8a22636cded58733913cc8bf2ef644\"},\"observations\":{\"strong_typed_scoped_builder_definitions\":3,\"code_frames\":2236,\"nonlocal_definitions\":2244,\"callable_undefined\":138,\"source_dependencies\":67,\"sdk_dependencies\":676,\"generated_dependencies\":0},\"scope\":\"One genuine stock Arrow builder owner object; three prior scoped typed provider obligations satisfied in this object. No full Arrow/DuckDB/Polars ownership, link, import, Table registration or guest.\"}}")
PUBLIC_MATH_EVIDENCE = json.loads("{\"base/sklearn\":{\"stage\":\"retained_public_mathematical_verification\",\"stdout\":{\"bytes\":99,\"sha256\":\"8669cf7f3baf61b8c456028fd3e9618a00ba67b3c252f7759f524e1611f91f44\"},\"prior_guest_count\":1,\"new_guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"observations\":{\"centers\":[[0,0.5],[10,10.5]],\"labels\":[0,0,1,1],\"inertia\":1,\"iterations\":2,\"weighted_control\":true},\"scope\":\"Independent exact rational recalculation of immutable public KMeans output; no current owner retrieval or guest replay.\"},\"analysis/shap-tree\":{\"stage\":\"retained_public_mathematical_verification\",\"stdout\":{\"bytes\":3712,\"sha256\":\"6f9c2b8ea3ef5cebbc113700f15af730c5b64a6118aacc2e631ec66a2b94722b\"},\"prior_guest_count\":1,\"new_guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"observations\":{\"predictions\":24,\"attributions\":48,\"splits\":709,\"leaves\":733,\"max_prediction_error\":1.7763568394002505e-15,\"max_attribution_error\":4.440892098500626e-15,\"max_additive_error\":4.440892098500626e-16},\"scope\":\"Independent retained tree/path-conditional mathematical witness; no current owner retrieval or guest replay.\"},\"analysis/hdbscan\":{\"stage\":\"retained_public_mathematical_verification\",\"stdout\":{\"bytes\":1276,\"sha256\":\"574f2133c1d6cecb552518c06dcb9f2e05d93a7555b521dd7da92510390ab900\"},\"prior_guest_count\":1,\"new_guest\":false,\"owner_runtime\":false,\"formal_site\":false,\"observations\":{\"rows\":96,\"clusters\":3,\"noise\":0,\"ari\":1,\"pairs\":4560,\"mst_edges\":93,\"max_probability_error\":4.42313e-13},\"scope\":\"Independent Prim/Kruskal and condensed tree mathematics over retained generic/precomputed public witness; historical default Boruvka, owner identity and formal Site not established.\"}}")
def exact_evidence(value, expected):
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return set(value) == set(expected) and all(exact_evidence(value[k], v) for k, v in expected.items())
    if type(expected) is list:
        return len(value) == len(expected) and all(exact_evidence(v, e) for v, e in zip(value, expected))
    return value == expected
def check_v7_evidence(rows, human):
    by_id = {r["id"]: r for r in rows}
    for field, expected, label in (("port_build_evidence", PORT_BUILD_EVIDENCE, "port build"),
                                    ("public_math_evidence", PUBLIC_MATH_EVIDENCE, "public retained math")):
        require({r["id"] for r in rows if field in r} == set(expected), label+" evidence roster")
        for ident, e in expected.items():
            require(exact_evidence(by_id[ident][field], e), label+" exact evidence")
    actual_lines = human.splitlines()
    build_lines = ["- Port build evidence `"+ident+"`: **"+e["stage"]+"**; "+e["scope"]
                   for ident, e in PORT_BUILD_EVIDENCE.items()]
    math_lines = ["- Public retained math `"+ident+"`: "+e["scope"]
                  for ident, e in PUBLIC_MATH_EVIDENCE.items()]
    require([l for l in actual_lines if l.startswith("- Port build evidence `")] == build_lines,
            "human port build evidence contradiction")
    require([l for l in actual_lines if l.startswith("- Public retained math `")] == math_lines,
            "human public math evidence contradiction")
# The sole new local result is a user-approved, path-free summary, not a receipt.
ZARR_ROW_KEYS = set(json.loads("[\"id\",\"profile\",\"case\",\"legacy_fixture\",\"legacy_terminal\",\"selected_legacy_distribution_versions\",\"gates\",\"historical_formal\",\"public_evidence\",\"next\",\"attempt_history\",\"current_site\",\"historical_linux_evidence\",\"local_semantic_summary\"]"))
ZARR_OWNER_GATE = json.loads("{\"state\":\"reported_scoped\",\"scope\":\"Existing owner version-0 archive17,832,005 bytes observed current whole digest, bounded selected proof and metadata only; historical whole digest unknown. Independently current restored module and neutral data/index/receipt plus already preserved L15 base, no combined new owner save or public distribution. No formal Site transfer.\"}")
ZARR_PUBLIC_REFERENCES = json.loads("{\"offline\":[],\"github_ci\":[],\"historical_catalog\":[],\"additional_public_reference\":null}")
ZARR_LOCAL_SUMMARY = json.loads("{\"classification\":\"local_semantic_science_pass\",\"guest_return_code\":0,\"guest_start_count\":1,\"expected_values_agree\":12,\"expected_values_total\":12,\"fresh_read_only_reopen\":true,\"same_result_independent\":true,\"guest_replay\":false,\"historical_wasm_submitted_source_bound\":null,\"formal_site\":false,\"scope\":\"Current local original-case Zarr workflow completed with guest return code 0 and one start; fresh read-only reopening and all 12 expected values agreed, independently verified on the same retained result. No guest replay or formal Site admission.\"}")
ZARR_LOCAL_GATES = json.loads("{\"migration_link\":{\"state\":\"reported_verified_scoped\",\"scope\":\"The current fixed local Wasm route was measured and independently joined to the bounded original-case workflow. source-only and preflight readiness are not guest acceptance. This is local evidence, not historical Wasm wrapper identity or a Site provider/deployment proof.\"},\"local_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"A newly authorized genuine local original-case Zarr 3.0.8 workflow completed with one guest start and return code 0. It created the directory array, wrote and closed the data, freshly reopened it read-only and read all 12 expected values. Earlier unsuccessful or incomplete efforts are not counted as successful workflows. This is a local original-case semantic science result, not formal Site acceptance.\"},\"independent_result\":{\"state\":\"reported_verified_scoped\",\"scope\":\"An independent reviewer checked the same retained successful local result without another guest run. All 12 expected values agreed, fresh read-only reopening and successful completion were independently confirmed. Local semantic science PASS only; no current Site or historical Wasm submitted-source identity assertion.\"}}")
ZARR_PUBLIC_GATE = json.loads("{\"state\":\"reported_scoped\",\"scope\":\"This snapshot contains only an approved path-free public summary of the independently verified local Zarr result; no private raw proof, runtime identifiers, trace or private code is published.\"}")
ZARR_CURRENT_SITE = json.loads("{\"version\":73,\"deployment\":{\"state\":\"unknown\",\"scope\":\"Exact current case-specific deployment not established in this snapshot.\"},\"actual_original\":{\"state\":\"unknown\",\"scope\":\"No current v73 actual original computation established in this snapshot.\",\"started\":null,\"science_pass\":null},\"independent_same_id\":{\"state\":\"unknown\",\"scope\":\"No current v73 independently retrieved immutable same-ID result established; no dispatch or inferred identifier.\",\"same_id_verified\":null}}")
ZARR_NEXT = "Preserve the separately verified local result under owner-only authorization, and evaluate integration with the existing Site under a separate approved release/execution scope; no new guest, transfer or formal Site acceptance is implied by this public summary."
ZARR_SUMMARY_LINE = "- Local semantic summary `science-plus/zarr`: **Local science PASS**; Current local original-case Zarr workflow completed with guest return code 0 and one start; fresh read-only reopening and all 12 expected values agreed, independently verified on the same retained result. No guest replay or formal Site admission."
def check_v8_local_summary(rows, human):
    require({r["id"] for r in rows if "local_semantic_summary" in r}=={"science-plus/zarr","base/jax"},"local semantic summary roster")
    row=next(r for r in rows if r["id"]=="science-plus/zarr")
    require(set(row)==ZARR_ROW_KEYS,"local semantic row exact keys")
    require(exact_evidence(row["local_semantic_summary"], ZARR_LOCAL_SUMMARY),"local semantic summary exact evidence")
    require(all(exact_evidence(row["gates"][k], e) for k,e in ZARR_LOCAL_GATES.items()),"local semantic summary gate")
    require(exact_evidence(row["gates"]["durable_and_github"]["public_evidence"],ZARR_PUBLIC_GATE),"local semantic public scope")
    require(exact_evidence(row["gates"]["durable_and_github"]["owner_private_material"],ZARR_OWNER_GATE) and exact_evidence(row["public_evidence"],ZARR_PUBLIC_REFERENCES),"local semantic owner/private unchanged")
    require(exact_evidence(row["current_site"],ZARR_CURRENT_SITE),"local semantic summary not formal Site")
    require(row["next"]==ZARR_NEXT,"local semantic next scope")
    require([line for line in human.splitlines() if line.startswith("- Local semantic summary `")]==[JAX_SUMMARY_LINE,ZARR_SUMMARY_LINE],"human local semantic summary contradiction")
# v9 adds only the independently checked path-free JAX summary.
JAX_ROW_KEYS = set(json.loads("[\"id\",\"profile\",\"case\",\"legacy_fixture\",\"legacy_terminal\",\"selected_legacy_distribution_versions\",\"gates\",\"historical_formal\",\"public_evidence\",\"next\",\"current_site\",\"attempt_history\",\"local_semantic_summary\"]"))
JAX_LOCAL_SUMMARY = json.loads("{\"classification\":\"local_semantic_science_pass\",\"input\":[1,2],\"expected\":[2,4],\"observed\":[2,4],\"shape\":\"2xf32\",\"guest_return_code\":0,\"guest_start_count\":1,\"same_result_independent\":true,\"guest_replay\":false,\"full_target_python_port\":false,\"formal_site\":false,\"scope\":\"Current local original-case CPU JIT gradient of the sum of squares, exported from JAX and executed in an adapted genuine IREE WASIp1/VMVX local-sync single-thread runtime, returned a 2xf32 vector [2,4] for the fixed input [1,2]. One successful guest start and return code 0; independent review of the same retained result verified shape and values. No full target CPython JAX/JAXlib port, guest replay, or formal Site admission.\"}")
JAX_LOCAL_GATES = json.loads("{\"original_material\":{\"state\":\"reported_verified_scoped\",\"scope\":\"The selected exported original-case executable and adapted genuine CPU runtime were independently checked for the bounded local execution; not full original Python package closure or owner-library save.\"},\"migration_link\":{\"state\":\"reported_verified_scoped\",\"scope\":\"A genuine IREE WASIp1/VMVX single-thread runtime was linked and used for the fixed local case; narrow stdin and no-custom-pool adaptations preserve the actual stock direct allocator path. This is not a full CPython JAX/JAXlib target package port.\"},\"local_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"The fixed original CPU JIT gradient of the sum of squares at [1,2] returned the expected [2,4] in one successful local guest. Earlier failed attempts are not counted as successful.\"},\"independent_result\":{\"state\":\"reported_verified_scoped\",\"scope\":\"An independent reviewer checked the same retained successful local result, confirming exact input and output shape/values and successful terminal without replay. No hosted result is implied.\"}}")
JAX_PUBLIC_GATE = json.loads("{\"state\":\"reported_scoped\",\"scope\":\"Path-free owner-reported local science summary only; no private runtime, receipt, raw code, identifier or binary is published.\"}")
JAX_OWNER_GATE = json.loads("{\"state\":\"unknown\",\"scope\":\"No independent owner runtime artifact custody established in this checklist snapshot.\"}")
JAX_PUBLIC_REFERENCES = json.loads("{\"offline\":[],\"github_ci\":[],\"historical_catalog\":[],\"additional_public_reference\":null}")
JAX_ATTEMPTS = json.loads("[{\"state\":\"measured_failed\",\"scope\":\"Earlier local attempt failed because the runtime had file input support compiled out, before reading the bytecode input.\"},{\"state\":\"measured_failed\",\"scope\":\"A later genuine local attempt read the module input but failed because the single-thread JavaScript proactor did not support notifications during local-sync device creation.\"}]")
JAX_NEXT = "Preserve the independently verified local result under separate owner-only scope. Full target CPython JAX/JAXlib package support and existing Site integration require separate work and acceptance; no new guest or formal Site admission is implied."
JAX_SUMMARY_LINE = "- Local semantic summary `base/jax`: **Local science PASS**; Current local original-case CPU JIT gradient of the sum of squares, exported from JAX and executed in an adapted genuine IREE WASIp1/VMVX local-sync single-thread runtime, returned a 2xf32 vector [2,4] for the fixed input [1,2]. One successful guest start and return code 0; independent review of the same retained result verified shape and values. No full target CPython JAX/JAXlib port, guest replay, or formal Site admission."
def check_v9_jax(rows):
    row=next(r for r in rows if r["id"]=="base/jax")
    require(set(row)==JAX_ROW_KEYS,"JAX row exact keys")
    require(exact_evidence(row["local_semantic_summary"],JAX_LOCAL_SUMMARY),"JAX exact local science evidence")
    require(all(exact_evidence(row["gates"][k], e) for k,e in JAX_LOCAL_GATES.items()),"JAX scoped local gates")
    require(exact_evidence(row["gates"]["durable_and_github"]["public_evidence"],JAX_PUBLIC_GATE),"JAX public scope")
    require(exact_evidence(row["gates"]["durable_and_github"]["owner_private_material"],JAX_OWNER_GATE) and exact_evidence(row["public_evidence"],JAX_PUBLIC_REFERENCES),"JAX owner/private unchanged")
    require(exact_evidence(row["current_site"],ZARR_CURRENT_SITE),"JAX not formal Site")
    require(exact_evidence(row["attempt_history"],JAX_ATTEMPTS),"JAX earlier failures preserved")
    require(row["next"]==JAX_NEXT,"JAX next scope")
V10_CURRENT_FORMAL = json.loads("{\"base/numpy-scipy-pandas\":{\"version\":73,\"deployment\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Existing owner-only v73 native runner executed this fixed original case with its verified current-compatible profile; no new Site release or access-scope change.\"},\"actual_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Actual current Python 3.15.2 with NumPy 2.5.4, SciPy 1.18.1 and pandas 3.1.0; unchanged fixed matrix solve and grouped sum verified (solve [2, 3] to floating-point tolerance; groups a=3, b=4). One successful terminal; assertion guard and actual values emitted.\",\"started\":true,\"science_pass\":true},\"independent_same_id\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Independent authenticated same-ID terminal/result readback verified exact saved identity and scientific/format evidence; archived-retention manifest observed. Immediate readback may be hot; archive-only retrieval after hot TTL not separately observed.\",\"same_id_verified\":true}},\"base/sympy\":{\"version\":73,\"deployment\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Existing owner-only v73 native runner executed this fixed original case with its verified current-compatible profile; no new Site release or access-scope change.\"},\"actual_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Actual current SymPy 1.14.0 integration of x squared on [0, 1] returned exact rational 1/3. Same original calculation; assertion guard and actual rational numerator/denominator emitted.\",\"started\":true,\"science_pass\":true},\"independent_same_id\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Independent authenticated same-ID terminal/result readback verified exact saved identity and scientific/format evidence; archived-retention manifest observed. Immediate readback may be hot; archive-only retrieval after hot TTL not separately observed.\",\"same_id_verified\":true}},\"science-plus/ase\":{\"version\":73,\"deployment\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Existing owner-only v73 native runner executed this fixed original case with its verified current-compatible profile; no new Site release or access-scope change.\"},\"actual_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Actual current ASE 3.25.0 cubic Cu4 EMT energy -0.02675507474315353 and maximum force magnitude about 1.12e-14; original geometry and calculation preserved. Guest-local HOME/config and already-existing working-directory adaptation only; not original environment identity. Two earlier distinct attempts stopped before the energy/force result; successful method did not replay them.\",\"started\":true,\"science_pass\":true},\"independent_same_id\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Independent authenticated same-ID terminal/result readback verified exact saved identity and scientific/format evidence; archived-retention manifest observed. Immediate readback may be hot; archive-only retrieval after hot TTL not separately observed.\",\"same_id_verified\":true}},\"engineering/poisson-fem\":{\"version\":73,\"deployment\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Existing owner-only v73 native runner executed this fixed original case with its verified current-compatible profile; no new Site release or access-scope change.\"},\"actual_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Actual current scikit-fem 11.0.0 and compatible SciPy sparse solve: three levels with 81/289/1089 degrees of freedom, L2 errors approximately .02113367133/.005377490066/.001350439672, successive ratios approximately 3.9300/3.9820, maximum residual about 3.29e-14. Fixed original convergence assertions and independent numerical checks passed.\",\"started\":true,\"science_pass\":true},\"independent_same_id\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Independent authenticated same-ID terminal/result readback verified exact saved identity and scientific/format evidence; archived-retention manifest observed. Immediate readback may be hot; archive-only retrieval after hot TTL not separately observed.\",\"same_id_verified\":true}},\"engineering/meshio\":{\"version\":73,\"deployment\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Existing owner-only v73 native runner executed this fixed original case with its verified current-compatible profile; no new Site release or access-scope change.\"},\"actual_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Actual current scoped Meshio 5.3.5 source-lock (version provenance, not a runtime marker) with NumPy 2.5.4: genuine VTU write/read of original three points, one triangle and temperatures 1, 2, 3 (sum 6). Independent raw format verified all five arrays and 17 scalars. Named in-memory I/O, not original /tmp lifecycle or full wheel coverage.\",\"started\":true,\"science_pass\":true},\"independent_same_id\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Independent authenticated same-ID terminal/result readback verified exact saved identity and scientific/format evidence; archived-retention manifest observed. Immediate readback may be hot; archive-only retrieval after hot TTL not separately observed.\",\"same_id_verified\":true}},\"engineering/portable-fem\":{\"version\":73,\"deployment\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Existing owner-only v73 native runner executed this fixed original case with its verified current-compatible profile; no new Site release or access-scope change.\"},\"actual_original\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Actual NumPy 2.5.4, SciPy 1.18.1 and scikit-fem 11.0.0 with scoped Meshio source-lock; original config read by name and genuine FEM solve, 81 DOF/128 triangles, L2 .042267342667656846 below .05. Both named outputs independently decoded; independent L2 .04226734266765696 and max residual about 1.57e-15. Named in-memory I/O, not original /tmp or portable planner lifecycle.\",\"started\":true,\"science_pass\":true},\"independent_same_id\":{\"state\":\"reported_verified_scoped\",\"scope\":\"Independent authenticated same-ID terminal/result readback verified exact saved identity and scientific/format evidence; archived-retention manifest observed. Immediate readback may be hot; archive-only retrieval after hot TTL not separately observed.\",\"same_id_verified\":true}}}")
def validate(ledger, previous, doc, human):
    require(previous.get("schema") == "lx.original38.stage-checklist/v1", "previous schema")
    require(doc.get("schema") == "lx.original38.stage-checklist/v2", "current schema")
    require(type(doc.get("snapshot_version")) is int and doc["snapshot_version"]==10, "snapshot version")
    require(doc.get("snapshot_parent_commit")=="0a346262e1c611df3bc4d842abe7e4aa5a7fd6fb", "snapshot parent")
    require(doc.get("as_of")=="2026-12-27T02:43:00+09:00" and doc.get("scope")=="Status by fixed original scientific case, not package count, catalog count, or average of intermediate gates. Public references and path-free owner-reported results only; no private runtime binary/IDs or raw records. Updated local-first; new guest or deployment still requires its own authorization. Prior snapshot v6 preserved v5 distinctions between same-attempt local assertion/scientific/semantic evidence and previously archived or owner-index-reported local evidence, adds three independently joined prior local evidence cases, and separates the Zarr historical Linux submitted-source identity, archived Wasm numeric/directory evidence, current material custody and unmeasured compile/guest gates. All formal Site admission gates remain unchanged; a local PASS alone never admits a formal case. Prior unsuccessful guest and preflight/observer stages remain distinct. No raw owner identifiers are published. Snapshot v8 preserves the prior public source/compile-only and retained mathematical evidence and adds one approved path-free local Zarr science summary. Historical source identity and formal Site admission remain separate; no owner-private raw files, trace, runtime identifiers or code are published. Snapshot v9 adds a path-free, independently checked same-attempt JAX original-case local scientific summary; full target Python package support, owner-library preservation and formal Site admission remain separate. Snapshot v10 records six independently checked current v73 original-case compatible executions and same-ID readbacks as path-free owner-reported evidence; updated versions and named I/O adaptations are distinct from strict legacy parity. No private job identifiers, result digests, raw output, or runtime assets are published.","snapshot V10 exact date/scope")
    require(doc["active_site_version"] == 73 and type(doc["active_site_version"]) is int, "active version")
    require(doc["states"] == previous["states"], "state vocabulary changed")
    states = set(doc["states"])
    require(doc["baseline"]["checklist_parent_commit"] == "35c129663780f0fc5651c833df0fa5f65f554082", "checklist parent")
    require({k:v for k,v in doc["baseline"].items() if k != "checklist_parent_commit"} == {k:v for k,v in previous["baseline"].items() if k != "checklist_parent_commit"}, "legacy baseline changed")
    rel = doc["current_site_release"]
    require(type(rel) is dict and set(rel) == {"version","previous_version","state","scope"}, "release shape")
    require(type(rel["version"]) is int and rel["version"] == 73 and type(rel["previous_version"]) is int and rel["previous_version"] == 72, "release version")
    state_gate({k:rel[k] for k in ("state","scope")}, states)
    src_rows=ledger["rows"]
    require(all(r["current_v71_hosted_evidence"] is None for r in src_rows), "legacy evidence mutated")
    old={r["profile"]+"/"+r["case"]:r for r in src_rows if r["kind"]=="science"}
    ctl={r["profile"]+"/"+r["case"] for r in src_rows if r["kind"]!="science"}
    rows=doc["rows"];prior={r["id"]:r for r in previous["rows"]}
    require(len(rows)==len(old)==len(prior)==38 and len(ctl)==3, "science/control counts")
    require(len({r["id"] for r in rows})==38 and {r["id"] for r in rows}==set(old)==set(prior), "science roster")
    require([r["id"] for r in rows]==[r["id"] for r in previous["rows"]], "science order")
    require(doc["controls"]==previous["controls"] and {r["id"] for r in doc["controls"]}==ctl and not (ctl&set(old)), "control roster")
    human_rows=[[c.strip() for c in line.strip().strip("|").split("|")] for line in human.splitlines() if line.startswith("| `")]
    require(len(human_rows)==38 and all(len(c)==11 for c in human_rows),"human table shape")
    require([c[0] for c in human_rows]==["`"+r["id"]+"`" for r in rows], "human roster")
    require({r["id"] for r in rows if "local_evidence" in r}==set(LOCAL_CASES), "local evidence roster")
    local_lines=[check_local_evidence(r["id"],r["local_evidence"]) for r in rows if "local_evidence" in r]
    require({r["id"] for r in rows if "historical_linux_evidence" in r}=={"science-plus/zarr"},"historical Linux reference roster")
    historical_linux_line=check_historical_linux(next(r for r in rows if r["id"]=="science-plus/zarr"))
    check_v7_evidence(rows, human)
    check_v8_local_summary(rows, human)
    check_v9_jax(rows)
    historical=set();admitted=[];deployed=[];blocked=[]
    for r,cells in zip(rows,human_rows):
        ident=r["id"];src=old[ident];pr=prior[ident]
        for k in ("legacy_fixture","legacy_terminal","selected_legacy_distribution_versions"):
            require(r[k]==src[k]==pr[k], "legacy case metadata changed")
        require(r["historical_formal"]==pr["historical_formal"], "historical evidence changed")
        if r["historical_formal"]:
            historical.add(ident)
            h=r["historical_formal"]
            require(h["state"]=="reported_historical_pass" and h["job_id"] is None and h["result_sha256"] is None and h["current_v72_reverified"] is False, "historical receipt")
        require(set(r["gates"])==REQUIRED, "legacy gate roster")
        for name,gate in r["gates"].items():
            if name=="durable_and_github":
                require(set(gate)==set(pr["gates"][name]),"durable gate roster")
                for field in gate.values():state_gate(field,states)
            else:state_gate(gate,states)
        for k in ("current_v72_site_execution","current_v72_same_id_independent_read"):
            require(r["gates"][k]==pr["gates"][k], "v72 evidence changed")
        require(type(r["next"]) is str and bool(r["next"].strip()) and type(r["public_evidence"]) is dict,"next/evidence")
        for att in r.get("attempt_history",[]):
            require(att["state"]=="measured_failed" and type(att["scope"]) is str and bool(att["scope"].strip()),"historical failed-attempt evidence")
        cur=r["current_site"]
        require(type(cur) is dict and set(cur)=={"version","deployment","actual_original","independent_same_id"} and type(cur["version"]) is int and cur["version"]==rel["version"],"case version/shape")
        dep=cur["deployment"];act=cur["actual_original"];read=cur["independent_same_id"]
        state_gate(dep,states);state_gate(act,states,("started","science_pass"));state_gate(read,states,("same_id_verified",))
        g=r["gates"]
        want=["`"+ident+"`",str(r["legacy_fixture"]["line"])]
        want += [STATE_LABEL[g[k]["state"]] for k in ("original_material","migration_link","local_original","independent_result")]
        want += [STATE_LABEL[g["durable_and_github"]["owner_private_material"]["state"]]]
        want += [STATE_LABEL[x["state"]] for x in (dep,act,read)]
        want += ["Reported PASS" if r["historical_formal"] else "—"]
        require(cells==want,"human table cell contradicts machine")
        require(all(tristate(x) for x in (act["started"],act["science_pass"],read["same_id_verified"])),"tri-state type")
        start=act["started"];science=act["science_pass"];same=read["same_id_verified"]
        if dep["state"] in VERIFIED:
            require(rel["state"] in VERIFIED,"case deployed without release evidence");deployed.append(ident)
        if act["state"]=="unknown":require(start is None and science is None,"unknown original inferred")
        if act["state"]=="blocked":
            require(start is not True and science is None,"blocked prestart contradiction");blocked.append(ident)
        if start is not True:require(science is None,"science without an actual start")
        if start is True:require(dep["state"] in VERIFIED,"actual start without deployed case")
        if act["state"]=="measured_failed":require(start is True and science is False,"measured failure without run")
        if science is True:require(start is True and act["state"] in VERIFIED,"science PASS without actual evidence")
        if act["state"] in VERIFIED:require(start is True and type(science) is bool,"verified original lacks terminal outcome")
        if read["state"]=="unknown":require(same is None,"unknown read inferred")
        if same is True:require(science is True and read["state"] in VERIFIED,"same-ID read without science evidence")
        if read["state"] in VERIFIED:require(type(same) is bool,"verified read lacks outcome")
        if start is True and science is True and same is True:
            require(dep["state"] in VERIFIED and act["state"] in VERIFIED and read["state"] in VERIFIED,"formal evidence incomplete")
            admitted.append(ident)
    require(historical==HISTORICAL,"historical reported case roster")
    current_by_id={r["id"]:r["current_site"] for r in rows}
    require(all(exact_evidence(current_by_id[k],value) for k,value in V10_CURRENT_FORMAL.items()),"v10 exact current evidence")
    require(set(V10_CURRENT_FORMAL)==set(admitted),"v10 exact admission roster")
    tally=doc["formal_tally"];old_tally=previous["formal_tally"]
    require({k:v for k,v in tally.items() if k not in ("current_v73_admitted_passes","current_v73_scope")}==old_tally,"historic tally altered")
    require(tally["science_denominator"]==38 and tally["non_science_controls"]==3 and tally["historical_owner_reported_passes"]==4 and tally["current_v72_admitted_passes"]==0,"historic tally counts")
    require(type(tally["current_v73_admitted_passes"]) is int and tally["current_v73_admitted_passes"]==len(admitted),"current formal tally not computed from evidence")
    require(type(tally["current_v73_scope"]) is str and bool(tally["current_v73_scope"].strip()),"current tally scope")
    lines=human.splitlines()
    require(sum(line.startswith("- Scientific denominator: ") for line in lines)==1 and "- Scientific denominator: **38**; separate non-science controls: **3**." in lines,"human denominator summary")
    historic=[line for line in lines if line.startswith("- Historical owner-reported formal PASS: ")]
    current=[line for line in lines if line.startswith("- Current v73 admitted formal PASS: ")]
    require(len(historic)==1 and historic[0].startswith("- Historical owner-reported formal PASS: **4/38 (10.53%)**;"),"human historical summary")
    require(len(current)==1 and current[0].startswith("- Current v73 admitted formal PASS: **"+str(len(admitted))+"/38**."),"human current summary")
    require("# LX original 38-case stage checklist (v10)" in lines, "human snapshot heading")
    require([line for line in lines if line.startswith("- Local evidence `")]==local_lines, "human local evidence contradiction")
    require([line for line in lines if line.startswith("- Historical Linux reference `")]==[historical_linux_line], "human historical Linux evidence contradiction")
    encoded=json.dumps(doc,ensure_ascii=False)
    require(not any(x in encoded or x in human for x in FORBIDDEN),"private marker")
    return {"science":38,"controls":3,"historical_reported":4,"v72_admitted":0,"active_version":73,"v73_admitted":len(admitted),"deployed_cases":len(deployed),"blocked_cases":len(blocked),"admitted_ids":admitted,"scope":"document consistency only; not independent provider/guest evidence"}
def load_context(args):
    return (read_json(args.ledger, LEDGER_SHA256),read_json(args.previous, PREVIOUS_SHA256),read_json(args.checklist),read_human(args.human))
def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    root=Path(__file__).resolve().parent
    p.add_argument("--ledger",default=root/"legacy_execution_ledger.json");p.add_argument("--previous",default=root/"stage-checklist.v3.json")
    p.add_argument("--checklist",default=root/"stage-checklist.json");p.add_argument("--human",default=root/"STAGE-CHECKLIST.md")
    return p.parse_args()
if __name__=="__main__":
    print(json.dumps(validate(*load_context(arguments())),sort_keys=True,separators=(",",":")))
