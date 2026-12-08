"""Exercise the actual Win32 patchers on PRIVATE driver copies, never live files.
python tests/host/test_sbpcm.py PRIVATE_2222_SYS [--bin installer/dist]
Requires pefile; binaries built with installer/build.ps1. Windows host.
"""

import argparse
import ctypes
import hashlib
from pathlib import Path
import struct
import subprocess
import shutil
import tempfile
import pefile

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("driver", type=Path)
ap.add_argument("--bin", type=Path, default=Path("installer/dist"))
args = ap.parse_args()
exe = (args.bin / "SBPCM.EXE").resolve()
ports = (args.bin / "SBPATCH.EXE").resolve()
raw = args.driver.read_bytes()
assert len(raw) == 36112
FM = struct.pack("<4I", *range(0x388, 0x38C))
FM_MOVED = struct.pack("<4I", *range(0x2A0, 0x2A4))
MI = struct.pack("<2I", 0x330, 0x331)
MI_MOVED = struct.pack("<2I", 0x2A4, 0x2A5)


def fixed(b):
    p = pefile.PE(data=b)
    p.OPTIONAL_HEADER.CheckSum = p.generate_checksum()
    return p.write()


def run(p, mode, rc=0):
    r = subprocess.run([str(exe), str(p), mode], capture_output=True, text=True)
    assert r.returncode == rc, (mode, r.returncode, r.stdout, r.stderr)
    return r.stdout


count = 0
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    # Modern Windows applies an elevation heuristic to filenames with 'patch'.
    # Test the identical bytes under a neutral name; Win98 has no such heuristic.
    shutil.copyfile(ports, root / "porttool.exe")
    ports = root / "porttool.exe"
    for fm in (FM, FM_MOVED):
        for mi in (MI, MI_MOVED):
            folder = root / str(count)
            folder.mkdir()
            p = folder / "SBEMUL.SYS"
            b = bytearray(raw)
            b[0x12A0:0x12B0] = fm
            b[0x12B0:0x12B8] = mi
            b = fixed(b)
            p.write_bytes(b)
            assert "disabled" in run(p, "status")
            run(p, "on")
            patched = p.read_bytes()
            assert len(patched) == 39936 and patched[0x12A0:0x12B8] == fm + mi
            assert pefile.PE(data=patched).verify_checksum()
            assert "enabled" in run(p, "status")
            assert Path(str(p) + ".pcm-backup").read_bytes() == b
            assert not Path(str(p) + ".orig").exists()
            if fm == FM and mi == MI_MOVED:
                assert (
                    hashlib.sha256(patched).hexdigest()
                    == "3962feeae00ac538733efff9b4805a3c50fc4b5aaf6c0a06b8a95d504d0412ee"
                )
            run(p, "on")
            assert p.read_bytes() == patched
            run(p, "off")
            assert p.read_bytes() == b
            run(p, "off")
            assert p.read_bytes() == b
            assert Path(str(p) + ".pcm-backup").read_bytes() == b
            # FM/MIDI may change independently while PCM remains enabled.
            run(p, "on")
            for choices in [("none",), ("fm", "midi"), ("fm",)]:
                r = subprocess.run(
                    [str(ports), str(p), *choices], capture_output=True, text=True
                )
                assert r.returncode == 0, r.stdout
                before = p.read_bytes()[0x12A0:0x12B8]
                assert "enabled" in run(p, "status")
                run(p, "off")
                assert p.read_bytes()[0x12A0:0x12B8] == before
                run(p, "on")
                assert p.read_bytes()[0x12A0:0x12B8] == before
            count += 1
    # Unknown byte changes, truncation, appended garbage and damaged table:
    for index in (0, 216 + 4, 0x12A0, 0x6FEC, len(raw) - 1):
        p = root / ("bad%d.sys" % index)
        b = bytearray(raw)
        b[index] ^= 1
        p.write_bytes(b)
        for mode in ("on", "off", "status"):
            run(p, mode, 3)
            assert p.read_bytes() == b
        assert not Path(str(p) + ".pcm-backup").exists()
        count += 1
    for b in (raw[:-1], raw + b"X", b""):
        p = root / "length.sys"
        p.write_bytes(b)
        run(p, "on", 3)
        assert p.read_bytes() == b
        count += 1
    p = root / "checksum.sys"
    b = bytearray(raw)
    b[216:220] = b"xxxx"
    p.write_bytes(b)
    run(p, "on")
    assert pefile.PE(data=p.read_bytes()).verify_checksum()
    run(p, "off")
    assert p.read_bytes() == fixed(raw)
    count += 1
    for suffix in (".pcm-new", ".pcm-old", ".pcm-backup"):
        folder = root / ("failure" + suffix)
        folder.mkdir()
        p = folder / "test.sys"
        p.write_bytes(raw)
        obstacle = Path(str(p) + suffix)
        if suffix == ".pcm-backup":
            # Parent is read-only to patcher? More reliable: backup name is a
            # directory. Existing directory must be rejected, never trusted.
            obstacle.mkdir()
        else:
            obstacle.write_bytes(b"do not overwrite")
        run(p, "on", 5)
        assert p.read_bytes() == raw
        count += 1
    # Windows file sharing prevents rename; patcher must leave the driver intact.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
    ]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    p = root / "locked.sys"
    p.write_bytes(raw)
    h = kernel.CreateFileW(str(p), 0x80000000, 1, None, 3, 0, None)
    assert h != ctypes.c_void_p(-1).value
    try:
        run(p, "on", 5)
        assert p.read_bytes() == raw
    finally:
        kernel.CloseHandle(h)
    assert not Path(str(p) + ".pcm-new").exists()
    count += 1
print(count, "round-trip/port-composition/refusal/I/O scenarios passed")
