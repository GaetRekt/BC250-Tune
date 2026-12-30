# Projets communautaires étudiés

*[English version](PROJETS.en.md)*

Étude faite en décembre 2026, en lecture seule : aucun script, Makefile ni installateur de ces
dépôts n'a été exécuté. Les références `fichier:ligne` renvoient au commit lu. Les tickets ont été
lus sur la page publique de chaque dépôt.

La liste de départ comptait 22 entrées, dont un doublon (MastaG/linux-cachyos-bc250 deux fois) :
21 dépôts distincts. Huit autres, trouvés en chemin, suivent.

**Verdicts** : *à reprendre* (méthode ou dépendance retenue), *en partie* (une partie seulement,
réécrite), *idées seulement* (rien de recopiable, souvent faute de licence), *à éviter*.

## Tableau

| Dépôt | Méthode | Verdict | Licence |
|---|---|---|---|
| MastaG/linux-cachyos-bc250 | noyau et Mesa patchés | à reprendre (voie B, à la main) | GPL-2.0 |
| redbeard1083/bc250-toolkit | script d'installation | idées seulement | aucune |
| bc250-collective/bc250_smu_oc | SMU (file 3) | en partie | MIT |
| e-tho/bc250-acpi-fix | tables ACPI par l'initrd | **à reprendre** (v1.1.1, embarqué) | MIT |
| WinnieLV/bc250-cu-live-manager | registres GPU à chaud (umr) | à éviter | aucune |
| movacx/bc250-control-center | application complète, bornes testées | à reprendre (bornes et méthodes) | MIT |
| rimidalv333/longshot-oberon | portage pour PS5 débridée | à éviter (hors sujet) | GPL-3.0 |
| rw-r-r-0644/bc250-smu-unlock | exploit du SMU | à éviter (option experte documentée) | MIT |
| Hexxeh/bc250-vrm-dkms | module hwmon du régulateur | **à reprendre, prérequis** | GPL-2.0 |
| GabriWar/bc250-core-cu-unlock | SMU `0x98`, BIOS, noyau | en partie | MIT (sauf `bios/`) |
| kalpakprod/awesome-bc250 | documentation | en partie | CC BY-SA 4.0 / MIT |
| Necrosiak/bc250-toolkit-decky | greffon Decky root | en partie (logique seulement) | BSD-3-Clause |
| fanoush/bc250_memcfg | CMOS (structure mémoire) | en partie (`UMA_SIZE`, réécrit) | MIT |
| superkeka/bc250-sleep | veille S3, variable EFI, modules | à éviter (idées) | GPL-2.0-only |
| L33TDUDE/BC250-safe-core-unlock | déblocage prudent des cœurs | en partie, meilleure base pour les cœurs | MIT |
| raphaeltournafond/bc250-themes | thèmes d'écran USB | en partie (méthode de mesure) | GPL-3.0 |
| Dkhanas/bc250-power-controller | montage Pico + script | idées seulement | aucune |
| simpmix/bc250-encoding-decoding-fix | VA-API logiciel | à éviter (option de diffusion à part) | GPL-3.0-only |
| MastaG/bc250-emulators | paquets d'émulateurs | en partie (réglages documentés) | aucune |
| tmlivergood-prog/bc250-taskmgr | gestionnaire de tâches | à éviter | aucune |
| Snk-B/bc250-packages | paquets binaires | à éviter | non déclarée |
| isaacalvex/BC250-Beach-Setup | assistant Kyty | à éviter (idée de diagnostic) | aucune |

---

## Les 21 dépôts de la liste

