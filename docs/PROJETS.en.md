# Community projects reviewed

*[Version française](PROJETS.md)*

Review done in December 2026, read-only: no script, Makefile or installer from these repositories
was run. `file:line` references point to the commit read. Issues were read on each repository's
public page.

The starting list had 22 entries, one of them duplicated (MastaG/linux-cachyos-bc250 twice): 21
distinct repositories. Eight more, found along the way, follow.

**Verdicts**: *reuse* (method or dependency kept), *partly* (only a part, rewritten), *ideas only*
(nothing copyable, often for lack of a licence), *avoid*.

## Table

| Repository | Method | Verdict | Licence |
|---|---|---|---|
| MastaG/linux-cachyos-bc250 | patched kernel and Mesa | reuse (path B, by hand) | GPL-2.0 |
| redbeard1083/bc250-toolkit | install script | ideas only | none |
| bc250-collective/bc250_smu_oc | SMU (queue 3) | partly | MIT |
| e-tho/bc250-acpi-fix | ACPI tables via initrd | **reuse** (v1.1.1, bundled) | MIT |
| WinnieLV/bc250-cu-live-manager | live GPU registers (umr) | avoid | none |
| movacx/bc250-control-center | full application, tested bounds | reuse (bounds and methods) | MIT |
| rimidalv333/longshot-oberon | port for a jailbroken PS5 | avoid (off-topic) | GPL-3.0 |
| rw-r-r-0644/bc250-smu-unlock | SMU exploit | avoid (documented expert option) | MIT |
| Hexxeh/bc250-vrm-dkms | regulator hwmon module | **reuse, prerequisite** | GPL-2.0 |
| GabriWar/bc250-core-cu-unlock | SMU `0x98`, BIOS, kernel | partly | MIT (except `bios/`) |
| kalpakprod/awesome-bc250 | documentation | partly | CC BY-SA 4.0 / MIT |
| Necrosiak/bc250-toolkit-decky | root Decky plugin | partly (logic only) | BSD-3-Clause |
| fanoush/bc250_memcfg | CMOS (memory structure) | partly (`UMA_SIZE`, rewritten) | MIT |
| superkeka/bc250-sleep | S3 sleep, EFI variable, modules | avoid (ideas) | GPL-2.0-only |
| L33TDUDE/BC250-safe-core-unlock | careful core unlock | partly, best base for cores | MIT |
| raphaeltournafond/bc250-themes | USB screen themes | partly (measurement method) | GPL-3.0 |
| Dkhanas/bc250-power-controller | Pico build + script | ideas only | none |
| simpmix/bc250-encoding-decoding-fix | software VA-API | avoid (separate streaming option) | GPL-3.0-only |
| MastaG/bc250-emulators | emulator packages | partly (documented settings) | none |
| tmlivergood-prog/bc250-taskmgr | task manager | avoid | none |
| Snk-B/bc250-packages | binary packages | avoid | undeclared |
| isaacalvex/BC250-Beach-Setup | Kyty helper | avoid (diagnosis idea) | none |

---

## The 21 listed repositories

### MastaG/linux-cachyos-bc250
- **What it does**: pacman repository (packages built by GitHub Actions) with a patched CachyOS
  kernel, a patched Mesa, three Protons with FSR4/OptiScaler and side packages.
  - `0010-cyan-skillfish-sclk-range.patch:9-12`: SCLK range 350–2230 MHz, VDDC unchanged
    (700–1129 mV).
  - Same patch, `:94-146`: voltage raised before the clock, clock lowered before the voltage.
  - `0011-bc250-40cu-unlock.patch:47-95` and `0029-bc250-cc-wgp-mask.patch`: 40 CUs when amdgpu
    loads, globally or per WGP. Off by default.
  - `0021-bc250-vrm-memory-hwmon.patch`: `bc250_vrm` (loaded) and `bc250_memory` (off).
  - `0001`–`0004`: correct `gpu_busy_percent`, 6- or 8-core SMU table.
  - `0044-bc250-dynamic-uma-scanout.patch`: `bc250_dynamic_uma` against `Failed to pin framebuffer`
    at 512 MiB.
  - Features used by Kyty (end-of-pipe interrupts, TLB flushes).
