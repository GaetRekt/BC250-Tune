# BC250-Tune

*[English version](README.en.md)*

<!-- ai-notice -->
> [!IMPORTANT]
> **Projet réalisé avec l'IA, à l'état d'ébauche.** Le code et la documentation de ce dépôt ont été écrits avec l'aide de l'intelligence artificielle. Ce n'est pas un produit fini : il sert à proposer des idées et à montrer ce qu'il est possible de faire. Libre à vous de l'essayer et de le reprendre ; il est fourni sans garantie ni suivi promis.

`bc250-tune` règle la carte **AMD BC-250** sous Linux pour en tirer les meilleures performances
**sans la rendre instable et sans l'abîmer**. La BC-250 est une ancienne carte de minage : un APU
« Oberon » avec un CPU Zen 2 (6 cœurs actifs sur 8), un GPU RDNA « Cyan Skillfish » (gfx1013, 24 CU
actifs sur 40) et 16 Gio de GDDR6 partagés.

Le script ne fait **rien sans confirmation**. Il avance **un étage à la fois**. Il sauvegarde chaque
fichier qu'il touche et sait **revenir en arrière** étage par étage. Ses essais de stabilité
**s'arrêtent seuls** au premier dépassement d'une limite (température, tension, 12 V, puissance,
erreur du noyau, capteur qui ne répond plus), puis défont l'étage essayé. Les étages `gpu`, `cpu`
et `cores` ne restent en place au démarrage qu'après un essai complet réussi.

Il a été écrit pour CachyOS avec Steam en mode jeu, sur le noyau d'origine ou le noyau BC-250 de
MastaG, avec le BIOS d'origine ou le BIOS MeiMeiDXEv3 de RescueMei. Tout ce qui ne touche pas à
l'initramfs fonctionne sur d'autres distributions basées sur systemd.

> [!WARNING]
> Pousser une carte au-delà de ses réglages d'usine comporte toujours un risque. Ce script le réduit
> autant que possible, mais il ne l'annule pas. Lisez [docs/MATERIEL.md](docs/MATERIEL.md) avant
> tout étage marqué « risqué ». Sur cette carte, une réinitialisation GPU ne revient pas : un
> réglage instable se termine par une **coupure secteur**. Le script prévoit ce cas.

## Ce qu'il fait, ce qu'il ne fait jamais

| Il fait | Il demande d'abord | Il ne fait jamais |
|---|---|---|
| Diagnostic en lecture seule (`check`) | Chaque étage (`apply`), chaque retour arrière | Flasher un BIOS, toucher à la flash SPI |
| Plan sans rien changer (`plan`) | Toute écriture dans le SMU ou la CMOS | Horloge ou timings de la GDDR6 |
| Sauvegarde de chaque fichier, retour arrière exact | Débloquer les cœurs cachés | GPU au-delà de 2200 MHz ou de 1075 mV |
| Surveillance en continu et arrêt automatique des essais | Changer la réserve vidéo | CPU au-dessus de 3500 MHz sans sous-voltage ; tension CPU prévue au-delà de 1250 mV |
| Profil sûr au démarrage si un essai n'a pas fini | | Redémarrer la machine tout seul (elle peut seulement l'éteindre si une température reste au-dessus de sa limite d'arrêt) |
| Refus net sur toute autre carte qu'une BC-250, services de démarrage compris (`rollback` y remet les fichiers, sans toucher au matériel) | | `pacman -Syu`, téléchargement, code tiers non vérifié |

## À quoi ça ressemble

`check` lit l'état de la carte, `plan` dit ce que chaque étage changerait et pourquoi il est
possible ou bloqué. Aucune des deux commandes ne modifie la machine.

<table>
  <tr>
    <td width="50%" valign="top"><img src="media/check.png" alt="Extrait de bc250-tune check : carte, noyau, services, gouverneur, capteurs"><br><sub><b><code>check</code></b> — l'état de la carte, un extrait</sub></td>
    <td width="50%" valign="top"><img src="media/plan.png" alt="Extrait de bc250-tune plan : étages appliqués, possibles et bloqués, avec leurs limites"><br><sub><b><code>plan</code></b> — les étages, un extrait</sub></td>
  </tr>
