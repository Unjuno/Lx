import {makeFixedRelativePathClassifier} from '../server-addons/server/wasi/fixed-profile/fixed-relative-path-classifier.mjs';
const bytes=s=>Uint8Array.from([...s].map(c=>c.charCodeAt(0)));
const asBytes=(...n)=>new Uint8Array(n);
const equal=(got,want)=>{
  if(JSON.stringify(got)!==JSON.stringify(want))throw Error('unexpected fixed path result');
};
const ok=(key,kind)=>({ok:true,key,kind,reason:null});
const deny=reason=>({ok:false,key:null,kind:null,reason});
function invalid(fn){
  let hit=false;
  try{fn()}catch(e){if(!(e instanceof RangeError)||e.message!=='invalid fixed virtual path policy')throw e;hit=true}
  if(!hit)throw Error('invalid policy accepted');
}
const config=(patch={})=>({
  directories:['box','box/Sub','box/Sub/deep'],files:['leaf.txt','box/a-1','box/Sub/name_2','box/Sub/deep/end'],
  maxBytes:32,maxDepth:5,allowDotSelf:true,...patch
});
export function runFixedRelativePathTests(){
  const passed=[],skipped=[],c=makeFixedRelativePathClassifier(config());
  const check=(name,f)=>{f();passed.push(name)};
  const expect=(base,s,want)=>equal(c.classify(base,bytes(s)),want);
  check('root-directory-and-file',()=>{
    expect('','box',ok('box','directory'));expect('','leaf.txt',ok('leaf.txt','file'));
  });
  check('exact-relative-descendant',()=>{
    expect('box','Sub/name_2',ok('box/Sub/name_2','file'));expect('box/Sub','deep',ok('box/Sub/deep','directory'));
  });
  check('dot-self-only',()=>{
    expect('','.',ok('','directory'));expect('box/Sub','.',ok('box/Sub','directory'));
    const x=makeFixedRelativePathClassifier(config({allowDotSelf:false}));
    equal(x.classify('box',bytes('.')),deny('syntax'));equal(x.classify('',bytes('.')),deny('syntax'));
  });
  check('invalid-base-not-authority',()=>{
    expect('absent','leaf.txt',deny('base-directory'));expect('leaf.txt','.',deny('base-directory'));
    equal(c.classify(null,bytes('box')),deny('base-directory'));
  });
  check('unlisted-and-case-distinct',()=>{
    for(const s of ['Box','box/sub','box/other','LEAF.TXT'])expect('',s,deny('not-listed'));
    expect('box','leaf.txt',deny('not-listed'));
  });
  check('no-absolute-or-dot-segment-alias',()=>{
    for(const s of ['/box','box/','box//Sub','./box','box/.','box/../leaf.txt','../box'])expect('',s,deny('syntax'));
  });
  check('no-backslash-control-or-punctuation-alias',()=>{
    for(const s of ['box\\Sub','box:Sub','box\x00','box\x1f','box\x7f','box\n','box\r','box ','box?Sub','box%2fSub'])expect('',s,deny('syntax'));
  });
  check('BOM-is-never-discarded',()=>{
    for(const base of ['', 'box']){
      const s=base===''?'box':'Sub',b=bytes(s);
      equal(c.classify(base,asBytes(0xef,0xbb,0xbf,...b)),deny('syntax'));
      equal(c.classify(base,asBytes(...b,0xef,0xbb,0xbf)),deny('syntax'));
    }
    equal(c.classify('',asBytes(0xef,0xbb,0xbf,0x2e)),deny('syntax'));
  });
  check('non-ASCII-and-malformed-UTF8-denied',()=>{
    for(const b of [[0xc3,0xa9],[0xe3,0x81,0x82],[0xc0,0xaf],[0x80],[0xe2,0x82],[0xed,0xa0,0x80],[0xf4,0x90,0x80,0x80]])equal(c.classify('',asBytes(...b)),deny('syntax'));
  });
  check('input-brand-and-empty',()=>{
    for(const v of ['box',[98,111,120],new Uint8ClampedArray([98,111,120]),new Uint16Array([98,111,120]),new DataView(new ArrayBuffer(3)),new Proxy(bytes('box'),{})])equal(c.classify('',v),deny('input'));
    equal(c.classify('',new Uint8Array(0)),deny('bounds'));
  });
  check('intrinsic-typed-array-brand-no-prototype-spoof',()=>{
    const wide=new Uint16Array([0x162,0x16f,0x178]),clamped=new Uint8ClampedArray([98,111,120]);
    Object.setPrototypeOf(wide,Uint8Array.prototype);Object.setPrototypeOf(clamped,Uint8Array.prototype);
    if(!(wide instanceof Uint8Array)||!(clamped instanceof Uint8Array))throw Error('invalid synthetic brand spoof');
    equal(c.classify('',wide),deny('input'));equal(c.classify('',clamped),deny('input'));
  });
  check('typed-view-offset-not-surrounding-bytes',()=>{
    const b=asBytes(0xff,98,111,120,0xff),sub=b.subarray(1,4);
    equal(c.classify('',sub),ok('box','directory'));equal([...b],[255,98,111,120,255]);
  });
  check('typed-array-intrinsics-not-overridden-properties',()=>{
    class View extends Uint8Array{
      get byteLength(){throw Error('do not call guest property')}
      get buffer(){throw Error('do not call guest property')}
      *[Symbol.iterator](){throw Error('do not call guest iterator')}
    }
    equal(c.classify('',new View([98,111,120])),ok('box','directory'));
  });
  if(typeof SharedArrayBuffer==='function')check('shared-backing-denied',()=>{
    const b=new Uint8Array(new SharedArrayBuffer(3));b.set([98,111,120]);
    equal(c.classify('',b),deny('input'));
  });else skipped.push('shared-backing-unavailable');
  check('raw-and-full-byte-bounds',()=>{
    const x=makeFixedRelativePathClassifier(config({directories:['a','a/b'],files:['12345678','a/b/c'],maxBytes:8,maxDepth:3}));
    equal(x.classify('',bytes('12345678')),ok('12345678','file'));
    equal(x.classify('',bytes('123456789')),deny('bounds'));
    equal(x.classify('a/b',bytes('12345678')),deny('bounds'));
  });
  check('relative-and-full-depth-bounds',()=>{
    const x=makeFixedRelativePathClassifier(config({directories:['a','a/b'],files:['a/z'],maxDepth:2}));
    equal(x.classify('a',bytes('z')),ok('a/z','file'));
    equal(x.classify('a/b',bytes('x')),deny('bounds'));
    equal(x.classify('',bytes('a/b/x')),deny('syntax'));
  });
  check('duplicate-or-colliding-role-policy-rejected',()=>{
    for(const patch of [{directories:['a','a'],files:[]},{directories:['a'],files:['a']},{directories:[''],files:[]}])invalid(()=>makeFixedRelativePathClassifier(config(patch)));
  });
  check('missing-or-file-parent-policy-rejected',()=>{
    for(const patch of [{directories:['a/b'],files:[]},{directories:[],files:['a/b']},{directories:[],files:['a','a/b']}])invalid(()=>makeFixedRelativePathClassifier(config(patch)));
  });
  check('strict-option-roster',()=>{
    invalid(()=>makeFixedRelativePathClassifier({...config(),extra:true}));
    invalid(()=>makeFixedRelativePathClassifier({...config(),[Symbol('extra')]:true}));
    const inherited=Object.create({files:[]});Object.assign(inherited,{directories:[],maxBytes:1,maxDepth:1,allowDotSelf:false});
    invalid(()=>makeFixedRelativePathClassifier(inherited));
  });
  check('invalid-config-limits-and-types',()=>{
    for(const patch of [{maxBytes:0},{maxBytes:4097},{maxBytes:1.5},{maxDepth:0},{maxDepth:65},{allowDotSelf:1},{files:'a'},{directories:null}])invalid(()=>makeFixedRelativePathClassifier(config(patch)));
  });
  check('noncanonical-roster-and-holes-rejected',()=>{
    for(const key of ['.','..','a//b','a/','/a','a\\b','a\n','a b','a\u00e9'])invalid(()=>makeFixedRelativePathClassifier(config({directories:[],files:[key]})));
    invalid(()=>makeFixedRelativePathClassifier(config({directories:[],files:new Array(1)})));
  });
  check('exact-roster-count-cap',()=>{
    const files=Array.from({length:4096},(_,i)=>'f'+i);
    const x=makeFixedRelativePathClassifier(config({directories:[],files}));
    equal(x.classify('',bytes('f4095')),ok('f4095','file'));
    invalid(()=>makeFixedRelativePathClassifier(config({directories:[],files:[...files,'overflow']})));
  });
  check('max-path-bytes-and-depth-constructor',()=>{
    const leaf='a'.repeat(4096),x=makeFixedRelativePathClassifier(config({directories:[],files:[leaf],maxBytes:4096}));
    equal(x.classify('',bytes(leaf)),ok(leaf,'file'));
    equal(x.classify('',bytes(leaf+'b')),deny('bounds'));
    const dirs=Array.from({length:63},(_,i)=>Array(i+1).fill('a').join('/')),deep=dirs[62]+'/z';
    const y=makeFixedRelativePathClassifier(config({directories:dirs,files:[deep],maxBytes:4096,maxDepth:64}));
    equal(y.classify(dirs[62],bytes('z')),ok(deep,'file'));
    invalid(()=>makeFixedRelativePathClassifier(config({directories:dirs,files:[deep],maxBytes:4096,maxDepth:63})));
  });
  check('policy-captured-not-later-mutated',()=>{
    const dirs=['a'],files=['a/b'],o=config({directories:dirs,files}),x=makeFixedRelativePathClassifier(o);
    dirs[0]='z';files[0]='z/q';o.allowDotSelf=false;
    equal(x.classify('a',bytes('b')),ok('a/b','file'));equal(x.classify('a',bytes('.')),ok('a','directory'));
    equal(x.classify('z',bytes('q')),deny('base-directory'));
  });
  check('result-fixed-immutable-and-byte-snapshot',()=>{
    const b=bytes('box'),r=c.classify('',b);b.fill(65);
    equal(r,ok('box','directory'));if(!Object.isFrozen(r)||!Object.isFrozen(c))throw Error('mutable authority');
    const d=c.classify('',bytes('unsupported-secret'));
    equal(d,deny('not-listed'));if(!Object.isFrozen(d))throw Error('mutable denial');
    equal(Object.keys(d).sort(),['key','kind','ok','reason']);
  });
  return Object.freeze({passed:Object.freeze(passed),skipped:Object.freeze(skipped)});
}
export const result=runFixedRelativePathTests();
