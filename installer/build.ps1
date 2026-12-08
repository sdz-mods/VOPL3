# Assemble the shippable VOPL3 installer into installer/dist/.
# Source lives in installer/ (this script, SBPATCH.C, the .BAT/.REG/README);
# dist/ contains ONLY what you copy onto the Win98 machine and run.
$ErrorActionPreference = 'Continue'
$root = Split-Path $PSScriptRoot -Parent
$ow   = Join-Path $root 'tools\ow'
$env:WATCOM  = $ow
$env:INCLUDE = "$ow\h;$ow\h\nt"
$env:PATH    = "$ow\binnt64;$ow\binnt;$env:PATH"

$dist = Join-Path $PSScriptRoot 'dist'
New-Item -ItemType Directory -Force $dist | Out-Null

Push-Location $PSScriptRoot
try {
    # 1. build the patcher + the renderer-stopper (Win32 console, run on Win98)
    & wcl386.exe -q -bt=nt -l=nt SBPATCH.C
    if ($LASTEXITCODE) { throw "SBPATCH build failed ($LASTEXITCODE)" }
    Move-Item SBPATCH.EXE (Join-Path $dist 'SBPATCH.EXE') -Force
    Remove-Item SBPATCH.OBJ -ErrorAction SilentlyContinue

    # Optional PCM patcher uses the checked-in, reproducible delta header.
    & wcl386.exe -q -bt=nt -l=nt SBPCM.C
    if ($LASTEXITCODE) { throw "SBPCM build failed ($LASTEXITCODE)" }
    Move-Item SBPCM.EXE (Join-Path $dist 'SBPCM.EXE') -Force
    Remove-Item SBPCM.OBJ -ErrorAction SilentlyContinue

    & wcl386.exe -q -bt=nt -l=nt VOPLSTOP.C
    if ($LASTEXITCODE) { throw "VOPLSTOP build failed ($LASTEXITCODE)" }
    Move-Item VOPLSTOP.EXE (Join-Path $dist 'VOPLSTOP.EXE') -Force
    Remove-Item VOPLSTOP.OBJ -ErrorAction SilentlyContinue

    # 2. stage the driver + the four renderer builds + the control panel +
    #    licenses under their install names (INSTALL.BAT lets the user pick a
    #    renderer; the chosen one is installed as C:\VOPL3\VOPLSRV.EXE)
    Copy-Item (Join-Path $root 'vxd\vopl3.vxd')         (Join-Path $dist 'VOPL3.VXD')    -Force
    Copy-Item (Join-Path $root 'renderer\voplsrv.exe')  (Join-Path $dist 'VOPLSRV.EXE')  -Force
    Copy-Item (Join-Path $root 'renderer\voplfast.exe') (Join-Path $dist 'VOPLFAST.EXE') -Force
    Copy-Item (Join-Path $root 'renderer\vopldb.exe')   (Join-Path $dist 'VOPLDB.EXE')   -Force
    Copy-Item (Join-Path $root 'renderer\voplym.exe')   (Join-Path $dist 'VOPLYM.EXE')   -Force
    # VOPLDB.EXE is GPL as a whole (DBOPL is): its license text must travel
    # with it, so unlike the ones below this copy is not allowed to fail.
    # DOSBox's COPYING is LF-only - normalise to CRLF so Win98 Notepad reads it.
    $gpl = [IO.File]::ReadAllText((Join-Path $root 'dbopl\COPYING'))
    [IO.File]::WriteAllText((Join-Path $dist 'DBOPL-LICENSE.txt'), (($gpl -replace "`r`n","`n") -replace "`n","`r`n"))
    # ymfm's BSD license asks for its notice to travel with the binary
    # (VOPLYM.EXE) - not allowed to fail either
    $bsd = [IO.File]::ReadAllText((Join-Path $root 'ymfm\LICENSE'))
    [IO.File]::WriteAllText((Join-Path $dist 'YMFM-LICENSE.txt'), (($bsd -replace "`r`n","`n") -replace "`n","`r`n"))
    Copy-Item (Join-Path $root 'gui\voplcfg.exe')       (Join-Path $dist 'VOPLCFG.EXE')  -Force
    Copy-Item (Join-Path $root 'nuked-opl3\LICENSE')    (Join-Path $dist 'NUKED-OPL3-LICENSE.txt') -Force -ErrorAction SilentlyContinue
    Copy-Item (Join-Path $root 'nuked-opl3-fast\LICENSE') (Join-Path $dist 'NUKED-OPL3-FAST-LICENSE.txt') -Force -ErrorAction SilentlyContinue

    # MIDILIST.EXE (lists MIDI output devices, for the FM+MIDI [midi] device= setting)
    & wcl386.exe -q -bt=nt -l=nt (Join-Path $root 'tests\MIDILIST.C') winmm.lib '-fe=MIDILIST.EXE'
    if ($LASTEXITCODE) { throw "MIDILIST build failed ($LASTEXITCODE)" }
    Move-Item MIDILIST.EXE (Join-Path $dist 'MIDILIST.EXE') -Force
    Remove-Item MIDILIST.OBJ -ErrorAction SilentlyContinue

    # 3. copy the runtime text files, normalised to CRLF for DOS
    $runtimeTextFiles = @(
        'INSTALL.BAT', 'UNINSTALL.BAT', 'INSTALL.REG', 'UNINSTALL.REG',
        'MIDION.REG', 'FMSBEMUL.REG', 'FMFREE.REG',
        'RUNFAST.REG', 'RUNDB.REG', 'RUNYM.REG', 'VOPLCFG.REG',
        'README.TXT', 'PCM.TXT', 'VOPL3.INI'
    )
    foreach ($t in $runtimeTextFiles) {
        $src = Join-Path $PSScriptRoot $t
        $dst = Join-Path $dist $t
        $c = ([IO.File]::ReadAllText($src) -replace "`r`n","`n") -replace "`n","`r`n"
        [IO.File]::WriteAllText($dst, $c)
    }

    "=== shippable package: $dist ==="
    Get-ChildItem $dist | Select-Object Name,Length | Format-Table -Auto | Out-String
}
finally { Pop-Location }
