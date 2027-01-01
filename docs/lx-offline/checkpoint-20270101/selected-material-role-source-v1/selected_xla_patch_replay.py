#!/usr/bin/env python3
"""Exact selected XLA overlay source layers, before any actor or workspace edit.

Four fixed public repository patch bytes are applied in order to the actual
same-run authenticated raw XLA source role. Read only 21 exact touched files
(or verified absence); no graph input, fuzz, subprocess, acquisition, target
compile, global workspace or raw tree mutation. Output is bounded source
replacement bytes and actual forward/reverse/history pins for sparse COW.
"""
import hashlib,json,os,re,stat,time
from pathlib import Path
import aquery_inspector as A
from aquery_logical_point_lookup import SealedDB,decode_row,SOURCE_SQL,canonical,tick,need
from selected_role_current_rejoin import rejoin_role
PATCH_CAP=16*1024*1024;FILE_CAP=4*1024*1024;M=1024*1024
RAW_XLA_COMMIT="df971129bd82e381954da0185b534220e21798a4"
RAW_XLA_ARCHIVE_SHA="11e9a568320cf7e7d61819620fd369927527ecefb68d5d1154b1521456bbdb72"
CHECKPOINT_COMMIT="053a2a37ca445e97cea12c34ed1356ff75b8b0ef"
CHECKPOINT_ROOT="docs/lx-offline/checkpoint-20270101/jax-xla-static-wasip1-source"
PATCH_LOCKS=[{"file":"02-xla-overlay-v2.patch","pin":[96127,"9674fcb6c939f5e81c9506987fcefa72d14e875259b1f14c793e25348581688b"],"git":"881ec60fc49e7a28c71f767e721d55667d6095e5","sections":["xla/python/xla.cc","xla/pjrt/c/pjrt_c_api_wrapper_impl.cc","xla/pjrt/pjrt_c_api_client.cc","xla/python/BUILD","xla/pjrt/pjrt_api.cc","xla/python/profiler.cc","xla/pjrt/plugin/lx_static_reference/BUILD","xla/pjrt/plugin/lx_static_reference/bounded-static-stablehlo-interpreter-core-v1.cc","xla/pjrt/plugin/lx_static_reference/same67-p1-client.cc","xla/pjrt/plugin/lx_static_reference/same67-p1-cp315-capsule.c","xla/pjrt/plugin/lx_static_reference/same67-p1-cp315-startup.h","third_party/stablehlo/workspace.bzl","third_party/stablehlo/lx_static_wasip1_reference.patch"],"fileRows":[{"path":"xla/python/xla.cc","old":[40876,"96ca27bb9a93da2356c34f772563a91ffdad7c6afab46748a3ee84064f255e11","1890f82b929679a0183137a0a81badc888f5c010"],"new":[42822,"63e4427f3dc38eb86520063cfd07e830e72e11365d998c8ac9f44c78669394c6","8405bc4b6af9084a13059242fb44f091f1b74950"],"hunks":12},{"path":"xla/pjrt/c/pjrt_c_api_wrapper_impl.cc","old":[117081,"f273c3bfac3699e023398afaf47d0e1d67faa8eda59450f9384f64d3e8c5b367","cb2c9cb68c4d92df3dacd9441a05a1bb0a8334c8"],"new":[118546,"8be525121ed20032a42758a656fd0a5c0c46810f9b16f07a481641896cbf19f7","82c58690fe08aff8d5259c5a72ae0997764685a8"],"hunks":4},{"path":"xla/pjrt/pjrt_c_api_client.cc","old":[107527,"8c5644e2c9600ae658e5d770bcb23a3a234d539fd67cba40c0f7a02f98c1ee39","ae37de0ce98cfba86cc78f68b89aeafab66fe8f4"],"new":[107631,"a9e360361b8dae00b28ad84edffca8af68bbe765de9b240e841c62ccaa7d9e8d","31555a52d6c125cb8973a3c79f8505242e49f3e0"],"hunks":1},{"path":"xla/python/BUILD","old":[50268,"5201e66c49b6d4ee57c6b104ef960382961af30ded72fd5d5b68e22b2c471d73","f26641559a4fef2455d19e7cfffd968bee3a2a3f"],"new":[55223,"995457966b60843b13613de02bb7f464135ccfdc16ee284b3c23697131003754","77d98647b2d6767d9a80bd92168bac0a4f9636eb"],"hunks":3},{"path":"xla/pjrt/pjrt_api.cc","old":[7366,"a166502e1a504ed65a357284d2e22620427fc3273732f2167158af8370b33ea7","ec78ccb3d3983c3ffafc08634c5af8e48e929ce0"],"new":[8004,"b49f01cda84f06b7b0fdc708ce306efc6148bf8f1898675674de39624df15fff","3943bcc02f077e3fc8b2c3b2fb3f121f212e528c"],"hunks":3},{"path":"xla/python/profiler.cc","old":[13386,"6b538b3979a9462de309e4676e9f5ed19943e47edf4a68916f8febfb82eded46","92c5bfd2f2608fc5b2c3f3d54732b68a17386782"],"new":[13506,"1e7380e0a2880689788bdf7e5a37b6864e43d7fd97e34f69eff1821d903e1291","2da452383958bec0b24dd9d8e8537dd1c919d385"],"hunks":3},{"path":"xla/pjrt/plugin/lx_static_reference/BUILD","old":None,"new":[2082,"12780116d8cb6c37e27bfbe1f7aac359c707c8c6c40e8d7188493efef388b813","e599d53a3bde7d67ba95fef406d9ebb3715a6733"],"hunks":1},{"path":"xla/pjrt/plugin/lx_static_reference/bounded-static-stablehlo-interpreter-core-v1.cc","old":None,"new":[13032,"8d9149ba676482cbc07e18de69206b356b57dd5bb0c9ded17dac2892dbdf5a0a","61813cee1211a4b95f7bddc47750a7e8ce40335a"],"hunks":1},{"path":"xla/pjrt/plugin/lx_static_reference/same67-p1-client.cc","old":None,"new":[24852,"2252118d562350e7b0d8493057be0fe3f635d1ef8e0aedf2aab10b129fc87216","3662b0c5a07f22e46f4a354ac2a52db0955087c0"],"hunks":1},{"path":"xla/pjrt/plugin/lx_static_reference/same67-p1-cp315-capsule.c","old":None,"new":[2376,"9bf209d7495ee68b7bb6093f867080294bb29ed940a15c5172751dd279b10b3c","18a7567bd687481c8043483ccef11ddc8522a7ca"],"hunks":1},{"path":"xla/pjrt/plugin/lx_static_reference/same67-p1-cp315-startup.h","old":None,"new":[480,"ffac1a90eb0a490c9f3e965d103c8574d8219b13695f63b4b3f7ae9752e73414","0d3a95181c49a09dfd41052e6b756780eb6c7420"],"hunks":1},{"path":"third_party/stablehlo/workspace.bzl","old":[776,"39a8580c7486340226f07fc489db8b765100504e776df7b2d1e376a697b6ca05","72b39e51b3724a07316ef2e89c706ecd7a3e0e75"],"new":[848,"8197b68df7dec48edb033d4ebc8495f5bf2b95acbc40627ffd79b19940a0be71","8170c7fecdd372b69f4acaced0b57fb9719063b0"],"hunks":1},{"path":"third_party/stablehlo/lx_static_wasip1_reference.patch","old":None,"new":[22264,"48bf924e4902dbfba4f1a5de594a3449e037bfd3657573c8890d146e5f716dea","99a87f0187f4ee53d1c9d7b2e7c5e1b81d5df097"],"hunks":1}]},{"file":"03-xla-native-wire-v3.patch","pin":[53281,"9b63bea9a0cfa75e6b88bf9dc303718d899f0b8650f93235e2caf063e0e9d119"],"git":"abecee31fdef5a8201f437c98db1b157b7dd4954","sections":["xla/pjrt/pjrt_c_api_client.cc","xla/pjrt/c/pjrt_c_api_wrapper_impl.cc","xla/python/py_client.cc","xla/python/py_compile_only_client.cc","xla/python/py_program.cc","xla/pjrt/plugin/lx_static_reference/BUILD","xla/pjrt/plugin/lx_static_reference/native-wire-codec.h","xla/pjrt/plugin/lx_static_reference/native-wire-codec.cc","xla/pjrt/BUILD","xla/pjrt/c/BUILD","xla/python/BUILD","third_party/stablehlo/lx_static_wasip1_reference.patch"],"fileRows":[{"path":"xla/pjrt/pjrt_c_api_client.cc","old":[107631,"a9e360361b8dae00b28ad84edffca8af68bbe765de9b240e841c62ccaa7d9e8d","31555a52d6c125cb8973a3c79f8505242e49f3e0"],"new":[109315,"72ee7ee9b01fee1516aee94a4fdbdbe9adf9f5465ca5d0dfdba8faa555b427c7","ff646aead1b81738efe798d9ce014cb1de1b0d7e"],"hunks":9},{"path":"xla/pjrt/c/pjrt_c_api_wrapper_impl.cc","old":[118546,"8be525121ed20032a42758a656fd0a5c0c46810f9b16f07a481641896cbf19f7","82c58690fe08aff8d5259c5a72ae0997764685a8"],"new":[119334,"fee85e7f9deb0f8262a448f90e746c49f508359f22cbe6b9434555c67d6d2109","71ba9e5dac82f4f7488a543c4a15622ab645fd91"],"hunks":7},{"path":"xla/python/py_client.cc","old":[32792,"6ae0d1ecf7387cfe947e620e4cc8e79f60dbadb6a65a4440e18f0697c1d0a8a2","19dce6935094c2f14f8ee30509e9a7979ded8268"],"new":[34043,"935cf565a40341616bc116eca9361ef257cf39bd064b5cc086eebed9e52923c4","c29628832dbcb45710d3bbe7dcff8f182fc68919"],"hunks":3},{"path":"xla/python/py_compile_only_client.cc","old":[5069,"3022063540578b56b7e89a215642f812f98a51d2adcaed0eacbefd3a6faaf5f9","7423d2f38bf7302f82f829f3bcc935c48c2837e9"],"new":[5330,"eb2b76bddef45088dbfa39056c076df987e1190e99326b0c6c1ed9ff82d6737b","8d40f6111057d0c0904805231012654352d3b367"],"hunks":3},{"path":"xla/python/py_program.cc","old":[11883,"af4e54de88a76ce4475b6efdf6f50f67413b4481bf794edd734df61936c60f09","6850b4199ff6923252d668d61728e8404be77b6c"],"new":[12518,"0cf985320e9c5fdb19af1e5ffb0dadc55ed54308d23ab156fd45f846717eb5f2","076650806de868ef852c0b01d0d3f1db64f4f5a7"],"hunks":2},{"path":"xla/pjrt/plugin/lx_static_reference/BUILD","old":[2082,"12780116d8cb6c37e27bfbe1f7aac359c707c8c6c40e8d7188493efef388b813","e599d53a3bde7d67ba95fef406d9ebb3715a6733"],"new":[2776,"56e057aa2b3295d60174a03ea8661a9ba924ff433360dbaf3e7ec452b585e94f","4e6b776b8cde52684086bdff51c43a6b2c4d79cb"],"hunks":1},{"path":"xla/pjrt/plugin/lx_static_reference/native-wire-codec.h","old":None,"new":[994,"99fe7bd3dda7595335e4bb46066760499d56e6c9c16085c92aa3f5c45544b110","c013dd682a2e31bcc3ab5beaca5276f4ab5d9ec7"],"hunks":1},{"path":"xla/pjrt/plugin/lx_static_reference/native-wire-codec.cc","old":None,"new":[3991,"537c97c00ef299efcff040c4e247df79b6bc8e23fe619f0973b9ff1430ee8cc6","afa7ab333c8d84fbcac1a72f81d8df2dbbfa9434"],"hunks":1},{"path":"xla/pjrt/BUILD","old":[36079,"330f790cf6856b999142e4c15dd772e6c9171c989bd93121fdb1220936202834","fc0915115d20109cd7497068a95132fcbca15acc"],"new":[38924,"b937f9225058c577d120e65980bd6aec8dc224430b592bf98990eb7bdafc6ded","b2d3f002d29877168be5fb91ecdf284ceb12ea23"],"hunks":1},{"path":"xla/pjrt/c/BUILD","old":[18359,"f65659f3aeebae4b5b92e25e5f987a9a8b989a7ca5c477ef132397e1b134b957","d925a787a095cfc69b38c084b337d11a064929f6"],"new":[20897,"e0e89d30c7562b5ac964066145ee58cf60d3db6413ddb95c5443ec79ffc13017","464015037b27910bfa8d14e603b9daaacd7e7e08"],"hunks":1},{"path":"xla/python/BUILD","old":[55223,"995457966b60843b13613de02bb7f464135ccfdc16ee284b3c23697131003754","77d98647b2d6767d9a80bd92168bac0a4f9636eb"],"new":[60433,"968f946bc86bb4542d29e574b1baa0465331e87a6ab159730737b1377698b564","749a196a0b3a8eb04891e6afe4c024f5b958da95"],"hunks":1},{"path":"third_party/stablehlo/lx_static_wasip1_reference.patch","old":[22264,"48bf924e4902dbfba4f1a5de594a3449e037bfd3657573c8890d146e5f716dea","99a87f0187f4ee53d1c9d7b2e7c5e1b81d5df097"],"new":[23904,"b2dba4f2dec0130d5e9d0d087fea71f9bcf2cfc5798ed64d92d89195176a0a42","b7d1970152d0ad3de52b7d2cc791bfd209616628"],"hunks":9}]},{"file":"04-xla-provider-ordinal-v3_1.patch","pin":[1149,"8032f10735fe85cbf2f87853f8b70bf2b2c9d3ef8afa0f934385af8fc07960c6"],"git":"200fd3eb835277c7397302277c38737fd421f2b6","sections":["xla/pjrt/plugin/lx_static_reference/same67-p1-client.cc"],"fileRows":[{"path":"xla/pjrt/plugin/lx_static_reference/same67-p1-client.cc","old":[24852,"2252118d562350e7b0d8493057be0fe3f635d1ef8e0aedf2aab10b129fc87216","3662b0c5a07f22e46f4a354ac2a52db0955087c0"],"new":[24875,"3469fbbbdbaa023347f2e39242a68552ab11a2b39e59d0858a9981f0d609eccf","cea712e426ec2f5c282cf269674e47f255844f5f"],"hunks":1}]},{"file":"06-xla-import-root-v4.patch","pin":[5970,"485e6d1e46d7c1d89b6556121521f1687cbfd2d27aeea081b33137be045269ca"],"git":"a9150fd17005298d2d5dfbdcab927470f1e38946","sections":["xla/python/BUILD","xla/python/custom_call_sharding_static_p1.cc"],"fileRows":[{"path":"xla/python/BUILD","old":[60433,"968f946bc86bb4542d29e574b1baa0465331e87a6ab159730737b1377698b564","749a196a0b3a8eb04891e6afe4c024f5b958da95"],"new":[61148,"072d943cc553ddb5d7d0eb7dc5af71c56910a1aafff8a474fa1d6413a1f634e8","b1207ee184b4c77d82b73cdd7fa5af024bd82c3e"],"hunks":1},{"path":"xla/python/custom_call_sharding_static_p1.cc","old":None,"new":[2969,"57e81f7db9c0670b5b7222d078cec140ddd2f10b8445d5d26028ee3bf4da2641","b5cbddd536d8ea2d0b216b36f2116059584914fd"],"hunks":1}]}]
NESTED_PATCH_PATH="third_party/stablehlo/lx_static_wasip1_reference.patch"
NESTED_PATCH_PIN=[23904,"b2dba4f2dec0130d5e9d0d087fea71f9bcf2cfc5798ed64d92d89195176a0a42"]
# Later separate CP315 synthetic smoke layer 07 is deliberately omitted
# from this initial direct native_wire_codec analysis variant.
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def git_blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode("ascii")+b"\0"+b).hexdigest()
def sig(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def path_key(s):
    need(type(s)is str and len(s)<=4096 and re.fullmatch(r"[A-Za-z0-9_.+-]+(?:/[A-Za-z0-9_.+-]+)*",s) and
         all(x not in (".","..") and 0<len(x)<=255 for x in s.split("/")) and len(s.split("/"))<=64,"xla-patch-path")
    return s
def parse_layer(b,lock):
    need(type(b)is bytes and pin(b)==lock["pin"] and git_blob(b)==lock["git"] and 0<len(b)<=PATCH_CAP,"xla-patch-pin")
    text=b.decode("utf8","strict");need(text.endswith("\n") and "\x00" not in text and "\r" not in text,"xla-patch-framing")
    lines=[x+"\n" for x in text[:-1].split("\n")];i=0;sections=[]
    while i<len(lines):
        h=re.fullmatch(r"diff --git a/([^\n]+) b/([^\n]+)\n",lines[i])
        need(h is not None and h[1]==h[2],"xla-patch-header");p=path_key(h[1]);i+=1
        new=i<len(lines) and lines[i]=="new file mode 100644\n"
        if new:i+=1
        need(i+2<len(lines) and lines[i]==("--- /dev/null\n" if new else "--- a/"+p+"\n") and lines[i+1]=="+++ b/"+p+"\n","xla-patch-header")
        i+=2;hunks=[]
        while i<len(lines) and not lines[i].startswith("diff --git "):
            h=re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:[^\n]*)\n",lines[i]);need(h is not None,"xla-patch-hunk")
            a=int(h[1]);an=int(h[2]) if h[2] is not None else 1
            z=int(h[3]);zn=int(h[4]) if h[4] is not None else 1
            need(0<=a<=FILE_CAP and 0<=z<=FILE_CAP and 0<=an<=FILE_CAP and 0<=zn<=FILE_CAP and
                 (an==0 or a>0) and (zn==0 or z>0),"xla-patch-hunk")
            i+=1;before=[];after=[]
            while len(before)<an or len(after)<zn:
                need(i<len(lines) and lines[i][0] in (" ","-","+"),"xla-patch-hunk")
                q=lines[i];i+=1
                if q[0] in (" ","-"):before.append(q[1:])
                if q[0] in (" ","+"):after.append(q[1:])
                need(len(before)<=an and len(after)<=zn,"xla-patch-hunk")
            need(before or after,"xla-patch-hunk");hunks.append((a,an,z,zn,before,after))
        need(hunks and (not new or all(x[1]==0 for x in hunks)),"xla-patch-section")
        sections.append((p,new,hunks))
    need([p for p,_,_ in sections]==lock["sections"] and len({p for p,_,_ in sections})==len(sections) and
         [(p,new,len(h)) for p,new,h in sections]==[(r["path"],r["old"] is None,r["hunks"]) for r in lock["fileRows"]],
         "xla-patch-roster")
    return sections
