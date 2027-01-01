#!/usr/bin/env python3
"""Selected preactor raw material reader with exact bounded SQLite keysets.

Only a genuine same-run sealed raw role descriptor after current complete
roster/stat rejoin. Fixed known source/material keys, never graph artifact
paths; no new bytes except bounded reads of requested exact patch preimages.
The complete symlink index is independently reconciled to current role count.
"""
import contextlib,hashlib,os,stat,time
from pathlib import Path
import aquery_inspector as A
from aquery_logical_point_lookup import SealedDB,decode_row,canonical,tick,need
from target_raw_material_ledger import GET_SQL,CHILD_SQL,LINK_SQL,CHILD_COUNT_SQL,DIR_ENTRIES,DIR_NAME_BYTES
from selected_role_current_rejoin import rejoin_role,rel,stat9,sig
M=1024*1024;FILE_CAP=4*M;SYMLINK_ROWS_CAP=20000;SYMLINK_NAME_BYTES_CAP=4*M;MAX_DEPTH=64
PLANS={GET_SQL:"SEARCH entries USING PRIMARY KEY (path=?)",
       CHILD_SQL:"SEARCH entries USING INDEX entries_children (parent=? AND name>?)",
       LINK_SQL:"SEARCH entries USING PRIMARY KEY (path>?)",
       CHILD_COUNT_SQL:"SEARCH entries USING COVERING INDEX entries_children (parent=?)"}
def verify_sql(c,sql,args):
    need(sql in PLANS,"raw-role-index")
    cur=c.execute("EXPLAIN QUERY PLAN "+sql,args)
    try:
        q=cur.fetchmany(2);need(len(q)==1 and len(q[0])==4 and q[0][3]==PLANS[sql],"raw-role-index")
    finally:cur.close()
def row_pin(x):return [len(x),hashlib.sha256(x).hexdigest()]
def shape(q,p):
    if q is None:return None
    need(type(q)is tuple and len(q)==10 and q[0]==p and type(q[1])is str and type(q[2])is str,"raw-role-row")
    fields=rel(p,True)
    need(q[1]=="/".join(fields[:-1]) and q[2]==(fields[-1] if fields else ""),"raw-role-row")
    r=decode_row((q[0],*q[3:]),p)
    return {"path":p,"kind":r["kind"],"explicit":bool(r["explicit"]),"pin":r["pin"],"rawLink":r["raw"],
            "relativeTarget":r["target"],"physicalIdentity":r["physical"]}
