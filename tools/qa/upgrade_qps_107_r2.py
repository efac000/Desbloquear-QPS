"""QPS 1.0.7 R1 -> R2 QA only. Does not write workshop, INI, or worlds.
Requires closed client/shards, verifies every changed file, retains rollback in temporary staging.
"""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, tempfile

ROOT=Path(__file__).resolve().parents[2]
R1="3debcd030045fd8620788691e20a4a6f9d0fd78e7e6e4e04f6fe26404e5d8e3a"
R2="c3861a7b6e85d255655fe8f80054575f5b0e149b3452ad1342650061b68e6bc3"
MOD="qps-107-qa-issue87"
HELPER="qps-placement-auto-qa-issue87"
def sha(b): return hashlib.sha256(b).hexdigest()
def closed():
    out=subprocess.check_output(["tasklist","/FO","CSV","/NH"]).decode(errors="replace").lower()
    if '"dontstarve' in out: raise SystemExit("BLOCKED: feche DST e os shards normalmente; nada foi alterado.")
def manifest(profile):
    return {str(f.relative_to(profile)):sha(f.read_bytes()) for slot in profile.glob("Cluster_*")
            if slot.is_dir() for f in slot.rglob("*") if f.is_file()}
def atom(p,data):
    fd,tmp=tempfile.mkstemp(prefix="qps-r2-",suffix=".tmp",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data)
        if sha(Path(tmp).read_bytes()) != sha(data): raise RuntimeError("staging checksum")
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--game",required=True,type=Path)
    ap.add_argument("--profile",required=True,type=Path)
    ap.add_argument("--apply",action="store_true")
    ap.add_argument("--rollback",action="store_true")
    a=ap.parse_args()
    if a.apply and a.rollback: ap.error("choose one")
    g=a.game.resolve(); profile=a.profile.resolve()
    assert profile.is_dir()
    prior=ROOT/".build"/"r1-recovery"
    old_lua="da0bf4e2a3cf14dd5324f9f6ee83b68e89674f828ff61a9b67387176f6eaf06f"
    old_helper="2a43e134b1817f7eb50a79170cd64050ebdc664274788032f948f7ff36a64b41"
    changes=[("native.dll",g/"bin64/dinput8.dll",ROOT/".build/dinput8-built.dll",R1),
             ("modmain.lua",g/"mods"/MOD/"modmain.lua",ROOT/"modmain.lua",old_lua),
             ("helper.lua",g/"mods"/HELPER/"modmain.lua",ROOT/"tools/qa/fixtures/qps-placement-auto-qa/modmain.lua",old_helper)]
    assert sha(changes[0][2].read_bytes())==R2
    head=subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()
    assert not subprocess.check_output(["git","-C",str(ROOT),"status","--porcelain","--untracked-files=no"]).strip()
    current={name:sha(dst.read_bytes()) for name,dst,src,old in changes}
    desired={name:sha(src.read_bytes()) for name,dst,src,old in changes}
    expected={name:old for name,dst,src,old in changes}
    print(json.dumps({"head":head,"current":current,"R2":desired},indent=2),flush=True)
    if not a.apply and not a.rollback: return
    closed()
    before=manifest(profile); ini=sha((g/"bin64/dst_fps.ini").read_bytes())
    if a.rollback:
        assert current==desired or current==expected, "unexpected installed files"
        assert all(sha((prior/name).read_bytes())==old for name,dst,src,old in changes)
        plan=[(dst,(prior/name).read_bytes()) for name,dst,src,old in changes]
        target=expected
    else:
        assert current==expected or current==desired, "unexpected installed files"
        if current==desired:
            print("R2_ALREADY_INSTALLED");return
        prior.mkdir(exist_ok=True)
        for name,dst,src,old in changes:
            b=dst.read_bytes(); assert sha(b)==old
            f=prior/name
            if f.exists(): assert sha(f.read_bytes())==old
            else: atom(f,b)
        plan=[(dst,src.read_bytes()) for name,dst,src,old in changes]
        target=desired
    old_data={dst:dst.read_bytes() for dst,_ in plan}
    done=[]
    try:
        for dst,data in plan:
            closed()
            atom(dst,data);done.append(dst)
        assert {name:sha(dst.read_bytes()) for name,dst,src,old in changes}==target
        assert before==manifest(profile) and ini==sha((g/"bin64/dst_fps.ini").read_bytes())
    except BaseException:
        # No writes if a process started during the transaction; preserve recovery data.
        closed()
        for dst in reversed(done):atom(dst,old_data[dst])
        raise
    print(json.dumps({"status":"R1_RESTORED" if a.rollback else "R2_INSTALLED","world_files_unchanged":len(before),"ini_unchanged":True,"files":target},indent=2))
if __name__=="__main__":main()
