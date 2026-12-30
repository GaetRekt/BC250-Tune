# Hardware, sensors and limits

*[Version française](MATERIEL.md)*

## The board

| Item | Detail |
|---|---|
| Board | ASRock "AMD BC-250", AMI BIOS (stock P3.00 or P5.00) |
| APU | "Oberon", family 17h model 47h. Close to the PS5 chip, but without its security processor or video block |
| CPU | Zen 2, 8 cores on die, **6 enabled** (factory mask `0x77`), 2 CCX with 4 MiB L3 each; SMT on (12 threads) |
| GPU | RDNA "Cyan Skillfish", gfx1013, PCI `1002:13fe`, **24 of 40 CUs enabled**; driver range 1000–2000 MHz, 700–1129 mV |
| Memory | 16 GiB GDDR6 shared by CPU and GPU; the VRAM carve-out is set in CMOS (512 MiB to 8 GiB) |
| Regulator | Renesas ISL69247, two rails (CPU and GPU), read over PMBus through the Nuvoton NCT6686D Super I/O |
| Power | 12 V through one 8-pin PCIe connector (rated 150 W by the standard); a second connector (J2000/J2001) exists |

Reported orders of magnitude: about 190 W in games, 240 to 250 W in a synthetic load at 2000 MHz /
960 mV, over 300 W with 40 CUs and an overclocked GPU (awesome-bc250, "power supply" page).

## Why this board is delicate

