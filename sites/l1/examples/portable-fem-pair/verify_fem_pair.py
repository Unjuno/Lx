"""Independent verification of finite-element metrics and their paired VTU."""
import base64
import binascii
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from math import cos, fsum, hypot, isfinite, pi, sin, sqrt
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree as ET
import zlib

N = 8
IN_BYTES = 4096
JSON_BYTES = 8192
VTU_BYTES = 16384
INPUT = "lx.portable-fem/v1"
RESULT = "lx.portable-fem-result/v1"
INTERIOR = tuple((i, j) for j in range(1, N) for i in range(1, N))
GRID = {(i, j) for j in range(N+1) for i in range(N+1)}
TRIS = {tuple(sorted(t)) for j in range(N) for i in range(N)
        for t in (((i,j),(i+1,j),(i,j+1)), ((i+1,j),(i,j+1),(i+1,j+1)))}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    keys = {}
    for k, value in pairs:
        need(k not in keys, "duplicate JSON key")
        keys[k] = value
    return keys


def no_constant(_):
    raise ValueError("nonfinite JSON literal")


def read_obj(raw, limit):
    need(type(raw) is bytes and 0 < len(raw) <= limit, "invalid JSON byte envelope")
    try:
        body = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=no_constant)
    except (UnicodeError, RecursionError) as e:
        raise ValueError("invalid bounded UTF-8 JSON") from e
    need(type(body) is dict, "expected JSON object")
    return body


def number(value, limit=None):
    need(type(value) in (int, float), "expected numeric value")
    if limit is not None:
        need(abs(value) <= limit, "input number outside bounds")
    try:
        f = float(value)
    except OverflowError as e:
        raise ValueError("nonfinite number") from e
    need(isfinite(f), "nonfinite number")
    return f


def rows(value, n, limit=None):
    need(type(value) is list and len(value) == n and all(
        type(row) is list and len(row) == n for row in value), "unexpected grid shape")
    return [[number(x, limit) for x in row] for row in value]


def read_input(raw):
    body = read_obj(raw, IN_BYTES)
    mode = body.get("mode")
    need(body.get("schema") == INPUT and mode in ("legacy-sine", "heat"), "input schema")
    if mode == "legacy-sine":
        need(body.keys() == {"schema", "mode"}, "legacy fixture takes no extra parameters")
        return mode, None, None
    need(body.keys() == {"schema", "mode", "heat", "boundary"}, "heat input fields")
    heat = [[Q(x) for x in row] for row in rows(body["heat"], N, 10000)]
    boundary = body["boundary"]
    need(type(boundary) is list and len(boundary) == 3, "boundary [c,a,b] required")
    return mode, heat, tuple(Q(number(a, 10000)) for a in boundary)


def grid_op(u, i, j):
    return 4*u[i,j] - sum(u[k] for k in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)))


def science(mode, u, heat, boundary, measured):
    if mode == "legacy-sine":
        need(measured is not None, "legacy quadrature L2 error missing")
        old = number(measured)
        need(abs(old - .04226734266765678) < 1e-11, "legacy quadrature mismatch")
        h = 1/N
        sinc = lambda z: sin(z)/z
        head = 2*pi*pi*h*h*sinc(pi*h/2)**2
        rhs = {(i,j):head*(sinc(pi*h)*cos(pi*h*(i-j))-cos(pi*h*(i+j))) for i,j in INTERIOR}
        need(all(u[p] == 0 for p in GRID.difference(INTERIOR)), "legacy boundary mismatch")
        rmax = max(abs(float(grid_op(u,*p))-f) for p,f in rhs.items())
        # Sine modes diagonalize the five-point stiffness operator; RHS is
        # from exact integration of sine against the P1 hat, not guest quadrature.
        def basis(k,l,i,j):
            return 2*h*sin(k*i*pi*h)*sin(l*j*pi*h)
        weights={(k,l):fsum(rhs[i,j]*basis(k,l,i,j) for i,j in INTERIOR)/
                 (4-2*cos(k*pi*h)-2*cos(l*pi*h)) for k,l in INTERIOR}
        modal=max(abs(float(u[i,j])-fsum(weights[k,l]*basis(k,l,i,j) for k,l in INTERIOR))
                  for i,j in INTERIOR)
        mass=0.
        for cells in sorted(TRIS):
            a,b,c=(u[p] for p in cells)
            mass+=float(a*a+b*b+c*c+a*b+a*c+b*c)
        cross=fsum(float(u[p])*rhs[p] for p in INTERIOR)
        l2=sqrt(1 + mass/(12*N*N) - cross/(pi*pi))
        need(rmax < 2e-7 and modal < 1e-6, "legacy sine-field mismatch")
        need(l2 < .05 and abs(old-l2)<2e-6, "legacy integrated L2 mismatch")
        return {"max_load_residual":rmax,"max_modal_difference":modal,
                "l2_degree_five":old,"l2_exact_integral":l2}
    need(measured is None, "no analytic L2 claim for arbitrary input")
    c,a,b=boundary
    edge=max(abs(u[i,j]-(c+a*Q(i,N)+b*Q(j,N))) for i,j in GRID.difference(INTERIOR))
    rhs={(i,j):(heat[j-1][i-1]+2*heat[j-1][i]+2*heat[j][i-1]+heat[j][i])/(6*N*N)
         for i,j in INTERIOR}
    rmax=max(abs(grid_op(u,*p)-f) for p,f in rhs.items())
    # Discrete max principle: R_i,j=i*(N-i)/2 has L R=1 and R≥0
    # on the boundary. Thus ||u-u_ref||∞ ≤ edge + 8*||L u-f||∞.
    upper=edge + Q(N*N,8)*rmax
    scale=max(Q(1),max(map(abs,u.values())),max(map(abs,rhs.values())))
    need(upper <= scale/(10**10), "discrete heat-field residual or boundary mismatch")
    return {"max_load_residual":float(rmax),"boundary_error":float(edge),
            "max_discrete_nodal_error_bound":float(upper),
            "integrated_source":str(sum(val for row in heat for val in row)/(N*N))}


