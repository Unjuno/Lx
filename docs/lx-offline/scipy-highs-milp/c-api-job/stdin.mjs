// An already validated data frame is the only data readable from stdin.
export const MAX_WIRE=84+64*16+64*12+512*12;

export function boundedStdin(source, getBuffer) {
  if (!(source instanceof Uint8Array)||source.length<84||source.length>MAX_WIRE)
    throw new RangeError("wire length");
  const input=Uint8Array.from(source);
  let pos=0;
  return (fd,iov,count,out)=>{
    if(fd!==0)return 8; // BADF
    const buffer=getBuffer(), len=buffer.byteLength;
    const ok=(p,n)=>Number.isInteger(p)&&p>=0&&n>=0&&p<=len-n;
    if(!Number.isInteger(count)||count<0||count>1024||!ok(iov,count*8)||!ok(out,4))return 21; // FAULT
    const d=new DataView(buffer), ranges=[];
    let n=Math.min(input.length-pos,MAX_WIRE), copy=0;
    for(let i=0;i<count;i++){
      const ptr=d.getUint32(iov+i*8,true), size=d.getUint32(iov+i*8+4,true);
      if(!ok(ptr,size))return 21;
      const take=Math.min(n,size); n-=take;
      ranges.push([ptr,take]); copy+=take;
    }
    for(const [ptr,take] of ranges){
      new Uint8Array(buffer,ptr,take).set(input.subarray(pos,pos+take));
      pos+=take;
    }
    d.setUint32(out,copy,true);
    return 0;
  };
}
