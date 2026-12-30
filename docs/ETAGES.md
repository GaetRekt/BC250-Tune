# Les étages

*[English version](ETAGES.en.md)*

Chaque étage s'applique avec `sudo bc250-tune apply <étage>` et se défait avec
`sudo bc250-tune rollback <étage>`. Avant de toucher un fichier, le script en garde une copie dans
`/var/lib/bc250-tune/stages/<étage>/`. Il note aussi chaque dossier créé, chaque service modifié
et chaque valeur du noyau changée. Le retour arrière remet tout cela tel quel. Les essais sans
matériel vérifient ce retour octet pour octet. Si un fichier ne peut pas être remis (disque plein), le
script le dit, garde la sauvegarde et laisse l'étage noté comme appliqué : relancez `rollback`
ensuite. Sur une autre machine qu'une BC-250, `rollback` remet fichiers et services, mais ne touche
ni au SMU, ni au ventilateur, ni à la CMOS ; l'étage `vram` attend alors sa carte d'origine.

Ordre conseillé : `guard` → `sensors` → `acpi` → réglages sans risque → `gpu` ou `govcurve` →
`fan` → `cpu` → `cores` → `vram`.

Le journal de chaque action est écrit dans `/var/log/bc250-tune.log`.

---

## guard — surveillance

- **Ce qu'il fait** : installe `bc250-tune-guard.service`, qui lit les capteurs une fois par
  seconde. Au premier dépassement d'une limite d'arrêt, il ramène la plage du gouverneur GPU à
  1000–1500 MHz par D-Bus ; si le gouverneur refuse ou ne répond pas, il le note et redemande toutes
  les 10 s. En dernier recours, il éteint proprement la machine : après 10 s de GPU au-dessus de sa
  limite si le gouverneur est arrêté ou n'a pas accepté la plage réduite, et après 60 s sans
  interruption pour toute température mesurée au-dessus de sa limite d'arrêt (GPU, CPU, VRM), même si
  tous les services paraissent actifs. Le défaut #41 du gouverneur peut en effet laisser le GPU figé à
  sa dernière consigne, sans bridage. Ce sont les limites de `limits.conf` qui comptent : une limite
  d'arrêt durcie avance aussi cette extinction. Au même dépassement, il arrête la charge
  d'un essai en cours ; si le dépassement touche le CPU (Tctl, VRM CPU, 12 V, puissance), il remet
  le réglage CPU d'origine pour ce démarrage et le marque non validé. Un capteur trouvé au
  démarrage puis illisible trois fois de suite compte comme un dépassement. Si le processus d'un
  essai disparaît (`kill -9`), il arrête la charge restée seule et défait l'étage essayé.
  De même pour un étage risqué dont l'`apply` a été tué avant la fin.
  Il installe aussi `bc250-tune-boot.service`, qui tourne au démarrage avant le gouverneur : si un
  essai n'a pas fini (gel, coupure), il défait l'étage essayé et applique le profil sûr pour ce
  démarrage. Il défait aussi un étage risqué dont l'application a été coupée avant la fin. Il défait aussi l'étage `gpu` s'il n'a jamais été validé, ou en profil sûr.
- **Gain** : aucun ; c'est la condition des étages `gpu`, `cpu` et `cores`.
- **Risque** : aucun pour le matériel.
- **Retour arrière** : services arrêtés, désactivés et supprimés. Refusé tant qu'un étage
  `gpu`, `cpu` ou `cores` est appliqué.
- **À savoir** : la plage réduite reste en place jusqu'au prochain démarrage, ou jusqu'à ce qu'un
  greffon la remette.

## sensors — capteurs

- **Ce qu'il fait** : `/etc/modules-load.d/bc250-tune.conf` charge `bc250_vrm` au démarrage ; avec
  `fan`, il charge aussi `nct6683` avec `force=1` (`/etc/modprobe.d/bc250-tune-nct6683.conf`).
- **Gain** : la mesure du 12 V, des VRM et du ventilateur, sans laquelle le script refuse les
  étages qui augmentent la puissance.
