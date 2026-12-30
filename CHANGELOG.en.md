# Changelog

[Français](CHANGELOG.md) · **English**

## 0.3.1

Nothing to redo on a board that is already tuned: no setting and no limit changes.

- `check` no longer prints empty brackets after a stage that has no setting: "guard", not
  "guard ()". A stage that has one still shows it: "gpu (target=2100)".
- README: two pictures show what `check` and `plan` print on a board.
- The version history now exists in full in each language, one file for French and one for English.

148 hardware-free tests, 3 new ones.

## 0.3.0

Nothing to redo on a board that is already tuned: stages and validations remain valid. To update, see
the README. This version passed the hardware-free tests; it has not run on a real board yet.

**Protecting the board**
- The monitor shuts the machine down cleanly if the GPU, the CPU or a VRM stays above its stop limit
  for 60 s, or 10 s for the GPU when its governor is stopped or does not obey. It used to do so only
  for the GPU with a stopped governor. A stricter limit in `limits.conf` also brings this forward.
- If the governor refuses to slow the GPU down, the log says so and the request is repeated every
  10 s. It used to record a reduction that had not happened.
- A limit written with a leading zero (`085`) is read as 85. It used to disable the emergency stop
  silently.
- The stock CPU setting is restored on every breach that concerns the CPU, no longer only on the
  first one since boot.

**Freeze or power cut while applying a setting**
- An `apply gpu`, `govcurve`, `cpu` or `cores` cut short is undone at the next boot, or at once after
  Ctrl-C or a closed SSH session. A curve that was never tested could stay in place, and the original
  backup could be lost.
- Backups and marks are written to disk before going on.
- A rollback that cannot finish (disk full) says so and keeps the backup.
- Two actions on the GPU or the CPU can no longer overlap.

**More honest tests**
- A GPU curve is validated only if the GPU really worked: at least half of the load time at the
  requested ceiling, at 50 W or more. A test left on the desktop no longer validates anything.
- A failed test withdraws an earlier validation: the setting no longer comes back at boot.
- A kernel error followed by a very long log is no longer missed.
- Copying a new version while a command is running no longer makes that command end in an error.

**Another machine, VRAM carve-out**
- A disk moved to another PC no longer tunes anything there: not the CPU, the fan or the CMOS.
- `rollback vram` restores the size only: a memory clock or timing changed since is left alone, and
  nothing is written if the CMOS was cleared.

**README**: updating, uninstalling, a freeze while applying, the programs the script talks to, and
the project being made with AI.

145 hardware-free tests, 38 new ones; 36 of them fail on 0.2.1.

## 0.2.1

Measurements of 28/12/2026 on the same board: 8 cores through the MeiMeiDXEv3 BIOS, 36 CUs through
the WGP mask, MastaG's Mesa.

- **Fixed**: `check` reported the IOMMU as active while it was disabled in the BIOS (with `nullglob`,
  `ls` on an empty `/sys/class/iommu` succeeded).
- `check` lists the published idle states and warns when C3 is published without
  `processor.max_cstate` ≤ 2: the ACPI tables of the MeiMeiDXEv3 BIOS publish it, and it freezes this
  board.
- Documentation: 8 cores through the MeiMeiDXEv3 menu (settings, thread-by-thread procedure with
  `maxcpus=1`, `processor.max_cstate=2`); 40 CUs through the WGP mask (reading the factory masks,
  group-by-group method, way back through the stock kernel), 36 CUs kept on the measured board;
  FurMark measurements at 24 and 36 CUs, with and without CPU load (+41 % score at 36 CUs /
  2000 MHz); MastaG's Mesa installed package by package; the "BC-250 Performance" plugin sets the
  real GPU ceiling at boot; `chmod -R go-w` after installing from an archive.
- 107 hardware-free tests, 2 new ones that fail on 0.2.0.

## 0.2.0