### MastaG/linux-cachyos-bc250
- **Ce qu'il fait** : dépôt pacman (paquets construits par GitHub Actions) d'un noyau CachyOS
  patché, d'une Mesa patchée, de trois Proton avec FSR4/OptiScaler et de paquets annexes.
  - `0010-cyan-skillfish-sclk-range.patch:9-12` : plage SCLK 350–2230 MHz, VDDC inchangé
    (700–1129 mV).
  - Même patch, `:94-146` : tension montée avant la fréquence, fréquence baissée avant la tension.
  - `0011-bc250-40cu-unlock.patch:47-95` et `0029-bc250-cc-wgp-mask.patch` : 40 CU au chargement
    d'amdgpu, globalement ou par WGP. Désactivé par défaut.
  - `0021-bc250-vrm-memory-hwmon.patch` : `bc250_vrm` (chargé) et `bc250_memory` (désactivé).
  - `0001`–`0004` : `gpu_busy_percent` juste, table SMU 6 ou 8 cœurs.
  - `0044-bc250-dynamic-uma-scanout.patch` : `bc250_dynamic_uma` contre `Failed to pin framebuffer`
    avec 512 Mio.
  - Fonctions utilisées par Kyty (interruptions de fin de pipe, vidages TLB).
- **Gains** : calcul asynchrone sur Cyberpunk, « +10 à 15 i/s » (README:242), +20 à 25 % selon
  DryhoppedIPA ; mesh shaders ; 2230 MHz.
