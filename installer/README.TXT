VOPL3 - OPL3 FM emulation for Windows 98/ME
===========================================

For Windows 98/ME. Adds OPL3 FM synthesis (Nuked OPL3, DOSBox's DBOPL or
ymfm) to DOS boxes,
coexisting with Microsoft's SBEMUL - the standard Win98 DOS Sound Blaster
emulation, which gives digital audio + MIDI but NO FM. The OPL3 audio plays
through the normal Windows audio output (waveOut), so its output is not tied
to any particular sound card.

VOPL3 is meant for systems whose audio hardware has no FM synthesizer of its
own and rely on SBEMUL. If your sound card already provides hardware OPL3/FM
(e.g. some Yamaha YMF7xx cards), DOS FM already works through the card and its
driver usually owns ports 388-38B itself - in that case you do NOT need VOPL3.
If you still want VOPL3's MIDI routing on such a card, choose FM = Left free
(see CHOICES).

INSTALL
  Run INSTALL.BAT from Windows (in an MS-DOS Prompt / DOS box), from the folder
  that contains these files. It:
    - installs VOPL3.VXD (C:\WINDOWS\SYSTEM, loads at boot),
    - installs the renderer (C:\VOPL3, autostarts at login) - all four
      OPL3 emulator builds. If VOPL3 plays FM, you choose the one to start
      with (switch any time in the control panel):
        1 = Nuked OPL3 (reference, the most accurate),
        2 = Nuked OPL3 fast (same output as 1, about half the CPU use -
            recommended, especially on slower machines),
        3 = DOSBox DBOPL (DOSBox's emulator: a small fraction of the CPU
            use of 1 or 2, but less accurate),
        4 = ymfm (MAME's emulator: about the CPU use of 2),
    - installs the control panel (C:\VOPL3\VOPLCFG.EXE; you choose whether
      it starts with Windows, minimized to the system tray),
    - asks who handles the FM ports and the MIDI ports (see CHOICES below),
    - sets up SBEMUL so it leaves the chosen ports alone (keeps its
      digital sound): FM through SBEMUL's own SoftFM registry setting, MIDI
      by patching SBEMUL.SYS (see ABOUT THE SBEMUL PATCH).
  Then REBOOT.

  If it says SBEMUL.SYS is "in use", finish that one step from MS-DOS mode
  (Start > Shut Down > Restart in MS-DOS mode), change to this folder and run:
      SBPATCH.EXE C:\WINDOWS\SYSTEM32\DRIVERS\SBEMUL.SYS <groups>
  where <groups> is what the installer printed: fm, midi, or fm midi
  (SBPATCH.EXE ... none gives back everything SBPATCH had moved).

USE
  After reboot the renderer starts automatically. In your DOS game set
  Sound FX = Sound Blaster, and Music = AdLib (or OPL3) or General MIDI,
  depending on what you chose. You then get the music AND digital sound
  effects (via SBEMUL) at the same time.

  Slow CPU and a game slows down (graphics and music together)? Some games
  time their frames on the VGA's vertical retrace and miss frames while the
  renderer is busy. Install renderer 3 (DOSBox DBOPL): it takes several
  times less CPU than the others. Games that time themselves off the timer
  (e.g. Doom, Duke Nukem 3D) aren't affected. This isn't particular to
  VOPL3: any background program busy on a slow machine slows such a game
  the same way.

CHOICES (asked by INSTALL.BAT)
  FM - the AdLib/OPL3 ports 388-38B and the Sound Blaster FM ports 2x8/2x9
  (base+8/+9, see ABOUT THE SBEMUL PATCH):
    VOPL3 (recommended)  SBEMUL is steered away from these ports, and VOPL3
                         traps them and synthesizes the music.
    Left free            SBEMUL is steered away from these ports, and VOPL3
                         does not trap them either: nothing claims them, so
                         they are free for anything else that uses them.
    SBEMUL               left as stock: games detect an AdLib, but AdLib
                         music is silent.
  MIDI - the MPU-401 ports 330/331:
    VOPL3 (recommended)  SBEMUL is steered away from these ports, and VOPL3
                         routes DOS-game MIDI to any device (see MIDI below).
    SBEMUL               left as stock: MIDI plays on the Microsoft GS
                         Wavetable synth.
  Leaving both to SBEMUL is not offered - VOPL3 would have nothing to do.
  To change your choices later, just run INSTALL.BAT again.

CONTROL PANEL (VOPLCFG.EXE)
  A small tray app for configuring and watching VOPL3 - no reboot needed:
    - pick the MIDI output device, pick the sound device the FM plays on and
      set the FM volume; Apply saves them to VOPL3.INI and the running
      renderer picks them up immediately,
    - pick the OPL3 emulator; Apply restarts the renderer as that build
      (and makes it the one that starts with Windows). A game playing FM
      music at that moment loses the instruments it had loaded, so its music
      may stay silent or sound wrong until it loads new ones: switch between
      games, or restart the music,
    - shows engine status (renderer/backend, FM playing/idle, priority,
      MIDI bridge + synth state), driver + renderer revisions, and the same
      debug counters VOPLSTAT prints.
  Minimize hides it to the system tray; the X button exits it. Everything
  works exactly the same with the control panel not running - it is a
  convenience, not a required part.

FM VOLUME
  The FM music volume is easiest to change in the control panel (applies
  live). It is stored in C:\VOPL3\VOPL3.INI (volume=<percent>, default 200,
  max 400). 100 is the OPL3 chip's authentic digital level, which sounds
  quiet next to SBEMUL's digital sound.

SOUND OUTPUT DEVICE
  With more than one sound card in the machine, the control panel picks which
  one the FM plays on (Apply reopens the output right away). This covers the
  FM only - DOS MIDI goes wherever the MIDI output device points (see MIDI
  below). It is stored in VOPL3.INI by name (device=<sound card>, empty =
  whatever Windows plays on); a card that is no longer installed falls back to
  the default device rather than leaving the FM silent.

TUNING (advanced - C:\VOPL3\VOPL3.INI, see the comments in the file)
  buffer=<ms>     audio buffering depth, default 160 (range 40-960). Raise
                  it (e.g. 480) if FM audio stutters in a regular pattern on
                  your sound driver; costs some FM latency. Applied at
                  renderer start.
  timerres=<ms>   timer resolution the renderer asks Windows for (default 5,
                  range 1-20). Windows 9x on its own wakes a waiting program
                  only about every 55 ms, which would make MIDI arrive in
                  audible clumps; FM does not depend on it. Do NOT set 1:
                  at 1 ms Windows runs the PC timer at 1000 Hz machine-wide
                  and some DOS games hang before they start. Applied at
                  renderer start.
  rate=<hz>       output sample rate: 11025, 16000, 22050, 32000, 44100
                  or 48000 (default; any other value counts as 48000). With
                  the Nuked and ymfm builds the OPL3 engine always runs at
                  the chip's native 49716 Hz and is resampled to this rate,
                  so its CPU use is the same at any rate (DBOPL computes
                  directly at this rate). 44100 can spare Windows a
                  sample-rate conversion on 44.1 kHz-native hardware.
                  Applied at renderer start; falls back to 48000 if the
                  driver refuses it.
  priority=...    auto (default) = realtime only while producing audio;
                  realtime = hold realtime always (pre-A04 behaviour);
                  normal = never raise (diagnostic).
  idleclose=<s>   release the sound device after this many seconds of FM
                  silence instead of streaming silence; 0 = never (default),
                  otherwise 5-3600. Taken back automatically when a game
                  plays FM again. Leave at 0 unless you have a reason (e.g.
                  data corruption during file transfers between drives on
                  some VIA chipsets). Applies live.

MIDI (if you chose MIDI = VOPL3 at install)
  Without VOPL3, DOS-game MIDI plays through SBEMUL's fixed synth (Microsoft
  GS Wavetable). With MIDI = VOPL3, VOPL3 takes over MPU-401 MIDI and sends
  it through the Windows MIDI Mapper - by default the same GS synth, so
  nothing changes until you pick another device. It can play on ANY
  installed synth or device - a software synth (Roland VSC, Yamaha S-YXG50,
  ...), a hardware wavetable, or an external module on a MIDI interface.
    - Pick the target in the VOPL3 control panel (VOPLCFG.EXE - easiest,
      applies live), in Control Panel > Multimedia > MIDI, or in
      C:\VOPL3\VOPL3.INI  [midi] device=  (65535 = MIDI Mapper (default), or a
      device index). Run MIDILIST.EXE to list devices and their indices.
    - This replaces SBEMUL's MIDI; with MIDI = SBEMUL it is left untouched.

