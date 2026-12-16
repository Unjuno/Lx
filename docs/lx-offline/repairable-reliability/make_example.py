"""Generate original little-endian int16 transition-rate fixtures without NumPy."""
import base64,json,struct
def arr(rows):
    h=("{'descr': '<i2', 'fortran_order': False, 'shape': ("+str(len(rows))+", 2), }").encode()
    h+=b" "*(-(10+len(h)+1)%64)+b"\n"
    raw=b"\x93NUMPY\x01\x00"+struct.pack("<H",len(h))+h+b"".join(struct.pack("<hh",*r) for r in rows)
    return base64.b64encode(raw).decode()
def c(i,t,rs):return dict(id=i,horizon_hours=t,rates_npy_base64=arr(rs))
if __name__=="__main__":
    print(json.dumps({"schema":1,"cases":[
        c("repairable-two-stage",3,[(16,0),(8,16)]),
        c("three-stage",6,[(8,0),(12,4),(16,8)]),
        c("exact-time-zero",0,[(16,0),(8,16)]),
        c("short-horizon",.02,[(16,0),(8,16)]),
        c("failure-blocked",4,[(16,0),(0,16),(16,8)]),
        c("rate-time-bound",3,[(128,0),(64,64),(32,96)]),
    ]},indent=2))
