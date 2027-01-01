function inspectSDK34RawSectionAndDataSpans(readAt, moduleBytes, limits) {
  // PURE metadata parser; caller supplies exact pinned raw linked bytes via a
  // bounded readAt adapter and independently verifies file stat/SHA authority.
  // Never read CODE bodies or DATA payload bytes.
  const need=(cond,k)=>{if(!cond)throw Error(k)},int=n=>Number.isSafeInteger(n)&&n>=0;
  need(int(moduleBytes)&&moduleBytes>=8&&int(limits.maxModuleBytes)&&moduleBytes<=limits.maxModuleBytes&&int(limits.maxReadBytes)&&limits.maxReadBytes>=8&&int(limits.maxReadCalls)&&limits.maxReadCalls>0&&int(limits.maxSections)&&limits.maxSections>0&&int(limits.maxDataSegments)&&limits.maxDataSegments>=0&&int(limits.maxCustomNameBytes)&&limits.maxCustomNameBytes>=0,"limits");
  let calls=0,readBytes=0;
  function read(off,n,end=moduleBytes){
    need(int(off)&&int(n)&&n>0&&int(off+n)&&off+n<=end&&end<=moduleBytes,"read_extent");
    need(calls+1<=limits.maxReadCalls&&readBytes+n<=limits.maxReadBytes,"metadata_read_budget");
    let b=readAt(off,n);need(b&&b.length===n,"short_metadata_read");for(let x of b)need(Number.isInteger(x)&&x>=0&&x<=255,"nonbyte");
    calls++;readBytes+=n;return b;
  }
  function u32(pos,end){
    let n=0;
    for(let j=0;j<5;j++){let b=read(pos++,1,end)[0],part=b&127;need(j!==4||part<=15,"uleb32_overflow");n+=part*2**(7*j);if(!(b&128)){need(j===0||part!==0,"nonminimal_uleb32");return [n,pos]}}
    throw Error("unterminated_uleb32");
  }
  function i32(pos,end){
    let n=0,shift=0,b=0,last=0;
    for(let j=0;j<5;j++){last=b;b=read(pos++,1,end)[0];const part=b&127;
      need(j!==4||(part<=7||part>=120),"sleb32_overflow");n+=part*2**shift;shift+=7;
      if(!(b&128)){need(j===0||!((part===0&&!(last&64))||(part===127&&(last&64))),"nonminimal_sleb32");if(b&64)n-=2**shift;need(n>=-2147483648&&n<=2147483647,"i32_range");return[n,pos]}}
    throw Error("unterminated_sleb32");
  }
  function utf8(b){
    let s="";
    for(let i=0;i<b.length;){let a=b[i++],n=0,c=0;if(a<128){c=a}else if(a>=194&&a<=223){n=1;c=a&31}else if(a>=224&&a<=239){n=2;c=a&15}else if(a>=240&&a<=244){n=3;c=a&7}else throw Error("invalid_utf8");
      need(i+n<=b.length,"truncated_utf8");for(let j=0;j<n;j++){let z=b[i++];need(z>=128&&z<=191,"invalid_utf8_cont");c=c*64+(z&63)}
      need(!(n===1&&c<128)&&!(n===2&&c<2048)&&!(n===3&&c<65536)&&c<=0x10ffff&&!(c>=0xd800&&c<=0xdfff)&&c>=32&&c!==127,"invalid_or_control_utf8_name");s+=String.fromCodePoint(c)}
    return s;
  }
  const magic=[0,97,115,109,1,0,0,0];need([...read(0,8)].every((x,i)=>x===magic[i]),"wasm_magic_version");
  const names={0:"CUSTOM",1:"TYPE",2:"IMPORT",3:"FUNCTION",4:"TABLE",5:"MEMORY",6:"GLOBAL",7:"EXPORT",8:"START",9:"ELEMENT",10:"CODE",11:"DATA",12:"DATACOUNT",13:"TAG"};
  // Core section order includes TAG after MEMORY and DATACOUNT before CODE.
  const order=[1,2,3,4,5,13,6,7,8,9,12,10,11];let rank=-1,pos=8;
  const sections=[],seen=new Set();let declaredDataCount=null,actualDataCount=null;
  while(pos<moduleBytes){
    need(sections.length<limits.maxSections,"section_limit");
    const offset=pos,id=read(pos++,1)[0];need(Object.prototype.hasOwnProperty.call(names,id),"section_id");
    if(id!==0){let r=order.indexOf(id);need(r>rank&&!seen.has(id),"section_order_duplicate");rank=r;seen.add(id)}
    let len;[len,pos]=u32(pos,moduleBytes);
    const payloadOffset=pos,end=pos+len;need(int(end)&&end<=moduleBytes,"section_length");
    const s={name:names[id],offset,payloadOffset,payloadBytes:len,fullBytes:end-offset};
    if(id===0){
      let nl;[nl,pos]=u32(pos,end);need(nl<=limits.maxCustomNameBytes&&pos+nl<=end,"custom_name_extent");
      const name=nl?utf8(read(pos,nl,end)):"";
      s.mapLabel=name?"CUSTOM("+name+")":"CUSTOM";
    } else if(id===10){
      let count;[count,pos]=u32(pos,end);s.count=count;need(count>0&&pos<end&&count<=end-pos,"code_count_extent"); // body payload untouched
    } else if(id===12){
      [declaredDataCount,pos]=u32(pos,end);need(pos===end,"datacount_trailing");
    } else if(id===11){
      let count;[count,pos]=u32(pos,end);need(count>0&&count<=limits.maxDataSegments,"data_count");s.count=count;s.dataPayloadRanges=[];actualDataCount=count;
      for(let j=0;j<count;j++){
        let flags;[flags,pos]=u32(pos,end);need(flags===0||flags===1||flags===2,"data_flags");
        if(flags===2){let idx;[idx,pos]=u32(pos,end);need(idx===0,"nonzero_data_memory_index")}
        if(flags!==1){need(read(pos++,1,end)[0]===0x41,"unsupported_nonstatic_data_offset_expr");let off;[off,pos]=i32(pos,end);need(read(pos++,1,end)[0]===0x0b,"data_offset_end")} // stock static wasm32 i32.const only
        let n;[n,pos]=u32(pos,end);need(int(pos+n)&&pos+n<=end,"data_payload_extent");
        s.dataPayloadRanges.push([pos,pos+n]);pos+=n; // SKIP, not read
      }
      need(pos===end,"data_section_trailing");
    }
    sections.push(s);pos=end; // every unparsed section payload skipped
  }
  need(pos===moduleBytes&&(!seen.has(12)||declaredDataCount===(actualDataCount??0)),"module_extent_or_datacount");
  return {moduleBytes,sections,actualMetadataReadBytes:readBytes,actualMetadataReadCalls:calls,codeBodiesRead:0,dataPayloadBytesRead:0,actualStockStaticWasm32ParserOnly:true};
}

