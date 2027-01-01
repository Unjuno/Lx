"""Narrow source-only exact baseline thread-roster supplement.

No complete transient-thread census claim. Requires the actual selected
whole-job cgroup v2 ordinary domain and previous process baseline. Captures
two stable bounded prelaunch snapshots; after direct root/adopted ECHILD,
requires two exact final matches through the forest owner.
"""
import os
from pathlib import Path
import re
import time
CG=Path("/sys/fs/cgroup")
CAP_THREADS=64
BYTE_CAP=4096
class ThreadHold(Exception):pass
def need(c,code):
    if not c:raise ThreadHold(code)
def tick(d):
    need(type(d) is int and time.monotonic_ns()<=d,"thread-baseline-deadline")
def read_small(p,cap):
    with open(p,"rb") as f:b=f.read(cap+1)
    need(len(b)<=cap,"thread-baseline-read-cap")
    return b.decode("ascii","strict")
def parse_tids(text):
    rows=text.splitlines()
    need(1<=len(rows)<=CAP_THREADS and all(re.fullmatch(r"[1-9][0-9]{0,19}",r) for r in rows),
         "thread-baseline-list")
    xs=[int(x) for x in rows]
    need(len(xs)==len(set(xs)),"thread-baseline-list")
    return set(xs)
def parse_tgid(text):
    rows=[x.split() for x in text.splitlines() if x.startswith("Tgid:")]
    need(len(rows)==1 and len(rows[0])==2 and
         re.fullmatch(r"[1-9][0-9]{0,19}",rows[0][1]),"thread-baseline-tgid")
    return int(rows[0][1])
def domain():
    need(read_small(CG/"cgroup.type",64).strip()=="domain","thread-baseline-cgroup-domain")
def tids():
    return parse_tids(read_small(CG/"cgroup.threads",BYTE_CAP))
def tgid(t):
    return parse_tgid(read_small("/proc/%d/status"%t,65536))
def one_thread(t,proc,d):
    tick(d);before=proc(t)
    group=tgid(t)
    after=proc(t)
    need(before[0]==after[0] and group==tgid(t),"thread-baseline-identity")
    tick(d)
    return (before[0],group)
def pure_rows(process_baseline,threads,thread_rows,monitor):
    need(type(process_baseline) is dict and monitor in process_baseline and
         set(thread_rows)==set(threads) and set(process_baseline)<=set(threads),
         "thread-baseline-shape")
    by_group={}
    for tid,(start,group) in thread_rows.items():
        need(type(tid) is int and tid>0 and type(start) is int and start>0 and
             type(group) is int and group in process_baseline and
             start>=process_baseline[group],"thread-baseline-group")
        by_group.setdefault(group,set()).add(tid)
        if tid==group:
            need(start==process_baseline[group],"thread-baseline-leader")
    need(all(thread_rows[p]==(start,p) for p,start in process_baseline.items()),
         "thread-baseline-leader")
    need(set(by_group)==set(process_baseline) and by_group[monitor]=={monitor},
         "thread-baseline-monitor")
    return dict(thread_rows)
def one_snapshot(process_baseline,ids,proc,monitor,d):
    # Normalize any incomplete observation at the exact boundary. Do not
    # publish raw paths/exception text. The outer owner retains sticky H.
    try:
        # No retry/poll beyond explicitly paired whole snapshots.
        tick(d);domain()
        first=ids();need(first==set(process_baseline),"thread-baseline-process")
        need(all(proc(p)[0]==process_baseline[p] for p in first),"thread-baseline-process")
        before=tids()
        rows={t:one_thread(t,proc,d) for t in sorted(before)}
        after=tids();last=ids()
        need(before==after==set(rows) and first==last==set(process_baseline),
             "thread-baseline-unstable")
        need(all(proc(p)[0]==process_baseline[p] for p in last),"thread-baseline-process")
        # Exact post-identity/Tgid rejoin for each bounded baseline thread.
        need(all(one_thread(t,proc,d)==rows[t] for t in sorted(after)),
             "thread-baseline-identity")
        need(tids()==after and ids()==last,"thread-baseline-unstable")
        domain();tick(d)
        return pure_rows(process_baseline,after,rows,monitor)
    except ThreadHold:
        raise
    except Exception:
        raise ThreadHold("thread-baseline-observation-H") from None


class BaselineThreads:
    def __init__(self,process_baseline,ids,proc,monitor,d):
        self.b=dict(process_baseline);self.ids=ids;self.proc=proc;self.monitor=monitor
        self.first=one_snapshot(self.b,ids,proc,monitor,d)
        second=one_snapshot(self.b,ids,proc,monitor,d)
        need(self.first==second,"thread-baseline-pair")
        self.initial_exact=True;self.final_matches=0
    def rejoin(self,d):
        actual=one_snapshot(self.b,self.ids,self.proc,self.monitor,d)
        need(actual==self.first,"thread-baseline-final-mismatch")
        self.final_matches+=1
        return True
