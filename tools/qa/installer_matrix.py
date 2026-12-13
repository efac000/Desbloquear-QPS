"""Windows-only. Execute unmodified powershell scripts in disposable game trees."""
from pathlib import Path
import hashlib
import subprocess
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
def sha(b):
    return hashlib.sha256(b).hexdigest()

with tempfile.TemporaryDirectory(prefix="QPS QA ") as temp:
    tmp = Path(temp)
    with ZipFile(ROOT/'pacotes/Desbloquear-QPS-DLL-Windows-x64.zip') as z:
        z.extractall(tmp)
    with ZipFile(ROOT/'pacotes/Desbloquear-QPS-v1.0.6-Completo.zip') as z:
        old = z.read("Desbloquear QPS/bin64/dinput8.dll")
    assert sha(old) == "c78d645d1a0925fb82d73dab09e9129370f0f06dc28875ea284a3c6fea587a02"
    dist = tmp/'Desbloquear QPS'
    game = tmp/'fake steam'/'steamapps'/'common'/"Don't Starve Together"
    (game/'mods').mkdir(parents=True)
    b = game/'bin64'
    b.mkdir()
    (b/'dontstarve_steam_x64.exe').touch()
    dll, ini = b/'dinput8.dll', b/'dst_fps.ini'
    entry = dist/'tools/instalar_workshop.ps1'
    current = (ROOT/'bin64/dinput8.dll').read_bytes()
    def run(expect, success=True):
        r = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-File',str(entry),
                            '-PastaJogo',str(game)],capture_output=True,timeout=40)
        out = r.stdout+r.stderr
        assert (r.returncode==0)==success and expect in out, out
        assert not list((game/'mods').iterdir()) and not list(b.glob('.qps*'))
    dll.write_bytes(old)
    ini.write_bytes(b'[FPS]\r\ntarget_fps=360\r\n; meu INI')
    custom = ini.read_bytes()
    run(b'ATUALIZADO COM SUCESSO')
    assert dll.read_bytes()==current and ini.read_bytes()==custom
    run(b'JA ESTA ATUALIZADO')
    assert ini.read_bytes()==custom
    r5 = subprocess.check_output(['git','show','7bf73486352dd7773ebad541307ea440280a875d:bin64/dinput8.dll'],cwd=ROOT)
    assert sha(r5) == "c3861a7b6e85d255655fe8f80054575f5b0e149b3452ad1342650061b68e6bc3"
    dll.write_bytes(r5)
    run(b'ATUALIZADO COM SUCESSO')
    assert dll.read_bytes()==current and ini.read_bytes()==custom
    run(b'JA ESTA ATUALIZADO')
    r6 = subprocess.check_output(['git','show','4440e69d267733e734500d4a828c7e1711876c73:bin64/dinput8.dll'],cwd=ROOT)
    assert sha(r6) == "bbf1fbee1ee981cb7013f35c80fd2c25b098772d239e280431d7569b93204188"
    dll.write_bytes(r6)
    run(b'ATUALIZADO COM SUCESSO')
    assert dll.read_bytes()==current and ini.read_bytes()==custom
    run(b'JA ESTA ATUALIZADO')
    dll.write_bytes(old)
    ini.unlink()
    ini.mkdir()  # fail after DLL replacement, verify rollback
    run(b'ERRO:',False)
    assert dll.read_bytes()==old and ini.is_dir()
    ini.rmdir()
    for filename in ['dinput8.dll','dst_fps.ini']:
        f=dist/'bin64'/filename
        original=f.read_bytes()
        f.write_bytes(original+b'corrupt')
        run(b'invalid',False)
        assert dll.read_bytes()==old and not ini.exists()
        f.write_bytes(original)
    package = dist/'bin64/dinput8.dll'
    package.rename(dist/'missing.dll')
    run(b'Falta',False)
    (dist/'missing.dll').rename(package)
    assert dll.read_bytes()==old and not ini.exists()
    lock = subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',
        "$f=[IO.File]::Open('dinput8.dll','Open','Read','Read');"
        "try{[Console]::WriteLine('LOCK');[void][Console]::ReadLine()}finally{$f.Dispose()}"],
        cwd=b,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        assert lock.stdout.readline().strip()==b'LOCK'
        run(b'ERRO:',False)
        assert dll.read_bytes()==old and not ini.exists()
    finally:
        lock.communicate(b'\n',timeout=10)
    dll.unlink()
    run(b'INSTALADO COM SUCESSO')
    assert dll.read_bytes()==current and ini.read_bytes()==(ROOT/'bin64/dst_fps.ini').read_bytes()
    print('PASS 1.0.6, R5 and R6 -> R7, custom INI, repeat, rollback, corrupt DLL/INI, locked DLL, clean')
