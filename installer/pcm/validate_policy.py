import json
import struct
import pefile
import random
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

meta = json.loads(Path("SBBASE-patch.json").read_text())


def run(
    base,
    kind,
    pos=1280,
    last=1280,
    age=10000,
    valid=1,
    rate=11025,
    ch=2,
    bits=8,
    chunk=128,
    size=4096,
    active=1,
    caller=True,
    highfreq=0,
    now=1000000,
    reloadmatch=True,
    size_match=True,
):
    p = pefile.PE("SBEXTEND.SYS")
    p.relocate_image(base)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(base, 0x10000)
    u.mem_write(base, p.get_memory_mapped_image())
    u.mem_map(0x1000000, 0x10000)
    u.mem_map(0x2000000, 0x1000)

    def put(a, *v):
        u.mem_write(a, struct.pack("<" + "I" * len(v), *v))

    put(base + meta["iat"], 0x2000000)
    u.mem_write(0x2000000, b"\xc2\x04\x00")
    ctx = [0] * 24
    ctx[1] = active
    ctx[5] = chunk
    ctx[12] = base + 0xA000
    ctx[13] = base + 0xA010
    put(base + 0x1740, *ctx)
    put(base + 0xA000, 0x800000 + pos, size - pos, 0)
    put(base + 0xA010, 0x800000, size)
    u.mem_write(
        base + 0x181C, struct.pack("<HHIIHHH", 1, ch, rate, rate * ch, 1, bits, 0)
    )
    # Actual SBEMUL WAVEFORMATEX layout used by trace bridge: bits at+18.
    u.mem_write(base + 0x1822, struct.pack("<H", ch))
    put(base + 0x1824, rate)
    u.mem_write(base + 0x182E, struct.pack("<H", bits))
    put(base + 0x1828, rate * ch)
    previous = (now - age) & 0xFFFFFFFFFFFFFFFF
    put(
        base + meta["state"],
        valid,
        last,
        0x800000 if reloadmatch else 0x900000,
        previous & 0xFFFFFFFF,
        previous >> 32,
        size if size_match else size + 1,
        0,
        0,
    )
    before_pcm = bytes(u.mem_read(base + 0xA000, 32))
    sp = 0x1008000
    returnto = base + 0x585B if kind == 8 and caller else base + 0x8000
    put(sp, returnto, base + 0x1740, 0, base + 0xA000)
    regs = [
        UC_X86_REG_EAX,
        UC_X86_REG_EBX,
        UC_X86_REG_ECX,
        UC_X86_REG_EDX,
        UC_X86_REG_ESI,
        UC_X86_REG_EDI,
        UC_X86_REG_EBP,
    ]
    initial = {r: 0x1000 + i * 0x111 for i, r in enumerate(regs)}
    for r, v in initial.items():
        u.reg_write(r, v)
    u.reg_write(UC_X86_REG_ESP, sp)
    u.reg_write(UC_X86_REG_EFLAGS, 0x246)
    calls = []
    stop = base + (0x6FF1 if kind == 2 else 0x1103)

    def hook(u, address, length, _):
        if address == 0x2000000:
            ptr = struct.unpack("<I", u.mem_read(u.reg_read(UC_X86_REG_ESP) + 4, 4))[0]
            put(ptr, 1193182, highfreq)
            u.reg_write(UC_X86_REG_EAX, now & 0xFFFFFFFF)
            u.reg_write(UC_X86_REG_EDX, now >> 32)
            u.reg_write(UC_X86_REG_ECX, 0xDEADBEEF)
            calls.append(ptr)
        if address in (stop, returnto):
            u.emu_stop()

    u.hook_add(UC_HOOK_CODE, hook)
    u.emu_start(base + (0x6FEC if kind == 2 else 0x10FE), base + 0x10000, count=300)
    supported = (
        active
        and 16 <= chunk <= 132
        and rate in (11025, 22050)
        and ch in (1, 2)
        and bits == 8
        and 4 * chunk <= size <= 65536
        and 0 <= pos < size
        and not highfreq
    )
    budget = max(chunk, (rate * ch * 18 // 1000 // chunk) * chunk)
    should_block = (
        (((pos + 128) // 256 - last // 256) % 16) > 1
        if (rate, ch, chunk, size) == (11025, 2, 128, 4096)
        else (pos + size - last) % size + chunk > budget
    )
    blocked = (
        kind == 2
        and supported
        and valid == 1
        and reloadmatch
        and size_match
        and age < 1193182 // 20
        and should_block
    )
    assert u.reg_read(UC_X86_REG_EIP) == (returnto if blocked else stop)
    assert bytes(u.mem_read(base + 0xA000, 32)) == before_pcm
    if blocked:
        assert u.reg_read(UC_X86_REG_ESP) == sp + 8 and u.reg_read(UC_X86_REG_EAX) == 0
        assert all(
            u.reg_read(r) == v for r, v in initial.items() if r != UC_X86_REG_EAX
        )
    else:
        assert u.reg_read(UC_X86_REG_ESP) == sp - 12
        assert u.reg_read(UC_X86_REG_EBP) == sp - 4
        assert all(
            u.reg_read(r) == v for r, v in initial.items() if r != UC_X86_REG_EBP
        )
        assert u.reg_read(UC_X86_REG_EFLAGS) == 0x246
    state = struct.unpack("<6I", u.mem_read(base + meta["state"], 24))
    if kind == 8 and caller and supported:
        assert state == (1, pos, 0x800000, now & 0xFFFFFFFF, now >> 32, size)
    return blocked


random.seed(740)
count = 0
for base in [0x10000, 0xC1230000]:
    for rate, ch, chunk, size in [
        (11025, 1, 64, 1792),
        (11025, 2, 128, 4096),
        (11025, 2, 128, 3552),
        (22050, 1, 127, 3552),
        (22050, 2, 128, 7072),
        (8000, 1, 64, 4096),
        (44100, 2, 128, 4096),
    ]:
        for i in range(60):
            pos = random.randrange(size)
            last = random.randrange(size)
            run(
                base,
                2,
                pos,
                last,
                random.choice([0, 10000, 59658, 59659, 100000, 2**32 + 100]),
                rate=rate,
                ch=ch,
                chunk=chunk,
                size=size,
                now=2**32 + 1000000,
            )
            count += 1
        for kind in [2, 8]:
            for kw in [
                dict(),
                dict(active=0),
                dict(valid=0),
                dict(bits=16),
                dict(caller=False),
                dict(highfreq=1),
                dict(reloadmatch=False),
                dict(size_match=False),
            ]:
                run(
                    base,
                    kind,
                    pos=128,
                    last=0,
                    rate=rate,
                    ch=ch,
                    chunk=chunk,
                    size=size,
                    now=2**32 + 1000000,
                    **kw
                )
                count += 1
print(count, "policy/timeout/wrap/bypass/register/stack/unchanged-DMA cases passed")
