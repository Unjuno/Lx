"""Distinct source-only stock-bootstrap forest ownership controller.

No launch. Requires exact externally verified whole-job cgroup, inherited
network/seccomp/no-namespace policy, one root launch by a single-thread
subreaper, and source-selected executable identities. This replaces only
same-session ownership in the stock host configure profile. The no-command
aquery profile retains the original same-session rule.
"""
import ctypes
import os
from pathlib import Path
from stock_bootstrap_boundaries import BootstrapInventory, Hold as BootstrapHold
import resource
import select
import signal
import time

MAX_PIDFDS=64
MAX_IDENTITIES=4096
MAX_CLEANUP_PASSES=128
GAP_NS=100_000_000
class ForestHold(Exception): pass
def need(cond,code):
    if not cond:raise ForestHold(code)
def deadline(d):
    need(time.monotonic_ns()<=d,"forest-deadline")
def parse_children(raw):
    parts=raw.split()
    need(len(parts)<=MAX_PIDFDS and all(x.isdigit() for x in parts),"forest-child-list")
    xs=[int(x) for x in parts]
    need(all(x>0 for x in xs) and len(xs)==len(set(xs)),"forest-child-list")
    return set(xs)
def children(monitor):
    need(os.getpid()==monitor and len(os.listdir("/proc/self/task"))==1,"forest-monitor-identity")
    p=Path("/proc/self/task")/str(monitor)/"children"
    with p.open("r",encoding="ascii") as f:
        s=f.read(4097)
    need(len(s)<=4096,"forest-child-list")
    return parse_children(s)
def subreaper_value():
    x=ctypes.c_int(-1)
    libc=ctypes.CDLL(None,use_errno=True)
    need(libc.prctl(37,ctypes.byref(x),0,0,0)==0 and x.value in (0,1),
         "forest-subreaper-read")
    return x.value
def set_subreaper(value):
    need(value in (0,1),"forest-subreaper-value")
    libc=ctypes.CDLL(None,use_errno=True)
    need(libc.prctl(36,value,0,0,0)==0 and subreaper_value()==value,
         "forest-subreaper-set")
def begin_monitor():
    monitor=os.getpid()
    need(not children(monitor),"forest-baseline-monitor-children")
    need(hasattr(os,"pidfd_open") and hasattr(os,"P_PIDFD") and
         hasattr(signal,"pidfd_send_signal"),"forest-pidfd-api")
    old=subreaper_value()
    set_subreaper(1)
    need(not children(monitor),"forest-baseline-monitor-children")
    return monitor,old
def end_monitor(monitor,old,known_release):
    # Do not remove the subreaper role while a release is unknown.
    need(known_release and not children(monitor),"forest-unknown-release")
    set_subreaper(old)
def qualify_rows(baseline,rows,listed,monitor,root,anchor,allow_root_z=False,
                 root_waited=False,subreaper=True,root_absent_z=False):
    """Pure ownership of new cgroup processes by exact present ancestry.

    row is (start ticks, PPID, PGRP, SID, state) from /proc/PID/stat.
    A direct new nonroot monitor child is a kernel-orphan adoption only if
    the actual monitor is a verified single-launch subreaper, initially
    childless. This model cannot establish those runtime premises itself.
    """
    need(subreaper and monitor in baseline and root not in baseline,"forest-premise")
    need(set(rows)==set(listed) and set(baseline)<=set(listed) and
         all(rows[p][0]==start for p,start in baseline.items()),"forest-baseline")
    new=set(listed)-set(baseline)
    if not root_waited:
        if root not in new:
            need(allow_root_z and root_absent_z,"forest-root-identity")
        else:
            need(rows[root][:4]==anchor and rows[root][1]==monitor,"forest-root-identity")
            if rows[root][4]=="Z":need(allow_root_z,"forest-root-z")
    else:
        need(root not in listed,"forest-root-reaped")
    owned=set()
    adopted=set()
    for p in new:
        start,ppid,grp,sid,state=rows[p]
        need(start>=anchor[0] and grp>0 and sid>0,"forest-start-or-session")
        chain=set()
        q=p
        while q!=root:
            need(q not in chain and q in new,"forest-lineage-cycle-or-gap")
            chain.add(q)
            child=rows[q]
            parent=child[1]
            if parent==monitor:
                # Kernel adoption premise, not cgroup-new inference alone.
                adopted.add(q)
                break
            need(parent in new,"forest-unrelated-parent")
            need(rows[parent][0]<=child[0],"forest-parent-start")
            q=parent
        if q==root:
            need(not root_waited and root in rows and rows[root][:4]==anchor,"forest-root-identity")
        owned.add((p,start))
    return owned,adopted
