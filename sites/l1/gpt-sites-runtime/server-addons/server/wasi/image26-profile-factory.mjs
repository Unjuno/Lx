/* Inactive assembly template. NOT an entry import while the owner bind is null.
 * Same-site deploy must independently prove its static WASM import is the
 * pinned 8c1beefe... bytes, plus the exact resolver and old assets/binding.
 * This source cannot stand in for the provider proof or owner authentication.
 */
import Image26Wasm from "./image26-python315-metered.wasm";
import {createLocalCodecNoPlotRunner} from "./codec-noplot-site-runtime.mjs";
import {loadPinnedRuntimeZIP} from "./pinned-archive.mjs";
import {bindImage26ExactFactory,buildImage26ProtectedRequestBinder} from "../image26-project-dispatch-ready.mjs";
export function wireImage26ThroughExistingProtectedOwner({build_scope,verified_build_materials,verifyExistingOwner}){
 const factory=bindImage26ExactFactory({compiled:Image26Wasm,createNoPlot:createLocalCodecNoPlotRunner,
  loadPinnedZip:loadPinnedRuntimeZIP,materials:verified_build_materials});
 return buildImage26ProtectedRequestBinder({factory,verifyExistingOwner,build_scope});
}