def exact_file_pin(b,expected):
    return type(expected)is list and len(expected)==3 and [*pin(b),git_blob(b)]==expected
def apply_section(data,hunks,expected,reverse=False):
    need(type(data)is bytes and len(data)<=FILE_CAP,"xla-patch-input")
    text=data.decode("utf8","strict")
    # The preserved unified source layers encode logical lines but not
    # the final newline of every original add/modify. The independently
    # reviewed old/new full SHA+Git pins select exact bytes, never a guess.
    lines=(text[:-1].split("\n") if text.endswith("\n") else text.split("\n")) if text else [];out=[];at=0
    for a,an,z,zn,before,after in hunks:
        if reverse:a,an,z,zn,before,after=z,zn,a,an,after,before
        p=a-(1 if an else 0);q=z-(1 if zn else 0)
        need(at<=p<=len(lines) and p+an<=len(lines),"xla-patch-position")
        out.extend(lines[at:p]);need(len(out)==q and lines[p:p+an]==[x[:-1] for x in before],"xla-patch-context-position")
        out.extend(x[:-1] for x in after);at=p+an
    out.extend(lines[at:]);base="\n".join(out).encode("utf8")
    if expected is None:
        need(not out,"xla-patch-reverse");return b""
    candidates=[base,base+b"\n"]
    got=[x for x in candidates if exact_file_pin(x,expected)]
    need(len(got)==1 and len(got[0])<=FILE_CAP,"xla-patch-exact-output-pin");return got[0]