class RawRoleReader:
    def __init__(self,owned,role,row,guard,d):
        self.owned=owned;self.role=role;self.row=row;self.guard=guard;self.d=d;self.db=None
        self.root=Path(row["actualRoleRoot"]);self.rootst=stat9(row["actualRoleRootStat9"])
        need(row["actualRoleLedgerKind"]=="raw" and row.get("actualCompleteCurrentRoleVerified") is True,
             "raw-role-authority")
        self.before=rejoin_role(owned,role,row,guard,d)
        need(self.before["actualCompleteCurrentRoleVerified"] is True and self.before["actualCurrentRosterRows"]==row["actualRoleTreeRows"],
             "raw-role-authority")
        self.db=SealedDB(row,d,guard,True)
        try:
            for q,args in ((GET_SQL,("",)),(CHILD_SQL,("","")),(LINK_SQL,("",)),(CHILD_COUNT_SQL,("",))):
                verify_sql(self.db.c,q,args)
        except BaseException:self.db.close();self.db=None;raise
    def entry(self,p):
        rel(p,True);tick(self.d)
        return shape(self.db.c.execute(GET_SQL,(p,)).fetchone(),p)
    def children(self,p):
        rel(p,True);r=self.entry(p);need(r is not None and r["kind"]=="dir","raw-role-child")
        exp=self.db.c.execute(CHILD_COUNT_SQL,(p,)).fetchone()[0]
        need(type(exp)is int and 0<=exp<=DIR_ENTRIES,"raw-role-child")
        names=[];last="";size=0
        while True:
            tick(self.d);q=self.db.c.execute(CHILD_SQL,(p,last)).fetchone()
            if q is None:break
            name=q[2];need(type(name)is str and len(rel(name))==1 and name.encode("utf8")>last.encode("utf8") and
                          q[1]==p and q[0]==((p+"/") if p else "")+name,"raw-role-child")
            r=shape(q,q[0]);need(r is not None,"raw-role-child")
            last=name;size+=len(name.encode("utf8"));names.append(name)
            need(len(names)<=exp and size<=DIR_NAME_BYTES,"raw-role-child")
            if len(names)%128==0:self.guard()
        need(len(names)==exp,"raw-role-child");self.guard();return names
    def symlinks(self):
        # The exact prior LINK_SQL yields both hard and sym, monotone PK.
        # Filter only genuine sym rows and independently compare complete count.
        expected=self.before["actualCurrentSymlinkRows"]
        need(type(expected)is int and 0<=expected<=SYMLINK_ROWS_CAP,"raw-role-link-index")
        last="";all_links=0;size=0;out=[]
        while True:
            tick(self.d);q=self.db.c.execute(LINK_SQL,(last,)).fetchone()
            if q is None:break
            p=q[0];need(type(p)is str and p.encode("utf8")>last.encode("utf8"),"raw-role-link-index")
            last=p;r=shape(q,p);all_links+=1
            need(r is not None and r["kind"] in ("sym","hard") and all_links<=self.row["actualRoleTreeRows"],"raw-role-link-index")
            if r["kind"]=="sym":
                size+=len(p.encode("utf8"));out.append(p)
                need(len(out)<=expected and size<=SYMLINK_NAME_BYTES_CAP,"raw-role-link-index")
            if all_links%128==0:self.guard()
        need(len(out)==expected,"raw-role-link-index");self.guard();tick(self.d);return out
    @contextlib.contextmanager
    def held(self,p,read=False):
        fields=rel(p,True);need(len(fields)<=MAX_DEPTH,"raw-role-path")
        tick(self.d)
        with contextlib.ExitStack() as stack:
            rootfd=os.open(self.root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC);stack.callback(os.close,rootfd)
            need(sig(os.fstat(rootfd))==sig(self.root.lstat())==self.rootst and self.root.resolve(strict=True)==self.root,"raw-role-root")
            prior=rootfd;retained=[];path=""
            for i,name in enumerate(fields):
                path=(path+"/"+name).lstrip("/");row=self.entry(path);need(row is not None,"raw-role-path")
                st=stat9(row["physicalIdentity"]["stat9"]);k=row["kind"];leaf=i==len(fields)-1
                if not leaf:
                    need(k=="dir" and stat.S_ISDIR(st[2]) and not st[2]&0o222,"raw-role-path")
                    flags=os.O_RDONLY|os.O_DIRECTORY
                elif read:
                    need(k in ("file","hard") and stat.S_ISREG(st[2]) and not st[2]&0o222,"raw-role-read")
                    flags=os.O_RDONLY
                else:flags=os.O_PATH
                ca=os.stat(name,dir_fd=prior,follow_symlinks=False);need(sig(ca)==st,"raw-role-path")
                fd=os.open(name,flags|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=prior);stack.callback(os.close,fd)
                need(sig(os.fstat(fd))==st,"raw-role-path")
                retained.append((prior,name,fd,st));prior=fd;tick(self.d)
            value=self.entry(p);need(value is not None,"raw-role-path")
            if value["kind"]=="sym":
                need(not read and os.readlink("",dir_fd=prior)==value["rawLink"],"raw-role-link")
            yield prior,value
            for parent,name,fd,st in reversed(retained):
                tick(self.d);need(sig(os.fstat(fd))==st==sig(os.stat(name,dir_fd=parent,follow_symlinks=False)),"raw-role-path")
            need(sig(os.fstat(rootfd))==sig(self.root.lstat())==self.rootst and self.root.resolve(strict=True)==self.root,"raw-role-root")
            self.guard();tick(self.d)
    def endpoint(self,p):
        with self.held(p) as (_,r):
            s=r["physicalIdentity"]
            if r["kind"]=="sym":
                q=s["actualResolvedRelative"];st=s["actualResolvedStat9"]
            else:q=p;st=s["stat9"]
            rel(q,True);st=stat9(st)
            with self.held(q) as (_,v):
                need(v["kind"] in ("dir","file","hard") and v["physicalIdentity"]["stat9"]==st and not st[2]&0o222,
                     "raw-role-endpoint")
                return {"physicalRole":self.role,"physicalRelative":q,"physicalKind":v["kind"],"actualResolvedStat9":st}
    def endpoint_rejoin(self,e):
        need(type(e)is dict and set(e)=={"physicalRole","physicalRelative","physicalKind","actualResolvedStat9"} and
             e["physicalRole"]==self.role,"raw-role-endpoint")
        q=e["physicalRelative"]
        with self.held(q) as (_,r):
            need(r["kind"] in ("dir","file","hard") and r["kind"]==e["physicalKind"] and
                 r["physicalIdentity"]["stat9"]==stat9(e["actualResolvedStat9"]),"raw-role-endpoint")
        return True
    def read(self,p,expected):
        need(type(expected)is dict and expected==self.entry(p) and expected["kind"] in ("file","hard") and
             0<=expected["pin"][0]<=FILE_CAP,"raw-role-read")
        with self.held(p,True) as (fd,row):
            need(row==expected,"raw-role-read")
            b=os.pread(fd,expected["pin"][0]+1,0);need(row_pin(b)==expected["pin"],"raw-role-read")
        return b
    def abort(self):
        if self.db is not None:self.db.close();self.db=None
    def __enter__(self):return self
    def __exit__(self,*exc):self.abort()
    def finish(self):
        # No selected caller may consume an unclosed/failed current role proof.
        need(self.db is not None,"raw-role-authority")
        try:self.db.check(self.d)
        finally:self.db.close();self.db=None
        after=rejoin_role(self.owned,self.role,self.row,self.guard,self.d)
        need(after==self.before,"raw-role-authority")
        return {"actualCompleteCurrentRoleVerified":True,"actualRoleCurrentBefore":self.before,"actualRoleCurrentAfter":after,
                "actualNoGraphPathOrNewProvider":True}
