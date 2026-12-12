"""Fail-closed compatibility routing for successive mod archives.
A data candidate still needs engine validation; do not infer that built-in assets reload.
"""
import argparse, hashlib, json, tomllib, zipfile
from pathlib import PurePosixPath
LIMIT=512*1024*1024
def scan(path):
    result={}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>LIMIT: raise ValueError("Expanded limit")
        for i in z.infolist():
            n=i.filename
            p=PurePosixPath(n)
            if not n or p.is_absolute() or ".." in p.parts or "\\" in n or n in result: raise ValueError("Unsafe or duplicate entry")
            if i.is_dir(): continue
            if (i.external_attr>>16)&0o170000==0o120000: raise ValueError("Symlink")
            with z.open(i) as f:
                result[n]=hashlib.file_digest(f,"sha256").hexdigest()
        if "sunrise-mod.toml" not in result: raise ValueError("No mod manifest")
        manifest=tomllib.loads(z.read("sunrise-mod.toml").decode())
        if not isinstance(manifest.get("id"),str): raise ValueError("Missing ID")
    return manifest,result
def route(old,new,*,external_data_verified=False):
    a,x=scan(old);b,y=scan(new)
    if a["id"]!=b["id"]: raise ValueError("Different mod IDs")
    changed=sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k))
    aa={k:v for k,v in a.items() if k!="version"};bb={k:v for k,v in b.items() if k!="version"}
    native=aa!=bb or any(not k.startswith(("assets/","data/")) and k!="sunrise-mod.toml" for k in changed)
    if not changed: decision="unchanged"
    elif native: decision="native_build_required"
    elif external_data_verified: decision="mod_only_candidate"
    else: decision="engine_validation_required"
    return {"mod":b["id"],"version":b.get("version"),"route":decision,"changed":changed}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("old");p.add_argument("new");p.add_argument("--external-data-verified",action="store_true");a=p.parse_args()
    print(json.dumps(route(a.old,a.new,external_data_verified=a.external_data_verified),indent=2))
