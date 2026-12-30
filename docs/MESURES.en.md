# Measurements on a tuned board

*[Version française](MESURES.md)*

What was actually done and measured on **one** BC-250 on 27 and 28 December 2026. Another board
has another margin: these figures show a method and an order of magnitude, not settings to copy.

## The board

| Item | State |
|---|---|
| BIOS | P3.00 "chipset menu" + RescueMei's DXE drivers (**MeiMeiDXEv3**), flashed with AFU ([BIOS.en.md](BIOS.en.md)) |
| BIOS settings after the flash | Chipset › GFX: IGC "Forces", UMA "UMA_SPECIFIED", 512M; on 28/12, MeiMeiDXEv3 Menu: ACPI Patch, SMU Unlock, SMU Reporting Patch on Enabled, Core Unlock on All Cores |
| Power | ModDIY power cable |
| Kernel | MastaG's `linux-cachyos-bc250` 7.4.0-6.548, **installed next to** the stock CachyOS kernel (7.4.0-3), which stays in the Limine menu |
| `[bc250-cachyos]` repository | added **last** in `pacman.conf`: CachyOS's Mesa (26.3.3) keeps priority. On 27/12, only the kernel comes from MastaG; on 28/12, his patched Mesa (26.3.3-1.531) is installed by hand, package by package |
| Modules | DKMS rebuilt for the new kernel; sensors `bc250_vrm` (12 V, VRM) and `nct6687` (fan; its hwmon is named `nct6686` on this board) |
| Governor | cyan-skillfish-governor-smu 0.4.15: `set-method = "kernel"`, `method = "kernel"`, `fix-metrics = false`, `temp-read = "sysfs"` |
| GPU | 27/12: 24 CUs, range 1000–2100 MHz. 28/12: **36 CUs** (WGP mask), range 1000–2000 MHz |
| CPU | 27/12: 6 cores / 12 threads. 28/12: **8 cores / 16 threads** through the BIOS menu. 3500 MHz, offset −34 |
| Kernel command line, added on 28/12 | `processor.max_cstate=2 amdgpu.bc250_cc_wgp_mask=0x1f,0x1e,0x1f,0x1e` (file in `/etc/limine-entry-tool.d/`) |

## Method

- **FurMark 2.12** (Geeks3D, Linux build), `furmark-vk` demo at 1920 × 1080, inside
  `gamescope --backend headless`, **180 s** per step, one sensor reading per second.
- Automatic stop of the load: GPU edge ≥ 90 °C, VRM ≥ 105 °C, Tctl ≥ 90 °C, 12 V ≤ 11.5 V, or a new
  amdgpu error in the kernel log. This bench was a separate tool, more permissive than
  `bc250-tune` (which stops at 85 °C on the GPU).
- FurMark is a maximum-power load, harder than a game: a step that holds here has margin in games,
  not the other way round. `bc250-tune validate` does not use FurMark.
- Temperatures: maximum of the step. Power: average GPU power at the VRM over the last two thirds.

## 27/12: GPU curve at 24 CUs

| GPU | Top-point voltage | Frames/s (min/avg/max) | Score | GPU edge max | GPU VRM max | GPU power | 12 V min | Result |
|---|---|---|---|---|---|---|---|---|
| 2000 MHz | 960 mV (original curve) | 88 / 89 / 92 | 16102 | 85 °C | 85 °C | 106 W | 11.69 V | reference |
| 2000 MHz | 930 mV | 88 / 89 / 92 | 16091 | 80 °C | 80 °C | 98 W | 11.71 V | stable |
| 2000 MHz | 900 mV | 87 / 89 / 93 | 16086 | 76 °C | 75 °C | 91 W | 11.73 V | stable |
| 2000 MHz | 870 mV | — | — | — | — | — | — | **freeze** |
| 2100 MHz | 950 mV | 91 / 93 / 96 | 16756 | 84 °C | 83 °C | 108 W | 11.69 V | stable, BIOS fan control, full speed |
| 2100 MHz | 930 mV | — | — | — | — | — | — | **freeze** |
| **2100 MHz** | **960 mV** + fan curve | 91 / 93 / 96 | **16788** | **76 °C** | **67 °C** | 110 W | 11.69 V | **kept** |

Kept setting: curve `1500:880 1600:885 1700:890 1850:900 2000:910 2100:960`, 2100 MHz ceiling,
and a fan curve run by a separate service, the same as the `fan` stage's up to 80 °C (250/255 at
80 °C, against 100 % for the stage). Gain on FurMark: +4.3 % score (16102 → 16788) for 4 W more
and 9 °C less on the GPU than the reference.

Two lessons:
- **The governor refuses a curve whose voltage drops while the frequency rises**, and the GPU then
  stays at 1000 MHz: first try at 2000/900 with 1850/930 left in place, 45 fps.
  `bc250-tune apply govcurve` refuses such a curve before writing, and puts the old one back if
  the governor stops anyway.
- The freezes at 870 mV (2000 MHz) and 930 mV (2100 MHz) needed a power cut. On the next boot,
  the Limine menu offers the stock kernel if the new one no longer boots.

## 28/12: 8 cores through the BIOS

