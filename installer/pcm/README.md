# Optional SBEMUL PCM workaround v1

This directory preserves the **hardware-tested payload source** and its
reproducible generation. Ordinary VOPL3 builds compile `../SBPCM.C` with the
checked-in `../PCM_DATA.H`; the target needs no Python, NASM, or diagnostic WDMHDA.
See [user-facing scope and recovery instructions](../PCM.TXT).

## Reproduce the delta

Requires Python 3, `pefile`, NASM on PATH, and a **private** copy of the exact
supported Microsoft SBEMUL 4.10.2222 driver. Do not commit the driver or generated
SYS files. Known stock/VOPL3 port variants and any PE checksum are normalized;
all other bytes must match. No internet access is needed for generation.

From the repository root:

```powershell
python installer/pcm/generate.py C:\private\SBEMUL.SYS --output tools/pcm-test
```

This runs `build_base.py` (HAL QPC import and `sbextended.asm` hooks) then
`build_selector.py` (64/128/original packet selector clones and relocations).
The selector edit recipes are in `selector64.json` and `selector128.json`.
It must reproduce the validated VOPL3-port driver SHA-256:

`3962feeae00ac538733efff9b4805a3c50fc4b5aaf6c0a06b8a95d504d0412ee`

It then emits a reversible delta into `PCM_DATA.H`: modified original bytes,
the appended payload, and SHA-256 fingerprints of both canonical images.
The exact validated pre-PCM VOPL3-port input has SHA-256:

`3db24184bdf265c772d029e0b7dc86da82a8d5308e53a0376a03df05ce8de677`

These are complete-file provenance hashes; the runtime canonical fingerprints
in the header intentionally differ because ports/checksum are normalized.
No complete Microsoft driver is included in this repository/package.

## Mechanism and limits

The two scheduling hooks target exact internal routines in the identified
image, preserving displaced instructions and registers. A recognized DMA-count
read records ring position, address/size and 64-bit QPC time. The worker limits
how far consumption can advance after that observation. The proven Doom
11025-stereo/4096-byte-ring profile retains its block-boundary rule; other
eligible tested profiles use an 18 ms budget. A 50 ms stale-query timeout,
changed ring identity/size or unsupported format bypasses the gate. There is
no busy wait, sample rewrite, new independent DMA position or WDMHDA-specific hook.

Packet selection changes only nominal 11025/22050 Hz, 8-bit mono/stereo formats.
11025 mono selects nominal 64-byte chunks; the other three select 128-byte
chunks. Original alignment may produce smaller chunks. Other formats dispatch
to the relocated original selector. The added code's relocation records are
included. The 22050-stereo queue-capacity limitation (~93 ms) remains documented;
this is an experimental compatibility workaround, not a universal scheduler.

## Validation

Host patcher tests (Windows, Open Watcom build and `pefile`):

```powershell
.\installer\build.ps1
python tests/host/test_sbpcm.py C:\private\SBEMUL.SYS
```

These exercise all stock/moved FM/MIDI combinations, repeated enable/disable,
composition with the existing port patcher, exact tested output identity,
unknown/damaged inputs, stale checksum repair, transaction leftovers, backup
failure and locked-file refusal. They never operate on live system files.

Instruction tests additionally require the Python `unicorn` package. After
generation above:

```powershell
Push-Location tools/pcm-test
python ../../installer/pcm/validate_policy.py
python ../../installer/pcm/validate_selector.py
Pop-Location
```

The policy tests cover 1064 cases, including counter wrap, bypass, preserved
registers/stack and unchanged DMA state. Selector tests compare 224 cases at
two image bases against original selectors with the explicit size edits.

Hardware evidence (2026-12-08): 14 synthetic captures with exact active source
bytes and no sustained internal WDMHDA zero runs, plus two Doom demos/six clean
pistol references. Read-only capture hooks verified the same standalone policy,
with WDMHDA-side scheduling disabled. Those hooks are **not** part of this payload.
The standalone driver then booted with official WDMHDA 0.27 and completed the Doom
demo. Broader games, machines, long loaded sessions and single-cycle/pause/resume
still need validation.

Installer utility validation: the Open Watcom `SBPCM.EXE` also enabled and
removed the patch on a disposable driver copy under Windows 98 (boot270),
reproducing the exact expected hashes in both directions. Its read-only status
command accepted the active patched driver; that driver was not replaced.
The full installer was not rerun on the development machine.

## Runtime file handling

`SBPCM path on|off|status` hashes the entire image after checking/normalizing the
known FM/MIDI tables and clearing the PE checksum. Unknown images are refused
before writing. It applies the delta in memory, checks the opposite fingerprint,
preserves current ports, and recalculates the checksum. On/off are idempotent.
Status is read only. The first pre-change `.pcm-backup` is never overwritten.

It stages and flushes `.pcm-new`, renames the old file to `.pcm-old`, then installs
the new file. On failure it tries to restore the old name. These are Win98
renames, **not an atomic power-loss-safe replace**. Leftover transaction files
cause refusal and must be inspected. The inverse delta removes PCM without
restoring stale FM/MIDI choices from a backup. The separate `SBPATCH.EXE` and
its `.orig` backup remain responsible for port routing.