function parsePinnedSDK34WasmMap(lines, sections, exactOwnerByChunkLabel, limits) {
  // Caller independently binds exact SDK34 binary, same-run map, final raw Wasm
  // section and DATA payload metadata, and exact object/member ownership.
  const need=(x,label)=>{if(!x)throw Error(label)};
  const integer=x=>Number.isSafeInteger(x)&&x>=0;
  const countUleb=n=>{let x=1;while(n>=128){n=Math.floor(n/128);x++}return x};
  const utf8s=s=>{let n=0;for(const c of s){const x=c.codePointAt(0);need(!(x>=0xd800&&x<=0xdfff),"invalid_unicode");n+=x<128?1:x<2048?2:x<65536?3:4;}return n};
  need(integer(limits.maxMapBytes)&&limits.maxMapBytes>0&&integer(limits.maxRows)&&limits.maxRows>0,"limits");
  const sectionsByName=new Map(), outputSectionSequence=[];
  need(integer(limits.moduleBytes)&&limits.moduleBytes>=8,"module_extent");let previousSectionEnd=8;
  for(const s of sections) {
    need(typeof s.name==="string"&&s.name.length>0,"section_names");
    const label=s.mapLabel??s.name;need(typeof label==="string"&&label.length>0,"section_label");
    need([s.offset,s.payloadOffset,s.fullBytes,s.payloadBytes,s.name==="CODE"||s.name==="DATA"?s.count:0].every(integer)&&s.offset>=8&&s.payloadOffset>s.offset&&s.fullBytes===s.payloadOffset-s.offset+s.payloadBytes&&integer(s.offset+s.fullBytes),"section_fields");
    need(s.offset===previousSectionEnd,"complete_module_section_sequence");previousSectionEnd=s.offset+s.fullBytes;
    outputSectionSequence.push({label,section:s});
    if(s.name!=="CODE"&&s.name!=="DATA")continue;
    need(s.count>0&&!sectionsByName.has(s.name)&&label===s.name,"measured_section_role");
    if(s.name==="DATA") {
      need(Array.isArray(s.dataPayloadRanges)&&s.dataPayloadRanges.length===s.count,"data_segment_ranges");
      let last=s.payloadOffset;
      for(const [a,b] of s.dataPayloadRanges) {need(integer(a)&&integer(b)&&a>=last&&a<=b&&b<=s.offset+s.fullBytes,"data_segment_extent");last=b}
    }
    sectionsByName.set(s.name,s);
  }
  need(previousSectionEnd===limits.moduleBytes,"complete_module_bytes");
  let rows=0,mapBytes=0,haveHeader=false,current=null,prevChunk=null,prevSegment=false;
  const seen=new Set(),byOwner=new Map(),totals={CODE:{chunks:0,ownedBytes:0,unownedBytes:0,virtualChunks:0,virtualBytes:0,aliasRows:0},DATA:{chunks:0,ownedBytes:0,unownedBytes:0,virtualChunks:0,virtualBytes:0,aliasRows:0}};
  let expectedCode=null,lastDataEnd=null,dataRangeIndex=0,nextOutputSection=0;
  for(const line of lines) {
    need(typeof line==="string"&&line.length>0&&!line.includes("\r")&&!line.includes("\n")&&!line.includes("\0"),"line_framing");
    rows++;mapBytes+=utf8s(line)+1;
    need(rows<=limits.maxRows&&mapBytes<=limits.maxMapBytes,"map_limit");
    if(!haveHeader){need(line===" Addr Off Size Out In Symbol","header");haveHeader=true;continue}
    const m=/^ *(-|[0-9a-f]+) +([0-9a-f]+) +([0-9a-f]+)( +)(\S.*)$/.exec(line);
    need(m,"map_row");
    const addr=m[1]==="-"?null:parseInt(m[1],16),off=parseInt(m[2],16),size=parseInt(m[3],16),pad=m[4].length,label=m[5];
    need((addr===null||integer(addr))&&integer(off)&&integer(size)&&integer(off+size),"numeric_range");
    if(addr===null&&pad===1) {
      const next=outputSectionSequence[nextOutputSection++];
      need(next&&label===next.label&&off===next.section.offset&&size===next.section.fullBytes,"output_section_sequence");
      current=(label==="CODE"||label==="DATA")?sectionsByName.get(label):null;
      prevChunk=null;prevSegment=false;
      if(label==="CODE"||label==="DATA"){
        need(current&&!seen.has(label)&&off===current.offset&&size===current.fullBytes,"section_identity");
        seen.add(label);
        if(label==="CODE")expectedCode=current.payloadOffset+countUleb(current.count);
        if(label==="DATA")lastDataEnd=current.payloadOffset;
      }
      continue;
    }
    if(!current)continue; // Only CODE/DATA belong to this measurement.
    const n=current.name,t=totals[n],physicalStart=off+(current.payloadOffset-current.offset);
    if(n==="DATA"&&addr!==null&&pad===1){prevSegment=true;prevChunk=null;continue} // segment container, not bytes
    if(pad===17){
      need(prevChunk,"alias_without_chunk");
      if(n==="CODE")need(addr===null&&off===prevChunk.off&&size===prevChunk.size,"code_alias_extent");
      else if(!prevChunk.virtual)need(addr!==null&&off>=prevChunk.off&&off+size<=prevChunk.off+prevChunk.size,"data_alias_extent");
      t.aliasRows++;continue; // never count symbol alias rows
    }
    need(pad===9,"chunk_indent");
    need(n==="CODE"?addr===null&&size>0:addr!==null&&prevSegment,"chunk_role");
    prevChunk={off,size,virtual:n==="DATA"&&off===0}; // actual map uses offset 0 when chunk has no output section
    if(prevChunk.virtual){t.virtualChunks++;t.virtualBytes+=size;continue}
    const e=physicalStart+size;
    need(integer(e)&&physicalStart>=current.payloadOffset&&e<=current.offset+current.fullBytes,"chunk_output_range");
    if(n==="CODE"){
      need(physicalStart===expectedCode,"code_chunk_gap_or_overlap");
      expectedCode=e;
    } else {
      need(physicalStart>=lastDataEnd,"data_chunk_overlap");
      while(dataRangeIndex<current.dataPayloadRanges.length&&(physicalStart>current.dataPayloadRanges[dataRangeIndex][1]||(physicalStart===current.dataPayloadRanges[dataRangeIndex][1]&&size>0)))dataRangeIndex++;
      const q=current.dataPayloadRanges[dataRangeIndex];
      need(q&&physicalStart>=q[0]&&e<=q[1],"data_chunk_not_in_physical_payload");
      lastDataEnd=e;
    }
    t.chunks++;
    // The caller resolves exact source/object/member identity by the entire label.
    const owner=exactOwnerByChunkLabel.get(label);
    if(typeof owner!=="string"||!owner){t.unownedBytes+=size;continue}
    t.ownedBytes+=size;
    let x=byOwner.get(owner);if(!x){x={owner,CODE:0,DATA:0};byOwner.set(owner,x)}
    x[n]+=size;
  }
  need(haveHeader&&sectionsByName.size===seen.size&&nextOutputSection===outputSectionSequence.length,"missing_output_section");
  for(const [n,s] of sectionsByName) {
    const t=totals[n];
    const physical=t.ownedBytes+t.unownedBytes;
    need(integer(physical)&&physical<=s.fullBytes,"physical_sum");
    if(n==="CODE")need(t.chunks===s.count&&expectedCode===s.offset+s.fullBytes&&s.fullBytes-physical===s.payloadOffset-s.offset+countUleb(s.count),"complete_code_extent");
    t.sectionFullBytes=s.fullBytes;t.framingPaddingAndOtherUnattributedBytes=s.fullBytes-physical;
    if(n==="DATA"){t.actualDataPayloadBytes=s.dataPayloadRanges.reduce((v,[a,b])=>v+b-a,0);t.dataPayloadBytesNotAttributedToListedChunks=t.actualDataPayloadBytes-physical;need(t.dataPayloadBytesNotAttributedToListedChunks>=0,"data_payload_accounting");}
  }
  return {actualMapRows:rows,actualMapUtf8LFBytes:mapBytes,totalBySection:totals,byOwner:[...byOwner.values()].sort((a,b)=>a.owner.localeCompare(b.owner)),exactPositiveChunkOwnerCoverage:totals.CODE.unownedBytes===0&&totals.DATA.unownedBytes===0,callerMustIndependentlyBindMapAndSectionMetadata:true};
}

