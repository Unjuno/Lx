import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';

const workerPins={
 'worker.mjs':'b7293e9470971170710651394166d3b1ef80f15b',
 'research-runner.mjs':'5a2ca35d190e61d9385049b56418bf37aaa7e796',
 'project-bundle.mjs':'64b2416507a6db201eaa811ab50c342051018964',
 'runner-diagnostics.mjs':'e1d1452d27dd285dbd70e6bb5a35ab91ea500957',
 'multipart-probe.mjs':'a01107eb92424b730104ed2729943304d2936b3c',
 'numeric.mjs':'cda108658289051c0929ebbe7898126f150523fe',
 'l1-script.mjs':'8a0149082a4815a9cb26d43472c881990e36078b',
 'transfer-session.mjs':'5c8689561d7e5fbf693588a05bd2fb1a28fe59ec'
};
const runtimePins={
 wasm:'fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096',
 stdlib:'f5117df147ff477e1b796249a3c28352ae3dd2e055eaf75b4b667a8063f803e9',
 loader:'4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5',
 shim_dist:'699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9',
 shim_package:'4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c',
 plot_assets:'empty-test-placeholders-204'
};
const profiles={
 '--scipy-repairable-reliability':{requestID:'public-v38-repairable-reliability-once',projectSize:7615,expectedProject:'35389e4fc2dbd78eacac5e03bc61c0280941231e20cc6900a0c3ae7939fdd24c',expectedInput:'472987cef2d657a1cbba9dabff4adffe1169465dfd0c8fe50a93300297d56027',caseIDs:["repairable-two-stage","three-stage","exact-time-zero","short-horizon","failure-blocked","rate-time-bound"],tool:'../repairable-reliability/project_tool.py',toolPin:'6eb432ff4481eb9687d627250aee8a06bf9a461d'},
 '--scipy-typed-darcy':{requestID:'public-v38-typed-darcy-once',projectSize:7563,expectedProject:'3a57de5b8dcc2ab4827525f89dbb3115d13da2f48c69370f7ffea54d78319848',expectedInput:'b02117bff0135bf22ac87c060eaa5e08ff247e5841775417268fc48bdc10d8a0',caseIDs:["uniform-gradient","recharge-and-pump","sealed-interface","left-sealed","closed-island-unbalanced","closed-island-unanchored"],tool:'../typed-darcy-column/project_tool.py',toolPin:'777d3526aed568dac61c71a416d718bc19e3fcab'},
 '--scipy-spectral-unmixing':{requestID:'public-v38-spectral-unmixing-once',projectSize:9024,expectedProject:'1bce5c1ab015e2031d6d43008f84cd413d26ba6dd641b556ea6ef42147e2b222',expectedInput:'15baa0ebdeaec0bec493f9452b91b8d82a19e8719323ca69ffd1591562d147e0',caseIDs:["calibrated-mixture","irregular-observed","identical-lines","nonphysical-negative","silent-detector","unresolved-grid"],tool:'../spectral-unmixing/project_tool.py',toolPin:'21dfee4b9632f8d40c31c48ba367460fc4948004'},
 '--scipy-spectral-moments':{requestID:'public-v38-spectral-moments-once',projectSize:5842,expectedProject:'4ff0ee0eda6a229be63b8604d1aa65e90d8621cac6eb22775e5c0dd36687b85b',expectedInput:'d5b264c2adac3e1ff772c6ef979f3bb9ed9ebef269836e84fdb3a4d9559e582a',caseIDs:["constant-band","quadratic-symmetric","asymmetric-irregular","amplitude-x3","zero-power","unresolved-support"],tool:'../spectral-moments/project_tool.py',toolPin:'0604a467ce5a2b36a628148a62c57f1ed1a92ff0'},
 '--scipy-voigt-spectroscopy':{requestID:'public-v38-voigt-spectroscopy-once',projectSize:4887,expectedProject:'d417e11e2b9e8ca68887539bd3fdee686bd8c78579138a52aac9ec1eaf651b36',expectedInput:'29211195633d7be2ae8e8c79341a9118969d987be07790db649257d4920f1cae',caseIDs:["gaussian-limit","lorentz-limit","mixed","scaled-mixed","narrow-lorentz-wing","wide-lorentz-component"],tool:'../voigt-spectroscopy/project_tool.py',toolPin:'867c53cf2eba8073cbdbb964dd6d882a78c2de80'},
 '--numpy-reversible-state-population':{requestID:'public-v38-reversible-state-population-once',projectSize:6996,expectedProject:'47cbfa24758de3d1db7309822f9b012d6604c891e25da83a610bd11b8d20b115',expectedInput:'6c47713ffffc61557fa076ece7472ac81dba8f672b27d3cfd7fcd403ddd3929b',caseIDs:["unequal-two-state","three-state-chain","disconnected","exact-time-zero","short-time","rate-time-bound"],tool:'../reversible-state-population/project_tool.py',toolPin:'70063da73c55cb709671ba2ac04fe6546485bd10'},
 '--scipy-thermal-penetration':{requestID:'public-v38-thermal-penetration-once',projectSize:4736,expectedProject:'acfc9f775540a2f5de28f530a67c8189486d0f0613f32df85eb7f9f001fcf723',expectedInput:'b29ee571f859117fdeff5de918224ffcaa0a55f5143040ba3c1fa13b56069c65',caseIDs:["surface","near","deep","far-tail","surface-time-x4","sign-cooling","zero-step"],tool:'../thermal-penetration/project_tool.py',toolPin:'5e0a02bb469050061fd5780e33a838ae38e41b49'},
 '--scipy-banded-systems':{requestID:'public-v38-banded-systems-once',projectSize:8182,expectedProject:'4b58345a807d8399d23faac1cbad9af792c3de358f6f38d956cb36ca17f6b38c',expectedInput:'70a7a06bde7324329be0392770c2e7af711e0d872cea1df6a73cb9e8255e9e0d',caseIDs:["pivot-tridiagonal","wider-advection","heat-tridiagonal","stiffness-pentadiagonal","singular","indefinite"],tool:'../banded-systems/project_tool.py',toolPin:'e0590a88549cdbbb9229eb37387abad479b210da'},
 '--numpy-weighted-sensor-pca':{requestID:'public-v38-weighted-sensor-pca-once',projectSize:7000,expectedProject:'7c340c1d09194d7121e302ec936ca57d27be356b45c7161a4d99284210fd7b4a',expectedInput:'403b1924883d0925a4ab195a50f79705e19f297c5bdc8ba5456e1ef56e4931a4',caseIDs:["translated-distinct","tied-top","rank-one","zero-variance"],tool:'../weighted-sensor-pca/project_tool.py',toolPin:'349d1b74a1678c04ca82c56d1f01863d30a117ba'},
 '--scipy-boundary-sensitivity':{requestID:'public-v38-derivative-once',projectSize:4916,expectedProject:'9489752830a98cb27c605b6345d2151fb9704afb95568ed79a634a40d2771c4c',expectedInput:'3c9edcdab157bf1545e89976f9c2b6349812a4ba955f75beef71374f98402c58',caseIDs:["lower-bound-right","interior-centered","upper-bound-left","stiff-decay-centered","zero-response-right","lower-bound-positive","interior-log-centered"],tool:'../boundary-sensitivity/project_tool.py',toolPin:'c547767547eb4e3a5a48e0f3d28888d825bf378a'},
 '--scipy-graph-laplacian':{requestID:'public-v38-laplacian-once',projectSize:7732,expectedProject:'4017e955f4c8ddf4fbe411156e3806ce08d5066efa2e667b04d0abe488c02c17',expectedInput:'f07ddb1890cf0cfecb63d9d66455792a7128f3fcac702be89f7ab0b73cefa57a',caseIDs:["directed-in","directed-out","symmetrized","normalized","directed-normalized","loops-only","one-vertex"],tool:'../graph-laplacian/project_tool.py',toolPin:'b572511e3151c5cc9fa2356bee56b3b215912536'},
 '--scipy-matrix-free-lsmr':{requestID:'public-v38-lsmr-once',projectSize:7951,expectedProject:'17d74c491307b4afafed5a8dca06f8bdddd255b40f39bdff2d7b78619b8d3924',expectedInput:'cd6b735838567650efaba4cb0d15e6b0ecebfc9b59a8de770217d96da2f918c9',caseIDs:["anchored-noisy","damped","gradient-only-damped","unanchored","iteration-cap","zero"],tool:'../matrix-free-lsmr/project_tool.py',toolPin:'44b6c70cf752b46bca0005bcadba07de71780b41'},
 '--scipy-heat-inverse':{requestID:'public-v38-heat-inverse-once',projectSize:5877,expectedProject:'e2139a4b17efe4a2074fb401c4c44b3a19332a43e95c3e6a09aec6883b6a1d18',expectedInput:'410f3783c299623c833a3fc6bf6dd72a639e282e2c5155d85da37a8782c60b9e',caseIDs:["mixed-heating","mixed-cooling","tiny-flux","radiation-only","pure-convection-endpoint","outside-bracket","unidentifiable"],tool:'../heat-flux-inverse/project_tool.py',toolPin:'6e0a33c52509cb453d4701ae8da172b36da8f84d'},
 '--scipy-krogh':{requestID:'public-v38-krogh-once',projectSize:5887,expectedProject:'74c13407b64c7d20b50bbd0a13a7833589d4455dfdcf736a2ceb1ad25199bc4b',expectedInput:'73a2093cf4f040de66e543f6035f3386c8830f579d8637fd5e1ba41df86ea708',caseIDs:["calibration-slope","curvature","close-nodes","arbitrary-readings","unsorted","too-many-repeats","too-close","extrapolation"],tool:'../krogh-calibration/project_tool.py',toolPin:'56d05c93c0d8d3b2cc8c9732565880ac60ed0411'},
 '--scipy-fir-filter':{requestID:'public-v38-fir-once',projectSize:6148,expectedProject:'4ef5edf13ed6dde3b9620b22c9ffb549677704254c182fcb97be2078e42227f5',expectedInput:'02413c2216e1b980f8bf378c5e8b753d565bd1cdc454d1bfd9a54b5e8dbaadf8',caseIDs:["impulse","prime-and-chunk","one-tap","zero-input-tail"],tool:'../fir-filter/project_tool.py',toolPin:'7e974c59792602817288e1275aae7a0ff4ce7658'},
 '--scipy-sos-response':{requestID:'public-v38-sos-once',projectSize:5850,expectedProject:'78fd75f2644790eaa25a7bfa4e5e138ce5d6f41934cd9920da07c22ff1475833',expectedInput:'aa39a83b1695826505669108776d7d41f46cd27bd5da1730f989143203f18a9b',caseIDs:["near-unit","cascade","reciprocal-gain","reordered","sample-rate-scaled"],tool:'../sos-response/project_tool.py',toolPin:'b1d099c59293ad41bb35e8d03d4887f2b53ac186'},
 '--scipy-kruskal':{requestID:'public-v38-kruskal-once',projectSize:4692,expectedProject:'6be1410ed7a63b534f8adc02aaa5d5a66e5f0bc27cf30a507bcecdbd26f98c92',expectedInput:'64a1b03b1618b680240818323782ab58b133d7a8d9a0bb586574ddb722f447a4',caseIDs:["three-tied","unbalanced","all-tied","two-groups","identical"],tool:'../kruskal-wallis/project_tool.py',toolPin:'4d7d6ac53062b740e070f2f74b7aa690d453a4a9'},
 '--scipy-logrank':{requestID:'public-v38-logrank-once',projectSize:6857,expectedProject:'c476d441e8a6bf7b521c5e5e7a1c8c416dbea9b32abb5fd2e06600b494e2ef34',expectedInput:'29b7f23920981d6fbd77a905a91549b4e715034a52010da188c75047754cd595',caseIDs:["ties","less","greater","swapped","identical","all-censored","zero-overlap"],tool:'../logrank/project_tool.py',toolPin:'f4915fd9e9ad43a592f2da2020821de075eed320'},
 '--scipy-kaplan-meier':{requestID:'public-v38-km-once',projectSize:5138,expectedProject:'d4cd6639c78985eb07057f6712809edfa47dd4e65d0a539939437ccd4169bd2f',expectedInput:'62bf09c2e084be64fbaa60c2015abfc199a4af258e591fe7ea954a470a3e3e73',caseIDs:["ties","all-censored","simultaneous-final-events","uncensored"],tool:'../kaplan-meier/project_tool.py',toolPin:'01c28f8984f78225491f801b76f5eac7a109b2fb'},
 '--scipy-fisher-exact':{requestID:'public-v38-fisher-exact-once',projectSize:5059,expectedProject:'1c98187f97aadc306ca70a6100c48635194f25b2be0c0ff1477c3722b4d0dfd2',expectedInput:'96e5316ddcceeb5114095956bbbc275bb8dc306fa4aef50e4ed41c065ae16cc2',caseIDs:["legacy-two","legacy-less","legacy-greater","zero-cross","zero-diagonal","empty-margin","equal-two-modes","upper-tail"],tool:'../fisher-exact/project_tool.py',toolPin:'0c503fb1b84db452b9b174b5fa237e55fac9c8cf'},
 '--scipy-binomtest':{requestID:'public-v38-binomtest-once',projectSize:4963,expectedProject:'b40c2348b8c5f4a5e98dbb9ae8a01d2a971972171e33610a889cbceed6783aa0',expectedInput:'320117f734ff25c5130e67caed3368af481e1be930659ed35067b0bd795fa14d',caseIDs:["published","symmetric-tie","one-sided-less","one-sided-greater","zero-success","all-success","null-zero","null-one"],tool:'../binomtest/project_tool.py',toolPin:'aa925f650bd5a3125b9873db88399d1bb9f89f75'},
 '--mean-coverage':{requestID:'public-v38-mean-coverage-once',projectSize:4859,expectedProject:'9fc6570aec7422dd435fc65e7f227bb2d27cf7c4593556f678542a523e3a31b3',expectedInput:'1cc3fee9e6fb91614c0ecb561d8f7d763c4b75493369e5fe40a1717d302264c0',caseIDs:['mean-coverage'],tool:'../mean-coverage/project_tool.py',toolPin:'5345918edf1860c65a556cb10d1b72ab2eaeb305'},
 '--stiff-restart-b':{requestID:'public-v38-stiff-segment-b',projectSize:6019,expectedProject:'bbba4cf11c562c02f22000c4089c1a4f15ac98cf1652e9188eff4dc6950c70ca',expectedInput:'8735d72f313b796e96be9b4b40f98c5d26de556057131c4e1a50ef731db6f845',caseIDs:['stiff-restart'],tool:'../stiff-restart/project_tool.py',toolPin:'8dbf16054bb730b61f4054b058af3e8bf2432866'},
 '--stiff-restart-a':{requestID:'public-v38-stiff-segment-a',projectSize:5649,expectedProject:'25c7bbe4cf2018b1d3e5c4fd015f1dc96de8ddafcde3b6df7f590e8a3ff758bc',expectedInput:'63b81efbdfc3dcbfbb38127832879a034c10060071de149933fa784613944978',caseIDs:['stiff-restart'],tool:'../stiff-restart/project_tool.py',toolPin:'8dbf16054bb730b61f4054b058af3e8bf2432866'},
 '--stiff-forecast':{requestID:'public-v38-stiff-forecast-once',projectSize:8620,expectedProject:'ece9e1ed0de775d0141fb60e1abeaccb619d34d63d350771c37b01e089a951a7',expectedInput:'423a8712d47755282699fe7921c0f74df54db4fee8ebbf487cb6e81a89832122',caseIDs:['stiff-forecast'],tool:'../stiff-forecast/project_tool.py',toolPin:'afe111eb26b8ef81f9144b8efe5bbb5eb79d2ff2'},
 '--ode-calibration':{requestID:'public-v38-ode-calibration-once',projectSize:7297,expectedProject:'5cd34cace79ee5dbbe0aed981174cc233b7097c0fbde43d8260709bd8c359531',expectedInput:'229d2d9f86cd69050a8b704fc28a697062d45b0bd09cf2bc405afc194233afa3',caseIDs:['coupled-calibration'],tool:'../coupled-ode-calibration/project_tool.py',toolPin:'ded63a1902b78d746bc5584bdfa0de2d14b1a9b6'},
 '--robust-fit':{requestID:'public-v38-robust-once',projectSize:9770,expectedProject:'388ca1d16ed6b6c8bc78142e22c7637a7336b62b1a3e037768900dcd1912326b',expectedInput:'8afce6c87a737afc0c40f49f59185ba488aed0dd6c2873b1f7182a16ed47d9ff',caseIDs:['thermal-outliers'],tool:'../robust-relaxation/project_tool.py',toolPin:'b08361921a5532329fe5330c011e98936cc5c037'},
 '--joint-compatibility':{requestID:'public-v38-compat-once',projectSize:17136,expectedProject:'4969ea2b29252326d942c99876dace4801a432c966de74f959c90534abbf21ef',expectedInput:'a3b344ed390120b0aa0a45c287523db4a82fb503f63acf46681cf352fb00faf5',caseIDs:['joint-relaxation'],tool:'../joint-compatibility/project_tool.py',toolPin:'adf44e389f9ec9d138fcb4ab8dd763a3a536cf7f'},
 '--joint-fit':{requestID:'public-v38-joint-fit-once',projectSize:10817,expectedProject:'8eef7c5d4c3018881e8419de9c76513606c61dc07575b0f85b154df1d763dc51',expectedInput:'5007ca90b76e6615aac69234ad12732cf0a5f0738809cdff2461cdf98c58f1c6',caseIDs:['joint-relaxation'],tool:'../joint-relaxation/project_tool.py',toolPin:'3526242fbb2e4d57b3364e3abc3cf08e286899c7'},
 integration:{
  requestID:'public-v38-project-integration-once',projectSize:8908,
  expectedProject:'631f9db1d9c55c13d0866b22bbee3a93eba0b6f41363cb9e2b2c86c484ffc7ae',
  expectedInput:'9cb86458bfa96d6c2b07cbbe8d209e9409202d4590e66150d2e4e0cb3ac54e42',
  caseIDs:['narrow-tiny-weight','broad-negative-slope','flat-in-log-domain',
   'cubic-heavy-tail','shifted-cubic-tail','steep-small-series'],
  tool:'project_tool.py',toolPin:'b456e389514c9bd4fb0e2dc9f584da509be81400'},
 '--gaussian-risk':{
  requestID:'public-v38-gaussian-risk-once',projectSize:6226,
  expectedProject:'3ec178c2e1a2320300d9a30e5b70eb079ca3d6e3f702d1d8b6f75ab3ed1b7d04',
  expectedInput:'1526064b7af2c9d3ee4b13af939904dccf4232ee58d590381a3c8438e834ff45',
  caseIDs:['zero-threshold-orthant','independent-margins','shared-load',
   'opposing-load','ultrarare-joint-tail','asymmetric-thresholds'],
  tool:'../gaussian-uncertainty/project_tool.py',toolPin:'d51d25600314f2b1c46cad842cee94c93d509b15'},
 '--thermal-fit':{
  requestID:'public-v38-thermal-fit-once',projectSize:9693,
  expectedProject:'e2dfe414d550bd58cea244f67e0a08add2d2fc1d309281b7f5550f157a44dc3e',
  expectedInput:'b9487371eead39d512a9b6a10c05162fc105b574ba75f92c77fa0b8eced39921',
  caseIDs:['thermal-relaxation'],
  tool:'../thermal-relaxation/project_tool.py',toolPin:'461cfdff58e34e43fba6cd4f3be923d7f9225a6b'},
};
const args=process.argv.slice(2);
const profileMode=['--gaussian-risk','--thermal-fit','--joint-fit','--joint-compatibility','--robust-fit','--ode-calibration','--stiff-forecast','--stiff-restart-a','--stiff-restart-b','--mean-coverage','--scipy-binomtest','--scipy-fisher-exact','--scipy-kaplan-meier','--scipy-logrank','--scipy-kruskal','--scipy-sos-response','--scipy-fir-filter','--scipy-krogh','--scipy-heat-inverse','--scipy-matrix-free-lsmr','--scipy-graph-laplacian','--scipy-boundary-sensitivity','--numpy-weighted-sensor-pca','--scipy-banded-systems','--scipy-thermal-penetration','--numpy-reversible-state-population','--scipy-voigt-spectroscopy','--scipy-spectral-moments','--scipy-spectral-unmixing','--scipy-typed-darcy','--scipy-repairable-reliability'].includes(args[0])?args.shift():'integration';
const {requestID,projectSize,expectedProject,expectedInput,caseIDs,tool,toolPin}=profiles[profileMode];
const hash=b=>createHash('sha256').update(b).digest('hex');
if(['--ode-calibration','--stiff-forecast','--stiff-restart-a','--stiff-restart-b'].includes(profileMode))runtimePins.stdlib='ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db';
if(profileMode==='--scipy-binomtest')runtimePins.stdlib='82d2c2a1c1dacf6538ac1438a66e7a436831f15d28eca57afb3c23f6929be165';
if(profileMode==='--scipy-fisher-exact')runtimePins.stdlib='a669482d2382e4b2c33079734090c13de585bdc2710f98e7bd43b3bfd97afff3';
if(profileMode==='--scipy-kaplan-meier')runtimePins.stdlib='ae5bf1c18b5e4f40712110b4c10d9a3854a0dade6a362caec8dae019148c4eb7';
if(profileMode==='--scipy-logrank')runtimePins.stdlib='59007a00d8841826546a37cbbd0374b8f01ccc17a55a9e4c6b7fb5dda927b987';
if(profileMode==='--scipy-kruskal')runtimePins.stdlib='bf12d10fe01c1b8b55d4f623a4b30c03a1ff5f73e20e5346b7a473c26fe4714a';
if(profileMode==='--scipy-sos-response')runtimePins.stdlib='f161c7795f688765da8ba208c46508f4a9ae61b9c602b33d956ce138e1729aa1';
if(profileMode==='--scipy-fir-filter')runtimePins.stdlib='24a2cef2dd055e8addbb967a4936bafae13f7d6be2d33a5fb960e49baaf447b6';
if(profileMode==='--scipy-krogh')runtimePins.stdlib='e6ba77d5cd19a3abd9701596c93e5e4a1ae8e82b2bca700c0108f8b5bab22211';
if(profileMode==='--scipy-heat-inverse')runtimePins.stdlib='204c89341f670a0701cc6549571eece7a97b8c405188226358906ae1be2b3dcd';
if(profileMode==='--scipy-matrix-free-lsmr')runtimePins.stdlib='f4a56be15eabb22d261a234491995fa32e65d3866de366991cc51cc83ebc8580';
if(profileMode==='--scipy-repairable-reliability')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--scipy-typed-darcy')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--scipy-spectral-unmixing')runtimePins.stdlib='4906224b873f202456548265a5f85ee62da67cf45c511c145b2325af86eeaeb6';
if(profileMode==='--scipy-spectral-moments')runtimePins.stdlib='4906224b873f202456548265a5f85ee62da67cf45c511c145b2325af86eeaeb6';
if(profileMode==='--scipy-voigt-spectroscopy')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--numpy-reversible-state-population')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--scipy-thermal-penetration')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--scipy-banded-systems')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--numpy-weighted-sensor-pca')runtimePins.stdlib='1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362';
if(profileMode==='--scipy-boundary-sensitivity')runtimePins.stdlib='cbc4f63fda08320af454cb7de03723a27f9d6212393bb880042b0b0823c8d69f';
if(profileMode==='--scipy-graph-laplacian')runtimePins.stdlib='e0819607f2fb2140c83c13bc0c82aaca40c672c781f6a162cbefcec93d0a79cf';
const build=hash(JSON.stringify({schema:'lx.offline-project-runtime/v1',workerPins,runtimePins}));
if(args.length===1 && args[0]==='--runtime-build'){console.log(build);process.exit(0);}
assert.ok(args.length===4 || args.length===5,
 'usage: run_project_wasi.mjs [--gaussian-risk|--thermal-fit] ODE_WASM INTEGRATION_ZIP V43_LOADER PREPARED_DIR [DURABLE_START_COMMIT]');