def pidfd_info(fd):
    with open("/proc/self/fdinfo/%d"%fd,"r",encoding="ascii") as f:b=f.read(4097)
    need(len(b)<=4096,"forest-pidfd-info")
    rows=[x.split() for x in b.splitlines() if x.startswith("Pid:")]
    need(len(rows)==1 and len(rows[0])==2 and
         (rows[0][1]=="-1" or rows[0][1].isdigit()),"forest-pidfd-info")
    return int(rows[0][1])
def stat9(path):
    s=os.stat(path,follow_symlinks=True)
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,
            s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def sample_exe(p,allowed,proc,anchor,cgroup_path,affinity):
    before=proc(p)
    need(before[:2]==anchor[:2] and before[4]!="Z","forest-exe-identity")
    with open("/proc/%d/cgroup"%p,"r",encoding="ascii") as f:b=f.read(4097)
    need(len(b)<=4096 and b==cgroup_path,"forest-cgroup-membership")
    link="/proc/%d/exe"%p
    exe=os.readlink(link)
    need(exe in allowed and Path(exe).resolve(strict=True)==Path(exe),"forest-exe-unapproved")
    need(stat9(link)==allowed[exe]==stat9(exe),"forest-exe-stat")
    need(os.sched_getaffinity(p)=={affinity},"forest-affinity")
    with open("/proc/%d/status"%p,"r",encoding="ascii") as f:b=f.read(65537)
    need(len(b)<=65536,"forest-policy-status")
    d={}
    for line in b.splitlines():
        if line.startswith(("CapEff:","CapPrm:","NoNewPrivs:","Seccomp:")):
            k,v=line.split(":",1)
            need(k not in d,"forest-policy-status")
            d[k]=v.strip()
    need(d.get("CapEff")==d.get("CapPrm")=="0000000000000000" and
         d.get("NoNewPrivs")=="1" and d.get("Seccomp")=="2","forest-policy-status")
    after=proc(p)
    need(before[:4]==after[:4] and after[4]!="Z" and os.readlink(link)==exe and
         stat9(link)==allowed[exe],"forest-exe-rejoin")
    return exe

