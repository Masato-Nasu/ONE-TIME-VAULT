"""Compare old and patched distributions using generated data only."""
import hashlib, json, os, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_loader, module_from_spec
root = Path(__file__).resolve().parents[1]
loader = SourceFileLoader("prepare", str(root/"scripts/prepare-verified-restore.py"))
spec = spec_from_loader(loader.name, loader)
mod = module_from_spec(spec)
loader.exec_module(mod)
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    assert hashlib.sha256(mod.ARCHIVE.read_bytes()).hexdigest() == mod.SHA
    with zipfile.ZipFile(mod.ARCHIVE) as z:
        z.extractall(work/"old")
    old = work/"old/ONE-TIME-VAULT-DESKTOP"
    new = mod.prepare(work/"new")
    for p in (old,new):
        print("VERSION", p.name, (p/"VERSION.txt").read_text(encoding="utf-8").strip())
    for name in ("main.py","i18n.py","README.md","VERSION.txt"):
        print("VERSION_REFERENCES", name)
        for line in (new/name).read_text(encoding="utf-8").splitlines():
            if "0.1.12" in line:
                print(line[:240])
    code = """
from pathlib import Path
import sys, json, hashlib, time
from crypto_core import encrypt_file, decrypt_file
from folder_core import encrypt_folder
mode, src, a, b = sys.argv[1:]
t = time.monotonic()
if mode == 'encrypt':
    c,k=encrypt_folder(src,a,b) if Path(src).is_dir() else encrypt_file(src,a,b)
    print(json.dumps([str(c),str(k)]))
else:
    out=decrypt_file(src,a,b)
    print(json.dumps(str(out)))
print('ELAPSED_SECONDS',round(time.monotonic()-t,3),file=sys.stderr)
"""
    def run(path, *args):
        result = subprocess.run([sys.executable, "-c", code, *map(str,args)], cwd=path, check=True, stdout=subprocess.PIPE, text=True)
        return json.loads(result.stdout.strip())
    def digest(p):
        with open(p,"rb") as f:
            return hashlib.file_digest(f,"sha256").hexdigest()
    for i, (sender,receiver) in enumerate(((old,new),(new,old))):
        case = work/str(i);case.mkdir()
        for n in ("cipher","keys","out","source"):
            (case/n).mkdir()
        src = case/"source/large.bin"
        with src.open("wb") as f:
            for _ in range(128):
                f.write(os.urandom(1024*1024))
        c,k=run(sender,"encrypt",src,case/"cipher",case/"keys")
        restored=run(receiver,"decrypt",c,k,case/"out")
        assert digest(restored)==digest(src)
        print("128_MIB_FILE_COMPATIBILITY_PASS",i,flush=True)
        folder=case/"source/folder";folder.mkdir()
        (folder/"empty").mkdir()
        src.rename(folder/"large.bin")
        c,k=run(sender,"encrypt",folder,case/"cipher",case/"keys")
        restored=Path(run(receiver,"decrypt",c,k,case/"out"))
        assert digest(restored/"large.bin")==digest(folder/"large.bin")
        assert (restored/"empty").is_dir()
        print("128_MIB_FOLDER_COMPATIBILITY_PASS",i,flush=True)
print("ALL_COMPATIBILITY_CHECKS_PASSED")
