// Offline consistency check only. No implied authorization, lock, or backup.
// Input must come from an authorized private snapshot and independent admission log.
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'

const sha=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)
const jid=v=>typeof v==='string'&&/^[0-9a-f]{32}$/.test(v)
const rid=v=>typeof v==='string'&&/^[a-zA-Z0-9_-]{1,80}$/.test(v)
const time=v=>Number.isSafeInteger(v)&&v>0
const terminal=j=>j?.state==='succeeded'||j?.state==='failed'

export function checkRetirement(evidence, now=Date.now()) {
  const {status,ledger,expected_build,admissions_paused,unresolved_admissions,
         backup_verified,backup_etag,current_etag}=evidence??{}
  if(!sha(expected_build)||status?.build!==expected_build||
     status?.schema!=='lx.ops.snapshot.v1'||status.scope!=='L1')return 'source_build_unknown_or_changed'
  if(!time(now)||!time(status.captured_ms)||status.captured_ms>now||
     now-status.captured_ms>60000)return 'snapshot_not_current'
  if(admissions_paused!==true||unresolved_admissions!==0)return 'admissions_not_reconciled'
  if(backup_verified!==true||typeof backup_etag!=='string'||!backup_etag.trim()||
     current_etag!==backup_etag)return 'backup_unverified_or_ledger_changed'
  // Missing fields are *not* a vacant slot. An ops summary alone is insufficient.
  if(status.slot!=='idle'||status.active!==null||ledger?.active!==null)return 'active_or_unknown'
  if(!Array.isArray(status.recent)||!Array.isArray(ledger.past)||!Array.isArray(ledger.requests)||
     ledger.past.length>24||ledger.requests.length>2048)return 'invalid_ledger'
  const receipts=new Map(), requests=new Set()
  for(const j of ledger.requests){
    if(!jid(j?.id)||!rid(j.request_id)||!sha(j.fingerprint)||!time(j.submitted_at)||
       receipts.has(j.id)||requests.has(j.request_id))return 'invalid_receipts'
    receipts.set(j.id,j); requests.add(j.request_id)
  }
  const ids=new Set(), visible=[]
  for(const j of ledger.past){
    const r=receipts.get(j?.id)
    if(!terminal(j)||!r||r.fingerprint!==j.fingerprint||r.request_id!==j.request_id||
       j.submitted_at!==r.submitted_at||!time(j.finished_at)||j.finished_at<j.submitted_at||
       j.finished_at>status.captured_ms||ids.has(j.id))return 'inconsistent_history'
    ids.add(j.id)
    if(status.captured_ms-j.finished_at<86400000)visible.push(j)
  }
  if(status.retention_ms!==86400000||status.recent.length!==visible.length||
     visible.some((j,i)=>{const s=status.recent[i];return !s||s.id!==j.id.slice(0,10)||
       s.state!==j.state||s.submitted_ms!==j.submitted_at||s.finished_ms!==j.finished_at}))
    return 'snapshot_history_mismatch'
  return 'evidence_consistent_only'
}

if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  let outcome
  try{outcome=checkRetirement(JSON.parse(readFileSync(0,'utf8')))}
  catch{outcome='unreadable_evidence'}
  console.log(outcome)
  if(outcome!=='evidence_consistent_only')process.exitCode=3
}
