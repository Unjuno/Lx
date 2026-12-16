"""Recreate exact little-endian int16 hydraulic fixture bytes, without NumPy."""
import base64,json,struct
def arr(edges,inflows):
    rows=list(zip(edges,[*inflows,0],strict=True))
    body=("{'descr': '<i2', 'fortran_order': False, 'shape': ("+str(len(rows))+", 2), }").encode("ascii")
    body+=b" "*(-(10+len(body)+1)%64)+b"\n"
    raw=b"\x93NUMPY\x01\x00"+struct.pack("<H",len(body))+body+b"".join(struct.pack("<hh",*r) for r in rows)
    return base64.b64encode(raw).decode("ascii")
def c(i,l,r,edges,recharge):return dict(id=i,left_mm=l,right_mm=r,hydraulic_npy_base64=arr(edges,recharge))
if __name__=="__main__":
    print(json.dumps({"schema":1,"cases":[
        c("uniform-gradient",100,40,[10,10,10,10],[0,0,0]),
        c("recharge-and-pump",80,95,[2,5,3,7],[10,-5,15]),
        c("sealed-interface",20,35,[4,0,5,6],[10,-4,8]),
        c("left-sealed",20,18,[0,4,2,5],[5,-7,4]),
        c("closed-island-unbalanced",100,0,[4,0,3,0],[0,10,0]),
        c("closed-island-unanchored",100,0,[4,0,3,0],[0,10,-10])]},indent=2))
