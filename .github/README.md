# BC250-Tune

*[Version française](../README.md)*

<!-- ai-notice -->
> [!IMPORTANT]
> **Made with AI, as a draft.** The code and documentation in this repository were written with the help of artificial intelligence. This is not a finished product: it is here to suggest ideas and to show what is possible. Try it, borrow from it, build on it; it comes with no warranty and no promise of support.

`bc250-tune` tunes the **AMD BC-250** board on Linux for the best performance it can give
**without becoming unstable and without damaging it**. The BC-250 is a former mining board: an
"Oberon" APU with a Zen 2 CPU (6 of 8 cores enabled), an RDNA "Cyan Skillfish" GPU (gfx1013, 24 of
40 CUs enabled) and 16 GiB of shared GDDR6.

The script does **nothing without confirmation**. It works **one stage at a time**, backs up every
file it touches and can **roll back** stage by stage. Its stability tests **stop on their own** at
the first limit crossed (temperature, voltage, 12 V, power, kernel error, a sensor that stops
answering), then undo the stage under test. The `gpu`, `cpu` and `cores` stages stay in place across
boots only after a complete successful test.

It was written for CachyOS with Steam in Gaming Mode, on the stock kernel or MastaG's BC-250
kernel, with the stock BIOS or RescueMei's MeiMeiDXEv3 BIOS. Everything that does not touch the
initramfs also works on other systemd-based distributions.

The script's messages are in French; the documentation exists in both languages.

> [!WARNING]
> Pushing a board beyond its factory settings always carries a risk. This script reduces it as much
> as it can; it does not remove it. Read [docs/MATERIEL.en.md](../docs/MATERIEL.en.md) before any
> "risky" stage. On this board a GPU reset does not recover: an unstable setting ends with a
> **power cut**. The script plans for that case.

## What it does, what it never does

| It does | It asks first | It never does |
|---|---|---|
| Read-only diagnosis (`check`) | Every stage (`apply`), every rollback | Flash a BIOS, touch the SPI flash |
| A plan that changes nothing (`plan`) | Any write to the SMU or the CMOS | GDDR6 clock or timings |
| Backup of every file, exact rollback | Unlocking the hidden cores | GPU above 2200 MHz or 1075 mV |
| Continuous monitoring, automatic test abort | Changing the VRAM carve-out | CPU above 3500 MHz without undervolt; predicted CPU voltage above 1250 mV |
| Safe profile at boot if a test did not finish | | Reboot the machine by itself (it may only power it off if a temperature stays above its stop limit) |
| Flat refusal on anything that is not a BC-250, boot services included (`rollback` puts the files back there, without touching the hardware) | | `pacman -Syu`, downloads, unverified third-party code |

## What it looks like

`check` reads the state of the board; `plan` says what each stage would change and why it is possible
or blocked. Neither command modifies the machine. The program's messages are in French.

<table>
  <tr>
    <td width="50%" valign="top"><img src="../media/check.png" alt="Excerpt of bc250-tune check: board, kernel, services, governor, sensors"><br><sub><b><code>check</code></b> — the state of the board, an excerpt</sub></td>
    <td width="50%" valign="top"><img src="../media/plan.png" alt="Excerpt of bc250-tune plan: applied, possible and blocked stages, with their limits"><br><sub><b><code>plan</code></b> — the stages, an excerpt</sub></td>
  </tr>
</table>

These outputs of version 0.3.0 come from a board that is already modified (MeiMeiDXEv3 BIOS, 8 cores,
more than 24 active CUs), which is why the `gpu` stage is blocked there. They are not settings to
copy.

## Installation

The script runs as root and installs services, so it must live in a root-owned directory: it
refuses to install a service that would run a file a user can modify.

```sh
git clone https://github.com/GaetRekt/BC250-Tune.git
cd BC250-Tune
sudo install -d /opt/bc250-tune
sudo cp -r bc250-tune lib etc third_party VERSION /opt/bc250-tune/
sudo chmod -R go-w /opt/bc250-tune
sudo ln -sf /opt/bc250-tune/bc250-tune /usr/local/bin/bc250-tune
```

The `chmod` is required if you start from an archive extracted as root: the archive's permissions
are kept, and `apply guard` then refuses (the French message says the file is writable by others
than root).

