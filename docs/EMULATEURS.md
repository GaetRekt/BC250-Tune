# Émulateurs

*[English version](EMULATEURS.en.md)*

La BC-250 est le plus souvent **limitée par le CPU** en émulation : 6 cœurs Zen 2 (8 débloqués)
répartis sur deux CCX de 4 Mio de L3. Les gains viennent donc d'abord de l'étage `cores` (après
test de chaque cœur), du réglage CPU et de l'ordonnanceur, plus que du GPU.

Les résultats ci-dessous sont **rapportés** par des tiers. Ils ne sont pas mesurés ici et
portent souvent sur une seule carte.

## Réglages communs

- **Vulkan partout**, et les versions Linux natives de préférence (Ryujinx natif est plus rapide
  que sous Proton).
- **Cache de shaders** : étage `shader-cache` (`MESA_SHADER_CACHE_MAX_SIZE=10G`). Le plafond Mesa
  par défaut est de 1 Go.
- **Fréquence GPU plancher** : un émulateur limité par le CPU charge peu le GPU, et le gouverneur
  peut le laisser à 1000 MHz. Si l'image saccade alors que le GPU reste bas, relevez la plage
  minimale du gouverneur pendant la partie (plage D-Bus, ou profil du greffon).
- **Ne compilez jamais un émulateur avec `-march=native`** : l'instruction RDSEED renvoie toujours
  `0xffffffff` sur cet APU, et les programmes qui l'appellent sans tester CPUID bouclent. Utilisez
  `-march=znver2 -mno-rdseed`, comme les paquets de MastaG/bc250-emulators.
- **Mémoire** : zswap avec un fichier d'échange de 16 à 32 Gio sur NVMe, plutôt que zram. Lichii et
  Ocarina demandent environ 10 Gio de RAM et 6 Gio de mémoire GPU.

## Par émulateur

| Émulateur | Réglages proposés | Résultat rapporté sur BC-250 |
|---|---|---|
| **RPCS3** (PS3) | décodeurs PPU et SPU en LLVM ; « Preferred SPU threads » à 3 (6 cœurs) ou 4 (8 cœurs) ; SPU Loop Detection ; shaders « Async (multi-threaded) » ; xfloat selon la fiche du jeu | Ratchet & Clank 45–60 i/s ; Uncharted stable |
| **shadPS4** (PS4) | Vulkan ; « readbacks » seulement si le jeu en a besoin (coûteux) ; correctif 60 i/s de Bloodborne dans « Patches » | Bloodborne sans chute ; The Last Guardian avec artefacts |
| **Eden / Lichii** (Switch, Switch 2) | `lichii-bc250` (znver2, PGO, ThinLTO, sans RDSEED) ; précision CPU « Auto » ; décodage ASTC sur le GPU ; cache de pipelines Vulkan ; mémoire vidéo « Conservative » ; `EDEN_NX2_FORCE_MESH_FALLBACK=1` | TOTK ~35 i/s (Eden + NX Optimizer) contre 20 sous Ryujinx ; Ocarina via Lichii 40 i/s, ~80 avec génération d'images ×2 |
| **Dolphin** (GameCube, Wii) | Vulkan ; ubershaders hybrides ou compilation avant démarrage ; double cœur | « excellent » |
| **PCSX2** (PS2) | Vulkan ; MTVU actif ; définition interne ×3 ou ×4 | « excellent » |
| **Cemu** (Wii U) | Vulkan ; compilation asynchrone ; recompilateur multicœur | BotW ~50 i/s en terrain ouvert, creux à 40 (8 cœurs) |
| **PPSSPP, Azahar, Vita3K** | défauts, Vulkan | PPSSPP en ×4 sans bridage |
| **Xenia** (Xbox 360) | à ne pas utiliser | fige le système, écran noir en jeu |

## Kyty (PS5) : ce qui est possible

La BC-250 **n'est pas une PS5** : pas de processeur de sécurité de PS5, pas de bloc vidéo, pas de
compatibilité générale. KytyPS5-Native est une émulation **expérimentale** qui fait tourner
quelques titres, à partir de vos propres copies : Astro Bot 45–55 i/s et GT7 40–60 i/s rapportés,
avec des plantages.

Réglages documentés (MastaG/bc250-emulators, README) :
- `ttm.pages_limit=3670016` (14 Gio de GTT) et `amdgpu.sched_policy=2 amdgpu.vm_update_mode=0
  amdgpu.cwsr_enable=0` sur la ligne de commande du noyau. Ces trois derniers n'agissent que sur
  KFD (calcul), pas sur les jeux Vulkan, et `sched_policy` marque le noyau comme altéré.
- réserve vidéo de **512 Mio** : `sudo bc250-tune apply vram 512` ;
- étage `kyty-mem` : shrinker zswap coupé, `lru_gen min_ttl_ms=0`, `compact_unevictable_allowed=0` ;
- service `kyty-lodhw` (aide en root ; tout membre du groupe `render` peut lire les registres du
  GPU et en écrire quelques-uns : à savoir) ;
- dossier des jeux PS5 **sans compression Btrfs** (`chattr +m` sur le dossier vide ; seuls les
  fichiers copiés ensuite en profitent) ;
- `KYTYPS5_LOG=0` ; `KYTY_FLIP_RATE=1` pour les jeux qui chargent beaucoup en continu ;
  Steam Input coupé pour l'émulateur ;
- avec le noyau de MastaG seulement : `amdgpu.bc250_gfx_eop_events=2` et les réglages de
  streaming, qui ramènent les images de plus de 40 ms de 12 à 5 % ; `bc250_fault_prefault` à 16
  (une valeur plus haute fait planter un titre une fois sur deux).

## Diffusion d'écran (Steam Link, Sunshine)

Sans bloc VCN, il n'y a pas d'encodage matériel. simpmix/bc250-encoding-decoding-fix fournit un
pilote VA-API **logiciel** (x264 sur le CPU par défaut) : il prend du CPU au jeu. Si vous le
voulez, activez-le **par application**, pas pour tout le système. Son installateur impose
`OMP_NUM_THREADS=2` à tous les programmes et remplace un fichier de Mesa.