def replay_layers(patch_bytes,read_raw,guard,d):
    need(type(patch_bytes)is dict and set(patch_bytes)=={x["file"] for x in PATCH_LOCKS} and
         sum(len(x) for x in patch_bytes.values())<=PATCH_CAP,"xla-patch-roster")
    final={};initial={};history=[]
    for lock in PATCH_LOCKS:
        tick(d);guard();sections=parse_layer(patch_bytes[lock["file"]],lock)
        for (path,new,hunks),receipt in zip(sections,lock["fileRows"]):
            tick(d)
            if path not in final:initial[path]=read_raw(path);before=initial[path]
            else:before=final[path]
            need((before is None)==new==(receipt["old"] is None),"xla-patch-absence")
            old=b"" if before is None else before
            if not new:need(exact_file_pin(old,receipt["old"]),"xla-patch-original-pin")
            after=apply_section(old,hunks,receipt["new"])
            need(apply_section(after,hunks,receipt["old"],True)==old,"xla-patch-reverse")
            final[path]=after
            history.append({"layer":lock["file"],"path":path,"actualBeforePin":None if new else pin(old),"actualAfterPin":pin(after),
                            "actualAfterGitBlob":git_blob(after),"actualHunks":len(hunks),"actualExactReverse":True})
            need(sum(len(x) for x in final.values())+sum(len(x) for x in initial.values() if x is not None)<=PATCH_CAP,"xla-patch-cap")
    need(len(final)==21 and len(history)==28 and sum(x["actualHunks"] for x in history)==75,"xla-patch-roster")
    need(pin(final[NESTED_PATCH_PATH])==NESTED_PATCH_PIN,"xla-nested-patch-pin")
    guard();tick(d)
    return final,{"actualLayerOrder":[x["file"] for x in PATCH_LOCKS],"actualChangedPaths":sorted(final),
                  "actualHistory":history,"actualNestedStableHLONewPatchPin":NESTED_PATCH_PIN,
                  "actualAll21FinalPayloadPins":{x:pin(b) for x,b in sorted(final.items())},
                  "actualPriorRawSourceChanged":False,"actualExactPublicPatchReplay":True,
                  "actualPhysicalDerivedSourceOrActorStarted":False}
