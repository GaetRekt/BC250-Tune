# BIOS

*[Version française](BIOS.md)*

`bc250-tune` **never** touches the BIOS or the SPI flash. This page describes what can be set by
hand, and what a modded BIOS implies.

**In short**: everything that gains frames (GPU and CPU clocks, cores, CUs, VRAM carve-out) is set
from Linux, **without flashing**. A modded BIOS only brings 8 cores that survive a power cut (with
MeiMeiDXEv3, a patched SMU that keeps telemetry right, MastaG's kernel included), and memory
settings whose gain is tiny for a maximal risk. Recommendation: **keep the stock BIOS**,
unless you need something specific.

The board of [MESURES.en.md](MESURES.en.md) did get RescueMei's **MeiMeiDXEv3** BIOS, flashed with
AFU **without a programmer**, at its owner's request: the procedure followed is described below,
with its hashes. It worked; a failed flash would have left the board dead until a programmer was
at hand. Its 8 cores are described below
([8 cores through the MeiMeiDXEv3 menu](#8-cores-through-the-meimeidxev3-menu)).

## Identifying your BIOS

```sh
cat /sys/class/dmi/id/bios_version /sys/class/dmi/id/bios_date
ls /sys/firmware/efi/efivars | grep MeiMeiDXEv3    # MeiMeiDXEv3 drivers present?
```

`bc250-tune check` also shows whether the MeiMeiDXEv3 drivers are present and the state of their
ACPI injection.

A "P3.00" can be the stock image or a modded one keeping that number ("chipset menu",
MeiMeiDXE…). Two ways to find out without risk:
- look at the BIOS menus: a "Chipset" tab instead of "Security" points to the "chipset menu"
  image;
- read the chip with a programmer and compare its hash with the table below.

## Useful settings without flashing

Enter Setup with **Del** at boot. The stock BIOS has no Chipset tab.

1. **IOMMU: Disabled** (Advanced › CPU Configuration). It is unstable on this board (black screens,
   crashes). Then check: `dmesg | grep -i iommu`.
2. **Fan Control: Full Speed** for the whole testing period. A software curve stays frozen if
   Linux hangs; the BIOS keeps cooling. Afterwards: `Customize` **or** a software curve, never
   both.
3. **UEFI**, **CSM disabled**, **Secure Boot disabled** (needed for DKMS modules and patched
   kernels), network boot (PXE) disabled.
4. **CPU DC BTC: Auto.** This CPU voltage calibration option lives in the `AmdSetup` EFI variable,
   bytes `0x6F6` to `0x6F8`. The superkeka/bc250-sleep tool sets it to "enabled, 690 mV" and **does
   not restore it** on uninstall. `bc250-tune check` shows its state, and the `cpu` stage refuses
   to apply unless it is on Auto. To restore it: in the BIOS (if the menu is visible), or with a
   CMOS clear.
5. **VRAM carve-out**: without a modded BIOS, through the CMOS: `sudo bc250-tune apply vram <MiB>`.
   After a CMOS clear, check `mem_info_vram_total`: the factory value comes back.
6. **CMOS battery**: if settings reset at every power cut, replace the CR2032.

**Do not touch**:
- "Soundwire": the picture disappears, and it takes 20 min without the battery to get it back;
- the memory clock (450 MHz shown, internal value): the board refuses to boot;
- "Integrated Graphics" disabled: no more picture.

A DisplayPort → HDMI adapter can give a black screen in the BIOS. Use a direct DisplayPort monitor
for any BIOS work.

### What the stock BIOS does not have

Whatever some tutorials say, the stock BIOS has no GPU/CPU clock or voltage setting (all of it goes
through the SMU from Linux), no Above 4G/ReBAR, no C-states, no power limits. It does contain 1193
hidden AMD CBS questions (static analysis by zachshallbetter/bc250-platform).

### To avoid without flashing

Rewriting the `AmdSetup` EFI variable from Linux to change a hidden setting (method used by some
plugins): the effect is not proven on stock P3.00, the value is not read back, and a misplaced
value in a CBS setting read at boot can prevent the board from booting. A CMOS clear does not
necessarily reset the NVRAM.

## Modded BIOSes: at your own risk

| Image | What it unlocks | Risk | Known SHA-256 |
|---|---|---|---|
| Stock P3.00 (`BC250_3.00.ROM`) | — | reference | `07595ca3aecf8a4caa28a397b5298f3946a1b769f87b16f67adc369c3f69045c` |
| P3.00 "chipset menu" (`BC250_3.00_CHIPSETMENU.ROM`, TuxThePenguin0) | Chipset tab (NBIO, GFX: VRAM carve-out, CBS IOMMU) | the most proven; the Security tab disappears; useless for the carve-out alone | `48fbe5d366e6a56e2fdffdca848426216ba1f083610dab63db89d2f4e6c940b5` |
| MeiMeiDXE v3, BC250 logo (Forbidden-Darkness) | 8 cores before the OS, patched SMU (correct 8-core telemetry), fixed ACPI | rewrites the boot block; validate the 8 cores from Linux first | `8338bf61b70d706d2376e5e9a9702a894ad7855f9932f5a39b4a8336e6256b49` |
| MeiMeiDXE v3, no logo | same | same | `606a7a7f9ef8fb1c445d8ccfa9640de0339bfec5ab52969135a9e87d62028182` |
| RescueMei's **MeiMeiDXEv3** (`BC250_3.00_MeiMeiDXEv3.ROM`, xdelta patch over "chipset menu") | "MeiMeiDXEv3 Menu" (Advanced): chosen cores, ACPI injection, unlocked and patched SMU; Chipset tab kept | rewrites the boot block; no CU driver in this image | published MD5 `38b7f947d6d0fd7e296485524ccd8967`; recomputed SHA-256 `3d9828415dfdd41eb6c83d770ca04d2e552e371ec277123f05a6d689c9a24736` |
| cool-c0der "unlocked" v8 | 8 cores, 40 CUs, CBS, CPU boost on by default (3700 MHz, 1.33 V measured) | tested on a single board; a memory profile froze at idle | — |
| P5.00_clv ("death") | everything (ReBAR, PXE, debug, GDDR6 timings) | no public hash, broken ReBAR and USB reported, easy to brick | — |
| P4.00 | — | 3D applications crash (bc-250.com wiki) | — |

Hashes come from elektricM's documentation, awesome-bc250 and movacx/bc250-control-center's
catalogue. For the P3.00 "chipset menu" they were cross-checked by three sources and recomputed.
**An image whose hash is in no public list is not flashed**, even if it circulates in a chat group
with an appealing description.

The images are not redistributed in this repository (proprietary licences).

### If a flash is decided anyway

**Safest: have a 3.3 V programmer at hand and know how to connect it, before you start.**
Without one, a failed flash leaves the board dead until you get one.

- **Programmer**: CH347, or a Raspberry Pi Pico running `serprog`. The unmodified black CH341A
  drives its data lines at 5 V: avoid it. The SOIC-8 clip works poorly on this board: connect to the
  **J4004 header** (1 = VCC, 2 = GND, 3 = CS, 4 = SCLK, 5 = MISO, 6 = MOSI; 7 and 8 unused; ">" mark
  or square pad = pin 1).
- **Chip**: `BIOS_A1`, 16 MiB (Winbond W25Q128JVSQ or Macronix MX25L12835F/12873F). **Never**
  `SIO1_R` (512 KiB, the Super I/O firmware: flashing it kills it). If flashrom detects a 512 KiB
  chip, stop.
- **Before**: read the chip **twice**, compare, and keep the copy off the board. Check the image's
  SHA-256 and its exact size: 16,777,216 bytes.
- **Software flash** (board that boots), from the UEFI shell:
  `AfuEfix64.efi <image> /P /B /N /K /RLC:E /CLRCFG`. The boot block is rewritten. Use a direct
  DisplayPort monitor. **Never cut power**: wait 15 min if everything looks frozen.
- **After**: clear the CMOS (CLRCMOS1 jumper on pins 2-3 for ~20 s, or battery out for 60 s), check
  that the clock was reset, then redo the settings: IOMMU, fan, VRAM carve-out.
- **Recovery**: power unplugged and capacitors drained, programmer on J4004; erase, write the saved
  image, verify (`flashrom -v`), unplug the wires, power on.
- **Forbidden**: `Smokeless_UMAF` (permanent damage reported), any write to `$KDB`.

### Procedure followed: MeiMeiDXEv3 through AFU, without a programmer

No image is provided here: rebuild it from its sources and check the hashes.

1. **Base image**: `BC250_3.00_CHIPSETMENU.ROM` from the GitLab repository
   [TuxThePenguin0/bc250-bios](https://gitlab.com/TuxThePenguin0/bc250-bios), MD5
   `d298267029fbbe9d29b0bfa0db5fbf9e`, SHA-256
   `48fbe5d366e6a56e2fdffdca848426216ba1f083610dab63db89d2f4e6c940b5`.
2. **Patch**: [RescueMei/BC250-DXEv3-BIOSMOD](https://github.com/RescueMei/BC250-DXEv3-BIOSMOD)
   (commit `bce5383`, MIT licence), `Patch/` folder: the xdelta file (MD5
   `0eb8aef4e99409c406b615bb57c2f6e0`) and `ApplyDeltaPatch.sh` (needs `xdelta3`), which checks the
   base image then the result: `BC250_3.00_MeiMeiDXEv3.ROM`, MD5
   `38b7f947d6d0fd7e296485524ccd8967`, 16,777,216 bytes.
3. **Backup**: chip read by flashrom from Linux (`internal` programmer, `-r` read; flashrom may ask
   for `laptop=this_is_not_a_laptop` and the chip name, `-c`) **twice**, both files compared
   (`cmp`), size of 16,777,216 bytes checked, copy kept off the board.
4. **Tools on the ESP**: a UEFI shell, `AfuEfix64.efi` (the one from the Forbidden-Darkness kit,
   SHA-256 `a21bab5c87e80676d06b44716a93251f9961316ab6ad4d242b3b247586120d9a`) and the image,
   copied to the EFI partition. A boot entry for the shell, picked for **one** boot only with
   `efibootmgr --bootnext` (BootNext): later boots go back to Linux without touching anything.
5. **Flash** from that shell: `AfuEfix64.efi BC250_3.00_MeiMeiDXEv3.ROM /P /B /N /K /RLC:E /CLRCFG`.
   Direct DisplayPort monitor; never cut power during the write.
6. **After** (`/CLRCFG` clears the settings): in Setup, Chipset › GFX: IGC "Forces", UMA
   "UMA_SPECIFIED", size 512M (or the one you choose); then IOMMU and fan as above. Then remove the
   shell's boot entry and files from the disk.
7. **Check**: `bc250-tune check` (MeiMeiDXEv3 drivers present, VRAM carve-out), and the kernel log.

The "MeiMeiDXEv3 Menu" picks the cores (driver rules: an even count when both CCXs are active, at
least one core on the first CCX), the ACPI injection and the patched SMU. The CU driver
(RescueMei/BC250-DXEv3-CU-Unlock) is **not** in this image: the `MeiMeiDXEv3CuVar` variable does
not exist there, and `bc250-tune` reads it if it appears.

### 8 cores through the MeiMeiDXEv3 menu

Done on the board of [MESURES.en.md](MESURES.en.md): all 16 threads without errors, correct
telemetry. The cores are then set in the BIOS; the `bc250-tune` `cores` stage is refused on this
BIOS.

**Settings** (Advanced › MeiMeiDXEv3 Menu):
- **ACPI Patch: Enabled**: the BIOS's CPU tables, cpufreq and cpuidle on all 16 threads. The
  `acpi` stage becomes useless and is refused.
- **SMU Unlock: Enabled.**
- **SMU Reporting Patch: Enabled**: without it, telemetry is wrong with 8 cores (temperatures
  included).
- **Core Unlock: All Cores.** Choices: Disabled, All Cores, or Custom with "Individual Core
  Options" to leave a faulty core off (driver rules above).

**Careful procedure**, one thread at a time, to know which one freezes if one is faulty:

1. Before changing the BIOS, limit Linux to a single thread on the next boot. With Limine on
   CachyOS, a `.conf` file in `/etc/limine-entry-tool.d/` containing
   `KERNEL_CMDLINE[default]+=" maxcpus=1"`, then `sudo limine-update`.
2. Set the menu as above and boot. Only thread 0 is online.
3. For each thread `N` (0 to 15), first write a marker to disk, then bring the thread online and
   load it alone:
   ```sh
   echo "$N" | sudo tee /var/tmp/thread-under-test && sync
   echo 1 | sudo tee /sys/devices/system/cpu/cpu$N/online    # not for thread 0, already online
   stress-ng --cpu 1 --taskset "$N" --cpu-method all --verify -t 45s
   ```
   After a freeze, the marker names the faulty thread. Run again to check it is the same one, then
   leave its core off with Custom.
4. All together: `stress-ng --cpu 16 --cpu-method all --verify -t 5m`, watching Tctl, the CPU VRM
   and the 12 V.
5. Remove the `maxcpus=1` file, `sudo limine-update`, reboot.
6. Revalidate the CPU setting (`sudo bc250-tune validate --stage cpu --load cpu`): voltage droop
   grows with 8 cores.

**C3 state: turn it off.** This BIOS's ACPI tables publish the POLL, C1, C2 **and C3** idle
states, and the kernel uses C3. That is the state e-tho/bc250-acpi-fix removed because it freezes
this board. Add `processor.max_cstate=2` to the kernel command line the same way
(`KERNEL_CMDLINE[default]+=" processor.max_cstate=2"` in a file kept in
`/etc/limine-entry-tool.d/`, then `sudo limine-update`). Then check:
`cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name` must give POLL, C1, C2. `bc250-tune check`
warns as long as C3 is published without that limit.

**ACPI errors at boot**: `Could not resolve symbol [\_PR.C00C]` to `[\_PR.C00F]`. No effect seen:
threads 12 to 15 do have cpufreq and cpuidle
(`ls /sys/devices/system/cpu/cpu15/cpufreq /sys/devices/system/cpu/cpu15/cpuidle`).

## Wake and sleep

- **S3** sleep is not reliable on this board (firmware hangs at 54–102 W, beyond the OS's control,
  reported by bc250-sleep). Only `s2idle` exists.
- Wake-on-LAN from power-off (S5) is not reliably documented. A risk-free lead to try: RTC wake,
  `rtcwake -m off -s 60`.