def decode_vtu(raw):
    need(type(raw) is bytes and 0 < len(raw) <= VTU_BYTES, "unexpected VTU bytes")
    xml=raw.decode("utf-8")
    upper=xml.upper()
    need("<!DOCTYPE" not in upper and "<!ENTITY" not in upper, "unsupported VTU declaration")
    try:
        root=ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValueError("invalid VTU XML") from e
    need(root.tag=="VTKFile" and root.get("type")=="UnstructuredGrid" and
         root.get("version")=="0.1" and root.get("byte_order")=="LittleEndian" and
         root.get("header_type","UInt32")=="UInt32" and root.get("compressor")=="vtkZLibDataCompressor" and
         [e.tag for e in root]==["UnstructuredGrid"], "unsupported VTU container")
    grid=root[0]
    need([e.tag for e in grid]==["Piece"], "unexpected VTU piece count")
    piece=grid[0]
    need(piece.attrib=={"NumberOfPoints":"81","NumberOfCells":"128"}, "VTU grid size mismatch")
    expected={"Points":{"Points":(81,3,("Float64",))},
              "Cells":{"connectivity":(384,1,("Int32","Int64")),"offsets":(128,1,("Int32","Int64")),
                       "types":(128,1,("Int32","Int64"))},
              "PointData":{"temperature":(81,1,("Float64",))},
              "CellData":{"heat_flux":(128,3,("Float64",))}}
    need(len(piece)==4 and set(e.tag for e in piece)==expected.keys(),"unexpected VTU sections")
    decoded={}
    for section in piece:
        arrays=expected[section.tag]
        names=set()
        for tag in section:
            name=tag.get("Name")
            need(tag.tag=="DataArray" and name in arrays and name not in names and len(tag)==0,"unexpected VTU array")
            names.add(name)
            count,width,kinds=arrays[name]
            kind=tag.get("type")
            need(kind in kinds and tag.get("format")=="binary" and tag.get("NumberOfComponents","1")==str(width),
                 "unsupported VTU array format")
            spec="<"+str(count*width)+{"Float64":"d","Int32":"i","Int64":"q"}[kind]
            size=struct.calcsize(spec)
            data=(tag.text or "").strip()
            try:
                frame=struct.unpack("<4I",base64.b64decode(data[:24],validate=True))
                compressed=base64.b64decode(data[24:],validate=True)
                need(frame==(1,32768,size,len(compressed)) and size<=32768,"unexpected VTU block layout")
                dec=zlib.decompressobj()
                payload=dec.decompress(compressed,size+1)
                need(len(payload)==size and dec.eof and not dec.unused_data and not dec.unconsumed_tail,
                     "invalid bounded VTU compression")
                flat=struct.unpack(spec,payload)
            except (binascii.Error,struct.error,zlib.error) as e:
                raise ValueError("invalid VTU block") from e
            need(all(isfinite(v) for v in flat),"nonfinite VTU values")
            decoded[name]=flat if width==1 else [flat[k:k+width] for k in range(0,len(flat),width)]
        need(names==arrays.keys(),"missing VTU array")
    return decoded


