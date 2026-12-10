"""Build the v0.1.13 maintenance package without changing v0.1.12."""
from pathlib import Path
import hashlib, importlib.util, sys, tempfile, zipfile, subprocess
root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prepare", root/"scripts/prepare-verified-restore.py")
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)
with tempfile.TemporaryDirectory() as tmp:
    app = prepare.prepare(Path(tmp)/"candidate")
    for name in ("VERSION.txt", "i18n.py", "README.md"):
        p=app/name
        s=p.read_text(encoding="utf-8")
        assert "0.1.12" in s
        p.write_text(s.replace("0.1.12","0.1.13"),encoding="utf-8")
    subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v"],cwd=app,check=True)
    archive=out/"ONE-TIME-VAULT-DESKTOP-v0.1.13.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(app.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
                z.write(p, Path(app.name)/p.relative_to(app))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
    (out/(archive.name+".sha256")).write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+"  "+archive.name+"\n",encoding="ascii")
    print("V013_PACKAGE_VERIFIED",archive.name)
