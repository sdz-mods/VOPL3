from pathlib import Path
import pefile
import struct
import hashlib
import json
import shutil

root = Path.cwd()
original = Path("SBBASE.SYS").read_bytes()
p = pefile.PE(data=original)
b = bytearray(original)
relocs = [
    e.rva for block in p.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type == 3
]


def add(d):
    off = (len(b) + 15) & ~15
    b.extend(bytes(off - len(b)))
    b.extend(d)
    return off


patches = json.loads(Path("selector128.json").read_text())["patches"]


def selector(bits):
    c = bytearray(original[0x6DCB:0x6E88])
    if bits != 512:
        edits = (
            patches
            if bits == 128
            else json.loads(Path("selector64.json").read_text())["patches"]
        )
        for off, a, v in edits:
            assert c[
                off - 0x6DCB : off - 0x6DCB + len(bytes.fromhex(a))
            ] == bytes.fromhex(a)
            c[off - 0x6DCB : off - 0x6DCB + len(bytes.fromhex(a))] = bytes.fromhex(v)
    at = add(c)
    for r in list(relocs):
        if 0x6DCB <= r < 0x6E88:
            relocs.append(at + r - 0x6DCB)
    return at


c64 = selector(64)
c128 = selector(128)
c512 = selector(512)
# Dispatch exact tested 8-bit formats only; original selector for others.
off = (len(b) + 15) & ~15
code = bytearray()
branches = []


def cmpword(addr, val):
    code.extend(bytes.fromhex("66833d"))
    relocs.append(off + len(code))
    code.extend(struct.pack("<I", 0x10000 + addr))
    code.append(val)


def cmpdword(addr, val):
    code.extend(bytes.fromhex("813d"))
    relocs.append(off + len(code))
    code.extend(struct.pack("<I", 0x10000 + addr))
    code.extend(struct.pack("<I", val))


def branch(op, target):
    code.extend(op)
    i = len(code)
    code.extend(bytes(4))
    branches.append((i, target))


cmpword(0x182E, 8)
branch(b"\x0f\x85", c512)
cmpword(0x1822, 1)
branch(b"\x0f\x82", c512)
cmpword(0x1822, 2)
branch(b"\x0f\x87", c512)
cmpdword(0x1824, 11025)
branch(b"\x0f\x84", "rate11")
cmpdword(0x1824, 22050)
branch(b"\x0f\x85", c512)
branch(b"\xe9", c128)
rate11 = off + len(code)
cmpword(0x1822, 1)
branch(b"\x0f\x84", c64)
branch(b"\xe9", c128)
for i, t in branches:
    if t == "rate11":
        t = rate11
    code[i : i + 4] = struct.pack("<i", t - (off + i + 4))
assert add(code) == off
assert b[0x6DCB:0x6DD0] == bytes.fromhex("538b5c2408")
b[0x6DCB:0x6DD0] = b"\xe9" + struct.pack("<i", off - 0x6DD0)
rdata = bytearray()
for page in sorted(set(r & ~4095 for r in relocs)):
    items = [0x3000 | (r & 4095) for r in sorted(set(relocs)) if r & ~4095 == page]
    if len(items) & 1:
        items.append(0)
    rdata.extend(struct.pack("<II", page, 8 + 2 * len(items)))
    rdata.extend(struct.pack("<" + "H" * len(items), *items))
rva = add(rdata)
b.extend(bytes(((len(b) + 15) & ~15) - len(b)))
q = pefile.PE(data=b)
s = q.sections[-1]
s.Misc_VirtualSize = s.SizeOfRawData = len(b) - s.VirtualAddress
q.OPTIONAL_HEADER.SizeOfImage = len(b)
q.OPTIONAL_HEADER.DATA_DIRECTORY[5].VirtualAddress = rva
q.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size = len(rdata)
q.OPTIONAL_HEADER.CheckSum = 0
q.OPTIONAL_HEADER.CheckSum = q.generate_checksum()
out = q.write()
assert pefile.PE(data=out).verify_checksum()
Path("SBEXTEND.SYS").write_bytes(out)
Path("extended-selector.json").write_text(
    json.dumps(
        {
            "sha256": hashlib.sha256(out).hexdigest(),
            "selectors": [c64, c128, c512],
            "dispatch": off,
        },
        indent=2,
    )
)
print(hashlib.sha256(out).hexdigest())
