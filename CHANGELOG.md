# Journal des modifications

**Français** · [English](CHANGELOG.en.md)

## 0.3.1

Rien n'est à refaire sur une carte déjà réglée : aucun réglage ni aucune limite ne change.

- `check` n'écrit plus de parenthèses vides derrière un étage sans réglage : « guard », et non
  « guard () ». Un étage qui a un réglage le montre toujours : « gpu (target=2100) ».
- README : deux images montrent ce que `check` et `plan` affichent sur une carte.
- Le journal des versions existe en entier dans chaque langue, un fichier pour le français et un pour
  l'anglais.

148 essais sans matériel, dont 3 nouveaux.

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

## 0.2.1

Mesures du 28/12/2026 sur la même carte : 8 cœurs par le BIOS MeiMeiDXEv3, 36 CU par masque WGP,
Mesa de MastaG.

- **Défaut corrigé** : `check` disait l'IOMMU active alors qu'elle était coupée dans le BIOS (avec
  `nullglob`, un `ls` sur un `/sys/class/iommu` vide réussissait).
- `check` affiche les états de repos publiés et avertit quand C3 l'est sans
  `processor.max_cstate` ≤ 2 : les tables ACPI du BIOS MeiMeiDXEv3 le publient, alors qu'il fige
  cette carte.
- Documentation : 8 cœurs par le menu MeiMeiDXEv3 (réglages, procédure fil par fil avec
  `maxcpus=1`, `processor.max_cstate=2`) ; 40 CU par masque WGP (lecture des masques d'usine,
  méthode groupe par groupe, retour par le noyau d'origine), 36 CU retenus sur la carte mesurée ;
  mesures FurMark à 24 et 36 CU, avec et sans charge CPU (+41 % de score à 36 CU / 2000 MHz) ;
  Mesa de MastaG installée paquet par paquet ; le greffon « BC-250 Performance » fixe le vrai
  plafond du GPU au démarrage ; `chmod -R go-w` après une installation depuis une archive.
- 107 essais sans matériel, dont 2 nouveaux qui échouent sur 0.2.0.

## 0.2.0

Mise en accord avec une carte réglée le 27/12/2026 (BIOS MeiMeiDXEv3, noyau de MastaG).

- **Défaut corrigé** : `apply gpu` ne vérifiait pas que le gouverneur tournait encore après son
  redémarrage ; une courbe refusée laissait l'étage appliqué et le GPU à sa fréquence de repos.
  L'étage est maintenant défait et le gouverneur relancé sur l'ancienne configuration.
- Étage `govcurve` : courbe GPU mesurée (`"2000:910 2100:960"`), tension jamais décroissante,
  plancher de 900 mV dès 1850 MHz, puis droite de 900 mV à 2000 MHz à 950 mV à 2100 MHz (plus basses
  tensions restées stables ; 870 et 930 mV ont figé), courbe de référence au-delà de 2100 MHz,
  contrôle à blanc avant toute question, validation exigée comme pour `gpu`.
- Étage `fan` : courbe max(GPU edge, CPU Tctl) → PWM du pilote `nct6687`, 100 % dès 80 °C ou
  sur température illisible, mode d'origine rendu à l'arrêt ; refusé si un autre service pilote le
  ventilateur ou si la sortie est déjà en mode manuel.
- Noyau de MastaG : `gpu` et `govcurve` passent le gouverneur en mode noyau ; `check` signale des
  méthodes du gouverneur qui ne vont pas avec le noyau, l'absence de noyau de secours et un dépôt
  `[bc250-cachyos]` placé avant ceux de CachyOS.
- BIOS MeiMeiDXEv3 : détecté par ses variables EFI ; `cores` et `vram` refusés (menu du BIOS,
  onglet Chipset), `acpi` refusé si son injection ACPI est activée.
- Documentation : `docs/MESURES.md` (mesures FurMark, gels, 40 CU), procédure de flash
  MeiMeiDXEv3 avec empreintes, noyau de MastaG installé à côté du noyau d'origine.
- 105 essais sans matériel, dont 28 nouveaux ; 26 d'entre eux échouent sur 0.1.1.

## 0.1.1

Relecture de sécurité avant le premier essai sur une vraie carte.

- Un capteur trouvé puis illisible trois fois de suite arrête l'essai (et déclenche la
  surveillance) au lieu d'être ignoré ; `bc250_vrm` renvoie justement une erreur quand le courant
  sort de sa plage.
- Capteurs GPU lus seulement sur le GPU 1002:13fe, pas sur une autre carte amdgpu.
- `validate` : Ctrl-C, fin de session (SIGHUP) ou arrêt défont l'étage essayé et arrêtent la
  charge ; un essai tué par `kill -9` est rattrapé par la surveillance. Intervalle de lecture
  plafonné à 2 s.
- Seul un essai complet (3 cycles de 240 s, `--load cpu` pour le CPU) valide un étage. L'étage
  `gpu` non validé, ou en profil sûr, est défait au démarrage.
- `cores` : chaque cœur seul puis tous ensemble avant tout réarmement au démarrage ; un essai
  `core:N` est un essai de l'étage ; refus si 16 fils sont déjà en ligne ; le réglage CPU repasse
  à « non validé ».
- La surveillance remet le CPU d'origine sur un dépassement qui le concerne.
- `cpu` : limite de température du SMU 5 °C sous l'arrêt (85 °C) ; tension relue après écriture,
  CPU remis d'origine au-delà de 1250 mV.
- `gpu` refusé avec plus de 24 CU (noyau MastaG, variable EFI `MeiMeiDXEv3CuVar`, KFD) ; `acpi`
  refusé si le BIOS fournit déjà cpufreq.
- Retour arrière : un étage plus récent qui a sauvegardé le même fichier est défait d'abord.
- `BC250_TUNE_TEST=1` exige `BC250_TUNE_ROOT`.
- Documentation : gain de `scx_lavd` attribué correctement.
- 77 essais sans matériel, dont 24 nouveaux qui échouent tous sur 0.1.0.

## 0.1.0

Première version.

- Commandes : `check`, `plan`, `apply`, `validate`, `rollback`, `status` ; services `guard`,
  `boot-check`, `cpu-boot`, `cores-boot`.
- Étages : `guard`, `sensors`, `acpi`, `smu-order`, `scx-gaming`, `shader-cache`, `kyty-mem`, `gpu`,
  `cpu`, `cores`, `vram`.
- Limites réglables, seulement plus strictes (`etc/limits.conf`).
- 53 essais sans matériel.
- Documentation en français et en anglais : matériel, étages, BIOS, émulateurs, projets étudiés.

### Pas encore fait

- Réappliquer le réglage CPU après une sortie de veille `s2idle` (le micrologiciel remet ses
  horloges).
- Sous-voltage GPU automatisé (méthode documentée).
- Garder 7 cœurs quand un seul est défectueux (`maxcpus=1` et mise en ligne sélective).
- Contrôle de l'horloge réelle sous charge (consigne − 50 MHz).
- Messages du script en anglais.
- Essais sur une vraie carte : cette version n'a été essayée que sur un faux système de fichiers.
