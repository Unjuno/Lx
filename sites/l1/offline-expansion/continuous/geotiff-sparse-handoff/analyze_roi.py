"""Analyze the exact saved GeoTIFF ROI, not the TIFF or an arbitrary raster."""
import hashlib,json
from fractions import Fraction as F
from pathlib import Path
import struct,sys
import numpy as np
import scipy
from scipy.sparse import coo_array

SHA="fbf1a99c40c5f0c207a295bebab1c8c6b78588174e7dc1e3599ae1b242c9ef01"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def analyze(raw):
    require(len(raw)==606 and hashlib.sha256(raw).hexdigest()==SHA,"unapproved GeoTIFF readback bytes")
    record=json.loads(raw)
    roi=record["roi"]
    require(record["epsg"]==26711 and record["dtype"]=="int16" and record["shape"]==[20,20]
            and record["pixel_is_area"] is True,"unexpected raster provenance")
    _,dx,skew1,_,skew2,dy=record["geotransform"]
    left,bottom,right,top=roi["bounds"]
    require((dx,skew1,skew2,dy)==(60.,0.,0.,-60.) and (right-left,top-bottom)==(240,240),
            "unexpected north-up metre grid")
    rows=roi["samples"]
    require(len(rows)==4 and all(len(row)==4 and all(type(z) is int and -32768<=z<=32767 for z in row)
                                 for row in rows),"unexpected 4x4 signed sample matrix")
    x=np.array([int(left+dx*(i+.5)) for i in range(4)],dtype=np.int64)
    y=np.array([int(top+dy*(j+.5)) for j in range(4)],dtype=np.int64)
    require([[int(x[0]),int(y[0])],[int(x[-1]),int(y[-1])]]==roi["centers"],"pixel center order differs")
    center=[int((left+right)/2),int((top+bottom)/2)]
    values=np.array(rows,dtype=np.int64).flatten()
    X=np.column_stack((np.ones(16,dtype=np.int64),np.tile(x-center[0],4),np.repeat(y-center[1],4)))
    gram=X.T@X
    rhs=X.T@values
    diag=gram.diagonal()
    require(np.array_equal(gram,np.diag(diag)) and all(v>0 for v in diag),"non-orthogonal plane design")
    coeff=[F(int(b),int(a)) for a,b in zip(diag,rhs,strict=True)]
    residual=sum((int(v)-sum(c*int(k) for c,k in zip(coeff,row,strict=True)))**2
                 for v,row in zip(values,X,strict=True))
    # CSR row difference: positive directions are east and north, not array row-down.
    east=[(4*j+i,4*j+i+1) for j in range(4) for i in range(3)]
    north=[(4*(j+1)+i,4*j+i) for j in range(3) for i in range(4)]
    cols=np.array(east+north,dtype=np.int32).flatten()
    op=coo_array((np.tile([-1,1],24),(np.repeat(np.arange(24,dtype=np.int32),2),cols)),
                 shape=(24,16)).tocsr()
    require(op.nnz==48 and op.format=="csr","unexpected directional incidence operator")
    delta=op@values
    ev,nv=(F(sum(int(v)**2 for v in a),24) for a in (delta[:12],delta[12:]))
    packed=struct.pack("<16h",*map(int,values))
    return {"input":{"bytes":len(raw),"sha256":SHA},"epsg":26711,"roi_shape":[4,4],
            "center_m":center,"roi_int16_le_sha256":hashlib.sha256(packed).hexdigest(),
            "plane":{"center_intercept":str(coeff[0]),"east_slope_per_m":str(coeff[1]),
                     "north_slope_per_m":str(coeff[2]),"residual_sum_squares":str(residual)},
            "one_pixel_semivariance":{"lag_m":60,"east":str(ev),"north":str(nv),"pairs_per_axis":12,
                                      "operator_format":"csr","operator_shape":[24,16],"operator_nnz":48}}

if __name__=="__main__":
    if sys.platform=="wasi":
        require(scipy.__version__=="1.18.1" and np.__version__=="2.5.4","unexpected LX numerical stack")
        with open("/work/dataset.bin","rb") as f:
            raw=f.read(607)
    else:
        require(len(sys.argv)==2,"usage: python3 analyze_roi.py SAVED_READBACK")
        raw=Path(sys.argv[1]).read_bytes()
    print(json.dumps(analyze(raw),sort_keys=True,separators=(",",":")))

