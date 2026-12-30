# Stages

*[Version française](ETAGES.md)*

Each stage is applied with `sudo bc250-tune apply <stage>` and undone with
`sudo bc250-tune rollback <stage>`. Before touching a file, the script keeps a copy in
`/var/lib/bc250-tune/stages/<stage>/`. It also records every directory it creates, every service it
changes and every kernel value it modifies. Rollback restores all of that as it was. The
hardware-free tests check the rollback byte for byte. If a file cannot be put back (disk full), the
script says so, keeps the backup and leaves the stage recorded as applied: run `rollback` again
afterwards. On a machine that is not a BC-250, `rollback` restores files and services but touches
neither the SMU, nor the fan, nor the CMOS; the `vram` stage then waits for its own board.

Suggested order: `guard` → `sensors` → `acpi` → risk-free settings → `gpu` or `govcurve` → `fan` →
`cpu` → `cores` → `vram`.

Every action is logged to `/var/log/bc250-tune.log`.

---

## guard — monitoring

- **What it does**: installs `bc250-tune-guard.service`, which reads the sensors once per second.
  At the first abort limit crossed, it brings the GPU governor's range down to 1000–1500 MHz over
  D-Bus; if the governor refuses or does not answer, it logs that and asks again every 10 s. As a last
  resort it shuts the machine down cleanly: after 10 s of GPU above its limit if the governor is
  stopped or did not accept the reduced range, and after 60 s without a break for any measured
  temperature above its stop limit (GPU, CPU, VRM), even if every service looks active. The governor's
  defect #41 can leave the GPU stuck at its last setting, without throttling. The limits of
  `limits.conf` apply: a stricter stop limit also brings this shutdown forward. On the same breach it stops the load of a running test; if the breach concerns the
  CPU (Tctl, CPU VRM, 12 V, power), it restores the stock CPU setting for this boot and marks it
  not validated. A sensor found at start-up and then unreadable three times in a row counts as a
  breach. If a test's process disappears (`kill -9`), it stops the orphaned load and undoes the stage
  under test. The same goes for a risky stage whose `apply` was killed before the end.
  It also installs `bc250-tune-boot.service`, which runs at boot before the governor: if a test did
  not finish (freeze, power cut), it undoes the stage under test and applies the safe profile for
  that boot. It also undoes a risky stage whose application was cut short. It also undoes the `gpu` stage if it was never validated, or in the safe profile.
- **Gain**: none; it is the prerequisite of the `gpu`, `cpu` and `cores` stages.
- **Risk**: none for the hardware.
- **Rollback**: services stopped, disabled and removed. Refused while a `gpu`, `cpu` or `cores`
  stage is applied.
- **Note**: the reduced range stays until the next boot, or until a plugin sets it again.

## sensors

- **What it does**: `/etc/modules-load.d/bc250-tune.conf` loads `bc250_vrm` at boot; with `fan`, it
  also loads `nct6683` with `force=1` (`/etc/modprobe.d/bc250-tune-nct6683.conf`).
- **Gain**: measuring 12 V, the VRMs and the fan. Without them the script refuses every stage that
  raises power.
- **Risk**: low. `bc250_vrm` can only write the regulator's page register. `nct6683` only reads,
  but `force=1` probes the Super I/O chip.
- **Rollback**: files removed; the modules stay loaded until reboot.

## fan — fan curve

- **What it does**: installs `bc250-tune-fan.service`, which reads the higher of the GPU edge and
  CPU Tctl temperatures every 2 s and drives the PWM output of the `nct6687` driver (output 2 by
  default: `sudo bc250-tune apply fan 2`). Curve: 110/255 (43 %) up to 50 °C, then +3 per °C up to
  60 °C, +4 up to 70 °C, +7 up to 80 °C, **100 % from 80 °C**. An unreadable temperature also gives
  100 %. When cooling down, a change of less than 12 is ignored (no hunting). The output mode read
  before the stage (BIOS control) is given back when the service stops, even when killed
  (`ExecStopPost`). If `nct6687` is not already loaded at boot, it adds
  `/etc/modules-load.d/bc250-tune-fan.conf`.
- **Gain**: the GPU stays below the governor's throttle (85 °C) at 2100 MHz; measurements in
  [MESURES.en.md](MESURES.en.md).