- **Risque** : faible. `bc250_vrm` ne peut écrire que le registre de page du régulateur.
  `nct6683` ne fait que lire, mais `force=1` sonde la puce Super I/O.
- **Retour arrière** : fichiers supprimés ; les modules restent chargés jusqu'au redémarrage.

## fan — courbe du ventilateur

- **Ce qu'il fait** : installe `bc250-tune-fan.service`, qui lit toutes les 2 s la plus haute des
  températures GPU edge et CPU Tctl, et règle la sortie PWM du pilote `nct6687` (sortie 2 par
  défaut : `sudo bc250-tune apply fan 2`). Courbe : 110/255 (43 %) jusqu'à 50 °C, puis
  +3 par °C jusqu'à 60 °C, +4 jusqu'à 70 °C, +7 jusqu'à 80 °C, **100 % dès 80 °C**. Une
  température illisible donne aussi 100 %. À la descente, un écart de moins de 12 est ignoré
  (pas de pompage). Le mode de la sortie lu avant l'étage (pilotage du BIOS) est rendu à l'arrêt
  du service, même tué (`ExecStopPost`). Si `nct6687` ne se charge pas déjà au démarrage, il
  ajoute `/etc/modules-load.d/bc250-tune-fan.conf`.
- **Gain** : le GPU reste sous le bridage du gouverneur (85 °C) à 2100 MHz ; mesures dans
  [MESURES.md](MESURES.md).
- **Risque** : faible. Jamais d'écriture de 0 (le ventilateur s'arrêterait). Si Linux se fige,
  la sortie reste à sa dernière valeur : pendant les essais, gardez le BIOS sur Full Speed et
  n'appliquez cet étage qu'ensuite.
- **Refusé** sans sortie PWM du pilote `nct6687` (noyau de MastaG, ou DKMS de Fred78290/nct6687d ;
  `nct6683` ne sait que lire), si `nct6683` est chargé, ou si un autre service pilote déjà le
  ventilateur (`bc250-fan.service`, `fancontrol.service`, ou une sortie déjà en mode manuel : ce
  mode serait « rendu » au retour arrière, ventilateur figé).
- **Retour arrière** : service arrêté et supprimé, mode d'origine rendu à la sortie PWM.

## acpi — états de repos et cpufreq

- **Ce qu'il fait** : compile les tables `SSDT-CPU`, `SSDT-PST` et `SSDT-STUBS` de
  e-tho/bc250-acpi-fix **v1.1.1**, embarquées dans `third_party/` et contrôlées par empreinte
  SHA-256. Il les place dans `/etc/initcpio/acpi_override/` et ajoute le crochet `acpi_override`
  par un fichier `/etc/mkinitcpio.conf.d/bc250-tune-acpi.conf` (jamais par `sed` sur
  `mkinitcpio.conf`). Il régénère ensuite l'initramfs (`limine-mkinitcpio`, sinon
  `mkinitcpio -P`).
- **Gain** : sans ces tables, il n'y a ni cpufreq ni cpuidle : le CPU reste à fréquence fixe et ne
  dort jamais. Avec elles : `acpi-cpufreq`, C1 et C2 sur les 16 fils, 800 MHz au repos.