const [wamPath,zipPath,loaderPath,dir,startCommit]=args;
const doRun=startCommit!==undefined;
assert.ok(!doRun || /^[0-9a-f]{40}$/.test(startCommit));
assert.equal(process.version,'v24.24.0');
const base=fileURLToPath(new URL('../../../',import.meta.url));
function read(p,n){
 const st=fs.lstatSync(p);
 assert.ok(st.isFile()&&st.size>0&&st.size<=n,String(p));
 return fs.readFileSync(p);
}
function pin(p,n,h){
 const b=read(p,n);
 assert.equal(b.length,n,String(p));
 assert.equal(hash(b),h,String(p));
 return b;
}
function gitBlob(p){
 const b=read(p,65536);
 return createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
}
for(const [f,expected] of Object.entries(workerPins))assert.equal(gitBlob(path.join(base,f)),expected,f);
const wasm=pin(wamPath,27543386,runtimePins.wasm),zip=pin(zipPath,profileMode==='--scipy-repairable-reliability'?14930890:profileMode==='--scipy-typed-darcy'?14930890:profileMode==='--scipy-spectral-unmixing'?14937901:profileMode==='--scipy-spectral-moments'?14937901:profileMode==='--scipy-voigt-spectroscopy'?14930890:profileMode==='--numpy-reversible-state-population'?14930890:profileMode==='--scipy-thermal-penetration'?14930890:profileMode==='--scipy-banded-systems'?14930890:profileMode==='--numpy-weighted-sensor-pca'?14930890:profileMode==='--scipy-boundary-sensitivity'?14983438:profileMode==='--scipy-graph-laplacian'?14947812:profileMode==='--scipy-matrix-free-lsmr'?14932994:profileMode==='--scipy-heat-inverse'?15023641:profileMode==='--scipy-krogh'?14947713:profileMode==='--scipy-fir-filter'?14957556:profileMode==='--scipy-sos-response'?14948443:profileMode==='--scipy-kruskal'?14976311:profileMode==='--scipy-logrank'?14978094:profileMode==='--scipy-kaplan-meier'?14968017:profileMode==='--scipy-fisher-exact'?14945915:profileMode==='--scipy-binomtest'?15039636:['--ode-calibration','--stiff-forecast','--stiff-restart-a','--stiff-restart-b'].includes(profileMode)?15114028:14993179,runtimePins.stdlib);
pin(loaderPath,6570,runtimePins.loader);
const shim=path.join(path.dirname(loaderPath),'shim');
const shimDist=path.join(shim,'dist');
assert.equal(hash(JSON.stringify(fs.readdirSync(shimDist).sort().map(name=>[name,hash(read(path.join(shimDist,name),65536))]))),runtimePins.shim_dist);
pin(path.join(shim,'package.json'),1373,runtimePins.shim_package);
const project=pin(path.join(dir,'project.zip'),projectSize,expectedProject);
const prepared=JSON.parse(read(path.join(dir,'manifest.json'),16384));
const upload=JSON.parse(read(path.join(dir,'dataset-put.args.json'),4*Math.ceil(projectSize/3)+1024));
const submit=JSON.parse(read(path.join(dir,'project-run.args.json'),4096));
assert.equal(prepared.project_id,expectedProject);
assert.equal(prepared.input_sha256,expectedInput);
assert.equal(prepared.runtime_build,build);
assert.equal(prepared.request_id,requestID);
assert.deepEqual(prepared.case_ids,caseIDs);
assert.deepEqual(submit,{project_id:expectedProject,request_id:requestID,entry_module:'lx_integration_entry',argv:[]});
assert.deepEqual(upload,{expected_sha256:expectedProject,base64:project.toString('base64')});
for(const file of ['accepted.json','result.json'])assert.throws(()=>fs.lstatSync(path.join(dir,file)),{code:'ENOENT'});
const pythonTool=fileURLToPath(new URL(tool,import.meta.url));
assert.equal(gitBlob(pythonTool),toolPin,'certifier code pin');

