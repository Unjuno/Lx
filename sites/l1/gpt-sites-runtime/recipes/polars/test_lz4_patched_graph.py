import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("patched_graph",Path(__file__).with_name("verify-lz4-patched-graph.py"))
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
W="/private/workspace";C="/private/cargo";D="/private/lz4/crate"

def lock_fixture(other_changed=False,keep_checksum=False):
    common=[]
    for i in range(439):
        common.append('[[package]]\nname = "p'+str(i)+'"\nversion = "1.0.0"\n')
    old='version = 4\n\n'+"\n".join(common)+'\n[[package]]\nname = "lz4-sys"\nversion = "1.11.1+lz4-1.10.0"\nsource = "'+v.REGISTRY+'"\nchecksum = "'+"a"*64+'"\n'
    new='version = 4\n\n'+"\n".join(common)+'\n[[package]]\nname = "lz4-sys"\nversion = "1.11.1+lz4-1.10.0"\n'
    if other_changed:new=new.replace('name = "p0"\nversion = "1.0.0"','name = "p0"\nversion = "2.0.0"',1)
    if keep_checksum:new+='checksum = "'+"a"*64+'"\n'
    old=old.encode();new=new.encode()
    return old,new,{"package":{"archive":{"sha256":"a"*64}},"profileEvidence":{"stockCandidateLock":v.pin(old),"patchedCandidateLock":v.pin(new)}}

def graph_fixture():
    units=[]
    for i in range(245):
        units.append({"pkg_id":"p"+str(i)+" 1.0.0 ("+v.REGISTRY+")","target":{"name":"p"+str(i),"kind":["lib"],"crate_types":["lib"],"src_path":C+"/registry/src/"+v.REGISTRY_DIR+"/p"+str(i)+"-1.0.0/src/lib.rs"},"platform":"wasm32-wasip1","mode":"build","profile":{},"features":[],"dependencies":[]})
    roles=sorted(v.EXPECTED_ROLES,key=lambda a:(a[0],str(a[4]),a[5]))
    for name,kind,ctype,rel,platform,mode in roles:
        units.append({"pkg_id":v.LZ4_NAME+" "+v.LZ4_VERSION+" (path+file://"+D+")","target":{"name":name,"kind":list(kind),"crate_types":list(ctype),"src_path":D+"/"+rel},"platform":platform,"mode":mode,"profile":{"name":"release"},"features":[],"dependencies":[]})
    return {"version":1,"roots":[0],"units":units}

def raw(g):
    return json.dumps(g,sort_keys=True,separators=(",",":")).encode()

class PatchedTests(unittest.TestCase):
    def test_exact_lock_change(self):
        o,n,p=lock_fixture()
        self.assertEqual(v.check_lock_change(o,n,p),{"packages":440,"unchanged":439,"changed":1})
    def test_lock_pin_tamper(self):
        o,n,p=lock_fixture()
        with self.assertRaises(v.Hold):v.check_lock_change(o+b" ",n,p)
    def test_other_lock_change_even_if_repinned(self):
        o,n,p=lock_fixture(other_changed=True)
        with self.assertRaises(v.Hold):v.check_lock_change(o,n,p)
    def test_local_checksum_forbidden(self):
        o,n,p=lock_fixture(keep_checksum=True)
        with self.assertRaises(v.Hold):v.check_lock_change(o,n,p)
    def test_exact_three_in_memory(self):
        g=graph_fixture();before=raw(g);comparison,roles=v.comparison_graph(before,W,C,D)
        self.assertEqual(g["units"][:245],comparison["units"][:245])
        self.assertEqual(set(roles),v.EXPECTED_ROLES)
        self.assertEqual(raw(g),before)
        for actual,normalized in zip(g["units"][245:],comparison["units"][245:]):
            expected=copy.deepcopy(actual)
            expected["pkg_id"]=v.LZ4_NAME+" "+v.LZ4_VERSION+" ("+v.REGISTRY+")"
            expected["target"]["src_path"]=C+"/registry/src/"+v.REGISTRY_DIR+"/"+v.LZ4_NAME+"-"+v.LZ4_VERSION+"/"+actual["target"]["src_path"][len(D)+1:]
            self.assertEqual(expected,normalized)
    def test_wrong_root(self):
        g=graph_fixture()
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D+"/wrong")
    def test_derivative_uri_query(self):
        g=graph_fixture();g["units"][-1]["pkg_id"]=v.LZ4_NAME+" "+v.LZ4_VERSION+" (path+file://"+D+"?x=1)"
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D)
    def test_nonlocal_lz4(self):
        g=graph_fixture();g["units"][-1]["pkg_id"]=v.LZ4_NAME+" "+v.LZ4_VERSION+" ("+v.REGISTRY+")"
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D)
    def test_wrong_source_role(self):
        g=graph_fixture();g["units"][-1]["target"]["src_path"]=D+"/../other"
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D)
    def test_duplicate_role(self):
        g=graph_fixture();g["units"][-1]=copy.deepcopy(g["units"][-2])
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D)
    def test_wrong_platform_or_mode(self):
        g=graph_fixture();g["units"][-1]["mode"]="other"
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D)
    def test_invalid_count(self):
        g=graph_fixture();g["units"].pop()
        with self.assertRaises(v.Hold):v.comparison_graph(raw(g),W,C,D)
    def test_duplicate_json_key(self):
        with self.assertRaises(v.Hold):v.unique_json(b'{"units":[],"units":[]}')
    def test_stock_comparison_invocation(self):
        o,n,p=lock_fixture();g=graph_fixture();before=raw(g)
        class Stock:
            def canonical(self,x):return raw(x)
            def verify_graph(self,b,lock,w,c,manifest):
                self.graph=json.loads(b);self.lock=lock
                return {"status":"GO","units":248,"edges":582,"registry_packages":134,"git_packages":5,"local_packages":19,"unused_candidate_registry":141,"unit_graph_semantic_pin":[1,"b"*64]}
        s=Stock();r=v.verify(before,o,n,W,C,D,s,{},p)
        self.assertEqual(r["actual_registry_packages"],133);self.assertEqual(r["actual_derivative_packages"],1)
        self.assertEqual(s.lock,o);self.assertEqual(s.graph["units"][:245],g["units"][:245])
        self.assertEqual(raw(g),before)
    def test_stock_comparison_failure(self):
        o,n,p=lock_fixture()
        class Stock:
            def canonical(self,x):return raw(x)
            def verify_graph(self,*args):raise ValueError("semantic mismatch")
        with self.assertRaises(ValueError):v.verify(raw(graph_fixture()),o,n,W,C,D,Stock(),{},p)
    def test_fixed_siblings(self):
        stock=v.load_stock()
        self.assertEqual(v.pin(v.pinned_sibling("target-preflight.json",v.STOCK_MANIFEST)),v.STOCK_MANIFEST)
        self.assertEqual(v.pin(v.pinned_sibling("lz4-wasip1-profile.json",v.PROFILE_MANIFEST)),v.PROFILE_MANIFEST)
        self.assertEqual(stock.TARGET,"wasm32-wasip1")

if __name__=="__main__":
    unittest.main()