Brought in line with a board tuned on 27/12/2026 (MeiMeiDXEv3 BIOS, MastaG's kernel).

- **Fixed**: `apply gpu` did not check that the governor still ran after its restart; a refused curve
  left the stage applied and the GPU at its idle clock. The stage is now undone and the governor
  restarted on the old configuration.
- `govcurve` stage: measured GPU curve (`"2000:910 2100:960"`), never-decreasing voltage, 900 mV
  floor from 1850 MHz, then the line from 900 mV at 2000 MHz to 950 mV at 2100 MHz (lowest voltages
  that stayed stable; 870 and 930 mV froze), reference curve above 2100 MHz, dry check before any
  question, validation required as for `gpu`.
- `fan` stage: max(GPU edge, CPU Tctl) curve → PWM of the `nct6687` driver, 100 % from 80 °C or on an
  unreadable temperature, original mode given back on stop; refused when another service drives the
  fan or when the output is already in manual mode.
- MastaG's kernel: `gpu` and `govcurve` switch the governor to kernel mode; `check` reports governor
  methods that do not match the kernel, a missing fallback kernel and a `[bc250-cachyos]` repository
  placed before CachyOS's own.
- MeiMeiDXEv3 BIOS: detected from its EFI variables; `cores` and `vram` refused (BIOS menu, Chipset
  tab), `acpi` refused when its ACPI injection is on.
- Documentation: `docs/MESURES.en.md` (FurMark measurements, freezes, 40 CUs), MeiMeiDXEv3 flash
  procedure with hashes, MastaG's kernel installed next to the stock one.
- 105 hardware-free tests, 28 new ones; 26 of them fail on 0.1.1.

## 0.1.1

Safety review before the first run on a real board.

- A sensor that was found and then cannot be read three times in a row stops the test (and trips the
  monitor) instead of being skipped; `bc250_vrm` returns an error precisely when the current leaves
  its range.
- GPU sensors read only from the 1002:13fe GPU, not from another amdgpu card.
- `validate`: Ctrl-C, the end of the session (SIGHUP) or a stop undo the stage under test and stop
  the load; a test killed with `kill -9` is caught by the monitor. Reading interval capped at 2 s.
- Only a complete test (3 cycles of 240 s, `--load cpu` for the CPU) validates a stage. The `gpu`
  stage is undone at boot when it is not validated, or in the safe profile.
- `cores`: each core alone, then all together, before any re-arming at boot; a `core:N` test is a test
  of the stage; refused when 16 threads are already online; the CPU setting goes back to "not
  validated".
- The monitor restores the stock CPU setting on a breach that concerns the CPU.
- `cpu`: SMU temperature limit 5 °C below the stop (85 °C); voltage read back after writing, stock CPU
  setting restored above 1250 mV.
- `gpu` refused with more than 24 CUs (MastaG's kernel, `MeiMeiDXEv3CuVar` EFI variable, KFD); `acpi`
  refused when the BIOS already provides cpufreq.
- Rollback: a newer stage that backed up the same file is undone first.
- `BC250_TUNE_TEST=1` requires `BC250_TUNE_ROOT`.
- Documentation: `scx_lavd` gain correctly attributed.
- 77 hardware-free tests, 24 new ones that all fail on 0.1.0.

## 0.1.0

First release.

- Commands: `check`, `plan`, `apply`, `validate`, `rollback`, `status`; `guard`, `boot-check`,
  `cpu-boot` and `cores-boot` services.
- Stages: `guard`, `sensors`, `acpi`, `smu-order`, `scx-gaming`, `shader-cache`, `kyty-mem`, `gpu`,
  `cpu`, `cores`, `vram`.
- Adjustable limits, stricter only (`etc/limits.conf`).
- 53 hardware-free tests.
- Documentation in French and English: hardware, stages, BIOS, emulators, projects reviewed.

### Not done yet

- Reapplying the CPU setting after an `s2idle` resume (the firmware puts its clocks back).
- Automated GPU undervolt (method documented).
- Keeping 7 cores when only one is faulty (`maxcpus=1` and selective onlining).
- Checking the real clock under load (target − 50 MHz).
- Script messages in English.
- Testing on a real board: this version has only been exercised against a fake file system.
