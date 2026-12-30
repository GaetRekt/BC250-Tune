# Matériel, capteurs et limites

*[English version](MATERIEL.en.md)*

## La carte

| Élément | Détail |
|---|---|
| Carte | ASRock « AMD BC-250 », BIOS AMI (P3.00 ou P5.00 d'origine) |
| APU | « Oberon », famille 17h modèle 47h. Proche de la puce de la PS5, mais sans son processeur de sécurité ni son bloc vidéo |
| CPU | Zen 2, 8 cœurs gravés, **6 actifs** (masque d'usine `0x77`), 2 CCX de 4 Mio de L3 ; SMT actif (12 fils) |
| GPU | RDNA « Cyan Skillfish », gfx1013, PCI `1002:13fe`, **24 CU actifs sur 40** ; plage du pilote 1000–2000 MHz, 700–1129 mV |
| Mémoire | 16 Gio de GDDR6 partagés entre CPU et GPU ; la réserve vidéo se règle dans la CMOS (512 Mio à 8 Gio) |
| Régulateur | Renesas ISL69247 à deux voies (CPU et GPU), lu en PMBus à travers la puce Super I/O Nuvoton NCT6686D |
| Alimentation | 12 V par un connecteur 8 broches PCIe (donné pour 150 W par la norme) ; un second connecteur (J2000/J2001) existe |

Ordres de grandeur rapportés : environ 190 W en jeu, 240 à 250 W en charge synthétique à
2000 MHz / 960 mV, plus de 300 W avec 40 CU et un GPU surcadencé (awesome-bc250, page
« power supply »).

## Ce qui rend cette carte délicate

- **Une réinitialisation GPU ne revient pas.** Le processeur de sécurité ne recharge pas le
  microcode une seconde fois (MastaG/linux-cachyos-bc250, tickets #15, #23, #24). Un GPU instable
  se termine donc par un gel et une coupure secteur. D'où les essais courts, le retour arrière
  automatique et la marque « essai en cours » relue au démarrage.
- **Plusieurs programmes parlent au SMU par la même fenêtre** (registres `0xB8`/`0xBC` du pont
  `00:00.0`) : le gouverneur GPU, `bc250_smu_oc` et les outils de déblocage. Si deux transactions
  se mélangent, le SMU peut cesser de répondre ; le chien de garde matériel redémarre alors la
  carte quelques minutes plus tard, et dans l'intervalle rien ne régule la température
  (bc250-collective/bc250_smu_oc, ticket #8). `bc250-tune` arrête le gouverneur avant chaque
  écriture et prend un verrou sur toute la transaction.
- **Le gouverneur GPU accepte n'importe quelle tension jusqu'à 10 V** et laisse tout utilisateur
  couper son bridage thermique par D-Bus (filippor/cyan-skillfish-governor). C'est le fichier de
  configuration qui doit borner : `bc250-tune` refuse tout point au-delà de 1075 mV.
- **Les deux cœurs cachés peuvent être défectueux.** Plusieurs cartes au masque `0x77` ont un cœur
  qui produit des erreurs machine ou fige le démarrage (L33TDUDE/BC250-safe-core-unlock).
- **Pas de capteur sur la GDDR6** sans patch du SMU. Une mémoire trop chaude se voit par des
  pixels parasites en jeu.

## Capteurs

Le script repère chaque capteur par le `name` et le `label` de hwmon, jamais par le numéro
`hwmonN`, qui change d'un démarrage à l'autre.

| Mesure | Source | Toujours là ? |
|---|---|---|
| Température GPU (edge) | hwmon `amdgpu`, `temp1` « edge » | oui |
| Tension GPU | hwmon `amdgpu`, `in0` « vddgfx » | oui |
| Puissance de la puce (PPT) | hwmon `amdgpu`, `power1_average` | oui |
| Température CPU | hwmon `k10temp`, « Tctl » | oui |
| Température du SSD | hwmon `nvme`, « Composite » | oui |
| **12 V d'entrée** | hwmon `bc250_vrm`, `in0` « VIN (12V Input) » | avec le module `bc250_vrm` |
| Tensions CPU et GPU au régulateur | `bc250_vrm`, `in1`, `in2` | idem |
| Courants CPU et GPU, seuil de défaut | `bc250_vrm`, `curr1/2_input`, `curr1/2_crit` | idem |
| Températures des VRM, seuils | `bc250_vrm`, `temp1/2_input`, `temp1/2_max` | idem |
| Puissance CPU et GPU au régulateur | `bc250_vrm`, `power1/2_input` | idem |
| Ventilateur principal | `nct6683` (avec `force=1`) ou `nct6687`, `fan2_input` « Pump Fan » ; le hwmon de `nct6687` s'appelle `nct6686` sur certaines cartes | avec l'un de ces modules |
| Commande du ventilateur | `nct6687` seulement, `pwm2` et `pwm2_enable` (étage `fan`) | avec `nct6687` |

### Installer `bc250_vrm`

Le module de Hexxeh ([Hexxeh/bc250-vrm-dkms](https://github.com/Hexxeh/bc250-vrm-dkms), GPL-2.0)
lit le régulateur sans fil ajouté depuis la version 1.1.0. Il n'écrit que le registre de page
PMBus : **il ne peut changer aucune tension**. Il ne se charge que sur une carte « AMD BC-250 ».

Il n'est pas recopié ici. Installez-le depuis sa source après l'avoir lue : DKMS avec les en-têtes
de votre noyau (`LLVM=1` sur CachyOS, dont le noyau est compilé avec clang). Le noyau BC-250 de
MastaG le contient déjà. La demande de fusion #2 du dépôt (remise en place du registre de page
et de la configuration de l'EC) est conseillée.

Une lecture coûte environ 10 ms par attribut. Le script lit une fois par seconde, et les seuils
du régulateur une seule fois au départ.

**Ne chargez jamais `nct6683` et `nct6687` ensemble** : on obtient des capteurs en double, et un
outil de ventilation peut s'accrocher au mauvais. `bc250-tune apply sensors fan` refuse
`nct6683` si `nct6687` est présent.

## Limites

Valeurs livrées dans [`etc/limits.conf`](../etc/limits.conf). On ne peut que les durcir.

| Mesure | Alerte | Arrêt de l'essai | D'où vient la valeur |
|---|---|---|---|
| GPU edge | 80 °C | **85 °C** | bridage du gouverneur à 85 °C ; reset vers 90 °C (awesome-bc250, refroidissement) |
| CPU Tctl | 85 °C | **90 °C** | limite SMU posée par bc250_smu_oc ; TJmax 100 °C |
| SSD | — | **80 °C** | seuil du disque (~90 °C) moins 10 ; il est placé dans la zone la plus chaude |
| VRM CPU et GPU | — | **seuil d'alerte du VRM − 10 °C, au plus 100 °C** | MastaG mesure 92 → 120 °C en 80 s à 2230 MHz, coupure de la carte à 140 °C ; elektricM mesure 57 °C à 2 GHz avec d'autres ventilateurs : on retient le pire |
| Courant VRM | — | **85 % du seuil de défaut** | marge sous la protection du régulateur |
| 12 V d'entrée | < 11,6 V | **< 11,4 V** (−5 % ATX) | une baisse de plus de 0,4 V entre repos et charge fait douter du câble |
| Puissance CPU + GPU au VRM | — | **230 W** | mesurée en sortie des deux VRM seulement : à l'entrée 12 V, ajoutez les pertes et les autres rails (mémoire, SoC). Les 240–250 W rapportés pour une charge synthétique à 2000 MHz sont une mesure à l'entrée, pas au VRM. Réglez cette limite d'après votre alimentation et votre câble |
| Tension GPU | — | **1075 mV** | 1129 mV = maximum absolu du pilote ; 1060–1075 mV à l'air (elektricM) |
| Tension CPU | — | **1250 mV** | l'outil d'origine accepte 1325 mV ; 1250 mV ne tenait pas sur plusieurs cartes, d'où 1275 recommandé par son auteur : on garde la marge |
| Fréquence GPU | — | **2200 MHz** | au-delà, le gain s'inverse (153 → 150 i/s, 200 → 288 W) et l'alimentation coupe |
| Fréquence CPU | — | **3800 MHz** | 3850–3900 MHz réalistes à l'air ; 4000 MHz bride souvent |
| Ventilateur | — | sous `fan_min_rpm` en charge (désactivé par défaut) | ventilateur arrêté ou débranché |

Un seul de ces signes fait aussi échouer un essai, puis défait l'étage essayé :
- une ligne nouvelle du journal du noyau qui contient `ring … timeout`, `GPU reset`, `page fault`,
  `VM_L2_PROTECTION_FAULT`, `mce:`, `Hardware Error`, `Machine check`, `AER:`, `nvme … timeout`,
  `soft lockup` ou `hard LOCKUP` (une erreur « corrigée » compte aussi) ;
- une charge `stress-ng --verify` qui sort en erreur (calcul faux) ;
- un capteur trouvé au début de l'essai qui ne répond plus trois lectures de suite.

Un échec retire toujours la validation : avec `--no-rollback`, l'étage reste en place mais ne revient
plus au démarrage ; sans `--stage`, tous les étages risqués appliqués perdent la leur (un Ctrl-C,
lui, ne prouve rien et n'y touche pas).

Ce que le script ne voit pas, et qui doit aussi vous arrêter : un artefact à l'écran, un gel, une
horloge qui reste nettement sous sa consigne sans bridage thermique.

## Essais : pourquoi courts

L'alimentation reste le point faible de la carte : un seul connecteur 8 broches pour 190 W en
jeu. Les essais du script sont donc courts : 60 s de repos de référence, puis 3 cycles de 4 min
de charge et 1 min de pause. Les pauses sollicitent aussi les transitions repos → charge, cause
classique d'instabilité avec un sous-voltage. Une charge de plus de 15 min par cycle est refusée.
**Pas de FurMark ni de calcul continu** : ce sont des charges de puissance maximale, plus dures
qu'un jeu, et sans intérêt pour valider un réglage de jeu. Les mesures de [MESURES.md](MESURES.md)
ont été faites avec FurMark (180 s par palier, arrêt automatique) : elles comparent des paliers
entre eux ; la validation d'un réglage se fait ensuite en jouant.

## Refroidissement

- Pendant les essais, mettez le ventilateur du BIOS sur **Full Speed** : une courbe logicielle
  reste figée si Linux se bloque (elektricM, « fan control »).
- Le dissipateur d'origine limite en charge continue, même avec deux ventilateurs de 120 mm
  (elektricM : 89,6 °C de moyenne sur le GPU en calcul continu à 40 CU / 2 GHz).
- Une pâte thermique sèche coûte 5 à 10 °C. Les pads de 2 mm se remplacent à épaisseur égale.
- Une coupure quelques secondes après la mise sous tension trahit un mauvais contact du
  dissipateur.
