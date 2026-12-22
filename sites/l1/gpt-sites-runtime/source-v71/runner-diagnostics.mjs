// Published capabilities, not a live health check. Do not execute jobs to build this response.
export function l1RunnerCapabilities(descriptor){
 const publicArchive=({compressed_bytes,compressed_sha256,zip_bytes,zip_sha256})=>({compressed_bytes,compressed_sha256,zip_bytes,zip_sha256});
 const runtime_archive=descriptor?{
  format:descriptor.python.suffix_overlay?'pinned_private_r2_with_bundled_suffix':'pinned_private_r2',python:publicArchive(descriptor.python),fonts:publicArchive(descriptor.fonts),
  // Legacy fields identify the compressed Python archive only.
  sha256:descriptor.python.compressed_sha256,compressed_bytes:descriptor.python.compressed_bytes,
 }:{status:'unavailable_in_local_source'};
 const yes=(version)=>({version,status:'bundled'});
 return {site:'L1',kind:'deployment_manifest',automatic_external_execution:false,
  default:{tool:'runner_submit_site_wasi',runtime:'site_worker',python:'3.15.2',
   packages:{numpy:yes('2.5.4'),sympy:yes('1.14.0'),mpmath:yes('1.3.0'),svgwrite:yes('1.4.3'),networkx:{...yes('3.7'),notes:'core graph operations; optional backends and bzip2 graph I/O are not supplied'},einops:{...yes('0.8.2'),backend:'numpy'},uncertainties:yes('3.2.3'),pint:{...yes('0.25.2'),notes:'bundled units; disk caching is not available'},tabulate:yes('0.10.0'),autograd:{...yes('1.9.1'),notes:'NumPy automatic differentiation; optional SciPy integration not verified'},opt_einsum:{...yes('3.4.0'),backend:'numpy'},portion:yes('2.6.3'),sortedcontainers:yes('2.4.0'),
    transforms3d:{...yes('0.4.2'),backend:'numpy',notes:'3D rotations and coordinate transforms'},array_api_compat:{...yes('1.16.0'),backend:'numpy',notes:'optional array backends are not bundled'},pandas:{...yes('3.1.0'),notes:'serial C CSV and groupby; memory_map and optional IO engines not provided'},matplotlib:{...yes('3.11.2'),backend:'Agg',notes:'No GUI or TeX; PNG in BytesIO; optional 64 KiB PNG artifact retrieval, no Japanese fonts'},pillow:{...yes('13.0.0'),notes:'PNG and JPEG support; optional codecs not promised'},torch:{status:'not_bundled'},scipy:{version:'1.18.1',status:'bundled_subset',modules:['linalg','sparse','special','integrate','optimize','signal.windows (subset)','spatial.cKDTree (workers=1)','spatial.distance (cdist and pdist)','cluster.vq (kmeans2 and vq)'],local_smoke:['solve','lu','svdvals','spsolve','gamma','erf','logm','quad','quad_vec','simpson','trapezoid','fixed_quad','solve_ivp:RK45','solve_ivp:LSODA','brentq','root_scalar','fmin','fminbound'],cluster_scope:'SciPy kmeans2 and vq with dense NumPy, fixed initial centers tested; not sklearn or hierarchy',spatial_scope:'cKDTree nearest-point queries (workers=1); distance.cdist and distance.pdist, verified dense Euclidean only',integrate_scope:'quadrature and initial-value ODE solve_ivp; solve_bvp is not bundled',optimize_scope:'root_scalar, brentq, bisect, fmin and fminbound; no minimize, linprog or constrained optimization',signal_scope:'windows only: hann, hamming, blackman, blackmanharris, flattop, bartlett, tukey, kaiser, gaussian; no full scipy.signal or scipy.fft',partial_modules:['linalg','sparse','special','integrate','optimize','signal','spatial','cluster'],not_bundled:['fft','interpolate','ndimage','stats']},sklearn:{version:'1.9.1',status:'bundled_subset',modules:['linear_model.LinearRegression','tree.DecisionTreeClassifier','preprocessing.OneHotEncoder','metrics.accuracy_score','metrics.confusion_matrix','metrics.f1_score'],scope:'Dense linear fit/predict, a small dense decision-tree classifier, and dense OneHotEncoder fit/transform with unknown categories ignored. Validated accuracy, confusion matrix, and binary F1 on held-out labels. Other metrics and preprocessing APIs, sklearn KMeans, neighbors, score and sparse fitting are not verified.'}},
   runtime_archive,package_install:false,network:false,host_shell:false},
  alternate_profiles:[{name:'numpy',tool:'runner_submit_site_wasi',input:{profile:'numpy'},numpy:'2.4.6',scope:'restricted numeric operations, not general Python'}],
  implemented_limits:{active_jobs:1,python_source_bytes:16384,text_workspace_file_bytes:8192,binary_mcp_put_bytes:262144,segmented_transfer_bytes:1048576,transfer_chunk_bytes:65536,raw_transfer_bytes:8388608,raw_transfer_chunk_bytes:1048576,binary_single_range_bytes:262144,wasm_guest_linear_memory_bytes:100663296},
  job_recovery:{expired_lease:'hold_slot_until_matching_terminal_receipt',automatic_retry:false,request_receipt_max:2048,capacity_exhausted:'reject_new_requests',legacy_receipts:'only_records_still_available_when_migrated'},
  artifact_output:{submit_tool:'runner_submit_site_wasi',opt_in:{artifact:'png'},max_bytes:65536,max_pixels:1048576,read_tool:'runner_result',alternate_read_tool:'runner_artifact_read',mime_type:'image/png',guest_fd_env:'L1_ARTIFACT_FD',scope:'one PNG per successful opted-in job; private immutable receipt; no general file output'},
  project_bundle:{tool:'runner_project_run',library_type:'pure_python',zip_bytes_each:262144,entries_each:128,expanded_bytes_each:2097152,compression:['stored','deflate'],native_extensions:false},
  inline_dependencies:{tool:'runner_submit_site_wasi',input:'inputs.dependency_ids',runtime:'pure_python_zipimport',count:3,zip_bytes_each:262144,expanded_bytes_each:2097152,native_extensions:false},
  bundle_resource_profile:'resources',
  dataset_dependencies:{tool:'runner_dataset_run',input:'inputs.dependency_ids',guest_range_bytes:262144,read_only:true,artifact:'png_or_binary'},
  general_execution:{project_inputs:true,project_dataset_range:true,dependency_ids:3,artifact:{type:'binary',max_bytes:65536,read_tool:'runner_binary_read',read_range_bytes:8192,content_addressed_dataset:true},result_retention:{opt_in:'inputs.retain_result',archive_new_wasi_only:true,requires_retained_request:true,storage_lifetime:'site_storage_policy',historical_backfill:false}},
  directory_dependencies:{input:'inputs.directory_dependency_id',format:'lx.directory/v1',container_bytes:2097152,file_bytes:1048576,file_count:256,node_count:1024,read_only:true,path:'/lx-deps',combined_dependency_slots:3,native_extensions:false},
  named_inputs:{input:'inputs.datasets',count:4,range_bytes_each:262144,total_bytes:1048576,range_sha256_required:true,path:'/work/input-NAME.bin',read_only:true,legacy_dataset_exclusive:true},
  named_outputs:{input:'inputs.outputs',count:4,max_bytes_each:262144,max_total_bytes:1048576,guest_fd_env:'L1_OUTPUT_FDS',read_tool:'runner_output_read',read_range_bytes:8192,all_required:true,legacy_artifact_exclusive:true,content_addressed_dataset:true},
  binary_output_limit:{input:'inputs.artifact_limit',requires:'artifact=binary',default_bytes:65536,max_bytes:262144,png_unchanged:true},
  raw_transfer:{start:'runner_transfer_stream_start',transport:'owner-authenticated_binary_http',limit_bytes:8388608,chunk_bytes:1048576,whole_verification:'r2_sha256_conditional_stream_put'},
  indexed_transfer:{start:'runner_transfer_stream_start',auto_selected_above_bytes:8388608,transport:'owner-authenticated_binary_http',limit_bytes:268435456,chunk_bytes:4194304,publication:'immutable_index_with_incremental_whole_sha256',guest_range_bytes:262144},
  not_verified_on_l1:['external_large_binary_upload','1_to_2_gb_dataset_read','large_model_inference'],
  check:{explanation:'This is a deployment manifest, not an import or load test.',actual_runtime:'runner_result reports the engine and Python version used.'}};
}
export function l1FailureDiagnostic(j){
 const why=j.result?.termination??j.error??'';
 const tail=String(j.result?.stderr??'').trim().split('\n').at(-1)??'';
 const diag=(category,action,retry,alternative=null)=>({category,action,retry_unchanged:retry,alternate_environment:alternative,automatically_replayed:false});
 if(why==='pinned_runtime_unavailable')return diag('runtime_version_unavailable','The pinned L1 build is not present. Inspect versions and explicitly choose a compatible build or a new job.',false);
 if(why==='runtime_plot_assets_unavailable')return diag('runtime_plot_assets_unavailable','Pinned plot assets were absent or failed integrity checks. No Python started.',false);
 if(/^runtime_part_(missing|size_mismatch)$/.test(why))return diag(why,'A pinned runtime segment was absent or had the wrong length. No Python started.',false);
 if(why==='runtime_archive_unavailable')return diag('runtime_archive_unavailable','The exact package archive was absent or did not verify. No Python started; check the pinned L1 release before retrying.',false);
 if(why==='fuel_exhausted')return diag('execution_budget','Reduce work per job or choose an approved environment with a larger compute budget.',false,'larger_isolated_runner');
 if(why==='site_wasi_interrupted')return diag('interrupted','Inspect the stored result and output before deciding whether to submit a new job. This job is not auto-replayed.',null);
 if(why==='runtime_trap')return diag('runtime_trap','Inspect stderr and simplify the program; a trap alone does not identify memory exhaustion.',null);
 if(why==='dataset_not_found'||why==='dataset_range_mismatch')return diag('dataset_input','Check the dataset ID and selected byte range before submitting again.',false);
 if(why==='project_bundle_unavailable'||why==='project_bundle_integrity'||/ValueError: bundle_/.test(tail))
  return diag('invalid_dependency_bundle','Verify the exact ZIP hash, allowed file types and package layout before retrying.',false);
 if(/^ModuleNotFoundError:/.test(tail))return diag('missing_dependency','Check the module name and runner_capabilities. A compatible pure-Python dependency can be supplied by pinned ZIP ID; native extensions need a compatible build.',false,'runner_with_required_dependency');
 if(/^ImportError:/.test(tail))return diag('import_failure','Inspect the traceback; the module may be present but incompatible or partially imported.',false);
 if(/^MemoryError(?::|$)/.test(tail))return diag('guest_memory','Use smaller arrays or a separately approved runner with more memory.',false,'larger_isolated_runner');
 if(j.result?.stderr)return diag('program_error','Read the traceback and correct the program or inputs before retrying.',false);
 return diag('unclassified','Inspect the stored error and logs before retrying.',null);
}
