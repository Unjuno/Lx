#!/usr/bin/env python3
"""Bounded physical DATA extraction for the one public PJRT layout probe.

Only a data-only relocatable wasm32 object, no guest or link. This parser
fails closed on unsupported constructs and never guesses missing regions.
"""
import hashlib, struct
SYMBOL="lx_pjrt_layout_v1"
MAX_OBJECT=1048576
DATA_BYTES=992
class Hold(Exception):pass
def need(ok,code):
    if not ok:raise Hold(code)
class Reader:
    def __init__(self,b,lo=0,hi=None):
        self.b=b;self.p=lo;self.e=len(b) if hi is None else hi
        need(0<=self.p<=self.e<=len(b),"bounds")
    def take(self,n):
        need(type(n) is int and 0<=n<=self.e-self.p,"bounds")
        p=self.p;self.p+=n;return self.b[p:self.p]
    def byte(self):return self.take(1)[0]
    def u(self,bits=32):
        need(bits in (32,64),"leb-width")
        value=0
        for i in range((bits+6)//7):
            c=self.byte();value|=(c&127)<<(7*i)
            if not c&128:
                need(value<1<<bits,"uleb-overflow");return value
        raise Hold("uleb-length")
    def s32(self):
        value=0
        for i in range(5):
            c=self.byte();value|=(c&127)<<(7*i)
            if not c&128:
                shift=7*(i+1)
                if c&64:value-=1<<shift
                need(-(1<<31)<=value<1<<31,"sleb-overflow")
                return value
        raise Hold("sleb-length")
    def name(self):
        n=self.u();need(n<=4096,"name-cap")
        try:return self.take(n).decode("utf8")
        except UnicodeError:raise Hold("name-utf8")
    def region(self,n):
        need(0<=n<=self.e-self.p,"bounds")
        p=self.p;self.p+=n;return Reader(self.b,p,p+n)
    def end(self):need(self.p==self.e,"trailing-region")

def extract_physical_data(b):
    need(type(b) is bytes and 8<len(b)<=MAX_OBJECT and b[:8]==b"\0asm\x01\0\0\0","object-header")
    r=Reader(b,8);sections={};custom={};section_count=0
    while r.p<r.e:
        k=r.byte();z=r.region(r.u());section_count+=1
        need(section_count<=64,"section-cap")
        if k==0:
            name=z.name()
            need(name not in custom and len(custom)<32,"duplicate-custom")
            # All layout cells are integer constants. No relocation is expected.
            need(not name.startswith("reloc."),"unexpected-relocation")
            custom[name]=(z.p,z.e)
        else:
            need(1<=k<=13 and k not in sections,"duplicate-or-unknown-section")
            sections[k]=(z.p,z.e)
    need(11 in sections and "linking" in custom,"data-linking-required")
    # Source contains no code/function, table, exported guest entry or start.
    for k in (1,3,4,5,6,7,9,10,13):
        if k in sections:
            q=Reader(b,*sections[k]);need(q.u()==0,"unexpected-nonempty-module-section");q.end()
    need(8 not in sections,"unexpected-start")
    imports=[]
    if 2 in sections:
        q=Reader(b,*sections[2]);n=q.u();need(n<=1,"import-count")
        for _ in range(n):
            module,name,kind=q.name(),q.name(),q.byte()
            need((module,name,kind)==("env","__linear_memory",2),"unexpected-import")
            flags=q.u();need(flags in (0,1),"unexpected-memory-limits")
            lo=q.u();hi=q.u() if flags==1 else None
            need(hi is None or lo<=hi,"memory-limits-order")
            imports.append((module,name,kind))
        q.end()
    q=Reader(b,*sections[11]);count=q.u();need(1<=count<=16,"data-segment-count")
    if 12 in sections:
        z=Reader(b,*sections[12]);need(z.u()==count,"data-count-mismatch");z.end()
    segments=[]
    for i in range(count):
        flag=q.u();need(flag in (0,1,2),"data-segment-flags")
        if flag==2:need(q.u()==0,"data-memory-index")
        offset=None
        if flag!=1:
            need(q.byte()==0x41,"data-offset-expression")
            offset=q.s32();need(offset>=0 and q.byte()==0x0b,"data-offset-expression")
        n=q.u();start=q.p;q.take(n);segments.append({"index":i,"fileStart":start,"fileEnd":start+n,"flag":flag,"offsetExpr":offset})
    q.end()
    q=Reader(b,*custom["linking"]);need(q.u()==2,"linking-version")
    subsections={}
    while q.p<q.e:
        k=q.byte();z=q.region(q.u())
        need(k not in subsections and len(subsections)<16,"duplicate-linking-subsection")
        subsections[k]=(z.p,z.e)
    q.end();need(8 in subsections,"symbol-table-required")
    if 5 in subsections:
        z=Reader(b,*subsections[5]);n=z.u();need(n==count,"segment-info-count")
        seen=set()
        for _ in range(n):
            name,alignment,flags=z.name(),z.u(),z.u()
            need(name not in seen and alignment<=31 and flags&~5==0,"segment-info")
            seen.add(name)
        z.end()
    # Initialization and COMDAT are not expected for this constant C probe.
    need(set(subsections)<={5,8},"unselected-linking-subsection")
    q=Reader(b,*subsections[8]);n=q.u();need(1<=n<=256,"symbol-count")
    symbols=[];selected=[];defined=[]
    for i in range(n):
        kind,flags=q.byte(),q.u();name=None;seg=off=size=None
        undefined=bool(flags&16)
        if kind==1:
            name=q.name()
            if not undefined:
                seg,off,size=q.u(),q.u(64),q.u(64)
                need(not flags&0x200 and seg<count and off<=segments[seg]["fileEnd"]-segments[seg]["fileStart"] and
                     size<=segments[seg]["fileEnd"]-segments[seg]["fileStart"]-off,"data-symbol-range")
        elif kind in (0,2,4,5):
            q.u();name=q.name() if not undefined or flags&64 else None
        elif kind==3:
            need(q.u()<section_count,"section-symbol-index")
        else:raise Hold("unsupported-symbol-kind")
        row={"symbolIndex":i,"kind":kind,"flags":flags,"name":name,"segment":seg,"offset":off,"size":size}
        symbols.append(row)
        if name==SYMBOL:selected.append(row)
        if kind==1 and not undefined:defined.append(row)
    q.end()
    # Uniqueness precedes strong/nonlocal/defined/extent filtering. Source has
    # no other named code or data definitions; only section metadata may coexist.
    need(len(selected)==1,"unique-name-before-filter")
    x=selected[0]
    need(x["kind"]==1 and not (x["flags"]&~0xe4) and x["size"]==DATA_BYTES,"strong-exact-data")
    need(all(s["kind"] in (1,3) for s in symbols),"unexpected-function-or-other-symbol")
    need(len(defined)==1 and defined[0] is x,"unselected-data-definition")
    s=segments[x["segment"]];lo=s["fileStart"]+x["offset"];hi=lo+x["size"]
    need(s["fileStart"]<=lo<hi<=s["fileEnd"],"physical-data-bounds")
    raw=b[lo:hi]
    return raw,{"symbol":SYMBOL,"kind":1,"flags":x["flags"],"symbolIndex":x["symbolIndex"],
               "segmentIndex":x["segment"],"segmentFlag":s["flag"],"physicalFileExtent":[lo,hi],
               "segmentRelativeOffset":x["offset"],"dataBytes":len(raw),"dataSHA256":hashlib.sha256(raw).hexdigest(),
               "objectBytes":len(b),"objectSHA256":hashlib.sha256(b).hexdigest(),"allNameCandidates":len(selected),
               "definedDataCount":len(defined),"actualFunctionBodyCount":0,"actualRelocationSections":0}