Requirements: `bash`, `python3` (3.11 or newer), `systemd`, `coreutils`, `util-linux`, `kmod`, `gawk`,
`grep`, `sed`. Depending on the stage:
`stress-ng` (load tests), `acpica` (the `iasl` command, `acpi` stage), `mkinitcpio` or
`limine-mkinitcpio` (`acpi` stage), the `bc250_vrm` module
([installation](../docs/MATERIEL.en.md#sensors)).

To adjust limits: `sudo install -Dm644 /opt/bc250-tune/etc/limits.conf /etc/bc250-tune/limits.conf`,
then edit that file. A limit can only be made **stricter** than the shipped one.

**Update**: copy the files into `/opt/bc250-tune` as for the installation, `chmod` included, then
`sudo systemctl restart bc250-tune-guard` (and `bc250-tune-fan` if the `fan` stage is applied).

**Uninstall**: `sudo bc250-tune rollback --all`, then, if it reported no incomplete rollback
(« retour incomplet »), reboot and delete `/opt/bc250-tune`,
`/usr/local/bin/bc250-tune`, `/etc/bc250-tune` and `/var/lib/bc250-tune`. Never delete
`/opt/bc250-tune` before rolling back: the settings would stay in place, with no boot check and no
monitoring.

## Step by step

1. **Look**: `bc250-tune check`, then `bc250-tune plan`. Nothing changes.
2. **BIOS** (by hand, [docs/BIOS.en.md](../docs/BIOS.en.md)): IOMMU disabled, fan on "Full Speed" for
   the whole testing period, "CPU DC BTC" on Auto.
3. **Monitoring**: `sudo bc250-tune apply guard`. Required by the GPU, CPU and cores stages.
4. **Sensors**: install the `bc250_vrm` module, then `sudo bc250-tune apply sensors` (add `fan` to
   read the fan). Without measured 12 V and VRM, the script refuses every stage that raises power.
5. **ACPI tables**: `sudo bc250-tune apply acpi`, then reboot. You gain CPU idle states and the
   `acpi-cpufreq` driver.
6. **Risk-free settings**, in any order: `scx-gaming`, `shader-cache`, `kyty-mem` (only if you use
   the Kyty PS5 emulator), `smu-order` (only if you keep `bc250-smu-oc`).
7. **GPU**: `sudo bc250-tune apply gpu 2100`, then `sudo bc250-tune validate --stage gpu`: 1 min of
   idle, then 3 cycles of 4 min of load and 1 min of pause. Let the idle minute pass, then play a
   demanding game during the 3 cycles. The stage is validated only if the GPU spent at least half
   of the load time at the requested ceiling, at 50 W or more at the VRM: a test left on the desktop
   validates nothing. If a limit is crossed or the test is interrupted, it stops and the stage is undone automatically. Without a
   complete successful test, the stage is undone at the next boot. Go to 2150 MHz only if the
   measured gain exceeds 3 %. Refused when more than 24 CUs are active.
   **Or** a curve measured on your board, lower (undervolt):
   `sudo bc250-tune apply govcurve "2000:910 2100:960"`, then `validate --stage govcurve` the same
   way ([docs/ETAGES.en.md](../docs/ETAGES.en.md#govcurve--measured-gpu-curve-undervolt)).
   **Fan**: once the tests are done, `sudo bc250-tune apply fan` replaces the BIOS fan control with a
   curve (100 % from 80 °C), with the `nct6687` driver.
8. **CPU**: `sudo bc250-tune apply cpu 3500 -34` (undervolt at stock frequency), then
   `sudo bc250-tune validate --stage cpu --load cpu`. The setting is reapplied at boot only after
   a successful test of at least 3 cycles of 240 s with `--load cpu`. You can then try 3700, then 3800 MHz, with a negative offset.
9. **8 cores** (optional, useless if your BIOS already enables them; with the MeiMeiDXEv3 BIOS, use
   its menu and turn the C3 state off:
   [docs/BIOS.en.md](../docs/BIOS.en.md#8-cores-through-the-meimeidxev3-menu)): `sudo bc250-tune apply cores`,
   a **warm** reboot (`sudo reboot`), then one test per core:
   `sudo bc250-tune validate --stage cores --load core:N` for N from 0 to 7, and one with all cores:
   `sudo bc250-tune validate --stage cores --load cpu`. The mask is re-armed after a cold boot only
   once these nine tests have passed. Revalidate the CPU setting afterwards: voltage droop grows with
   8 cores (the script marks it "not validated").
10. **VRAM carve-out** (optional): `sudo bc250-tune apply vram 512` (Kyty) or `4096` (some
    memory-hungry DX12 games). Takes effect on the next boot.
11. **When testing is over**: set the BIOS fan back to a curve, or keep Full Speed.

At any time: `bc250-tune status`, `sudo bc250-tune rollback` (last stage),
`sudo bc250-tune rollback gpu`, `sudo bc250-tune rollback --all`.

### When something goes wrong

- **Freeze during a test**: cut the power. On the next boot, `bc250-tune-boot` sees the test did not
  finish and undoes the stage under test.
- **Freeze or power cut during `apply gpu`, `govcurve`, `cpu` or `cores`**: the unfinished stage is
  undone at the next boot. An `apply` interrupted by Ctrl-C or a closed SSH session is undone at once.
  For the other stages, `status` reports the interrupted run: `sudo bc250-tune rollback <stage>`.
- **The board no longer boots normally**: add `bc250tune.safe` to the kernel command line (boot
  loader menu). The `gpu` and `govcurve` stages are undone; no CPU setting and no core mask is applied. `bc250tune.nocores` only disables the
  8-core re-arm.
- **Unstable 8 cores**: unplug for 60 s (back to 6 cores), then `sudo bc250-tune rollback cores`.
- **Test killed outright** (`kill -9`): the monitor notices within a second, stops the load and
  undoes the stage under test.

## Measured on one board

On 27 and 28/12/2026, on a board with the MeiMeiDXEv3 BIOS, MastaG's kernel next to the stock one
(details and method: [docs/MESURES.en.md](../docs/MESURES.en.md)). FurMark, 1080p, 180 s per step:

| CUs | GPU | Top point | Avg frames/s | GPU edge max | GPU VRM max | GPU power | Result |
|---|---|---|---|---|---|---|---|
| 24 | 2000 MHz | 960 mV (stock) | 89 | 85 °C | 85 °C | 106 W | reference |
| 24 | 2000 MHz | 900 mV | 89 | 76 °C | 75 °C | 91 W | stable |
| 24 | 2000 MHz | 870 mV | — | — | — | — | freeze |
| 24 | 2100 MHz | 930 mV | — | — | — | — | freeze |
| 24 | 2100 MHz | 960 mV + fan curve | 93 | 76 °C | 67 °C | 110 W | kept on 27/12 |
| 36 | 2000 MHz | 910 mV | 131 | 78 °C | 75 °C | 122 W | kept on 28/12: +41 % score |

- **36 CUs** through the WGP mask (`0x1f,0x1e,0x1f,0x1e`), set by hand: two WGPs out of twenty do
  not hold on this board, and all 40 CUs at once (`amdgpu.bc250_cc_write_mode=3`) froze it at boot.
  Each board must find its own mask.
- **8 cores / 16 threads** through the MeiMeiDXEv3 BIOS menu: each thread tested alone, no error.
  Its ACPI tables publish the C3 state, which freezes this board: `processor.max_cstate=2`.
- In the worst case (FurMark at 36 CUs with all 16 threads loaded), Tctl 87.6 °C and 12 V at
  11.54 V: the CPU stays at 3500 MHz, the GPU at 2000 MHz.

## Expected gains

Figures come from third parties and often from a single board. Measure on your own games.

| Setting | Reported gain | Source |
|---|---|---|
| GPU 2000 → 2100 MHz | +4.5 % cold, +11 % hot (Wukong) | SkillFishOS presets |
| GPU 2000 → 2230 MHz | +5.5 % (Cyberpunk), for much more heat | elektricM/amd-bc250-docs |
| `scx_lavd` (versus the default scheduler) | 1 % low from 42.9 to 48.2 fps (Elden Ring); Gaming mode also keeps cores at full clock | leafyjerk/elden-research, reinaldovcaetano |
| 8 cores | +10 to 27 % CPU-bound; Elden Ring 54.8 → 58.1 fps | GabriWar, SkillFishOS, reinaldovcaetano |
| CPU 3500 → 3900 MHz | +9 % in 7-zip; in games, mostly efficiency | awesome-bc250 |
| ACPI tables | 800 MHz at idle instead of a fixed clock | e-tho/bc250-acpi-fix, awesome-bc250 |
| `mitigations=off` (outside the script) | +3 to +18 fps when CPU-bound | elektricM, awesome-bc250 |
| MastaG kernel and Mesa (outside the script) | async compute: +10 to 25 % in Cyberpunk | MastaG/linux-cachyos-bc250 |

## What is impossible or useless

- **PS5 games**: the board is not a PS5. Only the experimental Kyty emulator runs a few titles,
  from your own copies (Astro Bot 45–55 fps, GT7 40–60 fps reported), with crashes.
- **Hardware video decode and encode**: the VCN block is powered off by the security processor.
  Nobody knows how to wake it, and reading some registers freezes the APU.
- **S3 sleep** and **wake-on-LAN from power-off**: not reliable on this board. Only `s2idle` exists.
- **GDDR6 overclocking**: +1 fps for one failed boot in 20, and a real risk of a dead board that a
  CMOS clear does not always fix.
- **GPU above 2200 MHz**: the gain reverses and the power supply may trip.
- **No effect**: `amd-pstate` (no CPPC), `split_lock_mitigate=0` on Zen 2,
  `RADV_PERFTEST=nggc` (already on), `RADV_DEBUG=nocompute`, `__GL_SHADER_DISK_CACHE_SIZE`.
- **Avoid**: `amdgpu.ppfeaturemask=0xffffffff`, `amdgpu.gpu_recovery=0`, gamemode's GPU
  optimisations, `-march=native` to build an emulator (RDSEED is broken on this APU).

## With other programs

`bc250-tune` depends on no plugin and calls none. It talks to these programs, installed separately;
without them, the stage concerned is refused with a message and the rest works.

| Program | What the script does with it | If it is absent |
|---|---|---|
| `cyan-skillfish-governor-smu` (GPU governor) | GPU curve and ceiling, through its file and D-Bus | `gpu` and `govcurve` refused |
| `bc250_vrm` (kernel module) | Reads 12 V, voltages, currents and VRMs | `gpu`, `govcurve`, `cpu` and `cores` refused |
| `nct6687` (kernel module) | Drives the fan | `fan` refused |
| `scx_loader` | Sets it to Gaming mode (with `scx_lavd` if no scheduler is chosen) | `scx-gaming` refused |
| `bc250-smu-oc` | Makes it start before the governor; the `cpu` stage disables and replaces it | `smu-order` refused |
| "BC-250 Performance" (Decky plugin, by another author) | Nothing: it reapplies its own GPU ceiling at every boot, set its profile to the same value | No effect |

## Documentation

- [docs/MATERIEL.en.md](../docs/MATERIEL.en.md): the board, sensors, limits and where they come from.
- [docs/ETAGES.en.md](../docs/ETAGES.en.md): each stage, its gain, risk and rollback; manual settings.
- [docs/BIOS.en.md](../docs/BIOS.en.md): settings without flashing; modded BIOSes, the MeiMeiDXEv3
  flash procedure and SPI programmers.
- [docs/MESURES.en.md](../docs/MESURES.en.md): what was done and measured on one board.
- [docs/EMULATEURS.en.md](../docs/EMULATEURS.en.md): per-emulator settings.
- [docs/PROJETS.en.md](../docs/PROJETS.en.md): community projects reviewed and their verdicts.
- [CHANGELOG.en.md](../CHANGELOG.en.md): the version history, also in [French](../CHANGELOG.md).

## Tests

Every published version passed all the hardware-free tests; they are not part of this repository.
They use a fake sysfs, a fake SMU and a fake CMOS in a temporary directory and do not touch the
system. Among other things, they check:
- the refusal on another board;
- `check` and `plan`, which change nothing;
- rollback, which restores a byte-identical state;
- the automatic abort of `validate`;
- the order of SMU messages;
- the CMOS guards.

## Licence

Code under the MIT licence ([LICENSE](../LICENSE)). The ACPI tables in `third_party/bc250-acpi-fix`
keep their author's MIT licence. The documentation in `docs/` is published under CC BY-SA 4.0
([LICENSE-DOCS.md](../LICENSE-DOCS.md)) because it summarises and cites guides published under that
licence. Acknowledgements and sources: [CREDITS.md](../CREDITS.md).
