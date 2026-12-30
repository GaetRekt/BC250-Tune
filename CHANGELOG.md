# Journal des modifications / Changelog

## 0.3.0

Rien n'est à refaire sur une carte déjà réglée : étages et validations restent valables. Pour mettre
à jour, voir le README. Cette version a passé les essais sans matériel ; elle n'a pas encore tourné
sur une vraie carte.

**Protection de la carte**
- La surveillance éteint proprement la machine si le GPU, le CPU ou un VRM reste 60 s au-dessus de sa
  limite d'arrêt, ou 10 s pour le GPU quand son gouverneur est arrêté ou n'obéit pas. Avant, elle ne
  le faisait que pour le GPU, gouverneur arrêté. Une limite durcie dans `limits.conf` avance aussi cet
  arrêt.
- Si le gouverneur refuse de baisser le GPU, le journal le dit et la demande est refaite toutes les
  10 s. Avant, il notait une baisse qui n'avait pas eu lieu.
- Une limite écrite avec un zéro devant (`085`) est lue 85. Avant, elle coupait l'arrêt d'urgence sans
  rien dire.
- Le réglage CPU d'origine est remis à chaque dépassement qui touche le CPU, plus seulement au premier
  depuis le démarrage.

**Gel ou coupure pendant un réglage**
- Un `apply gpu`, `govcurve`, `cpu` ou `cores` coupé en route est défait au démarrage suivant, ou
  aussitôt après un Ctrl-C ou une fin de session SSH. Avant, une courbe jamais essayée pouvait rester
  en place et la sauvegarde d'origine être perdue.
- Les sauvegardes et les marques sont écrites sur le disque avant de continuer.
- Un retour arrière qui n'aboutit pas (disque plein) le dit et garde la sauvegarde.
- Deux actions sur le GPU ou le CPU ne peuvent plus se croiser.

**Essais plus honnêtes**
- Une courbe GPU n'est validée que si le GPU a vraiment travaillé : au moins la moitié du temps de
  charge au plafond demandé, à 50 W ou plus. Un essai laissé sur le bureau ne valide plus rien.
- Un essai raté retire la validation déjà acquise : le réglage ne revient plus au démarrage.
- Une erreur du noyau suivie d'un très long journal n'est plus manquée.
- Copier une nouvelle version pendant qu'une commande tourne ne la fait plus finir en erreur.

**Autre machine, réserve vidéo**
- Un disque déplacé dans un autre PC n'y règle plus rien : ni processeur, ni ventilateur, ni CMOS.
- `rollback vram` ne remet que la taille : une horloge ou un timing mémoire changé depuis reste tel
  quel, et rien n'est écrit si la CMOS a été effacée.

**README** : mise à jour, désinstallation, gel pendant un réglage, programmes avec lesquels le script
parle, et projet réalisé avec l'IA.

145 essais sans matériel, dont 38 nouveaux ; 36 d'entre eux échouent sur 0.2.1.

### English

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

Mesures du 28/12/2026 sur la même carte : 8 cœurs par le BIOS MeiMeiDXEv3, 36 CU par masque WGP,
Mesa de MastaG. / Measurements of 28/12/2026 on the same board: 8 cores through the MeiMeiDXEv3
BIOS, 36 CUs through the WGP mask, MastaG's Mesa.

- **Défaut corrigé** : `check` disait l'IOMMU active alors qu'elle était coupée dans le BIOS (avec
  `nullglob`, un `ls` sur un `/sys/class/iommu` vide réussissait). / **Fixed**: `check` reported the
  IOMMU as active while it was disabled in the BIOS (with `nullglob`, `ls` on an empty
  `/sys/class/iommu` succeeded).
- `check` affiche les états de repos publiés et avertit quand C3 l'est sans
  `processor.max_cstate` ≤ 2 : les tables ACPI du BIOS MeiMeiDXEv3 le publient, alors qu'il fige
  cette carte. / `check` lists the published idle states and warns when C3 is published without
  `processor.max_cstate` ≤ 2: the MeiMeiDXEv3 BIOS tables publish it, and it freezes this board.
