# BIOS

*[English version](BIOS.en.md)*

`bc250-tune` ne touche **jamais** au BIOS ni à la flash SPI. Cette page décrit ce qu'on peut régler
à la main, et ce qu'implique un BIOS modifié.

**En résumé** : tout ce qui fait gagner des images (fréquences GPU et CPU, cœurs, CU, réserve
vidéo) se règle depuis Linux, **sans flash**. Un BIOS modifié n'apporte que la persistance des
8 cœurs après une coupure secteur (avec MeiMeiDXEv3, un SMU patché qui garde la télémétrie juste,
y compris sur le noyau de MastaG), et l'accès à des réglages mémoire dont le gain est minime
pour un risque maximal. Recommandation : **garder le BIOS d'origine**, sauf besoin précis.

La carte de [MESURES.md](MESURES.md) a pourtant reçu le BIOS **MeiMeiDXEv3** de RescueMei, flashé
par AFU **sans programmateur**, à la demande de son propriétaire : la procédure suivie est décrite
plus bas, avec ses empreintes. Elle a marché ; un flash raté, lui, aurait laissé la carte muette
jusqu'à l'arrivée d'un programmateur. Ses 8 cœurs sont décrits plus bas
([8 cœurs par le menu MeiMeiDXEv3](#8-cœurs-par-le-menu-meimeidxev3)).

## Identifier son BIOS

```sh
cat /sys/class/dmi/id/bios_version /sys/class/dmi/id/bios_date
ls /sys/firmware/efi/efivars | grep MeiMeiDXEv3    # pilotes MeiMeiDXEv3 présents ?
```

`bc250-tune check` affiche aussi la présence des pilotes MeiMeiDXEv3 et l'état de leur injection
ACPI.

Une « P3.00 » peut être l'image d'origine ou une image modifiée qui garde ce numéro (« chipset
menu », MeiMeiDXE…). Pour le savoir sans risque, il y a deux moyens :
- regarder les menus du BIOS : un onglet « Chipset » à la place de « Security » signale l'image
  « chipset menu » ;
- lire la puce avec un programmateur et comparer son empreinte à celles du tableau plus bas.

## Réglages utiles sans flash

Accès au Setup par la touche **Suppr** au démarrage. Sur le BIOS d'origine, l'onglet Chipset
n'existe pas.

1. **IOMMU : Disabled** (Advanced › CPU Configuration). Elle est instable sur cette carte (écrans
   noirs, plantages). Vérifier ensuite : `dmesg | grep -i iommu`.
2. **Fan Control : Full Speed** pendant toute la période d'essais. Une courbe logicielle reste
   figée si Linux se bloque ; le BIOS, lui, continue de ventiler. Ensuite : `Customize` **ou** une
   courbe logicielle, jamais les deux.
3. **UEFI**, **CSM désactivé**, **Secure Boot désactivé** (nécessaire pour les modules DKMS et les
   noyaux patchés), démarrage réseau (PXE) désactivé.
4. **CPU DC BTC : Auto.** Cette option d'étalonnage de la tension CPU est stockée dans la variable
   EFI `AmdSetup`, aux octets `0x6F6` à `0x6F8`. L'outil de veille superkeka/bc250-sleep la passe
   à « activé, 690 mV » et **ne la remet pas** à la désinstallation. `bc250-tune check` affiche son
   état, et l'étage `cpu` refuse de s'appliquer si elle n'est pas sur Auto. Pour la remettre :
   dans le BIOS (si le menu est visible), ou par un effacement de la CMOS.
5. **Réserve vidéo** : sans BIOS modifié, par la CMOS : `sudo bc250-tune apply vram <Mio>`. Après
   un effacement de la CMOS, vérifiez `mem_info_vram_total` : la valeur d'usine revient.
6. **Pile CMOS** : si les réglages sautent à chaque coupure, changez la CR2032.

**Ne touchez pas** à :
- « Soundwire » : l'image disparaît, et il faut 20 min sans pile pour la retrouver ;
- la fréquence mémoire (450 MHz affichés, valeur interne) : la carte refuse de démarrer ;
- « Integrated Graphics » désactivé : plus d'image.

Un adaptateur DisplayPort → HDMI peut donner un écran noir dans le BIOS. Utilisez un écran en
DisplayPort direct pour toute intervention sur le BIOS.

### Ce qui n'existe pas dans le BIOS d'origine

Quoi qu'en disent certains tutoriels, le BIOS d'origine n'a ni réglage de fréquence ou de tension
GPU/CPU (tout passe par le SMU depuis Linux), ni Above 4G/ReBAR, ni C-states, ni limites de
puissance. Il contient pourtant 1193 questions AMD CBS cachées (analyse statique de
zachshallbetter/bc250-platform).

### À éviter sans flash

Réécrire la variable EFI `AmdSetup` depuis Linux pour changer un réglage caché (méthode de
certains greffons) : l'effet n'est pas prouvé sur P3.00 d'origine, la valeur n'est pas relue, et
une valeur mal placée dans un réglage CBS lu au démarrage peut empêcher la carte de démarrer.
Un effacement de la CMOS ne remet pas forcément la NVRAM à zéro.

## BIOS modifiés : à vos risques

| Image | Ce qu'elle ouvre | Risque | SHA-256 connu |
|---|---|---|---|
| P3.00 d'origine (`BC250_3.00.ROM`) | — | référence | `07595ca3aecf8a4caa28a397b5298f3946a1b769f87b16f67adc369c3f69045c` |
| P3.00 « chipset menu » (`BC250_3.00_CHIPSETMENU.ROM`, TuxThePenguin0) | onglet Chipset (NBIO, GFX : réserve vidéo, IOMMU CBS) | le plus éprouvé ; l'onglet Security disparaît ; inutile pour la seule réserve vidéo | `48fbe5d366e6a56e2fdffdca848426216ba1f083610dab63db89d2f4e6c940b5` |
| MeiMeiDXE v3, logo BC250 (Forbidden-Darkness) | 8 cœurs avant l'OS, SMU patché (télémétrie 8 cœurs juste), ACPI corrigée | réécrit le bloc d'amorçage ; validez d'abord les 8 cœurs depuis Linux | `8338bf61b70d706d2376e5e9a9702a894ad7855f9932f5a39b4a8336e6256b49` |
| MeiMeiDXE v3, sans logo | idem | idem | `606a7a7f9ef8fb1c445d8ccfa9640de0339bfec5ab52969135a9e87d62028182` |
| **MeiMeiDXEv3** de RescueMei (`BC250_3.00_MeiMeiDXEv3.ROM`, patch xdelta sur « chipset menu ») | menu « MeiMeiDXEv3 Menu » (Advanced) : cœurs au choix, injection ACPI, SMU déverrouillé et patché ; onglet Chipset gardé | réécrit le bloc d'amorçage ; pas de pilote de CU dans cette image | MD5 publié `38b7f947d6d0fd7e296485524ccd8967` ; SHA-256 recalculé `3d9828415dfdd41eb6c83d770ca04d2e552e371ec277123f05a6d689c9a24736` |
| cool-c0der « unlocked » v8 | 8 cœurs, 40 CU, CBS, boost CPU activé par défaut (3700 MHz, 1,33 V mesurés) | testé sur une seule carte ; profil mémoire qui figeait au repos | — |
| P5.00_clv (« death ») | tout (ReBAR, PXE, débogage, timings GDDR6) | pas d'empreinte publique, ReBAR et USB cassés rapportés, brique facile | — |
| P4.00 | — | applications 3D qui plantent (wiki bc-250.com) | — |

Les empreintes viennent de la documentation d'elektricM, d'awesome-bc250 et du catalogue de
movacx/bc250-control-center. Pour la P3.00 « chipset menu », elles ont été recoupées par trois
sources et recalculées. **Une image dont l'empreinte n'est dans aucune liste publique ne se flashe
pas**, même si elle circule sur un groupe de discussion avec une description séduisante.

Les images ne sont pas redistribuées dans ce dépôt (licences propriétaires).

### Si un flash est quand même décidé

**Le plus sûr : avoir un programmateur 3,3 V en main et savoir le brancher, avant de
commencer.** Sans lui, un flash raté rend la carte muette jusqu'à ce qu'on en trouve un.

- **Programmateur** : CH347, ou Raspberry Pi Pico en `serprog`. Le CH341A noir non modifié sort ses
  lignes de données en 5 V : à éviter. La pince SOIC-8 marche mal sur cette carte : branchez-vous
  sur l'**en-tête J4004** (1 = VCC, 2 = GND, 3 = CS, 4 = SCLK, 5 = MISO, 6 = MOSI ; 7 et 8
  inutilisées ; repère « > » ou pastille carrée = broche 1).
- **Puce** : `BIOS_A1`, 16 Mio (Winbond W25Q128JVSQ ou Macronix MX25L12835F/12873F). **Jamais**
  `SIO1_R` (512 Kio, programme de la Super I/O : la flasher la tue). Si flashrom détecte une puce
  de 512 Kio, arrêtez.
- **Avant** : lisez la puce **deux fois**, comparez, et gardez la copie hors de la carte. Vérifiez
  l'empreinte SHA-256 de l'image et sa taille exacte : 16 777 216 octets.
- **Flash logiciel** (carte qui démarre), depuis le shell UEFI :
  `AfuEfix64.efi <image> /P /B /N /K /RLC:E /CLRCFG`. Le bloc d'amorçage est réécrit. Écran en
  DisplayPort direct. **Ne coupez jamais** : attendez 15 min si tout semble figé.
- **Après** : effacez la CMOS (cavalier CLRCMOS1 broches 2-3 pendant ~20 s, ou pile retirée 60 s),
  vérifiez que l'horloge est revenue à zéro, puis refaites les réglages : IOMMU, ventilateur,
  réserve vidéo.
- **Récupération** : courant débranché et condensateurs vidés, programmateur sur J4004 ; effacez,
  écrivez l'image sauvegardée, vérifiez (`flashrom -v`), débranchez les fils, rallumez.
- **Interdit** : `Smokeless_UMAF` (dommages permanents rapportés), toute écriture de `$KDB`.

### Procédure suivie : MeiMeiDXEv3 par AFU, sans programmateur

Aucune image n'est fournie ici : chacun la reconstruit depuis ses sources et vérifie les
empreintes.

1. **Image de base** : `BC250_3.00_CHIPSETMENU.ROM` du dépôt GitLab
   [TuxThePenguin0/bc250-bios](https://gitlab.com/TuxThePenguin0/bc250-bios), MD5
   `d298267029fbbe9d29b0bfa0db5fbf9e`, SHA-256
   `48fbe5d366e6a56e2fdffdca848426216ba1f083610dab63db89d2f4e6c940b5`.
2. **Patch** : [RescueMei/BC250-DXEv3-BIOSMOD](https://github.com/RescueMei/BC250-DXEv3-BIOSMOD)
   (commit `bce5383`, licence MIT), dossier `Patch/` : le fichier xdelta (MD5
   `0eb8aef4e99409c406b615bb57c2f6e0`) et `ApplyDeltaPatch.sh` (demande `xdelta3`), qui vérifie
   l'image de base puis le résultat : `BC250_3.00_MeiMeiDXEv3.ROM`, MD5
   `38b7f947d6d0fd7e296485524ccd8967`, 16 777 216 octets.
3. **Sauvegarde** : lecture de la puce par flashrom depuis Linux (programmateur `internal`, lecture
   `-r` ; flashrom peut demander `laptop=this_is_not_a_laptop` et le nom de la puce, `-c`)
   **deux fois**, comparaison des deux fichiers (`cmp`), taille de 16 777 216 octets vérifiée,
   copie gardée hors de la carte.
4. **Outils sur l'ESP** : un shell UEFI, `AfuEfix64.efi` (celui du kit Forbidden-Darkness, SHA-256
   `a21bab5c87e80676d06b44716a93251f9961316ab6ad4d242b3b247586120d9a`) et l'image, copiés sur la
   partition EFI. Une entrée de démarrage vers le shell, choisie pour **un seul** démarrage par
   `efibootmgr --bootnext` (BootNext) : les démarrages suivants reviennent à Linux sans rien
   toucher.
5. **Flash** depuis ce shell : `AfuEfix64.efi BC250_3.00_MeiMeiDXEv3.ROM /P /B /N /K /RLC:E /CLRCFG`.
   Écran en DisplayPort direct ; ne coupez jamais pendant l'écriture.
6. **Après** (`/CLRCFG` efface les réglages) : dans le Setup, Chipset › GFX : IGC « Forces »,
   UMA « UMA_SPECIFIED », taille 512M (ou celle de votre choix) ; puis IOMMU et ventilateur comme
   plus haut. Retirez ensuite du disque l'entrée et les fichiers du shell.
7. **Vérifier** : `bc250-tune check` (pilotes MeiMeiDXEv3 présents, réserve vidéo), et le journal
   du noyau.

Le menu « MeiMeiDXEv3 Menu » choisit les cœurs (règles du pilote : nombre pair si les deux CCX
sont actifs, au moins un cœur sur le premier CCX), l'injection ACPI et le SMU patché. Le pilote
de CU (RescueMei/BC250-DXEv3-CU-Unlock) **n'est pas** dans cette image : la variable
`MeiMeiDXEv3CuVar` n'y existe pas, et `bc250-tune` la lit si elle apparaît.

### 8 cœurs par le menu MeiMeiDXEv3

Fait sur la carte de [MESURES.md](MESURES.md) : les 16 fils sans erreur, télémétrie juste. Les
cœurs se règlent alors dans le BIOS ; l'étage `cores` de `bc250-tune` est refusé sur ce BIOS.

**Réglages** (Advanced › MeiMeiDXEv3 Menu) :
- **ACPI Patch : Enabled** : tables CPU du BIOS, cpufreq et cpuidle sur les 16 fils. L'étage
  `acpi` devient inutile et refusé.
- **SMU Unlock : Enabled.**
- **SMU Reporting Patch : Enabled** : sans lui, la télémétrie est fausse avec 8 cœurs
  (températures comprises).
- **Core Unlock : All Cores.** Choix possibles : Disabled, All Cores, ou Custom avec « Individual
  Core Options » pour laisser un cœur fautif éteint (règles du pilote plus haut).

**Procédure prudente**, un fil à la fois, pour savoir lequel fige si l'un d'eux est défectueux :

1. Avant de changer le BIOS, limitez Linux à un seul fil au prochain démarrage. Avec Limine sous
   CachyOS, un fichier `.conf` dans `/etc/limine-entry-tool.d/` contenant
   `KERNEL_CMDLINE[default]+=" maxcpus=1"`, puis `sudo limine-update`.
2. Réglez le menu comme ci-dessus et démarrez. Seul le fil 0 est en ligne.
3. Pour chaque fil `N` (0 à 15), écrivez d'abord un marqueur sur le disque, puis mettez le fil
   en ligne et chargez-le seul :
   ```sh
   echo "$N" | sudo tee /var/tmp/fil-en-essai && sync
   echo 1 | sudo tee /sys/devices/system/cpu/cpu$N/online    # pas pour le fil 0, déjà en ligne
   stress-ng --cpu 1 --taskset "$N" --cpu-method all --verify -t 45s
   ```
   Après un gel, le marqueur désigne le fil fautif. Recommencez pour vérifier que c'est le même,
   puis écartez son cœur avec Custom.
4. Tous ensemble : `stress-ng --cpu 16 --cpu-method all --verify -t 5m`, en surveillant Tctl, le
   VRM CPU et le 12 V.
5. Supprimez le fichier `maxcpus=1`, `sudo limine-update`, redémarrez.
6. Revalidez le réglage CPU (`sudo bc250-tune validate --stage cpu --load cpu`) : la chute de
   tension augmente avec 8 cœurs.

**État C3 : à couper.** Les tables ACPI de ce BIOS publient les états de repos POLL, C1, C2 **et
C3**, et le noyau utilise C3. C'est l'état que e-tho/bc250-acpi-fix a retiré parce qu'il fige
cette carte. Ajoutez `processor.max_cstate=2` à la ligne de commande du noyau, de la même façon
(`KERNEL_CMDLINE[default]+=" processor.max_cstate=2"` dans un fichier gardé de
`/etc/limine-entry-tool.d/`, puis `sudo limine-update`). Vérifiez ensuite :
`cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name` doit donner POLL, C1, C2. `bc250-tune check`
avertit tant que C3 est publié sans cette limite.

**Erreurs ACPI au démarrage** : `Could not resolve symbol [\_PR.C00C]` à `[\_PR.C00F]`. Sans
conséquence constatée : les fils 12 à 15 ont bien cpufreq et cpuidle
(`ls /sys/devices/system/cpu/cpu15/cpufreq /sys/devices/system/cpu/cpu15/cpuidle`).

## Réveil et veille

- La veille **S3** n'est pas fiable sur cette carte (blocages dans le micrologiciel à 54–102 W,
  sans contrôle de l'OS, rapportés par bc250-sleep). Seul `s2idle` existe.
- Le réveil réseau depuis l'arrêt (WoL en S5) n'est pas documenté de façon fiable. Piste sans
  risque à essayer : le réveil par l'horloge, `rtcwake -m off -s 60`.
