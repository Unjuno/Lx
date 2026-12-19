/** Pure independent oracle for the original fixed Dask int64 reduction. */
import assert from 'node:assert/strict';

const count=100_000n, width=8192n;

function arithmetic() {
  let total=0n, parts=0n, seen=0n;
  for(let first=0n;first<count;first+=width) {
    const end=first+width<count ? first+width : count;
    const length=end-first;
    total+=(first+end-1n)*length/2n;
    seen+=length; parts++;
  }
  assert.equal(seen,count);
  assert(total<=BigInt(Number.MAX_SAFE_INTEGER));
  return {chunks:Number(parts),records:Number(seen),sum:Number(total)};
}

export function verifyDaskFixed(stdout) {
  assert(typeof stdout==='string'&&Buffer.byteLength(stdout)<=256&&stdout.endsWith('\n'),
    'fixed Dask stdout shape');
  const {chunks,records,sum}=arithmetic();
  // Match Python json.dumps(sort_keys=True) plus a single LF. Comparing the
  // entire record rejects duplicate keys, extra keys and changed number types.
  const expected={case:'dask',chunks,dask:'2025.5.1',numpy:'2.5.4',
    platform:'wasi',records,sum};
  const quoted=Object.entries(expected).map(([k,v])=>JSON.stringify(k)+': '+JSON.stringify(v));
  assert.equal(stdout,'{'+quoted.join(', ')+'}\n','fixed Dask numeric, version or record mismatch');
  return expected;
}
