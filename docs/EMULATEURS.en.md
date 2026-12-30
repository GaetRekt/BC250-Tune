# Emulators

*[Version française](EMULATEURS.md)*

The BC-250 is most often **CPU-bound** in emulation: 6 Zen 2 cores (8 unlocked) split over two
CCX with 4 MiB of L3 each. Gains therefore come first from the `cores` stage (after testing each
core), the CPU setting and the scheduler, more than from the GPU.

The results below are **reported** by third parties. They are not measured here and often come
from a single board.

## Common settings

- **Vulkan everywhere**, and native Linux builds when possible (native Ryujinx is faster than under
  Proton).
- **Shader cache**: `shader-cache` stage (`MESA_SHADER_CACHE_MAX_SIZE=10G`). Mesa's default ceiling
  is 1 GB.
- **GPU clock floor**: a CPU-bound emulator puts little load on the GPU, and the governor may leave
  it at 1000 MHz. If the picture stutters while the GPU stays low, raise the governor's minimum
  range during the session (D-Bus range, or the plugin's profile).
- **Never build an emulator with `-march=native`**: RDSEED always returns `0xffffffff` on this APU,
  and programs that call it without checking CPUID loop forever. Use `-march=znver2 -mno-rdseed`,
  as MastaG/bc250-emulators' packages do.
- **Memory**: zswap with a 16 to 32 GiB swap file on NVMe rather than zram. Lichii and Ocarina need
  about 10 GiB of RAM and 6 GiB of GPU memory.

## Per emulator

| Emulator | Suggested settings | Reported result on BC-250 |
|---|---|---|
| **RPCS3** (PS3) | LLVM PPU and SPU decoders; "Preferred SPU threads" 3 (6 cores) or 4 (8 cores); SPU Loop Detection; "Async (multi-threaded)" shaders; xfloat per the game's wiki page | Ratchet & Clank 45–60 fps; Uncharted stable |
| **shadPS4** (PS4) | Vulkan; readbacks only if the game needs them (costly); Bloodborne 60 fps patch in "Patches" | Bloodborne without drops; The Last Guardian with artefacts |
| **Eden / Lichii** (Switch, Switch 2) | `lichii-bc250` (znver2, PGO, ThinLTO, no RDSEED); CPU accuracy "Auto"; GPU ASTC decoding; Vulkan pipeline cache; "Conservative" VRAM mode; `EDEN_NX2_FORCE_MESH_FALLBACK=1` | TOTK ~35 fps (Eden + NX Optimizer) vs 20 under Ryujinx; Ocarina via Lichii 40 fps, ~80 with ×2 frame generation |
| **Dolphin** (GameCube, Wii) | Vulkan; hybrid ubershaders or compile before start; dual core | "excellent" |
| **PCSX2** (PS2) | Vulkan; MTVU on; internal resolution ×3 or ×4 | "excellent" |
| **Cemu** (Wii U) | Vulkan; async shader compile; multi-core recompiler | BotW ~50 fps in the open, dips to 40 (8 cores) |
| **PPSSPP, Azahar, Vita3K** | defaults, Vulkan | PPSSPP at ×4 without throttling |
| **Xenia** (Xbox 360) | do not use | freezes the system, black screen in game |

## Kyty (PS5): what is possible

The BC-250 **is not a PS5**: no PS5 security processor, no video block, no general compatibility.
KytyPS5-Native is an **experimental** emulator that runs a few titles, from your own copies: Astro
Bot 45–55 fps and GT7 40–60 fps reported, with crashes.

Documented settings (MastaG/bc250-emulators, README):
- `ttm.pages_limit=3670016` (14 GiB of GTT) and `amdgpu.sched_policy=2 amdgpu.vm_update_mode=0
  amdgpu.cwsr_enable=0` on the kernel command line. The last three only act on KFD (compute), not on
  Vulkan games, and `sched_policy` taints the kernel.
- a **512 MiB** VRAM carve-out: `sudo bc250-tune apply vram 512`;
- the `kyty-mem` stage: zswap shrinker off, `lru_gen min_ttl_ms=0`, `compact_unevictable_allowed=0`;
- the `kyty-lodhw` service (a root helper; any member of the `render` group can read GPU registers
  and write a few of them: be aware);
- a PS5 game folder **without Btrfs compression** (`chattr +m` on the empty folder; only files
  copied afterwards benefit);
- `KYTYPS5_LOG=0`; `KYTY_FLIP_RATE=1` for games that stream heavily; Steam Input off for the
  emulator;
- with MastaG's kernel only: `amdgpu.bc250_gfx_eop_events=2` and the streaming settings, which bring
  frames over 40 ms from 12 to 5 %; `bc250_fault_prefault` at 16 (a higher value crashes one title
  every other run).

## Screen streaming (Steam Link, Sunshine)

Without the VCN block there is no hardware encoding. simpmix/bc250-encoding-decoding-fix provides
a **software** VA-API driver (x264 on the CPU by default): it takes CPU away from the game. If you
want it, enable it **per application**, not system-wide: its installer forces `OMP_NUM_THREADS=2`
on every program and replaces a Mesa file.
