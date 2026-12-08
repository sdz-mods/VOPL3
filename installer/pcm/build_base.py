from pathlib import Path
import hashlib
import struct
import json
import subprocess
import pefile

root = Path(__file__).parent
raw = (root / "input.sys").read_bytes()
assert (
    hashlib.sha256(raw).hexdigest()
    == "3db24184bdf265c772d029e0b7dc86da82a8d5308e53a0376a03df05ce8de677"
)
p = pefile.PE(data=raw)
assert p.OPTIONAL_HEADER.ImageBase == 0x10000
assert all(s.VirtualAddress == s.PointerToRawData for s in p.sections)
b = bytearray(raw)


def align(n):
    return (n + 15) & ~15


def add(data):
    off = align(len(b))
    b.extend(bytes(off - len(b)))
    b.extend(data)
    return off


name = add(b"HAL.dll\0")
sym = add(b"\0\0KeQueryPerformanceCounter\0")
ilt = add(struct.pack("<II", sym, 0))
iat = add(struct.pack("<II", sym, 0))
desc = b"".join(d.struct.__pack__() for d in p.DIRECTORY_ENTRY_IMPORT)
desc += struct.pack("<5I", ilt, 0, 0, name, iat) + bytes(20)
imports = add(desc)
code = align(len(b))
subprocess.run(
    [
        "nasm",
        "-f",
        "bin",
        "-DCODE_RVA=" + str(code),
        "-DQPC_IAT=" + str(iat),
        str(root / "sbextended.asm"),
        "-o",
        str(root / "sbextended.bin"),
    ],
    check=True,
)
blob = (root / "sbextended.bin").read_bytes()
assert add(blob) == code
worker, read, state = struct.unpack_from("<III", blob)
hooks = []
for site, expect, target in [
    (0x6FEC, bytes.fromhex("558bec5151"), worker),
    (0x10FE, bytes.fromhex("558bec5657"), read),
]:
    assert raw[site : site + 5] == expect
    assert not any(
        site <= e.rva < site + 5
        for block in p.DIRECTORY_ENTRY_BASERELOC
        for e in block.entries
        if e.type == 3
    )
    b[site : site + 5] = b"\xe9" + struct.pack("<i", target - site - 5)
    hooks.append(dict(site=site, target=target, original=expect.hex()))
b.extend(bytes(align(len(b)) - len(b)))
q = pefile.PE(data=bytes(b))
s = q.sections[-1]
s.Name = b".sbpoll\0"
s.Misc_VirtualSize = s.SizeOfRawData = len(b) - s.VirtualAddress
s.Characteristics = 0xE8000060
q.OPTIONAL_HEADER.SizeOfImage = align(len(b))
q.OPTIONAL_HEADER.DATA_DIRECTORY[1].VirtualAddress = imports
q.OPTIONAL_HEADER.DATA_DIRECTORY[1].Size = len(desc)
q.OPTIONAL_HEADER.DATA_DIRECTORY[12].VirtualAddress = 0
q.OPTIONAL_HEADER.DATA_DIRECTORY[12].Size = 0
q.OPTIONAL_HEADER.CheckSum = 0
q = pefile.PE(data=q.write())
q.OPTIONAL_HEADER.CheckSum = q.generate_checksum()
out = q.write()
r = pefile.PE(data=out)
assert r.verify_checksum() and out[0x12A0:0x12C0] == raw[0x12A0:0x12C0]
assert [
    (d.dll, [(i.name, i.address) for i in d.imports])
    for d in r.DIRECTORY_ENTRY_IMPORT[:-1]
] == [
    (d.dll, [(i.name, i.address) for i in d.imports]) for d in p.DIRECTORY_ENTRY_IMPORT
]
assert (
    r.OPTIONAL_HEADER.DATA_DIRECTORY[5].__pack__()
    == p.OPTIONAL_HEADER.DATA_DIRECTORY[5].__pack__()
)
(root / "SBBASE.SYS").write_bytes(out)
meta = dict(
    sha256=hashlib.sha256(out).hexdigest(),
    size=len(out),
    code=code,
    iat=iat,
    state=state,
    hooks=hooks,
)
(root / "SBBASE-patch.json").write_text(json.dumps(meta, indent=2))
print(json.dumps(meta, indent=2))