class Owner:
    def __init__(self,monitor,root,anchor,rootfd,baseline,ids,proc,cpu,allowed,cgroup_path,thread_baseline,bootstrap_inventory):
        need(monitor==os.getpid() and subreaper_value()==1 and
             pidfd_info(rootfd)==root and proc(root)[:4]==anchor and
             anchor[1]==monitor and root not in baseline and
             type(allowed) is dict and len(allowed)==1 and type(bootstrap_inventory) is BootstrapInventory and
             set(allowed)=={bootstrap_inventory.plan["argv"][0]} and
             thread_baseline.initial_exact and thread_baseline.monitor==monitor and
             thread_baseline.b==baseline,"forest-owner-preflight")
        need(type(cgroup_path) is str and cgroup_path.startswith("0::/") and
             cgroup_path.count("\n")==1,"forest-cgroup-membership")
        with open("/proc/self/cgroup","r",encoding="ascii") as f:
            need(f.read(4097)==cgroup_path,"forest-cgroup-membership")
        for exe,pin in allowed.items():
            need(Path(exe).is_absolute() and Path(exe).resolve(strict=True)==Path(exe) and
                 stat9(exe)==pin,"forest-exe-preflight")
        self.monitor=monitor;self.root=root;self.anchor=anchor;self.rootfd=rootfd
        self.b=baseline;self.ids=ids;self.proc=proc;self.cpu=cpu
        self.allowed=dict(allowed);self.cgroup_path=cgroup_path;self.thread_baseline=thread_baseline
        self.bootstrap_inventory=bootstrap_inventory
        self.complete_java_keys=set()
        self.fds={};self.seen=set();self.live_seen=set();self.exe_roles=set()
        self.adopted_seen=set();self.reaped=set();self.incomplete=0
        self.waited=False;self.closed=False;self.unknown=False
    def _root_z_absent(self):
        # cgroup.procs may omit a zombie. Permit its absence only with the
        # original direct owned root PIDFD ready and exact anchored Z.
        p=select.poll();p.register(self.rootfd,select.POLLIN)
        r=p.poll(0)
        need(r==[(self.rootfd,select.POLLIN)] and pidfd_info(self.rootfd)==self.root,
             "forest-root-z-pidfd")
        state=self.proc(self.root)
        need(state[:4]==self.anchor and state[4]=="Z","forest-root-z-anchor")
        return True
    def _known_terminal_fd(self,key,fd):
        p,start=key
        try: r=self.proc(p)
        except (FileNotFoundError,ProcessLookupError):r=None
        if r is not None and r[0]==start and r[4]=="Z":
            q=select.poll();q.register(fd,select.POLLIN)
            need(pidfd_info(fd)==p and q.poll(0)==[(fd,select.POLLIN)],
                 "forest-descendant-z-pidfd")
            return True
        try:signal.pidfd_send_signal(fd,0)
        except ProcessLookupError:return True
        return False
    def _reap_unlisted_adopted(self,d):
        # Linux cgroup.procs may omit zombie children. The kernel's direct
        # child relation to our single-launch verified subreaper plus exact
        # source-root age and cgroup path are necessary. Never use waitpid(-1).
        need(subreaper_value()==1,"forest-subreaper-read")
        for p in sorted(children(self.monitor)):
            deadline(d)
            if p==self.root and not self.waited:continue
            need(p not in self.b and p!=self.root,"forest-adopted-identity")
            r=self.proc(p)
            need(r[1]==self.monitor and r[0]>=self.anchor[0],"forest-adopted-identity")
            with open("/proc/%d/cgroup"%p,"r",encoding="ascii") as f:
                need(f.read(4097)==self.cgroup_path,"forest-cgroup-membership")
            key=(p,r[0])
            if r[4]!="Z":
                # Active adopted children still require the normal complete
                # forest snapshot and exact executable proof before signal.
                need(p in self.ids(),"forest-owned-task-outside-cgroup")
                continue
            fd=self._bind(key,r)
            need(pidfd_info(fd)==p and self.proc(p)[:4]==r[:4],"forest-adopted-pidfd")
            po=select.poll();po.register(fd,select.POLLIN)
            need(po.poll(0)==[(fd,select.POLLIN)],"forest-adopted-z-ready")
            got=os.waitid(os.P_PIDFD,fd,os.WEXITED|os.WNOHANG)
            need(got is not None and got.si_pid==p,"forest-adopted-reap")
            self.seen.add(key);self.adopted_seen.add(key);self.reaped.add(key)
            need(len(self.seen)<=MAX_IDENTITIES,"forest-identity-cap")
            os.close(fd);del self.fds[key]
    def _known_exec_transition(self,p,row):
        # First observation was already an approved exact executable; an
        # actual exec replacement may keep the same PID/start. Re-enumerate
        # once only if the current tuple and executable are independently
        # approved. Unknown live executable may never earn credit.
        try:
            r=self.proc(p)
            if r[:4]!=row[:4] or r[4]=="Z":return True
            exe=os.readlink("/proc/%d/exe"%p)
            return (exe in self.allowed and stat9("/proc/%d/exe"%p)==
                    self.allowed[exe]==stat9(exe))
        except (FileNotFoundError,ProcessLookupError):return True
    def _drain_after_root_echild(self,d):
        # /proc children can miss concurrent exits; cgroup.procs omits
        # zombies. With the dedicated childless single-launch subreaper and
        # root already directly reaped, observe P_ALL without reaping, then
        # bind exact adopted PPID/start/cgroup and reap only its PIDFD.
        need(self.waited and subreaper_value()==1,"forest-root-wait-required")
        for _ in range(MAX_PIDFDS):
            deadline(d)
            try:
                observed=os.waitid(os.P_ALL,0,os.WEXITED|os.WNOHANG|os.WNOWAIT)
            except ChildProcessError:
                return True
            if observed is None:
                return False
            p=observed.si_pid
            need(p>0 and p!=self.root and p not in self.b,"forest-adopted-identity")
            r=self.proc(p)
            need(r[1]==self.monitor and r[0]>=self.anchor[0] and r[4]=="Z",
                 "forest-adopted-identity")
            with open("/proc/%d/cgroup"%p,"r",encoding="ascii") as f:
                need(f.read(4097)==self.cgroup_path,"forest-cgroup-membership")
            key=(p,r[0]);fd=self._bind(key,r)
            po=select.poll();po.register(fd,select.POLLIN)
            need(pidfd_info(fd)==p and self.proc(p)[:4]==r[:4] and
                 po.poll(0)==[(fd,select.POLLIN)],"forest-adopted-z-ready")
            got=os.waitid(os.P_PIDFD,fd,os.WEXITED|os.WNOHANG)
            need(got is not None and got.si_pid==p and
                 got.si_code==observed.si_code and got.si_status==observed.si_status,
                 "forest-adopted-reap")
            self.seen.add(key);self.adopted_seen.add(key);self.reaped.add(key)
            need(len(self.seen)<=MAX_IDENTITIES,"forest-identity-cap")
            os.close(fd);del self.fds[key]
        raise ForestHold("forest-adopted-reap-cap")
    def _release_dead_fds(self,listed,rows):
        for key,fd in list(self.fds.items()):
            p,start=key
            if p in listed and rows.get(p,(None,))[0]==start:continue
            # An old PIDFD may denote a reaped task even if numeric PID has
            # been reused. Never signal by numeric PID. If it is still live
            # but absent from the cgroup, ownership/release is unknown.
            need(self._known_terminal_fd(key,fd),"forest-owned-task-outside-cgroup")
            os.close(fd);del self.fds[key]
    def _bind(self,key,row):
        p,start=key
        if p==self.root:
            need(start==self.anchor[0] and pidfd_info(self.rootfd)==p,
                 "forest-root-pidfd")
            return self.rootfd
        if key in self.fds:
            fd=self.fds[key]
            need(pidfd_info(fd)==p and self.proc(p)[0]==start,"forest-descendant-pidfd")
            return fd
        need(len(self.fds)<MAX_PIDFDS,"forest-pidfd-cap")
        fd=os.pidfd_open(p,0)
        try:
            need(pidfd_info(fd)==p and self.proc(p)[:4]==row[:4],"forest-descendant-pidfd")
            self.fds[key]=fd
            return fd
        except BaseException:
            os.close(fd);raise
    def snapshot(self,d,allow_root_z=False):
        """One bounded re-enumeration; no live unknown or incomplete credit."""
        self.complete_java_keys=set()
        for attempt in range(2):
            deadline(d)
            first=self.ids();rows={}
            for p in first:
                deadline(d)
                try: rows[p]=self.proc(p)
                except (FileNotFoundError,ProcessLookupError):pass
            last=self.ids()
            if first!=last or last!=set(rows):
                self.incomplete+=1
                if attempt==0:continue
                # Unknown live member never receives credit; H.
                raise ForestHold("forest-incomplete-cgroup")
            try:
                root_z_absent=(not self.waited and self.root not in last and allow_root_z and
                               self._root_z_absent())
                owned,adopted=qualify_rows(self.b,rows,last,self.monitor,self.root,self.anchor,
                         allow_root_z,self.waited,subreaper_value()==1,root_z_absent)
            except ForestHold:
                if attempt==0:
                    self.incomplete+=1;continue
                raise
            self._reap_unlisted_adopted(d)
            if self.ids()!=last:
                self.incomplete+=1
                if attempt==0:continue
                raise ForestHold("forest-incomplete-cgroup")
            self._release_dead_fds(last,rows)
            transient=False;live=set();roles=set();first_java=set();second_java=set()
            for key in sorted(owned):
                deadline(d)
                p,start=key;row=rows[p]
                try:
                    self._bind(key,row)
                    self.seen.add(key)
                    if p in adopted:self.adopted_seen.add(key)
                    if row[4]!="Z":
                        # Only this bootstrap can first observe the stock
                        # newly installed embedded JVM. All other paths H.
                        exe=os.readlink("/proc/%d/exe"%p)
                        if exe not in self.allowed:
                            need(exe==self.bootstrap_inventory.plan["actualBootstrapJavaPath"] and
                                 len(self.allowed)==1,"forest-exe-unapproved")
                            try:
                                self.allowed[exe]=self.bootstrap_inventory.bind_java(exe,d)
                            except BaseException:
                                self.unknown=True
                                raise ForestHold("forest-exe-unapproved") from None
                        role=sample_exe(p,self.allowed,self.proc,row,self.cgroup_path,self.cpu)
                        live.add(key);roles.add(role)
                        if role==self.bootstrap_inventory.plan["actualBootstrapJavaPath"]:first_java.add(key)
                except (FileNotFoundError,ProcessLookupError):
                    transient=True;break
                except ForestHold as e:
                    if e.args[0] not in ("forest-exe-identity","forest-exe-rejoin",
                                         "forest-descendant-pidfd"):
                        raise
                    # Only an actual vanished/changed tuple can justify one
                    # re-enumeration; never accept an unapproved live exe.
                    if e.args[0]=="forest-exe-rejoin":
                        changed=self._known_exec_transition(p,row)
                    else:
                        try:
                            now=self.proc(p)
                            changed=now[:4]!=row[:4] or now[4]=="Z"
                        except (FileNotFoundError,ProcessLookupError):changed=True
                    if not changed:raise
                    transient=True;break
            need(len(self.seen)<=MAX_IDENTITIES,"forest-identity-cap")
            final=self.ids()
            deadline(d)
            if transient or final!=last:
                self.incomplete+=1
                if attempt==0:continue
                raise ForestHold("forest-incomplete-cgroup")
            # Rejoin every process identity, ancestry and executable for live
            # sample so a PID/exec race never creates a valid observation.
            for p,row in rows.items():
                deadline(d)
                try: now=self.proc(p)
                except (FileNotFoundError,ProcessLookupError):transient=True;break
                if now[:4]!=row[:4] or (p not in self.b and now[4]=="Z" and row[4]!="Z"):
                    transient=True;break
            if transient or self.ids()!=last:
                self.incomplete+=1
                if attempt==0:continue
                raise ForestHold("forest-incomplete-cgroup")
            for key in live:
                p,_=key
                try:
                    role=sample_exe(p,self.allowed,self.proc,rows[p],self.cgroup_path,self.cpu)
                    roles.add(role)
                    if role==self.bootstrap_inventory.plan["actualBootstrapJavaPath"]:second_java.add(key)
                except (FileNotFoundError,ProcessLookupError):transient=True;break
                except ForestHold as e:
                    if e.args[0]!="forest-exe-rejoin" or not self._known_exec_transition(p,rows[p]):raise
                    transient=True;break
            if transient:
                self.incomplete+=1
                if attempt==0:continue
                raise ForestHold("forest-incomplete-cgroup")
            need(self.ids()==last,"forest-incomplete-cgroup")
            deadline(d)
            self.live_seen.update(live);self.exe_roles.update(roles)
            self.complete_java_keys=first_java&second_java
            return True,owned,rows
        raise ForestHold("forest-incomplete-cgroup")
    def rejoin_complete_java(self,rows,d):
        # No provisional hash or earlier partial snapshot receives credit.
        # Called after outer output/resource observation, before outer final
        # root/deadline check and accepted sample increment.
        keys=set(self.complete_java_keys);held=[]
        for p,start in sorted(keys):
            deadline(d);need(p in rows and rows[p][0]==start,"forest-exe-rejoin")
            fd=self.rootfd if p==self.root else self.fds.get((p,start))
            need(type(fd) is int and pidfd_info(fd)==p,"forest-descendant-pidfd")
            need(sample_exe(p,self.allowed,self.proc,rows[p],self.cgroup_path,self.cpu)==
                 self.bootstrap_inventory.plan["actualBootstrapJavaPath"],"forest-exe-rejoin")
            need(pidfd_info(fd)==p,"forest-descendant-pidfd")
            held.append((p,start,fd))
        if keys:need(self.ids()==set(rows),"forest-incomplete-cgroup")
        for p,start,fd in held:
            deadline(d)
            need(fd==(self.rootfd if p==self.root else self.fds.get((p,start))) and
                 pidfd_info(fd)==p,"forest-descendant-pidfd")
        deadline(d)
        return bool(keys)
    def _signal_known(self,key,fd):
        p,start=key
        # PIDFD, not PID, is the signal target. Direct fdinfo/proc identity
        # confirmed for present live task. No arbitrary cgroup/group kill.
        info=pidfd_info(fd)
        if info==-1:return
        need(info==p,"forest-signal-pidfd")
        try:r=self.proc(p)
        except (FileNotFoundError,ProcessLookupError):
            return
        need(r[0]==start,"forest-signal-identity")
        if r[4]=="Z":return
        need(p in self.ids(),"forest-signal-identity")
        try:signal.pidfd_send_signal(fd,signal.SIGKILL)
        except ProcessLookupError:pass
    def _reap_adopted(self,rows):
        for p,row in rows.items():
            if p in self.b or p==self.root or row[1]!=self.monitor or row[4]!="Z":continue
            key=(p,row[0]);fd=self.fds.get(key)
            need(fd is not None and pidfd_info(fd)==p and self.proc(p)[:4]==row[:4],
                 "forest-adopted-pidfd")
            r=os.waitid(os.P_PIDFD,fd,os.WEXITED|os.WNOHANG)
            need(r is not None and r.si_pid==p,"forest-adopted-reap")
            self.reaped.add(key)
    def finish(self,d):
        # A failed final owned/process/thread observation cannot be
        # replaced by a subsequent apparently clean cleanup observation.
        try:
            need(self.waited,"forest-root-wait-required")
            # Current cgroup baseline plus direct monitor children empty twice,
            # no arbitrary waitpid(-1) or unverified adopted-child signal.
            for _ in range(2):
                deadline(d)
                self._reap_unlisted_adopted(d)
                no_children=self._drain_after_root_echild(d)
                complete,owned,rows=self.snapshot(d,allow_root_z=True)
                need(complete and not owned and not children(self.monitor) and no_children,
                     "forest-release-not-empty")
                need(self.thread_baseline.rejoin(d),"forest-thread-baseline")
                need(not children(self.monitor) and self.ids()==set(self.b) and
                     self._drain_after_root_echild(d),"forest-release-not-empty")
            return True
        except BaseException:
            self.unknown=True
            raise
    def cleanup(self,p,d):
        # Root may already be waited. Signal only identities from anchored
        # snapshots. Retained descriptors remain valid across PID reuse.
        for _ in range(MAX_CLEANUP_PASSES):
            deadline(d)
            if not self.waited:self._signal_known((self.root,self.anchor[0]),self.rootfd)
            for key,fd in list(self.fds.items()):
                self._signal_known(key,fd)
            if not self.waited:
                po=select.poll();po.register(self.rootfd,select.POLLIN)
                e=po.poll(0)
                if e:
                    need(e==[(self.rootfd,select.POLLIN)],"forest-root-pidfd-event")
                    need(self.proc(self.root)[:4]==self.anchor and self.proc(self.root)[4]=="Z","forest-root-z-anchor")
                    p.wait(timeout=max(0,(d-time.monotonic_ns())/1e9));self.waited=True
            self._reap_unlisted_adopted(d)
            try:
                complete,owned,rows=self.snapshot(d,allow_root_z=True)
            except ForestHold:
                self.unknown=True
                # Previously verified identities were signalled; do not
                # infer new unknown ownership or perform a group kill.
                raise
            for key in owned:
                if key[0]!=self.root:self._signal_known(key,self.fds[key])
            if not self.waited:
                po=select.poll();po.register(self.rootfd,select.POLLIN)
                r=po.poll(0)
                if r:
                    need(r==[(self.rootfd,select.POLLIN)],"forest-root-pidfd-event")
                    p.wait(timeout=max(0,(d-time.monotonic_ns())/1e9));self.waited=True
            self._reap_adopted(rows)
            if self.waited and self.ids()==set(self.b) and not children(self.monitor) and self._drain_after_root_echild(d):
                return self.finish(d)
            time.sleep(min(0.002,max(0,(d-time.monotonic_ns())/1e9)))
        self.unknown=True
        raise ForestHold("forest-cleanup-cap")
    def close(self):
        need(not self.closed,"forest-close-repeated")
        self.closed=True;err=False
        for fd in self.fds.values():
            try:os.close(fd)
            except OSError:err=True
        self.fds.clear()
        need(not err,"forest-fd-close")
