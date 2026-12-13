"""Local candidate staging only. Never edit Workshop/cache or saved worlds.
Run from the checked-out QA branch on cdoPC. Requires closed DST and exact DLL.
--stage copies the candidate + disarmed helper to local mods.
--install-native explicitly replaces only the verified QPS DLL, reversibly.
--restore-native restores the exact 1.0.6 DLL from the checked-out baseline blob.
No global settings or server files are changed.
"""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
OLD="c78d645d1a0925fb82d73dab09e9129370f0f06dc28875ea284a3c6fea587a02"
NEW="3debcd030045fd8620788691e20a4a6f9d0fd78e7e6e4e04f6fe26404e5d8e3a"
ALIAS="qps-107-qa-issue87"
HELPER="qps-placement-auto-qa-issue87"
BASE="e18f7310ccc154b892b8fc0d0366923e32c227fb"
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])
def closed():
    result=subprocess.check_output(["tasklist","/FO","CSV","/NH"]).decode(errors="replace").lower()
    if '"dontstarve' in result:
        raise SystemExit("BLOCKED: DST active; no installation changes.")
def world_manifest(profile):
    return {str(f.relative_to(profile)):digest(f)
        for slot in sorted(profile.glob("Cluster_*")) if slot.is_dir()
        for f in sorted(slot.rglob("*")) if f.is_file()}
def verify_tree(dest, expected):
    actual={p.relative_to(dest).as_posix():digest(p) for p in dest.rglob("*") if p.is_file()}
    if actual != expected: raise RuntimeError("File manifest mismatch: "+str(dest))
def stage(dest, files):
    expected={rel:digest(src) for rel,src in files.items()}
    if dest.exists():
        verify_tree(dest,expected)
        return expected
    with tempfile.TemporaryDirectory(prefix="qps107-stage-",dir=dest.parent) as tmp:
        temp=pathlib.Path(tmp)/"candidate"
        temp.mkdir()
        for rel,src in files.items():
            d=temp/rel; d.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,d)
        verify_tree(temp,expected); closed()
        temp.rename(dest)
    verify_tree(dest,expected)
    return expected
p=argparse.ArgumentParser()
p.add_argument("--game",required=True,type=pathlib.Path)
p.add_argument("--profile",required=True,type=pathlib.Path)
g=p.add_mutually_exclusive_group(required=True)
g.add_argument("--stage",action="store_true")
g.add_argument("--install-native",action="store_true")
g.add_argument("--restore-native",action="store_true")
a=p.parse_args()
closed()
game=a.game.resolve(); profile=a.profile.resolve()
assert (game/"mods").is_dir() and (game/"bin64").is_dir() and profile.is_dir()
assert not git("status","--porcelain","--untracked-files=no").strip(), "dirty source"
old_bytes=git("show",BASE+":bin64/dinput8.dll")
assert hashlib.sha256(old_bytes).hexdigest()==OLD, "baseline blob diverges"
dst=game/"bin64/dinput8.dll"
built=ROOT/".build/dinput8-built.dll"
assert digest(dst) in (OLD,NEW), "unknown installed DLL"
assert digest(built)==NEW, "wrong candidate DLL"
before=world_manifest(profile)
ini_before=digest(game/"bin64/dst_fps.ini")
result={"source":git("rev-parse","HEAD").decode().strip(),"baseline":OLD,"candidate":NEW}
if a.stage:
    files={n:ROOT/n for n in ["modinfo.lua","modmain.lua","keybind.lua","modicon.tex","modicon.xml","preview.png","icone-workshop-512.png"]}
    files.update({f.relative_to(ROOT).as_posix():f for f in (ROOT/"shaders").rglob("*") if f.is_file()})
    helper=ROOT/"tools/qa/fixtures/qps-placement-auto-qa"
    result["mod"]=stage(game/"mods"/ALIAS,files)
    result["helper"]=stage(game/"mods"/HELPER,{n:helper/n for n in ["modinfo.lua","modmain.lua"]})
else:
    # The exact local candidate must exist before switching the shared DLL.
    if a.install_native:
        assert (game/"mods"/ALIAS/"modmain.lua").is_file()
        assert digest(game/"mods"/ALIAS/"modmain.lua")==digest(ROOT/"modmain.lua")
    new_bytes=built.read_bytes() if a.install_native else old_bytes
    want=NEW if a.install_native else OLD
    if digest(dst)!=want:
        # Atomic replace on same volume; original recoverable from exact checked-out Git blob.
        fd,tmp=tempfile.mkstemp(prefix="qps107-",suffix=".tmp",dir=dst.parent)
        try:
            with os.fdopen(fd,"wb") as f: f.write(new_bytes)
            assert digest(pathlib.Path(tmp))==want
            closed()
            os.replace(tmp,dst)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    assert digest(dst)==want
result["installed_dll"]=digest(dst)
assert digest(game/"bin64/dst_fps.ini")==ini_before
assert before==world_manifest(profile), "protected world mismatch"
result["world_files_unchanged"]=len(before)
result["ini_unchanged"]=True
print(json.dumps(result,indent=2))
