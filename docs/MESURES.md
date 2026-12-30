# Mesures sur une carte réglée

*[English version](MESURES.en.md)*

Ce qui a vraiment été fait et mesuré sur **une** BC-250 les 27 et 28 décembre 2026. Une autre
carte a une autre marge : ces chiffres montrent une méthode et un ordre de grandeur, pas une
consigne à recopier.

## La carte

| Élément | État |
|---|---|
| BIOS | P3.00 « chipset menu » + pilotes DXE de RescueMei (**MeiMeiDXEv3**), flashé par AFU ([BIOS.md](BIOS.md)) |
| Réglages du BIOS après le flash | Chipset › GFX : IGC « Forces », UMA « UMA_SPECIFIED », 512M ; le 28/12, MeiMeiDXEv3 Menu : ACPI Patch, SMU Unlock, SMU Reporting Patch sur Enabled, Core Unlock sur All Cores |
| Alimentation | câble d'alimentation ModDIY |
| Noyau | `linux-cachyos-bc250` 7.4.0-6.548 de MastaG, **installé à côté** du noyau CachyOS d'origine (7.4.0-3), qui reste au menu de Limine |
| Dépôt `[bc250-cachyos]` | ajouté **en dernier** dans `pacman.conf` : la Mesa de CachyOS (26.3.3) garde la priorité. Le 27/12, seul le noyau vient de MastaG ; le 28/12, sa Mesa patchée (26.3.3-1.531) est installée à la main, paquet par paquet |
| Modules | DKMS reconstruits pour le nouveau noyau ; capteurs `bc250_vrm` (12 V, VRM) et `nct6687` (ventilateur ; son hwmon s'appelle `nct6686` sur cette carte) |
| Gouverneur | cyan-skillfish-governor-smu 0.4.15 : `set-method = "kernel"`, `method = "kernel"`, `fix-metrics = false`, `temp-read = "sysfs"` |
| GPU | 27/12 : 24 CU, plage 1000–2100 MHz. 28/12 : **36 CU** (masque WGP), plage 1000–2000 MHz |
| CPU | 27/12 : 6 cœurs / 12 fils. 28/12 : **8 cœurs / 16 fils** par le menu du BIOS. 3500 MHz, décalage −34 |
| Ligne de commande du noyau, ajouts du 28/12 | `processor.max_cstate=2 amdgpu.bc250_cc_wgp_mask=0x1f,0x1e,0x1f,0x1e` (fichier de `/etc/limine-entry-tool.d/`) |

## Méthode

- **FurMark 2.12** (Geeks3D, version Linux), démo `furmark-vk` en 1920 × 1080, dans
  `gamescope --backend headless`, **180 s** par palier, une lecture des capteurs par seconde.
- Arrêt automatique de la charge : GPU edge ≥ 90 °C, VRM ≥ 105 °C, Tctl ≥ 90 °C, 12 V ≤ 11,5 V,
  ou une nouvelle erreur amdgpu au journal du noyau. Ce banc était un outil à part, plus
  permissif que `bc250-tune` (arrêt à 85 °C sur le GPU).
- FurMark est une charge de puissance maximale, plus dure qu'un jeu : un palier qui tient ici a
  de la marge en jeu, mais la réciproque n'est pas vraie. `bc250-tune validate` n'utilise pas
  FurMark.
- Températures : maximum du palier. Puissance : moyenne du GPU au VRM sur les deux derniers tiers.

## 27/12 : courbe du GPU à 24 CU

| GPU | Tension du point haut | Images/s (min/moy/max) | Score | GPU edge max | VRM GPU max | Puissance GPU | 12 V min | Résultat |
|---|---|---|---|---|---|---|---|---|
| 2000 MHz | 960 mV (courbe d'origine) | 88 / 89 / 92 | 16102 | 85 °C | 85 °C | 106 W | 11,69 V | référence |
| 2000 MHz | 930 mV | 88 / 89 / 92 | 16091 | 80 °C | 80 °C | 98 W | 11,71 V | stable |
| 2000 MHz | 900 mV | 87 / 89 / 93 | 16086 | 76 °C | 75 °C | 91 W | 11,73 V | stable |
| 2000 MHz | 870 mV | — | — | — | — | — | — | **gel** |
| 2100 MHz | 950 mV | 91 / 93 / 96 | 16756 | 84 °C | 83 °C | 108 W | 11,69 V | stable, ventilateur du BIOS, à fond |
| 2100 MHz | 930 mV | — | — | — | — | — | — | **gel** |
| **2100 MHz** | **960 mV** + courbe ventilateur | 91 / 93 / 96 | **16788** | **76 °C** | **67 °C** | 110 W | 11,69 V | **retenu** |

Réglage retenu : courbe `1500:880 1600:885 1700:890 1850:900 2000:910 2100:960`, plafond
2100 MHz, et une courbe de ventilateur tenue par un service à part, la même que celle de l'étage
`fan` jusqu'à 80 °C (250/255 à 80 °C, contre 100 % pour l'étage). Gain sur FurMark : +4,3 % de score
(16102 → 16788) pour 4 W de plus et 9 °C de moins sur le GPU que la référence.

Deux leçons :
- **Une courbe dont la tension baisse quand la fréquence monte est refusée par le gouverneur**, et
  le GPU reste alors à 1000 MHz : premier essai à 2000/900 avec 1850/930 resté en place, 45 i/s.
  `bc250-tune apply govcurve` refuse une telle courbe avant d'écrire, et remet l'ancienne si le
  gouverneur s'arrête quand même.
- Le gel à 870 mV (2000 MHz) et à 930 mV (2100 MHz) a demandé une coupure secteur. Au démarrage
  suivant, le chargeur Limine propose le noyau d'origine si le nouveau ne démarre plus.

## 28/12 : 8 cœurs par le BIOS

Cœurs débloqués par le menu du BIOS MeiMeiDXEv3, avec son SMU patché ; méthode prudente
(`maxcpus=1`, puis un fil à la fois) décrite dans [BIOS.md](BIOS.md#8-cœurs-par-le-menu-meimeidxev3).

| Essai | Résultat |
|---|---|
| Chaque fil seul, 0 à 15, 45 s de `stress-ng --cpu 1 --cpu-method all --verify` | aucune erreur |
| 16 fils, 5 min | aucune erreur ; Tctl 63 °C max, VRM CPU 41 °C, 12 V min 11,92 V, puissance CPU 25 W, 3,48 GHz |

- Avec le « SMU Reporting Patch », la télémétrie reste juste : GPU edge et Tctl cohérents.
- Le noyau affiche des erreurs ACPI `Could not resolve symbol [\_PR.C00C]` à `[\_PR.C00F]` : sans
  conséquence constatée, les fils 12 à 15 ont bien cpuidle et cpufreq.
- **Les tables ACPI injectées par ce BIOS publient l'état de repos C3** (POLL, C1, C2, C3 ; C3
  utilisé), celui que e-tho/bc250-acpi-fix a retiré parce qu'il fige cette carte. Ajouté :
  `processor.max_cstate=2` sur la ligne de commande du noyau. `bc250-tune check` le signale.
- CPU au-delà de 3500 MHz : écarté sur cette carte. Le CPU partage le radiateur du GPU, et Tctl
  atteint déjà 87,6 °C au pire cas (FurMark à 36 CU et 16 fils chargés) à 3500 MHz / −34.

## 28/12 : 36 CU par masque WGP

`amdgpu.bc250_cc_write_mode=3` (les 40 CU d'un coup, noyau de MastaG) **figeait cette carte au
démarrage**. Le masque par WGP (`amdgpu.bc250_cc_wgp_mask=…`) laisse éteints les WGP défectueux ;
méthode dans [ETAGES.md](ETAGES.md#40-cu-voie-b-seulement). Masque d'usine de cette carte :
`0x07,0x0e,0x07,0x0e` (24 CU).

| Masque (SE0.SH0, SE0.SH1, SE1.SH0, SE1.SH1) | CU | Résultat |
|---|---|---|
| `0x1f,0x0e,0x07,0x0e` | 28 | stable |
| WGP0 de SE0.SH1 ajouté (`0x0f` sur ce groupe) | — | **gel au démarrage** |
| WGP0 de SE1.SH1 ajouté (`0x0f` sur ce groupe) | — | démarre, puis **gel sous FurMark**, même à 1500 MHz / 950 mV |
| **`0x1f,0x1e,0x1f,0x1e`** | **36** | **retenu** |

Deux WGP sur vingt ne tiennent pas sur cette carte : 40 CU n'y sont pas possibles. Une autre
carte aura d'autres WGP fautifs, ou aucun : chacune cherche son masque.

### FurMark, 28/12

Même banc qu'au 27/12 (180 s sauf mention). Les essais à 1500 MHz ont servi à valider chaque masque.

| Réglage | Score | Images/s moy. | Puissance GPU | GPU edge max | VRM GPU max | 12 V min |
|---|---|---|---|---|---|---|
| 24 CU, 2100 MHz / 960 mV (réglage du 27/12) | 16788 | 93 | 110 W | 76 °C | 67 °C | 11,69 V |
| 24 CU, 2100 MHz + 16 fils CPU chargés | 16471 | 92 | 115 W | 78 °C | 68 °C | 11,60 V (Tctl 82 °C) |
| 28 CU, 1500 MHz (60 s) | — | 67 | 69 W | 63 °C | 51 °C | 11,83 V |
| 34 CU, 1500 MHz (60 s) | — | 89 | 81 W | 66 °C | 55 °C | 11,80 V |
| 36 CU, 1500 MHz (60 s) | — | 100 | 87 W | 68 °C | 58 °C | 11,78 V |
| 36 CU, 1850 MHz | 21962 | 122 | 110 W | 75 °C | 70 °C | 11,66 V |
| **36 CU, 2000 MHz** | **23613** | **131** | 122 W | 78 °C | 75 °C | 11,61 V |
| 36 CU, 2000 MHz + 16 fils CPU chargés | 22818 | 127 | 124 W (+28 W CPU) | 83 °C | 78 °C | 11,54 V (Tctl 87,6 °C, VRM CPU 63 °C) |

Réglage retenu : 36 CU, courbe `500:700 1000:800 1175:850 1500:880 1600:885 1700:890 1850:900
2000:910 2100:960` gardée, **plafond 2000 MHz**. +41 % de score FurMark sur le réglage du 27/12
(24 CU à 2100 MHz). Marges minces au pire cas, GPU et CPU chargés ensemble : Tctl 87,6 °C pour un
arrêt à 90 °C, 12 V à 11,54 V pour un arrêt à 11,4 V (alerte à 11,6 V). D'où pas de 2100 MHz à
36 CU sur cette carte.

Avec plus de 24 CU, les étages `gpu` et `govcurve` refusent de s'appliquer : courbe et plafond ont
été réglés à la main dans la configuration du gouverneur, **et** dans le profil du greffon Decky
« BC-250 Performance », qui fixe le vrai plafond à chaque démarrage
([ETAGES.md](ETAGES.md#gpu--plafond-du-gpu)).

### Mesa patchée de MastaG

Installée le 28/12 depuis `[bc250-cachyos]` (26.3.3-1.531), avec le dépôt toujours en dernier :
`pacman -S bc250-cachyos/<paquet>` pour chaque paquet Mesa déjà installé, un par un. Elle expose
4 files de calcul asynchrone. FurMark n'en utilise pas : score inchangé, stable. Le gain en jeu
annoncé par MastaG (+10 à 15 i/s sur Cyberpunk) n'a pas encore été mesuré ici. MastaG prévient
que certaines cartes demandent environ +25 mV sur le GPU avec cette Mesa.

## Après un gel

1. Couper le courant 10 s (la carte ne revient pas seule d'une réinitialisation GPU).
2. Au menu de Limine, choisir le noyau d'origine si le noyau de MastaG ne démarre plus, ou si un
   paramètre ajouté à la main fige le démarrage.
3. Avec `bc250-tune`, un essai interrompu par le gel est défait tout seul au démarrage suivant
   (étages `gpu`, `govcurve`, `cpu`, `cores`) ; `bc250tune.safe` sur la ligne de commande force
   le profil sûr.