MPU-401 INTELLIGENT MODE (on by default, no interrupt)
  Every General MIDI game from about 1991 on drives the MPU-401 in its simple
  "UART" mode, which VOPL3 has always emulated. Some older titles - Sierra's
  SCI era and its contemporaries, usually with an MT-32 - never switch to
  UART and talk to the card in intelligent mode instead; they are SILENT
  without it. VOPL3 emulates that too, and does so out of the box.

    [midi]
    intelligent=1     1 = also emulate the card's sequencer (the default)
                      0 = UART only, exactly as releases before A09
    irq=0             0 = answer and keep time, but never interrupt (default)
                      3-15 = also raise that interrupt

  Why no interrupt by default: taking an interrupt line is not free. While
  VOPL3 holds one, real interrupts on it are acknowledged and discarded
  instead of reaching whoever was using them.
  ONLY SET THIS TO A LINE NOTHING ELSE USES. Windows will hand over an IRQ
  one of its own drivers is using: setting 7 on a machine whose HD-Audio is
  there hangs the boot. VOPL3 refuses a line that looks busy and stays
  polled instead - but that check only knows whether a line is unmasked, not
  whether anything actually fires on it, so it sometimes refuses a line that
  would have worked. [midi] irqforce=1 overrides it.
  If you do that, watch the control panel: "<< HW IRQ xN" means real
  interrupts are arriving on the line VOPL3 holds, and each was taken from
  whatever device sent it. Forcing IRQ 9 where ACPI lives swallowed 16 of them
  in one boot. If the counter moves, set it back and reboot.

  The IRQ, when you use one, MUST match what the game is configured for, and
  it cannot be 2: Windows does not hand out the cascade line, and the BIOS
  redirection that makes a card jumpered to "IRQ 2" work on real hardware
  does not happen inside a DOS box. Set the game to 9 instead.

  intelligent= takes effect when the renderer next starts; irq= needs a
  reboot, because the interrupt is claimed for the whole Windows session.

  To see which way a game actually drives the card - they differ, and sound
  alone does not tell you - set [gui] mpulog=1 and leave the control panel
  running (the tray is fine). It writes C:\VOPL3\VOPLMPU.LOG: the mode, the
  commands the game sends, and whether the card's own sequencer is being
  used. The same line is shown in the control panel window.

