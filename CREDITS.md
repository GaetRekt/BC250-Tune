# Remerciements et sources / Credits and sources

Ce projet n'existerait pas sans le travail de la communauté BC-250. Rien n'est copié d'un dépôt sans
licence ; le code repris l'est sous sa licence, avec sa mention.

This project builds on the BC-250 community's work. Nothing is copied from an unlicensed repository;
reused code keeps its licence and notice.

## Code repris ou embarqué / Code reused or bundled

| Projet / Project | Licence | Ce qui est repris / What is reused |
|---|---|---|
| [e-tho/bc250-acpi-fix](https://github.com/e-tho/bc250-acpi-fix) v1.1.1 | MIT | tables `SSDT-*.dsl`, copiées sans modification dans `third_party/` / copied unmodified |
| [bc250-collective/bc250_smu_oc](https://github.com/bc250-collective/bc250_smu_oc) | MIT | adresses des boîtes aux lettres SMU, codage des arguments, modèle de tension prévue, règle « décalage d'abord » (réécrits dans `lib/smu.py`) / SMU mailbox addresses, argument encoding, predicted-voltage model, offset-first rule |
| [rw-r-r-0644/bc250-core-unlock](https://github.com/rw-r-r-0644/bc250-core-unlock) | MIT | séquence du masque de cœurs `0x98` (réécrite) / core-mask sequence (rewritten) |
| [fanoush/bc250_memcfg](https://github.com/fanoush/bc250_memcfg) | MIT | description de la structure mémoire de la CMOS (réécrite dans `lib/memcfg.py`) / CMOS memory structure layout |

## Méthodes et valeurs reprises / Methods and values reused

| Projet / Project | Licence | Apport / Contribution |
|---|---|---|
| [movacx/bc250-control-center](https://github.com/movacx/bc250-control-center) | MIT | bornes matérielles, test CPU par paliers, interdiction de l'UMA 2048, verrou global du SMU / hardware bounds, stepwise CPU test, UMA 2048 ban, global SMU lock |
| [L33TDUDE/BC250-safe-core-unlock](https://github.com/L33TDUDE/BC250-safe-core-unlock) | MIT | test d'un cœur seul puis de tous, reproductibilité, refus si le gouverneur tourne / single-core then all-core tests, reproducibility, refuse while the governor runs |
| [Necrosiak/bc250-toolkit-decky](https://github.com/Necrosiak/bc250-toolkit-decky) | BSD-3-Clause | plafond d'essais du réarmement, interrupteur sur la ligne de commande du noyau / re-arm attempt cap, kernel command-line switch |
| [GabriWar/bc250-core-cu-unlock](https://github.com/GabriWar/bc250-core-cu-unlock) | MIT | réarmement sans redémarrage, avertissement de revalidation / re-arm without reboot, revalidation warning |
| [filippor/cyan-skillfish-governor](https://github.com/filippor/cyan-skillfish-governor) | MIT | courbe de tension de référence, interface D-Bus / reference voltage curve, D-Bus interface |
| [MastaG/linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250) | GPL-2.0 | réglages mémoire pour Kyty (valeurs seulement), mesures VRM, voie B documentée / Kyty memory settings (values only), VRM measurements, documented path B |
| [Hexxeh/bc250-vrm-dkms](https://github.com/Hexxeh/bc250-vrm-dkms) | GPL-2.0 | capteurs du régulateur (dépendance installée à part, non recopiée) / regulator sensors (separate dependency, not copied) |
| [superkeka/bc250-sleep](https://github.com/superkeka/bc250-sleep) | GPL-2.0-only | emplacement de l'option DC BTC dans `AmdSetup` (lecture seulement) / DC BTC location in `AmdSetup` (read only) |
| [simpmix/bc250-encoding-decoding-fix](https://github.com/simpmix/bc250-encoding-decoding-fix) | GPL-3.0-only | avertissements matériels (VCN, SMN `0x1f81c`, `$KDB`) / hardware warnings |
| [raphaeltournafond/bc250-themes](https://github.com/raphaeltournafond/bc250-themes) | GPL-3.0 | idée de la charge GPU par `fdinfo` / GPU load through `fdinfo` idea |

## Documentation citée / Documentation cited

- [elektricM/amd-bc250-docs](https://github.com/elektricM/amd-bc250-docs) — CC BY-SA 4.0 / MIT
- [mkukuruza/awesome-bc250](https://github.com/mkukuruza/awesome-bc250) (ex-kalpakprod) — CC BY-SA 4.0 / MIT
- [zachshallbetter/bc250-platform](https://github.com/zachshallbetter/bc250-platform) — Apache-2.0
- TuxThePenguin0/bc250-bios (GitLab) — empreintes des images P3.00 / P3.00 image hashes
- [MastaG/bc250-emulators](https://github.com/MastaG/bc250-emulators) — réglages des émulateurs (cités, non copiés) / emulator settings (cited, not copied)
- [leafyjerk/elden-research](https://github.com/leafyjerk/elden-research) — mesures `scx_lavd` / `scx_lavd` measurements
- duggasco/bc250-40cu-unlock — mesures 40 CU / 40 CU measurements
- SkillFishOS, reinaldovcaetano/bc250-7-core-unlock, DryhoppedIPA/bc250-gfx1013-fix — mesures rapportées / reported measurements

## Étudiés, rien repris / Reviewed, nothing reused

redbeard1083/bc250-toolkit, WinnieLV/bc250-cu-live-manager, Dkhanas/bc250-power-controller,
tmlivergood-prog/bc250-taskmgr, isaacalvex/BC250-Beach-Setup (aucune licence / no licence) ;
Snk-B/bc250-packages (licence non déclarée / undeclared) ; rw-r-r-0644/bc250-smu-unlock,
rimidalv333/longshot-oberon (hors du périmètre / out of scope). Voir / see [docs/PROJETS.md](docs/PROJETS.md).
