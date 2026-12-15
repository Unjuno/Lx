"""Export only fixed source members from each available tagged local Git repository."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import subprocess
from tempfile import TemporaryDirectory

LOCK=Path(__file__).with_name("source-lock.json")


def git(repo,*args):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(repo),
                                    "-c","protocol.allow=never",*args],
                                   stderr=subprocess.DEVNULL,timeout=20)


def export(package,cache,output):
    name=package["name"]
    repo=cache/name
    if not repo.is_dir():
        return {"name":name,"status":"not_exported","reason":"local_pinned_git_unavailable"}
    if git(repo,"rev-parse","HEAD").decode().strip()!=package["commit"]:
        raise ValueError("checkout does not match exact release commit")
    with TemporaryDirectory(dir=output) as temp:
        staging=Path(temp)/name
        members=[package["metadata"],*package["members"]]
        for member in members:
            raw_path=member["source"]
            path=PurePosixPath(raw_path)
            if path.is_absolute() or not path.parts or any(x in {".",".."} for x in raw_path.split("/")):
                raise ValueError("invalid relative member")
            oid=git(repo,"rev-parse","HEAD:"+raw_path).decode().strip()
            if oid!=member["git_blob"]:
                raise ValueError("wrong source blob identity")
            data=git(repo,"cat-file","blob",oid)
            if len(data)!=member["bytes"] or hashlib.sha256(data).hexdigest()!=member["sha256"]:
                raise ValueError("source hash mismatch")
            dest=staging.joinpath(*path.parts)
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open("xb") as file:
                file.write(data)
        staging.rename(output/name)
    return {"name":name,"status":"exported_git_objects","source_files":len(members)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tagged_git_repositories",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    lock=json.loads(LOCK.read_text())["packages"]
    if [p["name"] for p in lock]!=["imageio","tifffile"]:
        parser.error("invalid source lock")
    args.output.mkdir(exist_ok=False)
    rows=[]
    for p in lock:
        try:
            rows.append(export(p,args.tagged_git_repositories,args.output))
        except (OSError,subprocess.SubprocessError,ValueError):
            rows.append({"name":p["name"],"status":"not_exported","reason":"local_git_or_source_pin_failed"})
    print(json.dumps(rows,sort_keys=True,indent=2))
    return 0 if all(r["status"]=="exported_git_objects" for r in rows) else 2


if __name__=="__main__":
    raise SystemExit(main())