UNINSTALL
  Run UNINSTALL.BAT (restores the original SBEMUL.SYS, removes VOPL3), reboot.
  A copy is installed as C:\VOPL3\UNINSTALL.BAT, so removing VOPL3 later
  does not need this package. A running batch file cannot delete itself, so
  after the reboot C:\VOPL3 holds only the uninstaller - remove the folder
  by hand if you want it gone.

OPTIONAL EXPERIMENTAL DIGITAL-AUDIO WORKAROUND
  INSTALL.BAT also offers Keep current / Enable / Disable for a separate
  SBEMUL PCM workaround. It addresses choppy/repeated DOS sound effects by
  adjusting packet sizes and pacing consumption against DMA-count queries.
  It is NOT required for VOPL3, and does not change FM/MIDI routing.

  Only the exact tested 4.10.2222 image (stock or VOPL3 ports) is accepted
  by full-image SHA-256 checks, apart from known ports and PE checksum.
  4.10.2223, SB16 patches and other modifications are refused. This does
  not restrict the separate FM/MIDI patcher described below.

  Tested: 11/22 kHz 8-bit mono/stereo streaming and Doom on Dell M4800,
  WDMHDA 0.27. Not a universal fix; broader game/hardware testing is needed.
  Keep current leaves the existing state alone. No automatic enable.
  SBPCM.EXE is copied to C:\VOPL3 for status/on/off without reinstalling.
  Off preserves current FM/MIDI settings. Restart after a change.
  Read PCM.TXT for commands, scope, backups and recovery details.