def pair(u, binary_u, field, flow_max):
    pts = []
    for x,y,z in field["Points"]:
        need(0 <= x <= 1 and 0 <= y <= 1 and z == 0,"VTU coordinate bounds")
        ij=int(x*N),int(y*N)
        need((x,y)==(ij[0]/N,ij[1]/N),"VTU grid location")
        pts.append(ij)
    need(len(set(pts))==81 and set(pts)==GRID,"VTU nodal coverage")
    need(field["offsets"]==tuple(range(3,385,3)) and field["types"]==(5,)*128,"VTU triangle record")
    for ij,t in zip(pts,field["temperature"],strict=True):
        need(struct.pack("<d",t)==struct.pack("<d",binary_u[ij]),"VTU temperature does not match metrics")
    tris=set()
    errs=[]
    peaks=[]
    conn=field["connectivity"]
    for off,v in zip(range(0,len(conn),3),field["heat_flux"],strict=True):
        inds=conn[off:off+3]
        need(all(0<=i<len(pts) for i in inds),"VTU connectivity range")
        p0,p1,p2=(pts[k] for k in inds)
        tri=tuple(sorted((p0,p1,p2)))
        need(tri in TRIS and tri not in tris,"VTU NW-SE mesh mismatch")
        tris.add(tri)
        ax,ay=p1[0]-p0[0],p1[1]-p0[1]
        bx,by=p2[0]-p0[0],p2[1]-p0[1]
        det=ax*by-ay*bx
        da,db=u[p1]-u[p0],u[p2]-u[p0]
        # Solve the two affine interpolant equations with exact rationals.
        expected=(-N*(by*da-ay*db)/det,-N*(ax*db-bx*da)/det,Q(0))
        need(v[2]==0,"nonzero normal component for planar heat flux")
        delta=max(abs(float(a)-b) for a,b in zip(expected,v,strict=True))
        need(delta <= 1e-10*max(1,*map(abs,map(float,expected))),"VTU cell heat flux mismatch")
        errs.append(delta)
        peaks.append(hypot(*map(float,expected)))
    need(tris==TRIS,"VTU topology coverage")
    peak=max(peaks)
    found=number(flow_max)
    need(found>=0 and abs(found-peak)<=1e-10*max(1,peak),"metrics maximum heat flux mismatch")
    return {"max_flux_error":max(errs),"reconstructed_flux_max":peak}


def verify(input_raw, metrics_raw, vtu_raw):
    mode,heat,bound=read_input(input_raw)
    report=read_obj(metrics_raw,JSON_BYTES)
    names={"schema","mode","input_sha256","vtu_sha256","points","triangles","temperature","l2_error","flux_max"}
    need(report.keys()==names and report["schema"]==RESULT and report["mode"]==mode and
         type(report["points"]) is int and type(report["triangles"]) is int and
         (report["points"],report["triangles"])==(81,128),"metrics schema or grid")
    stats=rows(report["temperature"],N+1)
    # Preserve negative-zero bits for cross-format comparisons while using exact
    # rational arithmetic for finite-element operations.
    binary_u={(i,j):stats[j][i] for i,j in GRID}
    u={ij:Q(value) for ij,value in binary_u.items()}
    ih=sha256(input_raw).hexdigest()
    vh=sha256(vtu_raw).hexdigest()
    need(report["input_sha256"]==ih and report["vtu_sha256"]==vh,"input or VTU digest mismatch")
    canonical=json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")+b"\n"
    need(metrics_raw==canonical,"noncanonical metrics JSON")
    scientific=science(mode,u,heat,bound,report["l2_error"])
    flux=pair(u,binary_u,decode_vtu(vtu_raw),report["flux_max"])
    return {"mode":mode,"input_sha256":ih,"vtu_sha256":vh,"metrics_sha256":sha256(metrics_raw).hexdigest(),
            "verified_nodes":81,"verified_triangles":128,"verified_flux_components":384,
            **scientific,**flux}


def main():
    if len(sys.argv)!=4:
        raise SystemExit("usage: verify_fem_pair.py INPUT.json METRICS.json FIELD.vtu")
    def contents(path, limit):
        with Path(path).open("rb") as f:
            return f.read(limit+1)
    print(json.dumps(verify(contents(sys.argv[1],IN_BYTES),contents(sys.argv[2],JSON_BYTES),
                            contents(sys.argv[3],VTU_BYTES)),sort_keys=True))


if __name__ == "__main__":
    main()