- **Risk**: low. Never writes 0 (the fan would stop). If Linux freezes, the output keeps its last
  value: during tests, keep the BIOS on Full Speed and apply this stage afterwards.
- **Refused** without a PWM output of the `nct6687` driver (MastaG's kernel, or Fred78290/nct6687d
  DKMS; `nct6683` can only read), if `nct6683` is loaded, or if another service already drives the
  fan (`bc250-fan.service`, `fancontrol.service`, or an output already in manual mode: that mode
  would be "given back" on rollback, with the fan stuck).
- **Rollback**: service stopped and removed, original mode given back to the PWM output.

## acpi — idle states and cpufreq

- **What it does**: builds the `SSDT-CPU`, `SSDT-PST` and `SSDT-STUBS` tables of
  e-tho/bc250-acpi-fix **v1.1.1**, shipped in `third_party/` and checked by SHA-256. It places them
  in `/etc/initcpio/acpi_override/` and adds the `acpi_override` hook through a
  `/etc/mkinitcpio.conf.d/bc250-tune-acpi.conf` file (never with `sed` on `mkinitcpio.conf`). It
  then regenerates the initramfs (`limine-mkinitcpio`, otherwise `mkinitcpio -P`).
- **Gain**: without these tables there is no cpufreq and no cpuidle: the CPU stays at a fixed clock
  and never sleeps. With them: `acpi-cpufreq`, C1 and C2 on all 16 threads, 800 MHz at idle.