ABOUT THE SBEMUL PATCH
  SBEMUL claims its FM ports only to fake AdLib *detection* - it makes no FM
  sound. These are the AdLib ports 388-38B and the Sound Blaster's own FM
  ports at base+8/+9, where "base" is the Sound Blaster's I/O address (the A
  value in BLASTER, normally 220, so 228/229). And it tears down its entire
  emulation when another driver takes 388 (or the MIDI ports).
  FM: SBEMUL has its own registry setting for this, SoftFM (in
  HKLM\Software\Microsoft\Multimedia\WDMAudio\SBEmulator). With SoftFM=1
  it leaves the AdLib ports 388-38B and the Sound Blaster's FM ports at
  base+8/+9 (228/229 at base 220) alone, and keeps its digital sound.
  INSTALL.BAT sets it when FM = VOPL3 or left free, and removes it when
  FM = SBEMUL. With FM = VOPL3, VOPL3 then traps both groups - base+8/+9
  for every SB base (220/240/260/280), so it needs no base setting - as a
  real Sound Blaster answers with the same chip at both. Some games (e.g.
  those using the DiamondWare Sound ToolKit) look for the FM chip at
  base+8 first and only fall back to 388 if nothing answers.
  MIDI: SBPATCH.EXE changes the MPU-401 port entries (330/331) inside your
  own SBEMUL.SYS to unused ports and fixes the PE checksum, so SBEMUL keeps
  its digital sound and leaves the MIDI ports alone. SoftFM is known to work
  on SBEMUL 4.10.2222 (98SE) and 4.10.2223 (the Q269601 hotfix); on any
  other SBEMUL build SBPATCH also moves the FM port entries (388-38B), as a
  fallback in case that build doesn't read SoftFM. SBPATCH:
    - locates each port table by byte pattern, required to match exactly
      once (works across W98 builds, refuses unrecognised files),
    - gives ports back to SBEMUL when you reinstall with different choices
      (e.g. MIDI = VOPL3 reinstalled as MIDI = SBEMUL), and gives back the
      FM ports an earlier VOPL3 version had moved where SoftFM now does it,
    - tolerates files modified by other patches (e.g. the SB16-enable
      patch): a stale PE checksum only warns, and the patched file gets a
      correct checksum written back,
    - backs up the original as SBEMUL.SYS.orig,
  No Microsoft binary is redistributed - your own file is patched in place.

FILES
  INSTALL.BAT / UNINSTALL.BAT   installer / uninstaller
  INSTALL.REG / UNINSTALL.REG   registry entries (incl. SBEMUL's SoftFM)
  MIDION.REG                    MIDI = VOPL3      (applied if chosen)
  FMSBEMUL.REG                  FM = SBEMUL, SoftFM removed (applied if chosen)
  FMFREE.REG                    FM = left free    (applied if chosen)
  RUNFAST.REG / RUNDB.REG /     start Nuked-fast / DBOPL / ymfm instead of
  RUNYM.REG                     Nuked OPL3 (applied if chosen)
  VOPLCFG.REG                   control-panel autostart (applied if chosen)
  SBPATCH.EXE                   the SBEMUL.SYS patcher
  SBPCM.EXE / PCM.TXT           optional PCM patcher and instructions
  MIDILIST.EXE                  lists MIDI output devices (for MIDI = VOPL3)
  VOPL3.VXD                     OPL3 (+ optional MPU-401 MIDI) port-trap VxD
  VOPLSRV.EXE                   renderer, Nuked OPL3 backend (LGPL 2.1)
  VOPLFAST.EXE                  renderer, Nuked-OPL3-fast backend (LGPL 2.1)
  VOPLDB.EXE                    renderer, DOSBox DBOPL backend (GPL v2 or
                                later - see DBOPL-LICENSE.txt; its source is
                                with VOPL3's, at the project's GitHub page)
  VOPLYM.EXE                    renderer, ymfm backend (BSD 3-clause - see
                                YMFM-LICENSE.txt)
                                (all four are installed; you pick which runs)
  VOPLCFG.EXE                   control panel / tray app (see above)
  VOPLSTOP.EXE                  stops the running renderer/control panel
                                (used by INSTALL.BAT on reinstall)
  VOPL3.INI                     renderer settings (FM volume, MIDI device)
  DBOPL-LICENSE.txt             the GNU GPL v2, which covers VOPLDB.EXE
  YMFM-LICENSE.txt              ymfm's license (BSD 3-clause), for VOPLYM.EXE