- **Gains**: async compute in Cyberpunk, "+10 to 15 fps" (README:242), +20 to 25 % according to
  DryhoppedIPA; mesh shaders; 2230 MHz.
- **Risks**:
  - a GPU reset does not recover (#15, #23, #24);
  - regressions (#26 hangs, #38 RDR2 corruption); the 7.4 rebase is marked "Not run on a board";
  - unsigned packages (`Optional TrustAll`);
  - GPU VRM from 92 to 120 °C in 80 s at 2230 MHz (docs/AI.md:292);
  - wrong telemetry with 8 cores without a patched SMU (`0001…:115-127`);
  - some boards need +25 mV with async compute (README:245).
- **Reversibility**: good. Keep `linux-cachyos` as a fallback; the repository keeps the 3 previous
  builds of each package.
- **Maintenance**: very active (several builds a day); 7 open issues.
- **Verdict**: reuse as path B, installed by hand, kernel then Mesa, without the meta-package. The
  `bc250-fixes` package edits the boot configuration and uninstalls `steamos-manager` from a pacman
  hook. Only its sysctl and tmpfiles settings are reused (`kyty-mem` stage, values rewritten).

### redbeard1083/bc250-toolkit
- **What it does**: a 6912-line interactive Bash script. It mostly installs other projects (clone of
  `main`, AUR, `curl`). It offers CPU profiles (3500/−22 to 4000/−30) and GPU profiles (1500 to
  2350 MHz), 40 CUs through `umr` and the 8 cores.
- **Defects**:
  - a `sed` that truncates `/etc/mkinitcpio.conf` after the HOOKS line (l. 3265);
  - a hidden `pacman -Syu --noconfirm` while installing the CPU governor (l. 505);
  - self-update from `main` without a hash (l. 6525-6570);
  - "Extreme" 2300–2350 MHz profiles undervolted by 30 to 35 mV against the governor's curve;
  - issue #15: two SMU services starting together.
- **Gains**: those of the tools it installs. The "+7–8 %" from disabling sched_ext comes from a
  single user.
- **Reversibility**: full "Revert" menu.
- **Maintenance**: 50 commits, last on 28/11/2026, 179 stars.
- **Verdict**: ideas only (catalogue and profile table). **No licence**: nothing can be copied.

### bc250-collective/bc250_smu_oc
- **What it does**: an SMU access library through the SMN window (`transport.py:56-64`). It
  declares five message queues (`api.py:13-19`). The tool uses `0x50` (curve offset), `0x8F` (CPU
  clock), `0x8B`/`0x8C` (CPU and GPU max temperature), `0x9A`, `0x36` (voltage) and `0x43` (one
  core's clock). `bc250-detect` steps up by 100 MHz with 10 s of `stress` (`bc250_detect.py:91-154`);
  `bc250-apply` installs a service.
- **Gains**: PassMark +14 % at 4.1 GHz / 1.30 V; about −200 mV at 3.5 GHz.
- **Risks**: the author destroyed a board by raising the clock without undervolting (README,
  "Disclaimer"). The 10 s validation is too short. No voltage ceiling is read back at boot. Its
  service is not ordered relative to the GPU governor.
- **Reversibility**: everything is volatile; a reboot restores the original state.
- **Maintenance**: active (21/11/2026), all issues closed.
- **Verdict**: partly. Reused as a minimal rewrite (`lib/smu.py`): mailbox addresses, encoding,
  predicted-voltage model and the "offset first" rule. Narrower whitelist; `0x9A` not reused, since
  its effect on the GPU is undocumented.

### e-tho/bc250-acpi-fix
- **What it does**: three SSDTs loaded from the initrd. `SSDT-CPU`: C1 and C2 on 16 processors,
  C3 deliberately absent (`:14-15`). `SSDT-PST`: 8 states from 3200 to 800 MHz. `SSDT-STUBS`: empty
  methods that silence ACPI errors.
- **Gains**: cpufreq and cpuidle, which do not exist at all without it.
- **Risks**: tag v1.1.0 publishes C3, which freezes the board; take v1.1.1. The README's `sed`
  command truncates `mkinitcpio.conf`.
- **Reversibility**: full (remove the tables, regenerate the initramfs).
- **Maintenance**: 5 commits, last on 05/10/2026.
- **Verdict**: **reuse**. The v1.1.1 sources are bundled in `third_party/` with their licence and
  checked by hash; installed through a `mkinitcpio.conf.d` file.

### WinnieLV/bc250-cu-live-manager
- **What it does**: writes, live and with `umr`, the registers that power the WGPs
  (`bc250-cu-live-manager.sh:1345-1360`) while the driver runs. It also unlocks the cores through
  `0x98` (l. 656-716).
- **Problems**: the driver still sees 24 CUs (issues #2, #9). The live write "can freeze the GPU"
  (l. 282-291). `umr` breaks after an update (#11).
- **Maintenance**: 221 stars, 3 open issues.
- **Verdict**: avoid. **No licence.** MastaG's kernel does the same thing properly, when the driver
  loads.

### movacx/bc250-control-center
- **What it does**: a Python application (Qt, terminal, web, Decky plugin) with narrow privileged
  helpers and a single limits contract, tested byte for byte (`privileged/lib/bc250_contract.py`).
  It ships a pinned and verified copy of bc250_smu_oc.
- **Bounds**: CPU 3100–4200 MHz, VID 950–1325 mV, Tmax 70–90 °C; GPU never below 920 mV on Oberon;
  UMA 2048 forbidden; fan curves. A stepwise CPU test method that stops above 1325 mV or at
  throttling (`cpu-smu-helper:389-472`). It points out that the GPU governor only locks each 32-bit
  access (`gddr6-temp-helper:20-45`).
- **Risks**: low by design; they come from optional features (unlock, GDDR6 SMU patch, BIOS USB
  sticks) and the web interface.
- **Maintenance**: very active (27/12/2026), 287 stars; issue #42 (512 MiB and dynamic memory on
  recent kernels).
- **Verdict**: reuse as a reference: bounds, test method, the 2048 MiB ban, the global SMU lock. Not
  installed: too heavy for a console, and one more SMU client.

### rimidalv333/longshot-oberon
- **What it is**: a game port for a **real** jailbroken PS5. "Oberon" names the PS5 chip here. Does
  not run on the BC-250.
- **Only interest**: its notes on gfx1013's NGG path (`host/hos_main.c:2478-2500`).
- **Verdict**: avoid, off-topic.

### rw-r-r-0644/bc250-smu-unlock
- **What it does**: exploits an SMU ring overflow (`unlock.py:41-179`) to open the secure accesses,
  then writes code into the SMU's SRAM (`patcher.py:48-59`): 8-core metrics table, calls into firmware
  functions, arbitrary core mask.
- **Gains**: none directly. The only software path to correct 8-core telemetry on MastaG's kernel.
- **Risks**: "BIOS 3 only" (README); full power over the SoC; a collision with another SMU client
  during the exploit would be unpredictable. Everything is volatile: no brick through this path.
- **Verdict**: avoid in a shared script; documented expert option.

### Hexxeh/bc250-vrm-dkms
- **What it does**: an SMBus adapter on the NCT6687 Super I/O (`nct6687_smbus.c`) and a PMBus
  client for the ISL69247 regulator (`bc250_vrm_core.c`). Exposes 12 V, voltages, currents,
  temperatures and thresholds. Only writes the PAGE register (`:93-103`). Only loads on an
  "AMD BC-250" board (`:298`).
- **Gains**: the only 12 V and VRM measurement.
- **Risks**: low; possible contention with the firmware on the same bus, not observed. The EC
  configuration is not restored (fixed by PR #2).
- **Maintenance**: v1.1.0 of 02/11/2026.
- **Verdict**: **reuse, prerequisite**. Dependency installed separately (GPL-2.0, not copied).

### GabriWar/bc250-core-cu-unlock
- **What it does**: `bc250-8core-unlock.sh` reads mask `0x0115A870` (l. 36), refuses any mask other
  than `0x77` (l. 157-160), sends `0x98` and reads back. Its "boot" mode re-arms without rebooting
  (l. 200-225). The 40 CU tool writes an option for the patched kernel. `bios/` contains a modded
  AMI image and AFU.
- **Gains**: 7-zip +26.9 % (README:14).
- **Risks**:
  - "100 % healthy" is contradicted by other boards;
  - no SMU lock ("the race is not formally eliminated");
  - 20 s test on a single thread per core;
  - an earlier version rebooted by itself and boot-looped a board.
- **Maintenance**: a single day of commits, 3 unanswered issues.
- **Verdict**: partly. Reused: the guarded sequence, the "boot" mode without reboot, the
  revalidation warning. `bios/` cannot be redistributed.

### kalpakprod/awesome-bc250 (now mkukuruza/awesome-bc250)
- **What it is**: a three-language manual, a fact base drawn from Telegram, Discord and Reddit, a
  catalogue of 440 projects.
- **Useful**: `08-bios.md` (hashes, J4004), `09-overclock-undervolt.md`, `03-power-supply.md` (190 W
  in games, 240–250 W in synthetic load), `04-cooling.md` (thresholds).
- **Limit**: many sources are private Telegram groups, impossible to verify.
- **Verdict**: partly. A map of sources and safety figures, cross-checked one by one.

### Necrosiak/bc250-toolkit-decky
- **What it does**: a root Decky plugin. It unlocks the cores (rw-r-r-0644's MIT script) and
  restores them at boot (`main.py:1960-2047`): at most 2 attempts, `bc250.nocoreunlock`, refusal if
  the mask is not `0x77`. It also handles CUs, UMA through the `AmdSetup` EFI variable, and
  per-game launch options.
- **Risks**:
  - silent, unsigned self-update of a root plugin (l. 764-805);
  - launch options downloaded and written without validation (l. 1272-1360);
  - automatic reboot after 30 s.
- **Verdict**: partly, logic only (attempt cap, kernel switch, refusal of unknown masks), reused
  without automatic reboot.

### fanoush/bc250_memcfg
- **What it does**: reads and writes the CMOS memory structure (`main.cpp:22-46`, `:244-258`):
  signature, checksum, GDDR6 clock, timings, `UMA_SIZE`.
- **Defects**: ranges not checked (`tCL` accepts 1–255, l. 102); the existing signature is not
  checked before writing; no read-back.
- **Risks**: `UMA_SIZE`, low; clock and timings: a dead board that a CMOS clear does not always fix.
- **Verdict**: partly. Only `UMA_SIZE` is reused, rewritten with guards (`lib/memcfg.py`).

### superkeka/bc250-sleep
- **What it does**: adds `\_S3` through an SSDT, sets the "DC BTC" BIOS option to 690 mV by
  rewriting the `AmdSetup` EFI variable (`tools/setvar.py:15-55`), and installs modules that modify
  the south bridge and an internal amdgpu variable through a kprobe (`src/bc250_pm.c:145-187`).
- **Risks**:
  - firmware hangs at 54–102 W, beyond the OS's control;
  - DC BTC never set back to Auto on uninstall (`install.sh:44`);
  - issues #9 (hibernation hangs) and #6 (governor looping after resume).
- **Ideas reused**: checking DC BTC (done by `check` and the `cpu` stage), reapplying settings after
  resume, the `sp5100_tco` hardware watchdog.
- **Verdict**: avoid.

### L33TDUDE/BC250-safe-core-unlock
- **What it does**:
  - an early boot service, refused if the governor runs (`bin/bc250-7c:782-784`);
  - upstream script hash checked (l. 37-39), attempt marker, 3 attempts, detection of a firmware
    freeze;
  - boot with `maxcpus=1`, then only the healthy cores brought online;
  - a single-core test (`stress-ng --verify`, 300 to 600 s), then all cores;
  - fallback to 7 cores (v1.4).
- **Risks**: if the online service does not run, the machine stays on 1 CPU; every cold boot becomes
  two boots. Issue #2: with the CPU at 4 GHz the faulty core changes between passes, hence the rule
  of testing at stock clock.
- **Verdict**: partly; the best base to keep 7 cores when one is faulty. `bc250-tune` reuses its
  per-core tests and its reproducibility rule. Choosing 7 cores stays manual.

### raphaeltournafond/bc250-themes
- **What it is**: themes for a small USB screen.
- **Useful**: GPU load computed from DRM `fdinfo` (`hardware.py:113-168`), since `gpu_busy_percent`
  is broken on this board.
- **Verdict**: partly (method, rewritten if needed); GPL-3.0.

### Dkhanas/bc250-power-controller
- **What it is**: a Raspberry Pi Pico 2 W build (button, wake by controller, second fan) and a
  SteamOS script.
- **Ideas**: stepwise GPU undervolt with a stop criterion (`steamos/bc250-steamos-setup.sh:293-322`),
  fan curve, micro-stutter monitor.
- **Verdict**: ideas only; no licence.

### simpmix/bc250-encoding-decoding-fix
- **What it does**: a software VA-API driver (x264 on the CPU by default, README:147).
  - Writes `OMP_NUM_THREADS=2` system-wide (`build_and_install.sh:218-224`).
  - Replaces a Mesa file at every boot.
  - `docs/hardware-notes.md:17-24`: VCN powered off by the PSP; reading SMN `0x1f81c` freezes the
    APU; modifying `$KDB` kills the board.
- **Verdict**: avoid in a performance script; its hardware warnings are reused.

### MastaG/bc250-emulators
- **What it is**: a pacman repository of emulators built for the BC-250 (`kytyps5-native-git`,
  `lichii-bc250`…), compiled for `znver2` without RDSEED, with PGO and ThinLTO.
- **Useful** (README): zswap shrinker off, `bc250_gfx_eop_events=2` (MastaG kernel), uncompressed PS5
  folder, `bc250_fault_prefault` at 16.
- **Verdict**: partly; settings rewritten in [EMULATEURS.en.md](EMULATEURS.en.md). No licence.

### tmlivergood-prog/bc250-taskmgr
- **What it does**: a Tkinter task manager and a local web page.
- **Problems**: `fix_governor` disables `bc250-smu-oc.service` (gui l. 168-176); the web page kills
  processes and drives services without a token.
- **Verdict**: avoid; no licence.

### Snk-B/bc250-packages
- **What it is**: binary packages without source.
- **Problems**:
  - an unauthenticated web server on port 8090, open to the whole network;
  - an SMU exploit at every boot;
  - services re-enabled at every update;
  - `pacman -Sy --overwrite "*"` in the README.
- **Only idea**: the warning that `set-method = "smu"` with `fix-metrics = true` saturates the SMU.
  It applies to MastaG's kernel, not to the stock kernel.
- **Verdict**: avoid.

### isaacalvex/BC250-Beach-Setup
- **What it is**: an alpha terminal helper to set up Kyty. It sets no clock. It checks the 512 MiB
  carve-out, a GTT of at least 14 GiB, the amdgpu parameters and the Kyty service
  (`app/main.py:20-45`).
- **Verdict**: avoid as is; the read-only diagnosis idea is reused by `check`. No licence.

---

## Found along the way

| Repository | What it brings | Verdict |
|---|---|---|
| filippor/cyan-skillfish-governor (MIT) | the SMU-based GPU governor. Accepts up to 10 V (`config.rs:415-440`); throttling can be disabled by any user over D-Bus; #41: GPU stuck at the last setting if the service dies; #39: 500 MHz / 699 mV caused ring timeouts | keep, bounded by `guard` and by the `gpu` stage's limits |
| Hexxeh/bc250-memory-dkms (GPL-2.0+ / MIT) | temperatures of the 8 GDDR6 chips, by patching the SMU's RAM (`bc250_smu_patch.c`) | experimental option, never during an SMU setting |
| elektricM/amd-bc250-docs (CC BY-SA 4.0 / MIT) | the reference: GPU steps, undervolt method, cooling, VRAM, 8 cores | reference |
| zachshallbetter/bc250-platform (Apache-2.0) | static analysis of the P3.00 BIOS (hidden CBS settings), principle of a fan with a watchdog | reference |
| TuxThePenguin0/bc250-bios (GitLab) | stock P3.00 and "chipset menu" images; cross-checked hashes | hash reference |
| rw-r-r-0644/bc250-core-unlock (MIT) | the `0x98` script reused by Necrosiak and L33TDUDE | method reused |
| duggasco/bc250-40cu-unlock | 40 CU measurements: ×1.6 in compute for +30 W at 1500 MHz | reference |
| leafyjerk/elden-research (MIT) | `scx_lavd` measurements on BC-250; a careful OC method (step written before being applied, never at boot without validation) | reference |