- Documentation : 8 cœurs par le menu MeiMeiDXEv3 (réglages, procédure fil par fil avec
  `maxcpus=1`, `processor.max_cstate=2`) ; 40 CU par masque WGP (lecture des masques d'usine,
  méthode groupe par groupe, retour par le noyau d'origine), 36 CU retenus sur la carte mesurée ;
  mesures FurMark à 24 et 36 CU, avec et sans charge CPU (+41 % de score à 36 CU / 2000 MHz) ;
  Mesa de MastaG installée paquet par paquet ; le greffon « BC-250 Performance » fixe le vrai
  plafond du GPU au démarrage ; `chmod -R go-w` après une installation depuis une archive. / Docs:
  8 cores through the MeiMeiDXEv3 menu (settings, thread-by-thread procedure with `maxcpus=1`,
  `processor.max_cstate=2`); 40 CUs through the WGP mask (reading the factory masks, group-by-group
  method, way back through the stock kernel), 36 CUs kept on the measured board; FurMark
  measurements at 24 and 36 CUs, with and without CPU load (+41 % score at 36 CUs / 2000 MHz);
  MastaG's Mesa installed package by package; the "BC-250 Performance" plugin sets the real GPU
  ceiling at boot; `chmod -R go-w` after installing from an archive.
- 107 essais sans matériel, dont 2 nouveaux qui échouent sur 0.2.0. / 107 hardware-free tests, 2
  new ones that fail on 0.2.0.

## 0.2.0

Mise en accord avec une carte réglée le 27/12/2026 (BIOS MeiMeiDXEv3, noyau de MastaG). / Brought
in line with a board tuned on 27/12/2026 (MeiMeiDXEv3 BIOS, MastaG's kernel).

- **Défaut corrigé** : `apply gpu` ne vérifiait pas que le gouverneur tournait encore après son
  redémarrage ; une courbe refusée laissait l'étage appliqué et le GPU à sa fréquence de repos.
  L'étage est maintenant défait et le gouverneur relancé sur l'ancienne configuration. / **Fixed**:
  `apply gpu` did not check that the governor still ran after its restart; the stage is now undone
  and the governor restarted on the old configuration.
- Étage `govcurve` : courbe GPU mesurée (`"2000:910 2100:960"`), tension jamais décroissante,
  plancher de 900 mV dès 1850 MHz, puis droite de 900 mV à 2000 MHz à 950 mV à 2100 MHz (plus basses
  tensions restées stables ; 870 et 930 mV ont figé), courbe de
  référence au-delà de 2100 MHz, contrôle à blanc avant toute question, validation exigée comme
  pour `gpu`. / `govcurve` stage: measured GPU curve, never-decreasing voltage, 900 mV floor from
  1850 MHz, then the line from 900 mV at 2000 MHz to 950 mV at 2100 MHz (lowest voltages that stayed
  stable; 870 and 930 mV froze), reference curve above 2100 MHz, dry
  check first, validation required like `gpu`.
- Étage `fan` : courbe max(GPU edge, CPU Tctl) → PWM du pilote `nct6687`, 100 % dès 80 °C ou
  sur température illisible, mode d'origine rendu à l'arrêt ; refusé si un autre service pilote le
  ventilateur ou si la sortie est déjà en mode manuel. / `fan` stage: fan curve on the `nct6687` PWM output, full speed from 80 °C or on an
  unreadable temperature, original mode given back on stop.
- Noyau de MastaG : `gpu` et `govcurve` passent le gouverneur en mode noyau ; `check` signale des
  méthodes du gouverneur qui ne vont pas avec le noyau, l'absence de noyau de secours et un dépôt
  `[bc250-cachyos]` placé avant ceux de CachyOS. / MastaG's kernel: kernel governor mode, and
  `check` reports mismatched governor methods, a missing fallback kernel and a misplaced repository.
- BIOS MeiMeiDXEv3 : détecté par ses variables EFI ; `cores` et `vram` refusés (menu du BIOS,
  onglet Chipset), `acpi` refusé si son injection ACPI est activée. / MeiMeiDXEv3 BIOS: detected
  from its EFI variables; `cores` and `vram` refused, `acpi` refused when its ACPI injection is on.
- Documentation : `docs/MESURES.md` (mesures FurMark, gels, 40 CU), procédure de flash
  MeiMeiDXEv3 avec empreintes, noyau de MastaG installé à côté du noyau d'origine. / Docs:
  measurements, MeiMeiDXEv3 flash procedure with hashes, MastaG's kernel next to the stock one.
- 105 essais sans matériel, dont 28 nouveaux ; 26 d'entre eux échouent sur 0.1.1. / 105
  hardware-free tests, 28 new ones; 26 of them fail on 0.1.1.

## 0.1.1

Relecture de sécurité avant le premier essai sur une vraie carte. / Safety review before the first
run on a real board.

- Un capteur trouvé puis illisible trois fois de suite arrête l'essai (et déclenche la
  surveillance) au lieu d'être ignoré ; `bc250_vrm` renvoie justement une erreur quand le courant
  sort de sa plage. / A sensor that becomes unreadable stops the test instead of being skipped.
- Capteurs GPU lus seulement sur le GPU 1002:13fe, pas sur une autre carte amdgpu. / GPU sensors
  only from the BC-250 GPU.
- `validate` : Ctrl-C, fin de session (SIGHUP) ou arrêt défont l'étage essayé et arrêtent la
  charge ; un essai tué par `kill -9` est rattrapé par la surveillance. Intervalle de lecture
  plafonné à 2 s. / Interrupted tests undo the stage; killed tests are cleaned up by the monitor.
- Seul un essai complet (3 cycles de 240 s, `--load cpu` pour le CPU) valide un étage. L'étage
  `gpu` non validé, ou en profil sûr, est défait au démarrage. / Only a complete test validates; an
  unvalidated `gpu` stage is undone at boot, and in the safe profile.
- `cores` : chaque cœur seul puis tous ensemble avant tout réarmement au démarrage ; un essai
  `core:N` est un essai de l'étage ; refus si 16 fils sont déjà en ligne ; le réglage CPU repasse
  à « non validé ». / Per-core and all-core validation before any re-arm.
- La surveillance remet le CPU d'origine sur un dépassement qui le concerne. / The monitor resets
  the CPU on a CPU-related breach.
- `cpu` : limite de température du SMU 5 °C sous l'arrêt (85 °C) ; tension relue après écriture,
  CPU remis d'origine au-delà de 1250 mV. / SMU limit below the abort threshold; read-back voltage
  check.
- `gpu` refusé avec plus de 24 CU (noyau MastaG, variable EFI `MeiMeiDXEv3CuVar`, KFD) ; `acpi` refusé si le BIOS fournit déjà cpufreq. / `gpu` refused
  above 24 CUs; `acpi` refused when the BIOS already provides cpufreq.
- Retour arrière : un étage plus récent qui a sauvegardé le même fichier est défait d'abord. /
  Rollback undoes a newer stage sharing a file first.
- `BC250_TUNE_TEST=1` exige `BC250_TUNE_ROOT`. / Test mode requires a fake root.
- Documentation : gain de `scx_lavd` attribué correctement. / `scx_lavd` gain correctly attributed.
- 77 essais sans matériel, dont 24 nouveaux qui échouent tous sur 0.1.0 (`tests/test_safety_review.py`). / 77 hardware-free tests, 24 new ones that all fail on 0.1.0.

## 0.1.0

Première version. / First release.

- Commandes / commands : `check`, `plan`, `apply`, `validate`, `rollback`, `status` ; services
  `guard`, `boot-check`, `cpu-boot`, `cores-boot`.
- Étages / stages : `guard`, `sensors`, `acpi`, `smu-order`, `scx-gaming`, `shader-cache`,
  `kyty-mem`, `gpu`, `cpu`, `cores`, `vram`.
- Limites réglables, seulement plus strictes / adjustable limits, stricter only (`etc/limits.conf`).
- 53 essais sans matériel / 53 hardware-free tests (`python3 tests/run_tests.py`).
- Documentation FR/EN : matériel, étages, BIOS, émulateurs, projets étudiés.

### Pas encore fait / Not done yet

- Réappliquer le réglage CPU après une sortie de veille `s2idle` (le micrologiciel remet ses
  horloges) / reapply the CPU setting after `s2idle` resume.
- Sous-voltage GPU automatisé (méthode documentée) / automated GPU undervolt (method documented).
- Garder 7 cœurs quand un seul est défectueux (`maxcpus=1` et mise en ligne sélective) / keeping
  7 cores when one is faulty.
- Contrôle de l'horloge réelle sous charge (consigne − 50 MHz) / real clock check under load.
- Messages du script en anglais / English script messages.
- Essais sur une vraie carte : cette version n'a été essayée que sur un faux système de fichiers /
  testing on a real board: this release has only been exercised against a fake file system.