- **A GPU reset does not recover.** The security processor does not reload the microcode a second
  time (MastaG/linux-cachyos-bc250, issues #15, #23, #24). An unstable GPU therefore ends with a
  freeze and a power cut. Hence short tests, automatic rollback and the "test in progress" marker
  read at boot.
- **Several programs talk to the SMU through the same window** (registers `0xB8`/`0xBC` of bridge
  `00:00.0`): the GPU governor, `bc250_smu_oc` and the unlock tools. If two transactions interleave,
  the SMU can stop answering; the hardware watchdog then resets the board a few minutes later, and
  meanwhile nothing regulates temperature (bc250-collective/bc250_smu_oc, issue #8). `bc250-tune`
  stops the governor before each write and holds a lock over the whole transaction.
- **The GPU governor accepts any voltage up to 10 V** and lets any user disable its thermal
  throttling over D-Bus (filippor/cyan-skillfish-governor). The configuration file must hold the
  bounds: `bc250-tune` refuses any point above 1075 mV.
- **The two hidden cores may be faulty.** Several boards with mask `0x77` have a core that raises
  machine-check errors or freezes at boot (L33TDUDE/BC250-safe-core-unlock).
- **No GDDR6 sensor** without patching the SMU. Overheating memory shows up as stray pixels in
  games.

## Sensors

The script finds each sensor by its hwmon `name` and `label`, never by the `hwmonN` number, which
changes from one boot to the next.

| Measurement | Source | Always there? |
|---|---|---|
| GPU temperature (edge) | hwmon `amdgpu`, `temp1` "edge" | yes |
| GPU voltage | hwmon `amdgpu`, `in0` "vddgfx" | yes |
| Package power (PPT) | hwmon `amdgpu`, `power1_average` | yes |
| CPU temperature | hwmon `k10temp`, "Tctl" | yes |
| SSD temperature | hwmon `nvme`, "Composite" | yes |
| **12 V input** | hwmon `bc250_vrm`, `in0` "VIN (12V Input)" | with the `bc250_vrm` module |
| CPU and GPU voltage at the regulator | `bc250_vrm`, `in1`, `in2` | same |
| CPU and GPU current, fault threshold | `bc250_vrm`, `curr1/2_input`, `curr1/2_crit` | same |
| VRM temperatures, thresholds | `bc250_vrm`, `temp1/2_input`, `temp1/2_max` | same |
| CPU and GPU power at the regulator | `bc250_vrm`, `power1/2_input` | same |
| Main fan | `nct6683` (with `force=1`) or `nct6687`, `fan2_input` "Pump Fan"; the `nct6687` hwmon is named `nct6686` on some boards | with one of those modules |
| Fan control | `nct6687` only, `pwm2` and `pwm2_enable` (`fan` stage) | with `nct6687` |

### Installing `bc250_vrm`

Hexxeh's module ([Hexxeh/bc250-vrm-dkms](https://github.com/Hexxeh/bc250-vrm-dkms), GPL-2.0) reads
the regulator without extra wiring since version 1.1.0. It only writes the PMBus page register:
**it cannot change any voltage**. It only loads on an "AMD BC-250" board.

It is not copied here. Install it from its source after reading it: DKMS with your kernel headers
(`LLVM=1` on CachyOS, whose kernel is built with clang). MastaG's BC-250 kernel already includes
it. The repository's pull request #2 (restores the page register and EC configuration) is
recommended.

One reading costs about 10 ms per attribute. The script reads once per second, and reads the
regulator thresholds only once at start.

**Never load `nct6683` and `nct6687` together**: you get duplicate sensors, and a fan tool may grab
the wrong one. `bc250-tune apply sensors fan` refuses `nct6683` when `nct6687` is present.

## Limits

Values shipped in [`etc/limits.conf`](../etc/limits.conf). They can only be made stricter.

| Measurement | Warning | **Test abort** | Where the value comes from |
|---|---|---|---|
| GPU edge | 80 °C | **85 °C** | governor throttles at 85 °C; reset around 90 °C (awesome-bc250, cooling) |
| CPU Tctl | 85 °C | **90 °C** | SMU limit set by bc250_smu_oc; TJmax 100 °C |
| SSD | — | **80 °C** | drive threshold (~90 °C) minus 10; it sits in the hottest area |
| CPU and GPU VRM | — | **VRM warning threshold − 10 °C, at most 100 °C** | MastaG measures 92 → 120 °C in 80 s at 2230 MHz, board shutdown at 140 °C; elektricM measures 57 °C at 2 GHz with other fans: the worst case is kept |
| VRM current | — | **85 % of the fault threshold** | margin below the regulator's protection |
| 12 V input | < 11.6 V | **< 11.4 V** (−5 % ATX) | a drop above 0.4 V between idle and load casts doubt on the cable |
| CPU + GPU power at the VRM | — | **230 W** | measured at the output of the two VRMs only: at the 12 V input, add losses and the other rails (memory, SoC). The 240–250 W reported for a synthetic load at 2000 MHz is an input measurement, not a VRM one. Set this limit from your PSU and cable |
| GPU voltage | — | **1075 mV** | 1129 mV = absolute driver maximum; 1060–1075 mV on air (elektricM) |
| CPU voltage | — | **1250 mV** | the original tool accepts 1325 mV; 1250 mV failed on several boards, hence 1275 recommended by its author: the margin is kept |
| GPU clock | — | **2200 MHz** | beyond that, the gain reverses (153 → 150 fps, 200 → 288 W) and the PSU trips |
| CPU clock | — | **3800 MHz** | 3850–3900 MHz realistic on air; 4000 MHz often throttles |
| Fan | — | below `fan_min_rpm` under load (off by default) | fan stopped or unplugged |

Any one of these signs also fails a test and undoes the stage under test:
- a new kernel log line containing `ring … timeout`, `GPU reset`, `page fault`,
  `VM_L2_PROTECTION_FAULT`, `mce:`, `Hardware Error`, `Machine check`, `AER:`, `nvme … timeout`,
  `soft lockup` or `hard LOCKUP` (a "corrected" error counts too);
- a `stress-ng --verify` load exiting with an error (wrong result);
- a sensor found at the start of the test that stops answering for three reads in a row.

A failure always withdraws the validation: with `--no-rollback`, the stage stays in place but no longer
comes back at boot; without `--stage`, every applied risky stage loses its own (a Ctrl-C proves
nothing and leaves it alone).

What the script cannot see, and which must stop you too: an on-screen artefact, a freeze, a clock
staying well below its target without thermal throttling.

## Tests: why short

The power supply remains the board's weak point: one 8-pin connector for 190 W in games. The
script's tests are therefore short: 60 s of idle reference, then 3 cycles of 4 min of load and
1 min of pause. The pauses also exercise idle → load transitions, a classic source of instability
with an undervolt. More than 15 min of load per cycle is refused. **No FurMark and no continuous
compute**: they are maximum-power loads, harsher than a game, and pointless to validate a gaming
setting. The measurements of [MESURES.en.md](MESURES.en.md)
were made with FurMark (180 s per step, automatic stop): they compare steps with each other; a
setting is then validated by playing.

## Cooling

- During tests, set the BIOS fan to **Full Speed**: a software curve stays frozen if Linux hangs
  (elektricM, "fan control").
- The stock heatsink limits sustained loads, even with two 120 mm fans (elektricM: 89.6 °C average
  on the GPU in continuous compute at 40 CUs / 2 GHz).
- Dry thermal paste costs 5 to 10 °C. Replace the 2 mm pads with the same thickness.
- A shutdown a few seconds after power-on points to poor heatsink contact.