- **Risque** : faible. La version 1.1.0 publiait C3, qui fige la carte ; la v1.1.1 l'a retiré.
  Refus si une autre table est déjà présente : les doublons ne se chargent pas. Refus aussi si
  cpufreq existe déjà : un BIOS modifié (MeiMeiDXE, par exemple) fournit ses propres tables CPU, et
  e-tho déconseille de cumuler les deux. **Les tables du BIOS MeiMeiDXEv3 publient encore C3** :
  ajoutez `processor.max_cstate=2` ([BIOS.md](BIOS.md#8-cœurs-par-le-menu-meimeidxev3)) ;
  `bc250-tune check` le signale.
- **Retour arrière** : tables et fichier supprimés, initramfs régénéré, redémarrage. Avec Limine,
  les entrées d'instantané Btrfs restent un secours.
- **Vérifier** : `cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver` (→ `acpi-cpufreq`),
  `cpupower idle-info`, plus d'erreur `\_PR.C000` au démarrage.
- **Dépend de** : `iasl` (paquet `acpica`), `mkinitcpio`. Sur un autre chargeur (GRUB,
  systemd-boot), suivez le README de e-tho.

## smu-order — ordre des clients du SMU

- **Ce qu'il fait** : si vous gardez `bc250-smu-oc.service` (outil bc250_smu_oc), il le fait
  passer en `oneshot` **avant** le gouverneur GPU, par deux fichiers de complément systemd.
- **Pourquoi** : les deux services démarrent dans la même seconde. Le dernier qui écrit fixe la
  limite de température GPU du SMU (90 °C pour l'un, 80 °C pour le gouverneur), et leurs
  transactions peuvent se mélanger. Avec l'ordre fixé, la limite finale est celle du gouverneur.
- **Inutile** si vous utilisez l'étage `cpu`, qui remplace `bc250-smu-oc`.

## scx-gaming — ordonnanceur

- **Ce qu'il fait** : `default_mode = "Gaming"` dans `/etc/scx_loader.toml` (les autres lignes
  sont gardées), puis redémarre `scx_loader`.
- **Gain rapporté** : `scx_lavd` contre l'ordonnanceur par défaut, 1 % bas de 42,9 à 48,2 i/s, et
  images de plus de 20 ms de 7,9 % à 2,3 % sur Elden Ring (leafyjerk/elden-research). Le mode
  « Gaming » lui-même n'a pas été mesuré en images par seconde : en mode « Auto », des cœurs
  restaient vers 1700 MHz en pleine charge (reinaldovcaetano), en « Gaming » tous montaient.
- **Risque** : faible ; le noyau éjecte un ordonnanceur BPF fautif et revient au sien.
- **Mesurer** : MangoHud sur un même parcours, avec et sans.

## shader-cache — cache de shaders

- **Ce qu'il fait** : `MESA_SHADER_CACHE_MAX_SIZE=10G` dans `/etc/environment.d/`.
- **Gain** : moins de recompilations dans RPCS3, Eden, Cemu et shadPS4, qui partagent le cache
  Mesa (1 Go par défaut). Steam gère son propre cache par jeu.
- **Risque** : de la place disque.

## kyty-mem — mémoire pour Kyty (émulateur PS5)

- **Ce qu'il fait** : `vm.compact_unevictable_allowed = 0` (sysctl.d), `lru_gen/min_ttl_ms = 0`
  et le shrinker de zswap coupé (tmpfiles.d), appliqués aussi tout de suite.
- **Gain rapporté** : la valeur 100 ms de CachyOS a tué Kyty par manque de mémoire 8 s après le
  lancement (MastaG, paquet `bc250-fixes`).
- **Risque** : nul pour le matériel. Ne l'appliquez que si vous utilisez Kyty.
- **Retour arrière** : fichiers supprimés et valeurs d'avant réécrites.

## gpu — plafond du GPU

- **Ce qu'il fait** : dans `/etc/cyan-skillfish-governor-smu/config.toml`, il garde vos points
  jusqu'à 2000 MHz. Au-dessus, il ajoute ceux de la courbe livrée avec le gouverneur
  (2050/980, 2100/1000, 2150/1035, 2200/1050 mV), jamais plus bas, puis règle `max` sur la cible.
  Il refuse toute courbe dont un point dépasse 1075 mV, dont la tension décroît, ou qui passe
  sous 700 mV au-dessus de 1000 MHz. Il redémarre ensuite le gouverneur et demande la nouvelle
  plage par D-Bus, et vérifie qu'il tourne encore : s'il s'est arrêté sur la nouvelle courbe,
  l'ancienne est remise. Sur le noyau de MastaG, il passe aussi le gouverneur en mode noyau
  (`set-method = "kernel"`, `method = "kernel"`, `fix-metrics = false`, `temp-read = "sysfs"`).
- **Cibles** : 2050, **2100** (défaut), 2150, 2200. Gardez 2150 seulement si le gain mesuré
  dépasse 3 % ; 2200 MHz est la limite haute.
- **Gain rapporté** : +4,5 à 11 % à 2100 MHz quand le jeu est limité par le GPU.
- **Risque** : chaleur et puissance en plus, VRM GPU surtout. C'est pourquoi `guard` et
  `bc250_vrm` sont obligatoires.
- **Valider** : `sudo bc250-tune validate --stage gpu` pendant que vous jouez à un jeu exigeant
  (la charge par défaut est « none » : le script surveille, vous chargez la carte). L'étage n'est
  validé que si le GPU a travaillé : au moins la moitié des lectures de charge à 98 % du plafond ou
  plus et à 50 W ou plus au VRM (FurMark : 69 W à 1500 MHz, 110 W à 2100 MHz). Le bilan affiche ces
  valeurs. Une fréquence ou une puissance illisible ne valide rien. Un greffon qui garde le plafond
  à 2000 MHz empêche donc aussi la validation, à raison : la nouvelle partie de la courbe n'a pas servi.
- **Persistance** : sans essai complet réussi (3 cycles de 240 s au moins), l'étage est défait au
  démarrage suivant ; il l'est aussi en profil sûr (`bc250tune.safe`).
- **Refusé** avec plus de 24 CU actifs (paramètres `bc250_cc_*` du noyau de MastaG, variable EFI
  `MeiMeiDXEv3CuVar` non nulle, ou nombre de CU vu par KFD) : à 40 CU, voir plus bas. Un autre BIOS
  qui débloque les CU sans que KFD le voie n'est pas détecté : dans ce cas, n'utilisez pas cet
  étage.
- **Retour arrière** : configuration d'origine, gouverneur redémarré.
- **Greffons** : le greffon Decky « BC-250 Performance » (mix3d, bc250-power) réapplique son
  profil actif à chaque démarrage (`settings/bc250-power/profiles.json` dans le dossier de Decky).
  C'est donc lui qui fixe le vrai plafond du GPU, quelle que soit la configuration du gouverneur :
  mettez aussi son profil à la nouvelle valeur, ou retirez ce greffon.
- **Plancher** : ne descendez pas sous 1000 MHz / 800 mV en jeu. 500 MHz à 699 mV épinglés ont
  provoqué des dépassements de délai d'anneau (gouverneur, ticket #39).

## govcurve — courbe GPU mesurée (sous-voltage)

- **Ce qu'il fait** : remplace les points de la courbe du gouverneur à partir de la plus basse
  fréquence donnée, garde ceux du dessous, et règle `max` sur le plus haut point (ou sur la valeur
  donnée en second argument). Exemple, la courbe retenue sur la carte de [MESURES.md](MESURES.md) :
  `sudo bc250-tune apply govcurve "1500:880 1600:885 1700:890 1850:900 2000:910 2100:960"`.
  Sur le noyau de MastaG, il passe aussi le gouverneur en mode noyau, comme l'étage `gpu`.
- **Règles** : points de 1000 à 2200 MHz ; tension jamais décroissante (le gouverneur refuserait la
  courbe et le GPU resterait à 1000 MHz) ; jamais au-delà de 1075 mV ; **jamais sous 900 mV de
  1850 à 2000 MHz, puis sous la droite qui va de 900 mV à 2000 MHz à 950 mV à 2100 MHz** (925 mV à
  2050 MHz) : ce sont les plus basses tensions restées stables sur la carte mesurée, où 870 mV à
  2000 MHz et 930 mV à 2100 MHz ont figé ; au-delà de 2100 MHz, rien n'a été mesuré : jamais sous la
  courbe de référence du gouverneur (1050 mV à 2200 MHz). La courbe est contrôlée sur une
  copie avant toute question. Si le gouverneur s'arrête quand même avec la nouvelle courbe,
  l'ancienne est remise et il est relancé.
- **Différence avec `gpu`** : `gpu` ajoute la courbe de référence du gouverneur, jamais plus bas ;
  `govcurve` pose une courbe propre à votre carte, plus basse, donc à valider. Les deux étages
  s'excluent.
- **Trouver sa courbe** : au palier visé, baissez le point haut de 10 à 30 mV, validez en jouant
  (`validate --stage govcurve`), recommencez ; au premier gel, remontez de **+25 à 30 mV**
  au-dessus du dernier réglage stable. Gardez chaque point au moins égal à celui du dessous.
- **Persistance** : comme `gpu` : défait au démarrage suivant sans essai complet réussi, et en
  profil sûr.
- **Refusé** comme `gpu` (garde, capteurs VRM, plus de 24 CU), et si l'étage `gpu` est appliqué.
- **Retour arrière** : configuration d'origine, gouverneur redémarré.


## cpu — fréquence et sous-voltage du CPU

- **Ce qu'il fait** : par la file 3 du SMU, et seulement avec des messages vérifiés :
  test `0x01`, limite de température CPU `0x8B`, décalage de la courbe tension/fréquence `0x50`,
  puis fréquence maximale `0x8F`. Il relit ensuite la tension par `0x36`. **Le décalage passe
  toujours avant la fréquence.** Le gouverneur GPU est arrêté pendant l'écriture, puis relancé.
  `bc250-tune-cpu.service` réapplique le réglage au démarrage, avant le gouverneur, **seulement
  s'il a été validé** par `validate --stage cpu`. Si `bc250-smu-oc.service` existe, il est
  désactivé, pour qu'un seul client écrive.
- **Règles** : 3500 à 3800 MHz ; décalage de −50 à 0 ; décalage **négatif obligatoire** au-dessus
  de 3500 MHz ; tension prévue ≤ 1250 mV selon le modèle publié par bc250_smu_oc ; limite de
  température transmise au SMU 5 °C sous le seuil d'arrêt (85 °C par défaut), pour qu'il bride avant
  que l'essai ou la surveillance ne s'arrête. Après l'écriture, la tension est relue : au-dessus de
  1250 mV, le CPU est remis d'origine et l'étage refusé.
- **Exemples** : `3500 -34` (≈ 984 mV prévus : sous-voltage à fréquence d'origine),
  `3700 -34` (≈ 1083 mV), `3800 -34` (≈ 1141 mV).
- **Gain rapporté** : +9 % en 7-zip à 3900 MHz. En jeu, surtout de l'efficacité : le CPU et le GPU
  partagent puce et radiateur, donc un CPU plus froid laisse de la marge au GPU.
- **Risque** : réel hors bornes. L'auteur de bc250_smu_oc a détruit une carte en montant la
  fréquence sans sous-voltage : la tension suit alors la courbe sans plafond.
- **Avant** : l'option BIOS « CPU DC BTC » doit être sur Auto. Le script refuse si elle est
  activée (bc250-sleep la laisse à 690 mV, même après désinstallation ; voir
  [BIOS.md](BIOS.md)).
- **Valider** : `sudo bc250-tune validate --stage cpu --load cpu` (stress-ng avec `--verify`,
  méthodes matrixprod, fft, int128 et jmp à tour de rôle). Seul un essai d'au moins 3 cycles de
  240 s avec `--load cpu` marque le réglage validé.
- **Retour arrière** : service et configuration supprimés, `bc250-smu-oc` réactivé s'il l'était,
  SMU remis à 3500 MHz sans décalage. Un redémarrage rend l'état exact.
- **Après une veille** : le micrologiciel remet ses propres horloges. La réapplication après
  `s2idle` n'est pas encore faite par le script (voir CHANGELOG).

## cores — 8 cœurs

- **Ce qu'il fait** : lit le masque de présence des cœurs (SMN `0x0115A870`). Il refuse tout autre
  masque que `0x77`. Il envoie le message SMU `0x98` avec cette adresse, **codée en dur**, puis
  relit le masque (`0xFF` attendu). Le gouverneur est arrêté pendant l'écriture. Les cœurs
  apparaissent au **prochain redémarrage à chaud** ; une coupure secteur les reperd.
  `bc250-tune-cores.service` réarme le masque après chaque démarrage à froid, **sans jamais
  redémarrer**, au plus deux fois de suite sans voir 16 fils, et **seulement une fois les 8 cœurs
  validés** (chacun seul, puis tous ensemble). Refusé si 16 fils sont déjà en ligne (BIOS qui
  active déjà les 8 cœurs). Il règle aussi `fix-freq` du
  gouverneur selon le nombre de cœurs : avec 8 cœurs, la fréquence GPU affichée est fausse sans
  ce réglage.
- **Gain rapporté** : +10 à 27 % en charge CPU (7-zip +26,9 %) ; Elden Ring de 54,8 à 58,1 i/s ;
  surtout les émulateurs gourmands en fils (PS3, PS4, PS5) et la compilation de shaders.
- **Risque** : un cœur caché peut être défectueux. Testez-les un par un, à fréquence et tension
  d'origine : `sudo bc250-tune validate --stage cores --load core:N` (N de 0 à 7 ; N désigne le
  N-ième cœur physique en ligne, quelle que soit la numérotation des fils), puis tous ensemble :
  `sudo bc250-tune validate --stage cores --load cpu`. Chaque essai dure au moins 3 cycles de
  240 s. Un gel pendant l'un d'eux défait l'étage au démarrage suivant. Deux passes doivent désigner le même cœur, sinon le défaut vient
  de l'alimentation ou d'un réglage, pas du cœur. Revalidez ensuite le réglage CPU : la chute de
  tension augmente avec 8 cœurs.
- **Refusé** :
  - sur le noyau BC-250 de MastaG : sans SMU patché, toute la télémétrie y devient fausse,
    températures comprises ;
  - sans l'étage `acpi` : les fils 12 à 15 n'auraient aucun état de repos ;
  - avec le BIOS MeiMeiDXEv3 : son menu débloque les cœurs, avec son SMU patché ; procédure
    prudente dans [BIOS.md](BIOS.md#8-cœurs-par-le-menu-meimeidxev3).
- **Garder 7 cœurs** quand un seul est défectueux : le script ne le fait pas. La méthode de
  L33TDUDE/BC250-safe-core-unlock (`maxcpus=1` puis mise en ligne des seuls cœurs sains) est
  décrite dans [PROJETS.md](PROJETS.md).
- **Interrupteur** : `bc250tune.nocores` sur la ligne de commande du noyau.
- **Retour arrière** : service supprimé, configuration du gouverneur rendue ; le masque reste à
  `0xFF` jusqu'à une coupure secteur de 60 s.

## vram — réserve vidéo

- **Ce qu'il fait** : réécrit le champ `UMA_SIZE` de la structure mémoire que le BIOS lit dans la
  CMOS étendue (ports `0x72`/`0x73`, octets `0x90` à `0xAB`). Avant d'écrire, il vérifie la
  signature, la somme de contrôle et la plage de **chaque** champ ; si l'horloge ou un timing
  GDDR6 sort de sa plage d'origine, il refuse. Il sauvegarde les 28 octets, n'écrit que la
  taille, puis relit.
- **Tailles** : 512, 1024, 4096, 6144, 8192 Mio. **2048 est refusé** : Linux ne démarre pas.
- **Choisir** : 512 Mio pour Kyty (avec `ttm.pages_limit=3670016`, soit 14 Gio de GTT) ;
  4 à 6 Gio pour certains jeux DX12 qui calculent leur budget sur la seule réserve (Crimson
  Desert, Hogwarts, Spider-Man 2 rapportés). Avec 512 Mio, gamescope peut abandonner
  (`Failed to pin framebuffer`) ; le noyau de MastaG le corrige par `bc250_dynamic_uma`.
- **Risque** : faible pour la taille seule. L'horloge et les timings ne sont jamais touchés.
- **Refusé** avec un BIOS MeiMeiDXEv3 (onglet Chipset) : réglez la réserve dans Chipset › GFX
  (« UMA_SPECIFIED », puis la taille) ; l'écriture CMOS n'a pas été essayée avec ce BIOS.
- **Retour arrière** : la CMOS est relue, puis la taille d'origine est remise ; une horloge ou un
  timing changé depuis par un autre outil reste tel quel. Si la CMOS a été effacée entre-temps
  (contenu invalide), rien n'est réécrit : le BIOS remet ses valeurs d'usine. Effet au démarrage
  suivant.

---

## Réglages faits à la main (hors script)

### `mitigations=off`

- **Gain rapporté** : +3 à +18 i/s dans les jeux limités par le CPU. Sur Zen 2, c'est surtout
  Retbleed qui coûte.
- **Risque** : de sécurité, pas matériel. La console exécute du code tiers (navigateur, greffons,
  jeux Windows). Variante plus mesurée : `retbleed=off spec_rstack_overflow=off`.
- **Vérifier** : `grep . /sys/devices/system/cpu/vulnerabilities/*`.
- Le script ne touche pas à la ligne de commande du noyau.

### Voie B : noyau et Mesa de MastaG

Le dépôt [MastaG/linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250) fournit un
noyau CachyOS et une Mesa patchés :
- calcul asynchrone sur gfx1013, rapporté à +10 à 25 % sur Cyberpunk ;
- mesh shaders (DirectMesh) ;
- `bc250_vrm` et `nct6687` intégrés ;
- plage GPU jusqu'à 2230 MHz avec un ordre tension/fréquence sûr ;
- 40 CU par masque WGP ;
- fonctions noyau utilisées par Kyty.

À savoir avant de l'installer :
- Le noyau et Mesa vont ensemble ; Mesa patchée sur un noyau d'origine fige la machine.
- Les paquets ne sont pas signés (`SigLevel = Optional TrustAll`). Épinglez les versions validées
  (`IgnorePkg`) et gardez `linux-cachyos` comme entrée de secours.
- **Noyau seul, à côté de l'autre** (fait et mesuré, [MESURES.md](MESURES.md)) : ajoutez
  `[bc250-cachyos]` **en dernier** dans `pacman.conf`, pour que la Mesa de CachyOS reste
  prioritaire ; installez `linux-cachyos-bc250` et ses en-têtes sans retirer `linux-cachyos` ;
  vérifiez que les modules DKMS se reconstruisent pour les deux noyaux (`dkms status`) ; chargez
  `nct6687` (`/etc/modules-load.d/`) ; `bc250_vrm` se charge seul. `bc250-tune check` signale un
  dépôt placé avant ceux de CachyOS et l'absence de noyau de secours.
- **Après un gel** : coupure secteur, puis au menu de Limine, le noyau d'origine si besoin.
- Avec le calcul asynchrone, certaines cartes ont besoin de **+25 mV** sur le GPU (écrans verts ou
  noirs).
- Changez une seule chose à la fois : le noyau seul d'abord, puis Mesa.
- **Mesa ensuite** (fait, [MESURES.md](MESURES.md)) : avec le dépôt toujours en dernier,
  `sudo pacman -S bc250-cachyos/<paquet>` pour chaque paquet Mesa **déjà installé**, un par un.
  Elle expose 4 files de calcul asynchrone (`vulkaninfo`). Épinglez ces paquets (`IgnorePkg`) :
  avec le dépôt en dernier, une mise à jour de CachyOS pourrait les remplacer.
- Sur ce noyau, réglez le gouverneur en `set-method = "kernel"`, `method = "kernel"`,
  `fix-metrics = false`, `temp-read = "sysfs"`. Ne le faites pas sur le noyau d'origine, où
  `gpu_busy_percent` n'existe pas.
- **8 cœurs et ce noyau s'excluent**, sauf avec un SMU patché (BIOS MeiMeiDXE v3 ou exploit du
  SMU, voir [BIOS.md](BIOS.md)). Fait sur la carte de [MESURES.md](MESURES.md) : 8 cœurs par le
  menu MeiMeiDXEv3, « SMU Reporting Patch » activé, télémétrie juste. L'étage `cores` refuse ce
  noyau, et aussi le BIOS MeiMeiDXEv3, dont le menu choisit lui-même les cœurs.

### 40 CU (voie B seulement)

Beaucoup de cartes ont des WGP défectueux : chaque carte doit trouver **son** masque. Jamais
`0x1f` partout sans essai, ni `amdgpu.bc250_cc_write_mode=3` : les 40 CU d'un coup ont **figé au
démarrage** la carte de [MESURES.md](MESURES.md), qui tient à 36 CU.

- **Le masque** : `amdgpu.bc250_cc_wgp_mask=SE0.SH0,SE0.SH1,SE1.SH0,SE1.SH1`, une valeur par
  groupe, 5 bits par groupe ; bit à 1 = WGP actif, 1 WGP = 2 CU, 10 CU par groupe au plus.
- **Masques d'usine** : `RADV_DEBUG=info vulkaninfo --summary`, lignes `cu_mask[SEx][SAy]` (10 bits
  de CU par groupe ; CU 2n et 2n+1 = WGP n). Sur la carte mesurée : `0x07,0x0e,0x07,0x0e`
  (24 CU).
- **Méthode** :
  1. GPU plafonné à 1500 MHz pendant tous les essais (configuration du gouverneur, **et** profil
     d'un greffon qui fixe la plage au démarrage, voir l'étage `gpu`).
  2. Ajoutez un ou deux WGP, dans un seul groupe à la fois, au masque d'usine. Le paramètre va sur
     la ligne de commande du noyau de MastaG (avec Limine sous CachyOS :
     `KERNEL_CMDLINE[default]+=" amdgpu.bc250_cc_wgp_mask=…"` dans un fichier de
     `/etc/limine-entry-tool.d/`, puis `sudo limine-update`).
  3. Après chaque démarrage, 1 min de FurMark (ou d'une charge GPU lourde), en surveillant
     températures, VRM et 12 V. Puis le groupe suivant.
  4. **En cas de gel** (au démarrage ou sous charge) : coupure secteur, puis au menu de Limine,
     le **noyau d'origine**, qui ignore ce paramètre. Retirez le dernier WGP ajouté.
  5. Facultatif : un petit service qui, tôt dans chaque démarrage, remet le dernier masque sûr
     dans le fichier de Limine (puis `limine-update`). Le masque essayé ne vaut alors que pour un
     démarrage : après un gel sous charge, le suivant repart du masque sûr. Un gel avant ce service
     demande toujours le noyau d'origine. Retirez le service une fois le masque final validé.
  6. Masque trouvé : montez par paliers (1850, puis 2000 MHz), en surveillant de près Tctl et le
     12 V avec le CPU chargé en même temps.
- Les étages `gpu` et `govcurve` sont refusés au-delà de 24 CU : courbe et plafond se règlent à
  la main dans la configuration du gouverneur. Sur la carte mesurée, 36 CU à 2000 MHz : +41 % sur
  FurMark contre 24 CU à 2100 MHz, et des marges minces au pire cas ([MESURES.md](MESURES.md)).
- À 2 GHz, 40 CU tirent environ 181 W et atteignent 96 °C (MastaG).
- Gain : énorme en calcul (×1,6), plus faible en jeu (+4 % en glmark2 rapporté) : mesurez vos
  jeux.
- Jamais par écriture à chaud des registres pendant que le pilote tourne (outils à base d'`umr`).

### Ce qu'il ne faut pas faire

- `RADV_DEBUG=nohiz` ou `zink` dans `/etc/environment` : par jeu seulement.
- `amdgpu.ppfeaturemask=0xffffffff`, `amdgpu.gpu_recovery=0`, `amdgpu.sg_display=1`.
- Écrire 0 dans un PWM de ventilateur (le ventilateur s'arrête), coder un chemin `hwmonN` en dur.
- Lancer deux outils SMU en même temps, ou `bc250_memory` (températures GDDR6) pendant un
  réglage SMU.
- Lire le registre SMN `0x1f81c` (fige l'APU) ; modifier `$KDB` en flash (carte muette).
