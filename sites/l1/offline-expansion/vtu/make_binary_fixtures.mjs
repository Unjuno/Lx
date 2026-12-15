// Independent wire encoder for two bounded legacy-mesh VTU fixtures.
import {deflateSync} from "node:zlib";
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";

const [dir = "."] = process.argv.slice(2);
const put=(kind, values)=>{
  const handlers = {
    Float64: [8, "writeDoubleLE"], Int64: [8, "writeBigInt64LE"],
    Int32: [4, "writeInt32LE"], UInt8: [1, "writeUInt8"],
  };
  const [width, fn] = handlers[kind];
  const raw = Buffer.alloc(values.length * width);
  values.forEach((x, i) => raw[fn](fn==="writeBigInt64LE"?BigInt(x):x, i*width));
  // meshio 5.3.5 uses separate Base64 text for the array header and the concatenated compressed blocks.
  const blocks=[];
  for (let p=0; p<raw.length; p+=32768) blocks.push(deflateSync(raw.subarray(p,p+32768)));
  const head=Buffer.alloc(4*(3+blocks.length));
  [blocks.length,32768,raw.length-(blocks.length-1)*32768,...blocks.map(b=>b.length)]
      .forEach((v,i)=>head.writeUInt32LE(v,i*4));
  return head.toString("base64")+Buffer.concat(blocks).toString("base64");
};
const da=(name,kind,data,components)=>{
  return `<DataArray type="${kind}" Name="${name}"${components?` NumberOfComponents="${components}"`:""} format="binary">${put(kind,data)}</DataArray>`;
};
function encode({points, triangles, temperature, pressure, legacy=false}){
 const counts=triangles.map((_,i)=>3*(i+1));
 return `<?xml version="1.0"?>
<VTKFile type="UnstructuredGrid" version="0.1" byte_order="LittleEndian" compressor="vtkZLibDataCompressor">
<UnstructuredGrid><Piece NumberOfPoints="${points.length}" NumberOfCells="${triangles.length}">
<Points>${da("Points","Float64",points.flat(),3)}</Points>
<Cells>${da("connectivity",legacy?"Int64":"Int64",triangles.flat())}${da("offsets","Int64",counts)}${da("types",legacy?"Int64":"UInt8",triangles.map(()=>5))}</Cells>
<PointData>${da("temperature","Float64",temperature)}</PointData>
${pressure?`<CellData>${da("pressure","Float64",pressure)}</CellData>`:""}
</Piece></UnstructuredGrid></VTKFile>`;
}
const old=encode({
 points:[[0,0,0],[1,0,0],[0,1,0]],triangles:[[0,1,2]],temperature:[1,2,3],legacy:true,
});
const points=Array.from({length:1024},(_,j)=>[j%32,Math.floor(j/32),j===5?-0:(j%4)*0.25]);
const triangles=[];
for(let y=0;y<31;y++)for(let x=0;x<31;x++){
 const a=y*32+x;triangles.push([a,a+1,a+32],[a+1,a+33,a+32]);
}
assert.equal(triangles.length,1922);
assert(triangles.length*3*8>32768);
const stress=encode({points,triangles,temperature:points.map((_,i)=>i===0?-0:(i-700)/8),
 pressure:triangles.map((_,i)=>(6-i)/4)});
for(const [name,bytes] of [["regenerated-legacy.vtu",old],["synthetic-two-block.vtu",stress]]){
 const target=path.join(dir,name);
 if(fs.existsSync(target)){assert.equal(fs.readFileSync(target,'utf8'),bytes);continue;}
 fs.writeFileSync(target,bytes,{flag:"wx"});
}