function runSyntheticMetadataSelftest(){
  const assert=(x,k)=>{if(!x)throw Error("synthetic_"+k)};
  const fixture=Uint8Array.from([0,97,115,109,1,0,0,0,1,4,1,96,0,0,3,2,1,0,5,3,1,0,1,0,2,1,120,12,1,3,10,4,1,2,0,11,11,19,3,0,65,0,11,3,170,187,204,1,2,221,238,2,0,65,0,11,0]), forbidden=[[33,36],[44,47],[49,51]];
  const rawLimits={"maxModuleBytes":1000,"maxReadBytes":1000,"maxReadCalls":1000,"maxSections":20,"maxDataSegments":10,"maxCustomNameBytes":20}, mapRows=[" Addr Off Size Out In Symbol"," -        8        6 TYPE"," -        e        4 FUNCTION"," -       12        5 MEMORY"," -       17        4 CUSTOM(x)"," -       1b        3 DATACOUNT"," -       1e        6 CODE"," -       1f        3         code.o:(f)"," -       1f        3                 f_alias"," -       24       15 DATA","      64       2a        3 data_segment_100","      64       2a        3         data.o:(d100)","      c8       2f        2 data_segment_200","      c8       2f        2         data.o:(d200)","     12c       37        0 data_segment_300","     12c       37        0         data.o:(d300)","     1f4       24       10 bss_segment","     1f4        0       10         virtual.o:(bss)"], owners=new Map([["code.o:(f)","core"],["data.o:(d100)","stock-active"],["data.o:(d200)","stock-passive"],["data.o:(d300)","stock-empty"]]);
  const limits={maxMapBytes:2000,maxRows:100,moduleBytes:fixture.length};
  let reads=[];
  const readAt=(off,n)=>{assert(!forbidden.some(([a,b])=>off<b&&off+n>a),"body_read");reads.push([off,n]);return fixture.slice(off,off+n)};
  const meta=inspectSDK34RawSectionAndDataSpans(readAt,fixture.length,rawLimits);
  assert(meta.actualMetadataReadBytes===40&&meta.actualMetadataReadCalls===33&&meta.codeBodiesRead===0&&meta.dataPayloadBytesRead===0,"metadata_only");
  assert(reads.length===33,"read_count");
  const joined=parsePinnedSDK34WasmMap(mapRows,meta.sections,owners,limits);
  assert(joined.totalBySection.CODE.ownedBytes===3&&joined.totalBySection.DATA.ownedBytes===5&&joined.totalBySection.DATA.virtualBytes===16,"physical_join");
  assert(joined.exactPositiveChunkOwnerCoverage&&joined.totalBySection.DATA.dataPayloadBytesNotAttributedToListedChunks===0,"data_coverage");
  let negatives=0;function reject(f){let failed=false;try{f()}catch{failed=true}assert(failed,"negative_accepted");negatives++}
  function parse(b,extra={}){return inspectSDK34RawSectionAndDataSpans((off,n)=>b.slice(off,off+n),b.length,{...rawLimits,...extra})}
  let bad=fixture.slice();bad[0]=1;reject(()=>parse(bad));bad=fixture.slice();bad[8]=99;reject(()=>parse(bad));reject(()=>parse(fixture.slice(0,-1)));reject(()=>parse(fixture,{maxReadBytes:8}));
  reject(()=>parsePinnedSDK34WasmMap(["bad header",...mapRows.slice(1)],meta.sections,owners,limits));
  const partial=new Map(owners);partial.delete("data.o:(d200)");const missing=parsePinnedSDK34WasmMap(mapRows,meta.sections,partial,limits);assert(!missing.exactPositiveChunkOwnerCoverage,"missing_owner_not_H");negatives++;
  return {positive:1,negative:negatives,metadataReadBytes:40,metadataReadCalls:33,codeOwned:3,dataOwned:5,virtualData:16,actualCodeDataPayloadRead:false};
}

export { inspectSDK34RawSectionAndDataSpans, parsePinnedSDK34WasmMap, runSyntheticMetadataSelftest };