Cores unlocked through the MeiMeiDXEv3 BIOS menu, with its patched SMU; careful method
(`maxcpus=1`, then one thread at a time) described in
[BIOS.en.md](BIOS.en.md#8-cores-through-the-meimeidxev3-menu).

| Test | Result |
|---|---|
| Each thread alone, 0 to 15, 45 s of `stress-ng --cpu 1 --cpu-method all --verify` | no error |
| 16 threads, 5 min | no error; Tctl 63 °C max, CPU VRM 41 °C, 12 V min 11.92 V, CPU power 25 W, 3.48 GHz |

- With the "SMU Reporting Patch", telemetry stays right: GPU edge and Tctl are consistent.
- The kernel logs ACPI errors `Could not resolve symbol [\_PR.C00C]` to `[\_PR.C00F]`: no effect
  seen, threads 12 to 15 do have cpuidle and cpufreq.
- **The ACPI tables injected by this BIOS publish the C3 idle state** (POLL, C1, C2, C3; C3 in
  use), the one e-tho/bc250-acpi-fix removed because it freezes this board. Added:
  `processor.max_cstate=2` on the kernel command line. `bc250-tune check` reports it.
- CPU above 3500 MHz: ruled out on this board. The CPU shares the GPU's heatsink, and Tctl already
  reaches 87.6 °C in the worst case (FurMark at 36 CUs with 16 threads loaded) at 3500 MHz / −34.

## 28/12: 36 CUs through the WGP mask

`amdgpu.bc250_cc_write_mode=3` (all 40 CUs at once, MastaG's kernel) **froze this board at boot**.
The per-WGP mask (`amdgpu.bc250_cc_wgp_mask=…`) leaves faulty WGPs off; method in
[ETAGES.en.md](ETAGES.en.md#40-cus-path-b-only). Factory mask of this board:
`0x07,0x0e,0x07,0x0e` (24 CUs).

| Mask (SE0.SH0, SE0.SH1, SE1.SH0, SE1.SH1) | CUs | Result |
|---|---|---|
| `0x1f,0x0e,0x07,0x0e` | 28 | stable |
| WGP0 of SE0.SH1 added (`0x0f` on that group) | — | **freeze at boot** |
| WGP0 of SE1.SH1 added (`0x0f` on that group) | — | boots, then **freezes under FurMark**, even at 1500 MHz / 950 mV |
| **`0x1f,0x1e,0x1f,0x1e`** | **36** | **kept** |

Two WGPs out of twenty do not hold on this board: 40 CUs are not possible here. Another board will
have other faulty WGPs, or none: each one looks for its own mask.

### FurMark, 28/12

Same bench as on 27/12 (180 s unless stated). The 1500 MHz runs served to validate each mask.

| Setting | Score | Avg frames/s | GPU power | GPU edge max | GPU VRM max | 12 V min |
|---|---|---|---|---|---|---|
| 24 CUs, 2100 MHz / 960 mV (27/12 setting) | 16788 | 93 | 110 W | 76 °C | 67 °C | 11.69 V |
| 24 CUs, 2100 MHz + 16 CPU threads loaded | 16471 | 92 | 115 W | 78 °C | 68 °C | 11.60 V (Tctl 82 °C) |
| 28 CUs, 1500 MHz (60 s) | — | 67 | 69 W | 63 °C | 51 °C | 11.83 V |
| 34 CUs, 1500 MHz (60 s) | — | 89 | 81 W | 66 °C | 55 °C | 11.80 V |
| 36 CUs, 1500 MHz (60 s) | — | 100 | 87 W | 68 °C | 58 °C | 11.78 V |
| 36 CUs, 1850 MHz | 21962 | 122 | 110 W | 75 °C | 70 °C | 11.66 V |
| **36 CUs, 2000 MHz** | **23613** | **131** | 122 W | 78 °C | 75 °C | 11.61 V |
| 36 CUs, 2000 MHz + 16 CPU threads loaded | 22818 | 127 | 124 W (+28 W CPU) | 83 °C | 78 °C | 11.54 V (Tctl 87.6 °C, CPU VRM 63 °C) |

Kept setting: 36 CUs, curve `500:700 1000:800 1175:850 1500:880 1600:885 1700:890 1850:900
2000:910 2100:960` unchanged, **2000 MHz ceiling**. +41 % FurMark score over the 27/12 setting
(24 CUs at 2100 MHz). Thin margins in the worst case, GPU and CPU loaded together: Tctl 87.6 °C for
a 90 °C stop, 12 V at 11.54 V for an 11.4 V stop (warning at 11.6 V). Hence no 2100 MHz at 36 CUs
on this board.

With more than 24 CUs, the `gpu` and `govcurve` stages refuse to apply: curve and ceiling were set
by hand in the governor configuration, **and** in the profile of the "BC-250 Performance" Decky
plugin, which sets the real ceiling at every boot
([ETAGES.en.md](ETAGES.en.md#gpu--gpu-ceiling)).

### MastaG's patched Mesa

Installed on 28/12 from `[bc250-cachyos]` (26.3.3-1.531), with the repository still last:
`pacman -S bc250-cachyos/<package>` for each Mesa package already installed, one by one. It
exposes 4 async compute queues. FurMark does not use them: unchanged score, stable. The in-game
gain MastaG reports (+10 to 15 fps in Cyberpunk) has not been measured here yet. MastaG warns that
some boards need about +25 mV on the GPU with this Mesa.

## After a freeze

1. Cut the power for 10 s (the board does not come back by itself from a GPU reset).
2. In the Limine menu, pick the stock kernel if MastaG's kernel no longer boots, or if a parameter
   added by hand freezes the boot.
3. With `bc250-tune`, a test interrupted by the freeze is undone by itself at the next boot
   (`gpu`, `govcurve`, `cpu`, `cores` stages); `bc250tune.safe` on the kernel command line forces
   the safe profile.
