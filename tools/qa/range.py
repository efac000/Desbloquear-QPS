"""Extract only pinned functions for controlled tests. Never edit Workshop."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
mods = Path(sys.argv[1])
source = (root / 'modmain.lua').read_text(encoding='utf8')
def read(number, digest):
    raw = (mods / number / 'modmain.lua').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest, number
    return raw.decode('utf-8-sig').splitlines()

gp = read('351325790', '3f568c7d7320304341e3192db17d65533c1824534250f6aeabe386bde1dc7c4b')
oc = read('2573375368', '4022432cb2ed2c4041277efc8192f021e5ef9aa1f0cf2e3e768d4806cd45fe63')
with tempfile.TemporaryDirectory() as folder:
    d = Path(folder)
    g = d/'workshop-351325790'/'modmain.lua'
    o = d/'workshop-2573375368'/'modmain.lua'
    g.parent.mkdir()
    o.parent.mkdir()
    a = next(i for i,x in enumerate(gp) if x.startswith('function Placer:RefreshBuildGrid('))
    b = next(i for i,x in enumerate(gp) if i>a and x.startswith('function Placer:RefreshGridPoint('))
    body = '\n'.join(gp[a:b])
    g.write_text('local Placer={}\n'+body+'\nfunction Placer:RefreshGridPoint(x,z) self.calls[#self.calls+1]={x,z} end\nfunction Placer:OnUpdate() end\nreturn Placer\n', encoding='utf8')
    lines = ['']*27 + oc[27:108]
    lines[0] = 'local _G=GLOBAL; local grownR,grownG,grownB=1,2,3; local notGrownR,notGrownG,notGrownB=4,5,6; local highlightR,highlightG,highlightB=7,8,9'
    lines[1] = 'local function GetModConfigData() return 1 end'
    lines.append('return {DeployHelperRing_OnUpdate_Natural,DeployHelperRing_OnUpdate_Player,DeployHelperRing_OnUpdate_Player_Small}')
    o.write_text('\n'.join(lines),encoding='utf8')
    block = d/'range.lua'
    end = '-- QPS_OCEAN_RANGE_R4_END'
    block.write_text(source[source.index('-- QPS_OCEAN_RANGE_R4_BEGIN'):source.index(end)],encoding='utf8')
    subprocess.run(['lua','tools/qa/test_qps_range_r4.lua',block,g,o],cwd=root,check=True)
    subprocess.run([sys.executable,'tools/qa/test_gp_normal.py','--gp',str(mods/'351325790'/'modmain.lua'),'--lua','lua'],cwd=root,check=True)