- **Risques** :
  - une réinitialisation GPU ne revient pas (#15, #23, #24) ;
  - régressions (#26 blocages, #38 corruption RDR2) ; rebase 7.4 noté « Not run on a board » ;
  - paquets non signés (`Optional TrustAll`) ;
  - VRM GPU de 92 à 120 °C en 80 s à 2230 MHz (docs/AI.md:292) ;
  - télémétrie fausse avec 8 cœurs sans SMU patché (`0001…:115-127`) ;
  - certaines cartes demandent +25 mV avec le calcul asynchrone (README:245).
- **Réversibilité** : bonne. On garde `linux-cachyos` en secours ; le dépôt conserve les
  3 versions précédentes de chaque paquet.
- **Maintenance** : très active (plusieurs versions par jour) ; 7 tickets ouverts.
- **Verdict** : à reprendre comme voie B, installée à la main, noyau puis Mesa, sans le
  méta-paquet. Le paquet `bc250-fixes` modifie l'amorçage et désinstalle `steamos-manager` depuis
  un crochet pacman. Seuls ses réglages sysctl et tmpfiles sont repris (étage `kyty-mem`, valeurs
  réécrites).

### redbeard1083/bc250-toolkit
- **Ce qu'il fait** : script Bash interactif de 6912 lignes. Il installe surtout d'autres projets
  (clone de `main`, AUR, `curl`). Il propose des profils CPU (3500/−22 à 4000/−30) et GPU
  (1500 à 2350 MHz), les 40 CU par `umr` et les 8 cœurs.
- **Défauts** :
  - `sed` qui tronque `/etc/mkinitcpio.conf` après la ligne HOOKS (l. 3265) ;
  - `pacman -Syu --noconfirm` caché dans l'installation du gouverneur CPU (l. 505) ;
  - mise à jour depuis `main` sans empreinte (l. 6525-6570) ;
  - profils « Extreme » 2300–2350 MHz sous-voltés de 30 à 35 mV par rapport à la courbe du
    gouverneur ;
  - ticket #15 : deux services SMU qui démarrent ensemble.
- **Gains** : ceux des outils qu'il installe. Le « +7–8 % » obtenu en coupant sched_ext vient
  d'un seul utilisateur.
- **Réversibilité** : menu « Revert » complet.
- **Maintenance** : 50 commits, dernier le 28/11/2026, 179 étoiles.
- **Verdict** : idées seulement (catalogue et table de profils). **Aucune licence** : rien n'est
  recopiable.

### bc250-collective/bc250_smu_oc
- **Ce qu'il fait** : bibliothèque d'accès au SMU par la fenêtre SMN (`transport.py:56-64`). Elle
  déclare cinq files de messages (`api.py:13-19`). L'outil emploie `0x50` (décalage de courbe),
  `0x8F` (fréquence CPU), `0x8B`/`0x8C` (température max CPU et GPU), `0x9A`, `0x36` (tension) et
  `0x43` (fréquence d'un cœur). `bc250-detect` monte par pas de 100 MHz avec 10 s de `stress`
  (`bc250_detect.py:91-154`) ; `bc250-apply` installe un service.
- **Gains** : PassMark +14 % à 4,1 GHz / 1,30 V ; environ −200 mV à 3,5 GHz.
- **Risques** : l'auteur a détruit une carte en montant la fréquence sans sous-voltage (README,
  « Disclaimer »). La validation de 10 s est trop courte. Aucun plafond de tension relu au
  démarrage. Son service n'est pas ordonné par rapport au gouverneur GPU.
- **Réversibilité** : tout est volatil ; un redémarrage rend l'état d'origine.
- **Maintenance** : active (21/11/2026), tous les tickets fermés.
- **Verdict** : en partie. Repris en réécriture minimale (`lib/smu.py`) : les adresses des boîtes
  aux lettres, le codage, le modèle de tension prévue et la règle « décalage d'abord ». Liste
  blanche réduite ; `0x9A` non repris, son effet sur le GPU n'étant pas documenté.

### e-tho/bc250-acpi-fix
- **Ce qu'il fait** : trois SSDT chargées par l'initrd. `SSDT-CPU` : C1 et C2 sur 16 processeurs,
  C3 volontairement absent (`:14-15`). `SSDT-PST` : 8 états de 3200 à 800 MHz. `SSDT-STUBS` :
  méthodes vides contre des erreurs ACPI.
- **Gains** : cpufreq et cpuidle, qui n'existent pas du tout sans lui.
- **Risques** : le tag v1.1.0 publie C3, qui fige la carte ; prendre v1.1.1. La commande `sed` du
  README tronque `mkinitcpio.conf`.
- **Réversibilité** : totale (retirer les tables, régénérer l'initramfs).
- **Maintenance** : 5 commits, dernier le 05/10/2026.
- **Verdict** : **à reprendre**. Les sources v1.1.1 sont embarquées dans `third_party/` avec leur
  licence et contrôlées par empreinte ; installation par un fichier `mkinitcpio.conf.d`.

### WinnieLV/bc250-cu-live-manager
- **Ce qu'il fait** : écrit à chaud, avec `umr`, les registres qui allument les WGP
  (`bc250-cu-live-manager.sh:1345-1360`) pendant que le pilote tourne. Il débloque aussi les
  cœurs par `0x98` (l. 656-716).
- **Problèmes** : le pilote voit toujours 24 CU (tickets #2, #9). L'écriture à chaud « peut figer
  le GPU » (l. 282-291). `umr` se casse après une mise à jour (#11).
- **Maintenance** : 221 étoiles, 3 tickets ouverts.
- **Verdict** : à éviter. **Aucune licence.** Le noyau de MastaG fait la même chose
  proprement, au chargement du pilote.

### movacx/bc250-control-center
- **Ce qu'il fait** : application Python (Qt, terminal, web, greffon Decky) avec des aides
  privilégiées étroites et un contrat de limites unique, testé octet par octet
  (`privileged/lib/bc250_contract.py`). Elle embarque une copie épinglée et vérifiée de
  bc250_smu_oc.
- **Bornes** : CPU 3100–4200 MHz, VID 950–1325 mV, Tmax 70–90 °C ; GPU jamais sous 920 mV pour
  Oberon ; UMA 2048 interdit ; courbes de ventilateur. Méthode de test CPU par paliers, avec arrêt
  au-delà de 1325 mV ou au bridage (`cpu-smu-helper:389-472`). Elle signale que le gouverneur GPU
  ne verrouille que chaque accès de 32 bits (`gddr6-temp-helper:20-45`).
- **Risques** : faibles par conception ; viennent des fonctions optionnelles (déblocage, patch
  SMU de la GDDR6, clés USB de BIOS) et de l'interface web.
- **Maintenance** : très active (27/12/2026), 287 étoiles ; ticket #42 (512 Mio et mémoire
  dynamique sur noyaux récents).
- **Verdict** : à reprendre comme référence : bornes, méthode de test, interdiction de 2048 Mio,
  verrou global du SMU. Pas installé : trop lourd pour une console, et un client SMU de plus.

### rimidalv333/longshot-oberon
- **Ce que c'est** : portage d'un jeu vers une **vraie PS5** débridée. « Oberon » y désigne la puce
  de la PS5. Ne tourne pas sur la BC-250.
- **Seul intérêt** : ses notes sur le chemin NGG de gfx1013 (`host/hos_main.c:2478-2500`).
- **Verdict** : à éviter, hors sujet.

### rw-r-r-0644/bc250-smu-unlock
- **Ce qu'il fait** : exploite un débordement d'anneau du SMU (`unlock.py:41-179`) pour ouvrir les
  accès sécurisés, puis écrit du code dans la SRAM du SMU (`patcher.py:48-59`) : table de métriques
  8 cœurs, appel de fonctions du micrologiciel, masque de cœurs arbitraire.
- **Gains** : aucun direct. C'est la seule voie logicielle vers une télémétrie 8 cœurs juste sur le
  noyau de MastaG.
- **Risques** : « BIOS 3 only » (README) ; pouvoir total sur le SoC ; une collision avec un autre
  client SMU pendant l'exploit serait imprévisible. Tout est volatil : pas de brique par cette
  voie.
- **Verdict** : à éviter dans un script partagé ; option experte documentée.

### Hexxeh/bc250-vrm-dkms
- **Ce qu'il fait** : adaptateur SMBus sur la Super I/O NCT6687 (`nct6687_smbus.c`) et client
  PMBus du régulateur ISL69247 (`bc250_vrm_core.c`). Expose le 12 V, les tensions, courants,
  températures et seuils. N'écrit que le registre PAGE (`:93-103`). Ne se charge que sur une
  carte « AMD BC-250 » (`:298`).
- **Gains** : la seule mesure du 12 V et des VRM.
- **Risques** : faibles ; contention possible avec le micrologiciel sur le même bus, non
  observée. La configuration de l'EC n'est pas remise en place (corrigé par la PR #2).
- **Maintenance** : v1.1.0 du 02/11/2026.
- **Verdict** : **à reprendre, prérequis**. Dépendance installée à part (GPL-2.0, non recopiée).

### GabriWar/bc250-core-cu-unlock
- **Ce qu'il fait** : `bc250-8core-unlock.sh` lit le masque `0x0115A870` (l. 36), refuse tout
  autre masque que `0x77` (l. 157-160), envoie `0x98` et relit. Son mode « boot » réarme sans
  redémarrer (l. 200-225). L'outil 40 CU écrit une option du noyau patché. `bios/` contient une
  image AMI modifiée et AFU.
- **Gains** : 7-zip +26,9 % (README:14).
- **Risques** :
  - « 100 % healthy » est contredit par d'autres cartes ;
  - pas de verrou SMU (« the race is not formally eliminated ») ;
  - test de 20 s sur un seul fil par cœur ;
  - une version précédente redémarrait toute seule et a fait boucler une carte.
- **Maintenance** : un seul jour de commits, 3 tickets sans réponse.
- **Verdict** : en partie. Repris : la séquence avec garde-fous, le mode « boot » sans redémarrage,
  l'avertissement de revalidation. `bios/` n'est pas redistribuable.

### kalpakprod/awesome-bc250 (aujourd'hui mkukuruza/awesome-bc250)
- **Ce que c'est** : manuel en trois langues, base de faits issue de Telegram, Discord et Reddit,
  catalogue de 440 projets.
- **Utile** : `08-bios.md` (empreintes, J4004), `09-overclock-undervolt.md`, `03-power-supply.md`
  (190 W en jeu, 240–250 W en charge synthétique), `04-cooling.md` (seuils).
- **Limite** : beaucoup de sources sont des groupes Telegram privés, invérifiables.
- **Verdict** : en partie. Carte des sources et chiffres de sécurité, recoupés un par un.

### Necrosiak/bc250-toolkit-decky
- **Ce qu'il fait** : greffon Decky root. Il débloque les cœurs (script MIT de rw-r-r-0644) et les
  rétablit au démarrage (`main.py:1960-2047`) : 2 essais au plus, `bc250.nocoreunlock`, refus si
  le masque n'est pas `0x77`. Il gère aussi les CU, l'UMA par la variable EFI `AmdSetup`, et les
  options de lancement par jeu.
- **Risques** :
  - mise à jour automatique silencieuse et sans signature d'un greffon root (l. 764-805) ;
  - options de lancement téléchargées et écrites sans validation (l. 1272-1360) ;
  - redémarrage automatique après 30 s.
- **Verdict** : en partie, la logique seulement (plafond d'essais, interrupteur noyau, refus des
  masques inconnus), reprise sans redémarrage automatique.

### fanoush/bc250_memcfg
- **Ce qu'il fait** : lit et écrit la structure mémoire de la CMOS (`main.cpp:22-46`, `:244-258`) :
  signature, somme de contrôle, horloge GDDR6, timings, `UMA_SIZE`.
- **Défauts** : plages non contrôlées (`tCL` accepte 1–255, l. 102) ; signature présente non
  vérifiée avant écriture ; pas de relecture.
- **Risques** : `UMA_SIZE`, faible ; horloge et timings : carte muette qu'un effacement de la CMOS ne
  répare pas toujours.
- **Verdict** : en partie. Seul `UMA_SIZE` est repris, réécrit avec garde-fous (`lib/memcfg.py`).

### superkeka/bc250-sleep
- **Ce qu'il fait** : ajoute `\_S3` par SSDT, passe l'option BIOS « DC BTC » à 690 mV en réécrivant
  la variable EFI `AmdSetup` (`tools/setvar.py:15-55`), et installe des modules qui modifient le
  pont sud et une variable interne d'amdgpu par kprobe (`src/bc250_pm.c:145-187`).
- **Risques** :
  - blocages dans le micrologiciel à 54–102 W, sans contrôle de l'OS ;
  - DC BTC jamais remis sur Auto à la désinstallation (`install.sh:44`) ;
  - tickets #9 (hibernation bloquée) et #6 (gouverneur en boucle après un réveil).
- **Idées reprises** : vérifier DC BTC (fait par `check` et l'étage `cpu`), réappliquer les
  réglages après une reprise, chien de garde matériel `sp5100_tco`.
- **Verdict** : à éviter.

### L33TDUDE/BC250-safe-core-unlock
- **Ce qu'il fait** :
  - service tôt au démarrage, refusé si le gouverneur tourne (`bin/bc250-7c:782-784`) ;
  - empreinte du script amont vérifiée (l. 37-39), marqueur de tentative, 3 essais, détection
    d'un gel du micrologiciel ;
  - démarrage avec `maxcpus=1`, puis mise en ligne des seuls cœurs sains ;
  - test d'un cœur seul (`stress-ng --verify`, 300 à 600 s), puis de tous ;
  - repli sur 7 cœurs (v1.4).
- **Risques** : si le service de mise en ligne ne tourne pas, la machine reste sur 1 CPU ; chaque
  démarrage à froid devient deux démarrages. Ticket #2 : avec un CPU à 4 GHz, le cœur fautif
  change d'une passe à l'autre, d'où la règle de tester à fréquence d'origine.
- **Verdict** : en partie ; la meilleure base pour garder 7 cœurs quand un seul est défectueux.
  `bc250-tune` en reprend les tests par cœur et la règle de reproductibilité. Le choix de 7 cœurs
  reste manuel.

### raphaeltournafond/bc250-themes
- **Ce que c'est** : thèmes pour un petit écran USB.
- **Utile** : la charge GPU calculée par les `fdinfo` DRM (`hardware.py:113-168`), puisque
  `gpu_busy_percent` est cassé sur cette carte.
- **Verdict** : en partie (méthode, réécrite si besoin) ; GPL-3.0.

### Dkhanas/bc250-power-controller
- **Ce que c'est** : montage Raspberry Pi Pico 2 W (bouton, réveil par manette, second
  ventilateur) et script SteamOS.
- **Idées** : sous-voltage GPU par paliers avec critère d'arrêt (`steamos/bc250-steamos-setup.sh:293-322`),
  courbe de ventilateur, moniteur de micro-saccades.
- **Verdict** : idées seulement ; aucune licence.

### simpmix/bc250-encoding-decoding-fix
- **Ce qu'il fait** : pilote VA-API logiciel (x264 sur le CPU par défaut, README:147).
  - Écrit `OMP_NUM_THREADS=2` pour tout le système (`build_and_install.sh:218-224`).
  - Remplace un fichier de Mesa à chaque démarrage.
  - `docs/hardware-notes.md:17-24` : VCN éteint par le PSP ; lire SMN `0x1f81c` fige l'APU ;
    modifier `$KDB` rend la carte muette.
- **Verdict** : à éviter dans un script de performance ; ses avertissements matériels sont repris.

### MastaG/bc250-emulators
- **Ce que c'est** : dépôt pacman d'émulateurs construits pour la BC-250 (`kytyps5-native-git`,
  `lichii-bc250`…), compilés `znver2` sans RDSEED, avec PGO et ThinLTO.
- **Utile** (README) : shrinker zswap coupé, `bc250_gfx_eop_events=2` (noyau MastaG), dossier PS5
  non compressé, `bc250_fault_prefault` à 16.
- **Verdict** : en partie ; réglages réécrits dans [EMULATEURS.md](EMULATEURS.md). Aucune licence.

### tmlivergood-prog/bc250-taskmgr
- **Ce qu'il fait** : gestionnaire de tâches Tkinter et page web locale.
- **Problèmes** : `fix_governor` désactive `bc250-smu-oc.service` (gui l. 168-176) ; la page web
  tue des processus et pilote des services sans jeton.
- **Verdict** : à éviter ; aucune licence.

### Snk-B/bc250-packages
- **Ce que c'est** : paquets binaires sans source.
- **Problèmes** :
  - serveur web sans authentification sur le port 8090, ouvert à tout le réseau ;
  - exploit du SMU à chaque démarrage ;
  - services réactivés à chaque mise à jour ;
  - `pacman -Sy --overwrite "*"` dans le README.
- **Seule idée** : l'avertissement selon lequel `set-method = "smu"` et `fix-metrics = true`
  saturent le SMU. Il vaut sur le noyau de MastaG, pas sur le noyau d'origine.
- **Verdict** : à éviter.

### isaacalvex/BC250-Beach-Setup
- **Ce que c'est** : assistant terminal en alpha pour préparer Kyty. Il ne règle aucune fréquence.
  Il vérifie la réserve vidéo de 512 Mio, la GTT d'au moins 14 Gio, les paramètres amdgpu et le
  service Kyty (`app/main.py:20-45`).
- **Verdict** : à éviter tel quel ; l'idée du diagnostic en lecture seule est reprise par `check`.
  Aucune licence.

---

## Trouvés en plus

| Dépôt | Ce qu'il apporte | Verdict |
|---|---|---|
| filippor/cyan-skillfish-governor (MIT) | le gouverneur GPU par le SMU. Accepte jusqu'à 10 V (`config.rs:415-440`) ; bridage désactivable par tout utilisateur par D-Bus ; #41 : GPU figé à la dernière consigne si le service meurt ; #39 : 500 MHz / 699 mV ont causé des dépassements de délai | à garder, encadré par `guard` et par les bornes de l'étage `gpu` |
| Hexxeh/bc250-memory-dkms (GPL-2.0+ / MIT) | températures des 8 puces GDDR6, en patchant la RAM du SMU (`bc250_smu_patch.c`) | option expérimentale, jamais pendant un réglage SMU |
| elektricM/amd-bc250-docs (CC BY-SA 4.0 / MIT) | la référence : paliers GPU, méthode de sous-voltage, ventilation, VRAM, 8 cœurs | référence |
| zachshallbetter/bc250-platform (Apache-2.0) | analyse statique du BIOS P3.00 (réglages CBS cachés), principe d'un ventilateur avec chien de garde | référence |
| TuxThePenguin0/bc250-bios (GitLab) | images P3.00 d'origine et « chipset menu » ; empreintes recoupées | référence des empreintes |
| rw-r-r-0644/bc250-core-unlock (MIT) | le script `0x98` repris par Necrosiak et L33TDUDE | méthode reprise |
| duggasco/bc250-40cu-unlock | mesures 40 CU : ×1,6 en calcul pour +30 W à 1500 MHz | référence |
| leafyjerk/elden-research (MIT) | mesures `scx_lavd` sur BC-250 ; méthode d'OC prudente (palier écrit avant d'être appliqué, jamais au démarrage sans validation) | référence |
