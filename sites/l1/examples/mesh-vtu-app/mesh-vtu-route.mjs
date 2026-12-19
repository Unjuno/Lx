/**
 * This owner tool adds typed mesh input, not an authorization path.
 * The Site must invoke it only inside its current authenticated MCP dispatcher.
 * The project/receipt/storage primitives passed to it are the existing ones.
 */
import {buildMeshVtuProject} from "./mesh-vtu-bundle.mjs";

export const MESH_TOOL = "runner_meshio_vtu";
export const MESH_OUTPUT = "mesh-vtu";
const schema = "lx.meshio.vtu/v1";
const cap = 65536;
const maxPoints = 64, maxCells = 96;
const requestId = /^[a-zA-Z0-9_-]{1,80}$/;
const num={type:"number",minimum:-1000000,maximum:1000000};
const triple=(shape)=>({type:"array",minItems:3,maxItems:3,items:shape});

export const meshVtuTool = {
 name:MESH_TOOL,title:"Export a triangle mesh to VTU",
 description:"Owner-only: export a bounded triangle mesh with nodal temperatures using the pinned meshio VTU profile. One normal LX job preserves the named mesh-vtu result. If the acknowledgement is lost, look up this request_id without submitting again.",
 inputSchema:{type:"object",additionalProperties:false,required:["request_id","mesh"],properties:{
  request_id:{type:"string",pattern:requestId.source},
  mesh:{type:"object",required:["schema","points","triangles","temperature"],additionalProperties:false,properties:{
   schema:{type:"string",enum:[schema]},points:{type:"array",minItems:3,maxItems:maxPoints,items:triple(num)},
   triangles:{type:"array",minItems:1,maxItems:maxCells,items:triple({type:"integer",minimum:0,maximum:maxPoints-1})},
   temperature:{type:"array",minItems:3,maxItems:maxPoints,items:num}
  }}
 }},
 annotations:{readOnlyHint:false,destructiveHint:false,idempotentHint:false,openWorldHint:false}
};

const shape=(x,names)=>x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===names.length&&names.every(k=>Object.hasOwn(x,k));
const number=x=>typeof x==="number"&&Number.isFinite(x)&&Math.abs(x)<=1e6;
const row=x=>Array.isArray(x)&&x.length===3&&x.every(number);

function canonicalMesh(m){
 if(!shape(m,["schema","points","triangles","temperature"])||m.schema!==schema)return null;
 if(!Array.isArray(m.points)||m.points.length<3||m.points.length>maxPoints||!m.points.every(row))return null;
 if(!Array.isArray(m.temperature)||m.temperature.length!==m.points.length||!m.temperature.every(number))return null;
 if(!Array.isArray(m.triangles)||m.triangles.length<1||m.triangles.length>maxCells)return null;
 const faceKeys=new Set();
 for(const face of m.triangles){
  if(!Array.isArray(face)||face.length!==3||new Set(face).size!==3||!face.every(i=>Number.isInteger(i)&&i>=0&&i<m.points.length))return null;
  const k=[...face].sort((a,b)=>a-b).join(",");
  if(faceKeys.has(k))return null;
  faceKeys.add(k);
  const [a,b,c]=face.map(i=>m.points[i]);
  const u=b.map((v,j)=>v-a[j]),v=c.map((v,j)=>v-a[j]);
  if(u[1]*v[2]-u[2]*v[1]===0&&u[2]*v[0]-u[0]*v[2]===0&&u[0]*v[1]-u[1]*v[0]===0)return null;
 }
 return {schema,points:m.points.map(p=>[...p]),triangles:m.triangles.map(t=>[...t]),temperature:[...m.temperature]};
}

function base64(b){
 let out="";
 for(let i=0;i<b.length;i+=0x4000)out+=String.fromCharCode(...b.subarray(i,i+0x4000));
 return btoa(out);
}

export async function runMeshVtu(callExisting, args, assets){
 if(!shape(args,["request_id","mesh"])||typeof args.request_id!=="string"||!requestId.test(args.request_id))return {code:"invalid_input"};
 const mesh=canonicalMesh(args.mesh);
 if(!mesh)return {code:"invalid_mesh",safe_to_retry:false};
 const inputJson=new TextEncoder().encode(JSON.stringify(mesh));
 if(inputJson.length>cap)return {code:"mesh_input_too_large",safe_to_retry:false};
 let project;
 try { project=await buildMeshVtuProject({...assets,inputJson}); }
 catch { return {code:"mesh_project_unavailable",safe_to_retry:false}; }
 const data=await callExisting("runner_dataset_put",{base64:base64(project.bytes),expected_sha256:project.projectId});
 if(!data||typeof data!=="object"||data.dataset_id!==project.projectId||data.bytes!==project.bytes.byteLength)
   return {code:"mesh_project_not_registered",safe_to_retry:false};
 // The original request ID goes to the same existing ledger. This adapter
 // never follows a receipt, polls, sends again, or retries after an error.
 return callExisting("runner_project_run",{
  project_id:project.projectId,entry_module:"lx_meshio_project",argv:[],request_id:args.request_id,
  inputs:{fuel:650000000,retain_result:true,outputs:[{name:MESH_OUTPUT,max_bytes:cap}]}
 });
}