// Compiling admits format and import checks without creating or running an instance.
function leb(b,i){let n=0;for(let k=0;k<5;k++){assert.ok(i<b.length);const c=b[i++];n+=(c&127)*2**(7*k);if(c<128){assert.ok(n<=0xffffffff);return[n,i]}}throw Error('bad uleb')}
const sections=new Map();
for(let i=8;i<wasm.length;){const id=wasm[i++],[n,p]=leb(wasm,i);assert.ok(p+n<=wasm.length&&(!id||!sections.has(id)));if(id)sections.set(id,wasm.subarray(p,p+n));i=p+n;}
assert.ok(!sections.has(8));
assert.deepEqual(sections.get(5),Buffer.from([1,1,0x80,5,0x80,12]));
const module=new WebAssembly.Module(wasm);
assert.equal(hash(JSON.stringify(WebAssembly.Module.imports(module))),'5735fa86cd8745d1aedb7734c03d4b46e1e07e1ec89c7acc65b84977ba63d7ed');
assert.deepEqual(WebAssembly.Module.exports(module).map(x=>[x.name,x.kind]),[['memory','memory'],['_start','function'],['__l1_remaining','global']]);

globalThis.fetch=()=>{throw Error('offline test');};
let instances=0, callbacks=0;
const original=WebAssembly.Instance;
WebAssembly.Instance=new Proxy(original,{construct(t,a){
 assert.ok(doRun,'guest forbidden in preflight');
 assert.equal(++instances,1,'no second guest allowed');
 return Reflect.construct(t,a);
}});
const {createWasiRunner}=await import(pathToFileURL(loaderPath).href);
const run=createWasiRunner(module,zip,new Uint8Array(0),
 Object.fromEntries([['matplotlibrc',[0,0]],...Array.from({length:203},(_,i)=>['unused'+i,[0,0]])]));