- **Risk**: low. Version 1.1.0 published C3, which freezes the board; v1.1.1 removed it. Refused if
  another table is already present: duplicates do not load. Also refused if cpufreq already exists:
  a modded BIOS (MeiMeiDXE, for example) provides its own CPU tables, and e-tho advises against
  stacking both. **The MeiMeiDXEv3 BIOS tables still publish C3**: add `processor.max_cstate=2`
  ([BIOS.en.md](BIOS.en.md#8-cores-through-the-meimeidxev3-menu)); `bc250-tune check` reports it.
- **Rollback**: tables and file removed, initramfs regenerated, reboot. With Limine, the Btrfs
  snapshot entries remain a fallback.
- **Check**: `cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver` (→ `acpi-cpufreq`),
  `cpupower idle-info`, no more `\_PR.C000` errors at boot.
- **Needs**: `iasl` (package `acpica`), `mkinitcpio`. With another boot loader (GRUB,
  systemd-boot), follow e-tho's README.

## smu-order — order of SMU clients

- **What it does**: if you keep `bc250-smu-oc.service` (the bc250_smu_oc tool), it makes it a
  `oneshot` that runs **before** the GPU governor, through two systemd drop-ins.
- **Why**: both services start in the same second. The last one to write sets the SMU's GPU
  temperature limit (90 °C for one, 80 °C for the governor), and their transactions may interleave.
  With a fixed order, the final limit is the governor's.
- **Useless** if you use the `cpu` stage, which replaces `bc250-smu-oc`.

## scx-gaming — scheduler

- **What it does**: `default_mode = "Gaming"` in `/etc/scx_loader.toml` (other lines kept), then
  restarts `scx_loader`.
- **Reported gain**: `scx_lavd` versus the default scheduler, 1 % low from 42.9 to 48.2 fps, and
  frames over 20 ms from 7.9 % to 2.3 % in Elden Ring (leafyjerk/elden-research). Gaming mode itself
  was not measured in fps: in "Auto" mode, cores stayed around 1700 MHz under full load
  (reinaldovcaetano), in "Gaming" they all went up.
- **Risk**: low; the kernel ejects a faulty BPF scheduler and falls back to its own.
- **Measure**: MangoHud on the same route, with and without.

## shader-cache

- **What it does**: `MESA_SHADER_CACHE_MAX_SIZE=10G` in `/etc/environment.d/`.
- **Gain**: fewer recompilations in RPCS3, Eden, Cemu and shadPS4, which share the Mesa cache
  (1 GB by default). Steam manages its own per-game cache.
- **Risk**: disk space.

## kyty-mem — memory for Kyty (PS5 emulator)

- **What it does**: `vm.compact_unevictable_allowed = 0` (sysctl.d), `lru_gen/min_ttl_ms = 0` and the
  zswap shrinker off (tmpfiles.d), also applied right away.
- **Reported gain**: CachyOS's 100 ms value got Kyty killed for lack of memory 8 s after launch
  (MastaG, `bc250-fixes` package).
- **Risk**: none for the hardware. Apply it only if you use Kyty.
- **Rollback**: files removed and previous values written back.

## gpu — GPU ceiling

- **What it does**: in `/etc/cyan-skillfish-governor-smu/config.toml`, it keeps your points up to
  2000 MHz. Above that, it adds the ones of the curve shipped with the governor (2050/980,
  2100/1000, 2150/1035, 2200/1050 mV), never lower, then sets `max` to the target. It refuses any
  curve with a point above 1075 mV, a falling voltage, or a point below 700 mV above 1000 MHz. It
  then restarts the governor, requests the new range over D-Bus, and checks that the governor still
  runs: if it stopped on the new curve, the old one is put back. On MastaG's kernel, it also
  switches the governor to kernel mode (`set-method = "kernel"`, `method = "kernel"`,
  `fix-metrics = false`, `temp-read = "sysfs"`).
- **Targets**: 2050, **2100** (default), 2150, 2200. Keep 2150 only if the measured gain exceeds
  3 %; 2200 MHz is the upper limit.
- **Reported gain**: +4.5 to 11 % at 2100 MHz when the game is GPU-bound.
- **Risk**: more heat and power, especially on the GPU VRM. That is why `guard` and `bc250_vrm` are
  mandatory.
- **Validate**: `sudo bc250-tune validate --stage gpu` while you play a demanding game (the default
  load is "none": the script monitors, you load the board). The stage is validated only if the GPU
  worked: at least half of the load readings at 98 % of the ceiling or more and at 50 W or more at the
  VRM (FurMark: 69 W at 1500 MHz, 110 W at 2100 MHz). The summary shows these values. An unreadable
  clock or power validates nothing. A plugin that keeps the ceiling at 2000 MHz therefore prevents
  validation too, and rightly so: the new part of the curve was never used.
- **Persistence**: without a complete successful test (at least 3 cycles of 240 s), the stage is
  undone at the next boot; it is also undone in the safe profile (`bc250tune.safe`).
- **Refused** with more than 24 active CUs (`bc250_cc_*` parameters of MastaG's kernel, a non-zero
  `MeiMeiDXEv3CuVar` EFI variable, or the CU count seen by KFD): at 40 CUs, see below. Another BIOS
  that unlocks CUs without KFD seeing it is not detected: in that case, do not use this stage.
- **Rollback**: original configuration, governor restarted.
- **Plugins**: the "BC-250 Performance" Decky plugin (mix3d, bc250-power) reapplies its active
  profile at every boot (`settings/bc250-power/profiles.json` in Decky's folder). It therefore sets
  the real GPU ceiling, whatever the governor configuration says: set its profile to the new value
  too, or remove that plugin.
- **Floor**: do not go below 1000 MHz / 800 mV while gaming. 500 MHz at 699 mV pinned caused ring
  timeouts (governor issue #39).

## govcurve — measured GPU curve (undervolt)

- **What it does**: replaces the governor curve points from the lowest given frequency up, keeps
  the ones below, and sets `max` to the highest point (or to the value given as a second argument).
  Example, the curve kept on the board of [MESURES.en.md](MESURES.en.md):
  `sudo bc250-tune apply govcurve "1500:880 1600:885 1700:890 1850:900 2000:910 2100:960"`.
  On MastaG's kernel, it also switches the governor to kernel mode, like the `gpu` stage.
- **Rules**: points from 1000 to 2200 MHz; voltage never decreasing (the governor would refuse the
  curve and the GPU would stay at 1000 MHz); never above 1075 mV; **never below 900 mV from
  1850 to 2000 MHz, then never below the line from 900 mV at 2000 MHz to 950 mV at 2100 MHz**
  (925 mV at 2050 MHz): these are the lowest voltages that stayed stable on the measured board,
  where 870 mV at 2000 MHz and 930 mV at 2100 MHz froze; above 2100 MHz nothing was measured: never below the governor's reference curve
  (1050 mV at 2200 MHz). The curve is checked on a copy before
  any question. If the governor stops anyway with the new curve, the old one is put back and the
  governor restarted.
- **Difference with `gpu`**: `gpu` adds the governor's reference curve, never lower; `govcurve` sets
  a curve specific to your board, lower, hence to be validated. The two stages exclude each other.
- **Finding your curve**: at the target step, lower the top point by 10 to 30 mV, validate while
  playing (`validate --stage govcurve`), repeat; at the first freeze, go back up **+25 to 30 mV**
  above the last stable setting. Keep each point at least equal to the one below.
- **Persistence**: like `gpu`: undone at the next boot without a complete successful test, and in
  the safe profile.
- **Refused** like `gpu` (guard, VRM sensors, more than 24 CUs), and when the `gpu` stage is
  applied.
- **Rollback**: original configuration, governor restarted.


## cpu — CPU clock and undervolt

- **What it does**: through SMU queue 3, and only with verified messages: test `0x01`, CPU
  temperature limit `0x8B`, voltage/frequency curve offset `0x50`, then maximum clock `0x8F`. It
  then reads the voltage back with `0x36`. **The offset always goes before the clock.** The GPU
  governor is stopped during the write, then restarted. `bc250-tune-cpu.service` reapplies the
  setting at boot, before the governor, **only once it has been validated** with
  `validate --stage cpu`. If `bc250-smu-oc.service` exists, it is disabled so that a single client
  writes.
- **Rules**: 3500 to 3800 MHz; offset from −50 to 0; **negative offset required** above 3500 MHz;
  predicted voltage ≤ 1250 mV according to the model published by bc250_smu_oc; temperature limit
  passed to the SMU 5 °C below the abort limit (85 °C by default), so that it throttles before the
  test or the monitor aborts. After the write the voltage is read back: above 1250 mV the CPU is
  reset to stock and the stage refused.
- **Examples**: `3500 -34` (≈ 984 mV predicted: undervolt at stock clock), `3700 -34` (≈ 1083 mV),
  `3800 -34` (≈ 1141 mV).
- **Reported gain**: +9 % in 7-zip at 3900 MHz. In games, mostly efficiency: CPU and GPU share the
  die and heatsink, so a cooler CPU leaves headroom to the GPU.
- **Risk**: real outside the bounds. bc250_smu_oc's author destroyed a board by raising the clock
  without undervolting: the voltage then follows the curve with no ceiling.
- **Before**: the BIOS option "CPU DC BTC" must be on Auto. The script refuses if it is enabled
  (bc250-sleep leaves it at 690 mV, even after uninstalling; see [BIOS.en.md](BIOS.en.md)).
- **Validate**: `sudo bc250-tune validate --stage cpu --load cpu` (stress-ng with `--verify`,
  methods matrixprod, fft, int128 and jmp in turn). Only a test of at least 3 cycles of 240 s with
  `--load cpu` marks the setting validated.
- **Rollback**: service and configuration removed, `bc250-smu-oc` re-enabled if it was, SMU reset
  to 3500 MHz without offset. A reboot restores the exact state.
- **After sleep**: the firmware restores its own clocks. Reapplying after `s2idle` is not done by
  the script yet (see CHANGELOG).

## cores — 8 cores

- **What it does**: reads the core presence mask (SMN `0x0115A870`). It refuses any mask other than
  `0x77`. It sends SMU message `0x98` with that **hard-coded** address, then reads the mask back
  (`0xFF` expected). The governor is stopped during the write. The cores appear on the **next warm
  reboot**; a power cut loses them. `bc250-tune-cores.service` re-arms the mask after each cold
  boot, **never rebooting**, at most twice in a row without seeing 16 threads, and **only once the
  8 cores are validated** (each alone, then all together). Refused if 16 threads are already online
  (a BIOS that already enables the 8 cores). It also sets the
  governor's `fix-freq` according to the core count: with 8 cores, the displayed GPU clock is wrong
  without it.
- **Reported gain**: +10 to 27 % CPU-bound (7-zip +26.9 %); Elden Ring 54.8 → 58.1 fps; mostly
  thread-hungry emulators (PS3, PS4, PS5) and shader compilation.
- **Risk**: a hidden core may be faulty. Test them one by one, at stock clock and voltage:
  `sudo bc250-tune validate --stage cores --load core:N` (N from 0 to 7; N is the N-th physical
  core online, whatever the thread numbering), then all together:
  `sudo bc250-tune validate --stage cores --load cpu`. Each test lasts at least 3 cycles of 240 s.
  A freeze during one of them undoes the stage at the next boot. Two passes must point to the same core, otherwise the fault comes from
  the power supply or a setting, not the core. Then revalidate the CPU setting: voltage droop grows
  with 8 cores.
- **Refused**:
  - on MastaG's BC-250 kernel: without a patched SMU, all telemetry becomes wrong there,
    temperatures included;
  - without the `acpi` stage: threads 12 to 15 would have no idle state;
  - with the MeiMeiDXEv3 BIOS: its menu unlocks the cores, with its patched SMU; careful procedure
    in [BIOS.en.md](BIOS.en.md#8-cores-through-the-meimeidxev3-menu).
- **Keeping 7 cores** when one is faulty: the script does not do it. L33TDUDE/BC250-safe-core-unlock's
  method (`maxcpus=1`, then bringing only the healthy cores online) is described in
  [PROJETS.en.md](PROJETS.en.md).
- **Switch**: `bc250tune.nocores` on the kernel command line.
- **Rollback**: service removed, governor configuration restored; the mask stays at `0xFF` until a
  60 s power cut.

## vram — VRAM carve-out

- **What it does**: rewrites the `UMA_SIZE` field of the memory structure the BIOS reads from
  extended CMOS (ports `0x72`/`0x73`, bytes `0x90` to `0xAB`). Before writing, it checks the
  signature, the checksum and the range of **every** field; if the GDDR6 clock or a timing is out of
  its stock range, it refuses. It backs up the 28 bytes, writes only the size, then reads back.
- **Sizes**: 512, 1024, 4096, 6144, 8192 MiB. **2048 is refused**: Linux does not boot.
- **Choosing**: 512 MiB for Kyty (with `ttm.pages_limit=3670016`, i.e. 14 GiB of GTT); 4 to 6 GiB for
  some DX12 games that size their budget on the carve-out alone (Crimson Desert, Hogwarts,
  Spider-Man 2 reported). With 512 MiB, gamescope can give up (`Failed to pin framebuffer`);
  MastaG's kernel fixes it with `bc250_dynamic_uma`.
- **Risk**: low for the size alone. Clock and timings are never touched.
- **Refused** with a MeiMeiDXEv3 BIOS (Chipset tab): set the carve-out in Chipset › GFX
  ("UMA_SPECIFIED", then the size); the CMOS write has not been tried with that BIOS.
- **Rollback**: the CMOS is read again, then the original size is put back; a clock or timing
  changed since by another tool is left as it is. If the CMOS was cleared in the meantime (invalid
  content), nothing is written: the BIOS restores its factory values. Takes effect on the next boot.

---

## Manual settings (outside the script)

### `mitigations=off`

- **Reported gain**: +3 to +18 fps in CPU-bound games. On Zen 2, Retbleed is the costly one.
- **Risk**: security, not hardware. The console runs third-party code (browser, plugins, Windows
  games). A more measured variant: `retbleed=off spec_rstack_overflow=off`.
- **Check**: `grep . /sys/devices/system/cpu/vulnerabilities/*`.
- The script does not touch the kernel command line.

### Path B: MastaG's kernel and Mesa

[MastaG/linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250) provides a patched
CachyOS kernel and Mesa:
- async compute on gfx1013, reported at +10 to 25 % in Cyberpunk;
- mesh shaders (DirectMesh);
- `bc250_vrm` and `nct6687` built in;
- GPU range up to 2230 MHz with a safe voltage/clock order;
- 40 CUs through a WGP mask;
- kernel features used by Kyty.

Know before installing:
- Kernel and Mesa go together; patched Mesa on a stock kernel freezes the machine.
- Packages are unsigned (`SigLevel = Optional TrustAll`). Pin validated versions (`IgnorePkg`) and
  keep `linux-cachyos` as a fallback entry.
- **Kernel alone, next to the other one** (done and measured, [MESURES.en.md](MESURES.en.md)): add
  `[bc250-cachyos]` **last** in `pacman.conf`, so CachyOS's Mesa keeps priority; install
  `linux-cachyos-bc250` and its headers without removing `linux-cachyos`; check that DKMS modules
  rebuild for both kernels (`dkms status`); load `nct6687` (`/etc/modules-load.d/`); `bc250_vrm`
  loads by itself. `bc250-tune check` reports a repository placed before CachyOS's and a missing
  fallback kernel.
- **After a freeze**: power cut, then the stock kernel from the Limine menu if needed.
- With async compute, some boards need **+25 mV** on the GPU (green or black screens).
- Change one thing at a time: the kernel alone first, then Mesa.
- **Mesa next** (done, [MESURES.en.md](MESURES.en.md)): with the repository still last,
  `sudo pacman -S bc250-cachyos/<package>` for each Mesa package **already installed**, one by
  one. It exposes 4 async compute queues (`vulkaninfo`). Pin these packages (`IgnorePkg`): with the
  repository last, a CachyOS update could replace them.
- On this kernel, set the governor to `set-method = "kernel"`, `method = "kernel"`,
  `fix-metrics = false`, `temp-read = "sysfs"`. Do not do it on the stock kernel, where
  `gpu_busy_percent` does not exist.
- **8 cores and this kernel are mutually exclusive**, except with a patched SMU (MeiMeiDXE v3 BIOS
  or SMU exploit, see [BIOS.en.md](BIOS.en.md)). Done on the board of
  [MESURES.en.md](MESURES.en.md): 8 cores through the MeiMeiDXEv3 menu, "SMU Reporting Patch"
  enabled, correct telemetry. The `cores` stage refuses this kernel, and the MeiMeiDXEv3 BIOS
  too, whose menu picks the cores itself.

### 40 CUs (path B only)

Many boards have faulty WGPs: each board must find **its own** mask. Never `0x1f` everywhere
without testing, nor `amdgpu.bc250_cc_write_mode=3`: all 40 CUs at once **froze at boot** the
board of [MESURES.en.md](MESURES.en.md), which holds at 36 CUs.

- **The mask**: `amdgpu.bc250_cc_wgp_mask=SE0.SH0,SE0.SH1,SE1.SH0,SE1.SH1`, one value per group,
  5 bits per group; bit set = WGP on, 1 WGP = 2 CUs, at most 10 CUs per group.
- **Factory masks**: `RADV_DEBUG=info vulkaninfo --summary`, `cu_mask[SEx][SAy]` lines (10 CU bits
  per group; CUs 2n and 2n+1 = WGP n). On the measured board: `0x07,0x0e,0x07,0x0e` (24 CUs).
- **Method**:
  1. GPU capped at 1500 MHz during all tests (governor configuration, **and** the profile of any
     plugin that sets the range at boot, see the `gpu` stage).
  2. Add one or two WGPs, in one group at a time, to the factory mask. The parameter goes on
     MastaG's kernel command line (with Limine on CachyOS:
     `KERNEL_CMDLINE[default]+=" amdgpu.bc250_cc_wgp_mask=…"` in a file in
     `/etc/limine-entry-tool.d/`, then `sudo limine-update`).
  3. After each boot, 1 min of FurMark (or another heavy GPU load), watching temperatures, VRM and
     12 V. Then the next group.
  4. **On a freeze** (at boot or under load): power cut, then in the Limine menu the **stock
     kernel**, which ignores that parameter. Remove the last WGP added.
  5. Optional: a small service that, early in every boot, puts the last safe mask back in the
     Limine file (then `limine-update`). The mask under test then only lasts for one boot: after a
     freeze under load, the next boot starts from the safe mask. A freeze before that service still
     needs the stock kernel. Remove the service once the final mask is validated.
  6. Mask found: go up in steps (1850, then 2000 MHz), watching Tctl and the 12 V closely with the
     CPU loaded at the same time.
- The `gpu` and `govcurve` stages are refused above 24 CUs: curve and ceiling are set by hand in
  the governor configuration. On the measured board, 36 CUs at 2000 MHz: +41 % on FurMark against
  24 CUs at 2100 MHz, with thin margins in the worst case ([MESURES.en.md](MESURES.en.md)).
- At 2 GHz, 40 CUs draw about 181 W and reach 96 °C (MastaG).
- Gain: huge in compute (×1.6), smaller in games (+4 % in glmark2 reported): measure your games.
- Never by writing the registers live while the driver runs (`umr`-based tools).

### What not to do

- `RADV_DEBUG=nohiz` or `zink` in `/etc/environment`: per game only.
- `amdgpu.ppfeaturemask=0xffffffff`, `amdgpu.gpu_recovery=0`, `amdgpu.sg_display=1`.
- Writing 0 to a fan PWM (the fan stops), hard-coding an `hwmonN` path.
- Running two SMU tools at once, or `bc250_memory` (GDDR6 temperatures) during an SMU setting.
- Reading SMN register `0x1f81c` (freezes the APU); modifying `$KDB` in flash (dead board).