</table>

Ces sorties de la version 0.3.0 viennent d'une carte déjà modifiée (BIOS MeiMeiDXEv3, 8 cœurs, plus
de 24 CU actifs) : c'est pourquoi l'étage `gpu` y est bloqué. Ce ne sont pas des réglages à recopier.

## Installation

Le script tourne en root et installe des services. Il doit donc vivre dans un dossier qui
appartient à root : il refuse d'installer un service qui lancerait un fichier modifiable par un
utilisateur.

```sh
git clone https://github.com/GaetRekt/BC250-Tune.git
cd BC250-Tune
sudo install -d /opt/bc250-tune
sudo cp -r bc250-tune lib etc third_party VERSION /opt/bc250-tune/
sudo chmod -R go-w /opt/bc250-tune
sudo ln -sf /opt/bc250-tune/bc250-tune /usr/local/bin/bc250-tune
```

Le `chmod` est indispensable si vous partez d'une archive extraite en root : les droits de
l'archive sont gardés, et `apply guard` refuse alors (« modifiable par d'autres que root »).

Dépendances : `bash`, `python3` (3.11 ou plus récent), `systemd`, `coreutils`, `util-linux`, `kmod`,
`gawk`, `grep`, `sed`.
Selon les étages : `stress-ng` (essais de charge), `acpica` (commande `iasl`, étage `acpi`),
`mkinitcpio` ou `limine-mkinitcpio` (étage `acpi`), le module `bc250_vrm`
([installation](docs/MATERIEL.md#capteurs)).

Pour régler les limites : `sudo install -Dm644 /opt/bc250-tune/etc/limits.conf /etc/bc250-tune/limits.conf`,
puis modifiez ce fichier. Une limite ne peut être que **plus stricte** que celle livrée.

**Mettre à jour** : recopiez les fichiers dans `/opt/bc250-tune` comme à l'installation, `chmod`
compris, puis `sudo systemctl restart bc250-tune-guard` (et `bc250-tune-fan` si l'étage `fan` est
appliqué).

**Désinstaller** : `sudo bc250-tune rollback --all`, puis, s'il n'a signalé aucun retour incomplet,
redémarrez et supprimez `/opt/bc250-tune`,
`/usr/local/bin/bc250-tune`, `/etc/bc250-tune` et `/var/lib/bc250-tune`. Ne supprimez jamais
`/opt/bc250-tune` avant le retour arrière : les réglages resteraient en place, sans contrôle au
démarrage ni surveillance.

## Pas à pas

1. **Regarder** : `bc250-tune check`, puis `bc250-tune plan`. Rien n'est modifié.
2. **BIOS** (à la main, [docs/BIOS.md](docs/BIOS.md)) : IOMMU désactivé, ventilateur sur
   « Full Speed » pendant toute la période d'essais, option « CPU DC BTC » sur Auto.
3. **Surveillance** : `sudo bc250-tune apply guard`. Prérequis des étages GPU, CPU et cœurs.
4. **Capteurs** : installez le module `bc250_vrm`, puis `sudo bc250-tune apply sensors`
   (ajoutez `fan` pour lire le ventilateur). Sans 12 V ni VRM mesurés, le script refuse les
   étages qui augmentent la puissance.
5. **Tables ACPI** : `sudo bc250-tune apply acpi`, puis redémarrez. Vous gagnez les états de repos
   du CPU et le pilote `acpi-cpufreq`.
6. **Réglages sans risque**, dans l'ordre de votre choix : `scx-gaming`, `shader-cache`,
   `kyty-mem` (seulement si vous utilisez l'émulateur PS5 Kyty), `smu-order` (seulement si vous
   gardez `bc250-smu-oc`).
7. **GPU** : `sudo bc250-tune apply gpu 2100`, puis `sudo bc250-tune validate --stage gpu` : 1 min de
   repos, puis 3 cycles de 4 min de charge et 1 min de pause. Laissez passer la minute de repos, puis
   jouez à un jeu exigeant pendant les 3 cycles. L'étage n'est validé que si le GPU a passé au moins
   la moitié du temps de charge au plafond demandé, à 50 W ou plus au VRM : un essai laissé sur le
   bureau ne valide rien. En cas de dépassement ou d'interruption, l'essai
   s'arrête et l'étage est défait tout seul. Sans essai complet réussi, l'étage est défait au
   démarrage suivant. Montez à 2150 MHz seulement si le gain mesuré dépasse 3 %. Refusé si plus de 24 CU sont actifs.
   **Ou** une courbe mesurée sur votre carte, plus basse (sous-voltage) :
   `sudo bc250-tune apply govcurve "2000:910 2100:960"`, puis `validate --stage govcurve` de la
   même façon ([docs/ETAGES.md](docs/ETAGES.md#govcurve--courbe-gpu-mesurée-sous-voltage)).
   **Ventilateur** : une fois les essais finis, `sudo bc250-tune apply fan` remplace le pilotage du
   BIOS par une courbe (100 % dès 80 °C), avec le pilote `nct6687`.
8. **CPU** : `sudo bc250-tune apply cpu 3500 -34` (sous-voltage à fréquence d'origine), puis
   `sudo bc250-tune validate --stage cpu --load cpu`. Le réglage n'est réappliqué au démarrage
   qu'après un essai réussi d'au moins 3 cycles de 240 s avec `--load cpu`. Vous pouvez essayer ensuite 3700, puis 3800 MHz, avec un décalage
   négatif.
9. **8 cœurs** (facultatif, inutile si votre BIOS les active déjà ; avec le BIOS MeiMeiDXEv3,
   passez par son menu et coupez l'état C3 : [docs/BIOS.md](docs/BIOS.md#8-cœurs-par-le-menu-meimeidxev3)) :
   `sudo bc250-tune apply cores`, redémarrage **à chaud** (`sudo reboot`), puis un essai par cœur :
   `sudo bc250-tune validate --stage cores --load core:N` pour N de 0 à 7, et un essai de tous :
   `sudo bc250-tune validate --stage cores --load cpu`. Le masque n'est réarmé après un démarrage à
   froid qu'une fois ces neuf essais réussis. Revalidez ensuite le réglage CPU, car la chute de
   tension augmente avec 8 cœurs (le script le remet à « non validé »).
10. **Réserve vidéo** (facultatif) : `sudo bc250-tune apply vram 512` (Kyty) ou `4096` (certains
    jeux DX12 gourmands). Effet au démarrage suivant.
11. **Fin des essais** : remettez le ventilateur du BIOS sur une courbe, ou gardez Full Speed.

À tout moment : `bc250-tune status`, `sudo bc250-tune rollback` (dernier étage),
`sudo bc250-tune rollback gpu`, `sudo bc250-tune rollback --all`.

### En cas de problème

- **Gel pendant un essai** : coupez le courant. Au démarrage suivant, `bc250-tune-boot` voit que
  l'essai n'a pas fini et défait l'étage essayé.
- **Gel ou coupure pendant `apply gpu`, `govcurve`, `cpu` ou `cores`** : l'étage commencé est défait au
  démarrage suivant. Un `apply` interrompu par Ctrl-C ou une fin de session SSH est défait aussitôt.
  Pour les autres étages, `status` signale l'application interrompue : `sudo bc250-tune rollback <étage>`.
- **La carte ne démarre plus normalement** : ajoutez `bc250tune.safe` à la ligne de commande du
  noyau (menu du chargeur d'amorçage). Les étages `gpu` et `govcurve` sont défaits ; aucun réglage CPU ni masque de
  cœurs n'est appliqué.
  `bc250tune.nocores` désactive seulement le réarmement des 8 cœurs.
- **8 cœurs instables** : coupure secteur de 60 s (retour à 6 cœurs), puis
  `sudo bc250-tune rollback cores`.
- **Essai tué brutalement** (`kill -9`) : la surveillance le voit dans la seconde, arrête la charge
  et défait l'étage essayé.

## Mesuré sur une carte

Les 27 et 28/12/2026, sur une carte au BIOS MeiMeiDXEv3, noyau de MastaG à côté du noyau
d'origine (détails et méthode : [docs/MESURES.md](docs/MESURES.md)). FurMark, 1080p, 180 s par
palier :

| CU | GPU | Point haut | Images/s moy. | GPU edge max | VRM GPU max | Puissance GPU | Résultat |
|---|---|---|---|---|---|---|---|
| 24 | 2000 MHz | 960 mV (d'origine) | 89 | 85 °C | 85 °C | 106 W | référence |
| 24 | 2000 MHz | 900 mV | 89 | 76 °C | 75 °C | 91 W | stable |
| 24 | 2000 MHz | 870 mV | — | — | — | — | gel |
| 24 | 2100 MHz | 930 mV | — | — | — | — | gel |
| 24 | 2100 MHz | 960 mV + courbe du ventilateur | 93 | 76 °C | 67 °C | 110 W | retenu le 27/12 |
| 36 | 2000 MHz | 910 mV | 131 | 78 °C | 75 °C | 122 W | retenu le 28/12 : +41 % de score |

- **36 CU** par masque WGP (`0x1f,0x1e,0x1f,0x1e`), réglés à la main : deux WGP sur vingt ne
  tiennent pas sur cette carte, et les 40 CU d'un coup (`amdgpu.bc250_cc_write_mode=3`) l'ont figée
  au démarrage. Chaque carte doit trouver son masque.
- **8 cœurs / 16 fils** par le menu du BIOS MeiMeiDXEv3 : chaque fil essayé seul, sans erreur. Ses
  tables ACPI publient l'état C3, qui fige cette carte : `processor.max_cstate=2`.
- Au pire cas (FurMark à 36 CU et les 16 fils chargés), Tctl 87,6 °C et 12 V à 11,54 V : le CPU
  reste à 3500 MHz, le GPU à 2000 MHz.

## Gains attendus

Les chiffres viennent de tiers et portent souvent sur une seule carte. Mesurez sur vos jeux.

| Réglage | Gain rapporté | Source |
|---|---|---|
| GPU 2000 → 2100 MHz | +4,5 % à froid, +11 % à chaud (Wukong) | préréglages SkillFishOS |
| GPU 2000 → 2230 MHz | +5,5 % (Cyberpunk), pour beaucoup plus de chaleur | elektricM/amd-bc250-docs |
| `scx_lavd` (contre l'ordonnanceur par défaut) | 1 % bas de 42,9 à 48,2 i/s (Elden Ring) ; le mode Gaming garde en plus les cœurs à pleine fréquence | leafyjerk/elden-research, reinaldovcaetano |
| 8 cœurs | +10 à 27 % en charge CPU ; Elden Ring de 54,8 à 58,1 i/s | GabriWar, SkillFishOS, reinaldovcaetano |
| CPU 3500 → 3900 MHz | +9 % en 7-zip ; en jeu, surtout de l'efficacité | awesome-bc250 |
| Tables ACPI | 800 MHz au repos au lieu d'une fréquence fixe | e-tho/bc250-acpi-fix, awesome-bc250 |
| `mitigations=off` (hors script) | +3 à +18 i/s si le jeu est limité par le CPU | elektricM, awesome-bc250 |
| Noyau et Mesa de MastaG (hors script) | calcul asynchrone : +10 à 25 % sur Cyberpunk | MastaG/linux-cachyos-bc250 |

## Ce qui est impossible ou inutile

- **Jeux PS5** : la carte n'est pas une PS5. Seul l'émulateur expérimental Kyty fait tourner
  quelques titres, à partir de vos propres copies (Astro Bot 45 à 55 i/s, GT7 40 à 60 i/s
  rapportés), avec des plantages.
- **Décodage et encodage vidéo matériels** : le bloc VCN est éteint par le processeur de sécurité.
  Personne ne sait le réveiller, et lire certains registres fige l'APU.
- **Veille S3** et **réveil réseau depuis l'arrêt** : non fiables sur cette carte. Seul `s2idle`
  existe.
- **Surcadencer la GDDR6** : +1 i/s pour un démarrage raté sur 20, et un vrai risque de carte
  muette qu'un effacement de la CMOS ne répare pas toujours.
- **GPU au-delà de 2200 MHz** : le gain s'inverse et l'alimentation peut couper.
- **Sans effet** : `amd-pstate` (pas de CPPC), `split_lock_mitigate=0` sur Zen 2,
  `RADV_PERFTEST=nggc` (déjà actif), `RADV_DEBUG=nocompute`, `__GL_SHADER_DISK_CACHE_SIZE`.
- **À éviter** : `amdgpu.ppfeaturemask=0xffffffff`, `amdgpu.gpu_recovery=0`, les optimisations
  GPU de gamemode, `-march=native` pour compiler un émulateur (RDSEED est cassé sur cet APU).

## Avec les autres programmes

`bc250-tune` ne dépend d'aucun plugin et n'en appelle aucun. Il parle à ces programmes, installés à
part ; sans eux, l'étage concerné est refusé avec un message et le reste fonctionne.

| Programme | Ce que le script en fait | S'il est absent |
|---|---|---|
| `cyan-skillfish-governor-smu` (gouverneur GPU) | Courbe et plafond du GPU, par son fichier et D-Bus | `gpu` et `govcurve` refusés |
| `bc250_vrm` (module du noyau) | Lit le 12 V, les tensions, les courants et les VRM | `gpu`, `govcurve`, `cpu` et `cores` refusés |
| `nct6687` (module du noyau) | Pilote le ventilateur | `fan` refusé |
| `scx_loader` | Le règle sur le mode Gaming (avec `scx_lavd` si aucun ordonnanceur n'est choisi) | `scx-gaming` refusé |
| `bc250-smu-oc` | Le fait démarrer avant le gouverneur ; l'étage `cpu` le désactive et le remplace | `smu-order` refusé |
| « BC-250 Performance » (greffon Decky, d'un autre auteur) | Rien : il réapplique son propre plafond GPU à chaque démarrage, mettez son profil à la même valeur | Aucun effet |

## Documentation

- [docs/MATERIEL.md](docs/MATERIEL.md) : la carte, les capteurs, les limites et leur origine.
- [docs/ETAGES.md](docs/ETAGES.md) : chaque étage, son gain, son risque, son retour arrière ; les
  réglages faits à la main.
- [docs/BIOS.md](docs/BIOS.md) : réglages sans flash ; BIOS modifiés, procédure de flash de
  MeiMeiDXEv3 et programmateur SPI.
- [docs/MESURES.md](docs/MESURES.md) : ce qui a été fait et mesuré sur une carte.
- [docs/EMULATEURS.md](docs/EMULATEURS.md) : réglages par émulateur.
- [docs/PROJETS.md](docs/PROJETS.md) : les projets communautaires étudiés et leurs verdicts.
- [CHANGELOG.md](CHANGELOG.md) : le journal des versions, aussi en [anglais](CHANGELOG.en.md).

## Essais

Chaque version publiée a passé tous les essais sans matériel ; ils ne font pas partie de ce dépôt.
Ils utilisent un faux sysfs, un faux SMU et une fausse CMOS dans un dossier temporaire, et ne
touchent pas au système. Ils vérifient notamment :
- le refus sur une autre carte ;
- `check` et `plan`, qui ne changent rien ;
- le retour arrière, qui rend un état identique octet pour octet ;
- l'arrêt automatique de `validate` ;
- l'ordre des messages SMU ;
- les garde-fous de la CMOS.

## Licence

Code sous licence MIT ([LICENSE](LICENSE)). Les tables ACPI de `third_party/bc250-acpi-fix`
restent sous la licence MIT de leur auteur. La documentation de `docs/` est publiée sous
CC BY-SA 4.0 ([LICENSE-DOCS.md](LICENSE-DOCS.md)), parce qu'elle résume et cite des guides publiés
sous cette licence. Remerciements et sources : [CREDITS.md](CREDITS.md).
