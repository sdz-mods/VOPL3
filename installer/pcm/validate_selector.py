import pefile
import struct
import json
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import *


def run(file, base, block, rate, ch, bits, edits=()):
    raw = bytearray(Path(file).read_bytes())
    for off, old, new in edits:
        assert raw[off : off + len(bytes.fromhex(old))] == bytes.fromhex(old)
        raw[off : off + len(bytes.fromhex(old))] = bytes.fromhex(new)
    p = pefile.PE(data=bytes(raw))
    p.relocate_image(base)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(base, 0x10000)
    u.mem_write(base, p.get_memory_mapped_image())
    u.mem_map(0x1000000, 0x10000)
    for r, v in [(0x1828, rate * ch * (bits // 8)), (0x1824, rate), (0x12E0, 0)]:
        u.mem_write(base + r, struct.pack("<I", v))
    for r, v in [(0x182C, ch * (bits // 8)), (0x1822, ch), (0x182E, bits)]:
        u.mem_write(base + r, struct.pack("<H", v))
    u.mem_write(0x1008000, struct.pack("<3I", base + 0xF000, block, 0x1009000))
    u.reg_write(UC_X86_REG_ESP, 0x1008000)
    for reg in [UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP]:
        u.reg_write(reg, 0x12345678)
    u.emu_start(base + 0x6DCB, base + 0xF000, count=1000)
    assert u.reg_read(UC_X86_REG_ESP) == 0x100800C
    for reg in [UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP]:
        assert u.reg_read(reg) == 0x12345678
    return (
        u.reg_read(UC_X86_REG_EAX),
        bytes(u.mem_read(0x1009000, 4)),
        bytes(u.mem_read(base + 0x1814, 4)),
    )


n = 0
for base in [0x10000, 0xC1230000]:
    for block in [32, 128, 256, 512, 896, 1776, 4096]:
        for rate in [8000, 11025, 22050, 44100]:
            for ch in [1, 2]:
                for bits in [8, 16]:
                    kind = (
                        64
                        if (bits, rate, ch) == (8, 11025, 1)
                        else 128 if bits == 8 and rate in [11025, 22050] else None
                    )
                    edits = (
                        json.loads(
                            (
                                Path(__file__).parent / ("selector%d.json" % kind)
                            ).read_text()
                        )["patches"]
                        if kind
                        else ()
                    )
                    assert run("SBEXTEND.SYS", base, block, rate, ch, bits) == run(
                        "SBBASE.SYS", base, block, rate, ch, bits, edits
                    ), (base, block, rate, ch, bits)
                    n += 1
print(n, "selector/relocation/stack/preserved-register comparisons passed")