globalThis.l1BuildRuntimeDigest=build;
let guestMs=null;
globalThis.l1LoadWasi=async()=>({runWasi(code,options,bucket){
 assert.ok(doRun && bucket===storage);
 assert.equal(++callbacks,1);
 assert.deepEqual(Object.keys(options).filter(k=>options[k]!==undefined),['projectFiles']);
 assert.equal(options.projectFiles.length,1);
 assert.equal(options.projectFiles[0].name,'project.zip');
 assert.equal(hash(options.projectFiles[0].data),expectedProject);
 assert.equal(hash(code),started.active.execution_manifest.source_sha256);
 const t=performance.now();
 try{return run(code,options);}finally{guestMs=performance.now()-t;}
}});
const {default:worker}=await import(pathToFileURL(path.join(base,'worker.mjs')).href);
const entries=new Map(), settled=[];
let etags=0, rpc=0, claims=0, terminalWrites=0, started;
const storage={
 async put(key,value,{onlyIf}={}){
  const prior=entries.get(key);
  if(onlyIf?.has('If-None-Match')&&prior ||
     onlyIf?.has('If-Match')&&onlyIf.get('If-Match')!=='"'+prior?.etag+'"')return null;
  const body=typeof value==='string'?value:new Uint8Array(value);
  if(typeof body==='string'&&body[0]==='{'){
   const parsed=JSON.parse(body);
   if(parsed.active?.state==='running'){started=parsed;claims+=1;}
   if(key.startsWith('research-runner/v1/terminal/'))terminalWrites+=1;
  }
  const item={body,etag:String(++etags)};entries.set(key,item);return {etag:item.etag};
 },
 async get(key){
  const item=entries.get(key);
  if(!item)return null;
  const {body,etag}=item;
  return typeof body==='string'?{etag,json:async()=>JSON.parse(body)}:{size:body.byteLength,body:new Response(body).body};
 }};
