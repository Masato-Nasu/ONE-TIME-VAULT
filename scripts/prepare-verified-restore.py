"""Build a review-only source tree from the exact v0.1.12 distribution."""
import hashlib
from pathlib import Path, PurePosixPath
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "dist/ONE-TIME-VAULT-DESKTOP-v0.1.12.zip"
SHA = "b2b6f43fe18b60693bd2b5b3c70bdf42b2fac838479c29651228ffa542d620bc"

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("reviewed source mismatch")
    return s.replace(old, new, 1)

def prepare(destination):
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != SHA:
        raise RuntimeError("distribution digest mismatch")
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(ARCHIVE) as archive:
        for info in archive.infolist():
            p = PurePosixPath(info.filename)
            if p.is_absolute() or ".." in p.parts or p.parts[0] != "ONE-TIME-VAULT-DESKTOP" or "\\" in info.filename:
                raise RuntimeError("unexpected archive member")
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise RuntimeError("unexpected link")
        archive.extractall(destination)
    root = destination / "ONE-TIME-VAULT-DESKTOP"
    path = root / "crypto_core.py"
    s = path.read_text(encoding="utf-8")
    s = replace_once(s, "Path(cipher.name).stat().st_size", "os.fstat(cipher.fileno()).st_size")
    s = replace_once(s, "Path(key.name).stat().st_size", "os.fstat(key.fileno()).st_size")
    s = replace_once(s, "        _check_cancel(cancel)\n        cf.seek(HEADER.size)", """        verified_c, verified_k = cm.digest(), km.digest()
        cm = hmac.new(auth, b"OTV-CIPHER-v1\\0" + hc, hashlib.sha256)
        km = hmac.new(auth, b"OTV-KEY-v1\\0" + hk + auth, hashlib.sha256)
        def read_verified(n):
            a, b = cf.read(n), kf.read(n)
            if len(a) != n or len(b) != n:
                raise VaultError("復号中にデータが変化しました。")
            cm.update(a)
            km.update(b)
            return _xor(a, b)
        _check_cancel(cancel)
        cf.seek(HEADER.size)""")
    s = replace_once(s, "_xor(cf.read(2), kf.read(2))", "read_verified(2)")
    s = replace_once(s, "_xor(cf.read(name_len), kf.read(name_len))", "read_verified(name_len)")
    s = replace_once(s, "                    a, b = cf.read(take), kf.read(take)\n                    if len(a) != take or len(b) != take:", "                    a, b = cf.read(take), kf.read(take)\n                    cm.update(a)\n                    km.update(b)\n                    if len(a) != take or len(b) != take:")
    s = replace_once(s, "            _atomic_publish(temp, target)", """            if not hmac.compare_digest(cm.digest(), verified_c) or not hmac.compare_digest(km.digest(), verified_k):
                raise VaultError("復号中にデータが変化しました。")
            _atomic_publish(temp, target)""")
    path.write_text(s, encoding="utf-8")
    path = root / "folder_core.py"
    s = path.read_text(encoding="utf-8")
    s = replace_once(s, "        c._check_cancel(cancel)\n        cf.seek(c.HEADER.size)", """        verified_c, verified_k = mac_c.digest(), mac_k.digest()
        mac_c = hmac.new(auth, b"OTV-CIPHER-v1\\0" + hc, hashlib.sha256)
        mac_k = hmac.new(auth, b"OTV-KEY-v1\\0" + hk + auth, hashlib.sha256)
        c._check_cancel(cancel)
        cf.seek(c.HEADER.size)""")
    s = replace_once(s, "            remaining -= n\n            restored_bytes += n", "            mac_c.update(a)\n            mac_k.update(b)\n            remaining -= n\n            restored_bytes += n")
    s = replace_once(s, "            temporary.rename(target)", """            if not hmac.compare_digest(mac_c.digest(), verified_c) or not hmac.compare_digest(mac_k.digest(), verified_k):
                raise c.VaultError("復号中にデータが変化しました。")
            temporary.rename(target)""")
    path.write_text(s, encoding="utf-8")
    (root / "tests/test_verified_restore.py").write_text(TESTS, encoding="utf-8")
    return root

TESTS = '''from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import hmac
from crypto_core import encrypt_file, decrypt_file, VaultError
from folder_core import encrypt_folder

class VerifiedRestore(unittest.TestCase):
    def test_mutation_after_verification_never_publishes(self):
        for folder in (False, True):
            for mutate_key in (False, True):
                with self.subTest(folder=folder, mutate_key=mutate_key), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    for n in ("source", "cipher", "keys", "out"):
                        (root / n).mkdir()
                    src = root / "source" / "sample"
                    if folder:
                        src.mkdir()
                        (src / "content.bin").write_bytes(b"A" * (2 * 1024 * 1024))
                        cipher, key = encrypt_folder(src, root / "cipher", root / "keys")
                    else:
                        src.write_bytes(b"A" * (2 * 1024 * 1024))
                        cipher, key = encrypt_file(src, root / "cipher", root / "keys")
                    changed = False
                    comparisons = 0
                    compare = hmac.compare_digest
                    def after_verified(a, b):
                        nonlocal comparisons, changed
                        result = compare(a, b)
                        comparisons += 1
                        if comparisons == 2 and result:
                            target = key if mutate_key else cipher
                            with target.open("r+b", buffering=0) as f:
                                f.seek(-64, 2)
                                byte = f.read(1)
                                f.seek(-64, 2)
                                f.write(bytes([byte[0] ^ 1]))
                            changed = True
                        return result
                    with patch.object(hmac, "compare_digest", after_verified):
                        with self.assertRaises(VaultError):
                            decrypt_file(cipher, key, root / "out")
                    self.assertTrue(changed)
                    self.assertEqual(list((root / "out").iterdir()), [])
'''
if __name__ == "__main__":
    print(prepare(Path(sys.argv[1]).resolve()))