class XlaRawReader:
    def __init__(self,job,owned,role,guard,d):
        self.guard=guard;self.d=d;self.role=role;self.root=job/"material/xla";self.db=None
        need(role["actualRoleRoot"]==str(self.root) and role["actualRoleLedgerKind"]=="raw" and
             role.get("actualCompleteCurrentRoleVerified") is True and role["actualSameRunOfficialArchivePin"][1]==RAW_XLA_ARCHIVE_SHA,
             "xla-raw-role")
        v=rejoin_role(owned,"xla",role,guard,d);need(v["actualCompleteCurrentRoleVerified"] is True,"xla-raw-role")
        self.db=SealedDB(role,d,guard,True)
    def get(self,p):
        tick(self.d);return decode_row(self.db.c.execute(SOURCE_SQL,(p,)).fetchone(),p)
    def read(self,p):
        p=path_key(p);r=self.get(p);q=self.root/p
        # Every ancestor is either a real verified raw directory, or the
        # first absent component of a genuinely new selected file path.
        parts=p.split("/");a=self.root
        for i,name in enumerate(parts[:-1]):
            a=a/name;prefix="/".join(parts[:i+1]);v=self.get(prefix)
            if v is None:
                need(r is None and not os.path.lexists(a),"xla-patch-absence");return None
            need(v["kind"]=="dir" and a.resolve(strict=True)==a and sig(a.lstat())==v["physical"]["stat9"],"xla-raw-path")
        if r is None:
            need(not os.path.lexists(q),"xla-patch-absence");return None
        want=r["pin"];st=r["physical"]["stat9"]
        need(r["kind"] in ("file","hard") and q.resolve(strict=True)==q and stat.S_ISREG(st[2]) and not st[2]&0o222 and
             0<=want[0]<=FILE_CAP and sig(q.lstat())==st,"xla-patch-input")
        fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
        with os.fdopen(fd,"rb") as f:
            need(sig(os.fstat(f.fileno()))==st,"xla-raw-path")
            b=f.read(want[0]+1)
            need(pin(b)==want and sig(os.fstat(f.fileno()))==sig(q.lstat())==st and q.resolve(strict=True)==q,"xla-patch-input")
        self.guard();tick(self.d);return b
    def close(self):
        if self.db is not None:
            try:self.db.check(self.d);need(sig(self.root.lstat())==self.role["actualRoleRootStat9"],"xla-raw-role")
            finally:self.db.close();self.db=None
def replay_verified_raw_xla(job,owned,role,patch_bytes,guard,d):
    r=XlaRawReader(job,owned,role,guard,d)
    try:out,proof=replay_layers(patch_bytes,r.read,guard,d)
    finally:r.close()
    v=rejoin_role(owned,"xla",role,guard,d);need(v["actualCompleteCurrentRoleVerified"] is True,"xla-raw-role")
    return out,{**proof,"actualRawXlaRoleReceiptPin":pin(canonical(role)),
                "actualRawXlaArchivePin":role["actualSameRunOfficialArchivePin"],"actualRawXlaCommit":RAW_XLA_COMMIT,
                "actualRawRoleAfterReplay":v}