const env={PROBE_LOG:storage};
async function call(name,arguments_,ctx){
 const id=++rpc;
 const response=await worker.fetch(new Request('https://lx.invalid/mcp',{
   method:'POST',headers:{'content-type':'application/json'},
   body:JSON.stringify({jsonrpc:'2.0',id,method:'tools/call',params:{name,arguments:arguments_}})
 }),env,ctx);
 assert.equal(response.status,200);
 const r=await response.json();
 assert.equal(r.id,id);
 assert.equal(r.jsonrpc,'2.0');
 assert.ok(r.result?.structuredContent,JSON.stringify(r));
 assert.deepEqual(JSON.parse(r.result.content[0].text),r.result.structuredContent);
 return r.result.structuredContent;
}
const manifest={
 schema:'lx.offline-project-acceptance/v1',scope:'in-process repository MCP and simulated object store; actual public WASI only when run; no hosted Site',
 protocol_commit:'9d07b010bd58ea7a81d6006998e2fec49fd75abf',worker_pins:workerPins,runtime_pins:runtimePins,runtime_build:build,node:process.version,
 profile:prepared,memory_initial_mib:40,memory_max_mib:96,fuel_cap:650000000,stdout_cap:4000,stderr_cap:2000,
};
const caps=await call('runner_capabilities',{});
assert.equal(caps.runtime_build,build);
assert.equal(instances,0);
if(!doRun){
 console.log(JSON.stringify({...manifest,state:'preflight',admitted:true,instances,callbacks,claims,terminal_writes:terminalWrites}));
 process.exit(0);
}
let accepted,result,readback,receipt,certificate,err;
try{
 const stored=await call('runner_dataset_put',upload);
 assert.deepEqual(stored,{dataset_id:expectedProject,bytes:project.byteLength,status:'created'});
 accepted=await call('runner_project_run',submit,{waitUntil(promise){settled.push(promise);}});
 assert.equal(accepted.dispatch,'wait_until');
 assert.equal(accepted.state,'queued');
 assert.equal(settled.length,1);
 await settled[0];
 result=await call('runner_result',{job_id:accepted.job_id});
 readback=await call('runner_result',{job_id:accepted.job_id});
 assert.deepEqual(result,readback);
 assert.equal(instances,1);
 assert.equal(callbacks,1);
 assert.equal(claims,1);
 assert.equal(terminalWrites,1);
 assert.equal(started.active.id,accepted.job_id);
 assert.equal(started.active.attempt_id,result.attempt_id);
 assert.ok(started.active.start_committed_at<=result.finished_at);
 const terminalKey='research-runner/v1/terminal/'+accepted.job_id+'/'+result.attempt_id+'.json';
 receipt=await (await storage.get(terminalKey)).json();
 assert.equal(receipt.stop_observed,true);
 assert.deepEqual(receipt.outcome.result,result.result);
 assert.equal(result.result.language,'site-wasi-python');
 assert.equal(result.result.python_version,'3.15.2');
 assert.equal(JSON.parse(result.result.stdout).scipy,'1.18.1');
 for(const [file,data] of [['accepted.json',accepted],['result.json',result]])
  fs.writeFileSync(path.join(dir,file),JSON.stringify(data)+'\n',{flag:'wx',mode:0o600});
 const verified=spawnSync('python3',['-IB',pythonTool,'certify',dir,path.join(dir,'accepted.json'),path.join(dir,'result.json')],{
  encoding:'utf8',timeout:20000,maxBuffer:24576
 });
 assert.equal(verified.status,0,String(verified.stderr||verified.error).slice(0,1200));
 certificate=JSON.parse(verified.stdout);
 assert.deepEqual(certificate.certificate.cases.map(c=>c.id),prepared.case_ids);
 assert.equal(certificate.job_id,accepted.job_id);
}catch(e){err=String(e).slice(0,1500);}
console.log(JSON.stringify({...manifest,state:'terminal',start_commit:startCommit,verified:!err,
 utc:new Date().toISOString(),instances,callbacks,claims,terminal_writes:terminalWrites,repeat_read_identical:!!readback&&JSON.stringify(readback)===JSON.stringify(result),
 guest_elapsed_ms:guestMs,accepted,result,receipt,certificate,error:err}));
if(err)process.exitCode=1;
