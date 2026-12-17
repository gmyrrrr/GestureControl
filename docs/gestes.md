# Guide des gestes

Démarrage en mode 1, souris et bureaux, fenêtre agrandie. Montrer uniquement la main gauche pendant 0,65 s sans
pincer. Le mode est directement opérationnel, sans geste d’activation.
Le panneau affiche les doigts détectés à gauche (G) et à droite (D).
La caméra inverse les mains. navigation.swap_hands vaut true pour compenser.
Sur une caméra sans inversion, choisir false puis taper R.

```text
1  Souris et bureaux     Index
2  Dessin                Index et majeur
3  Volume                Index, majeur et annulaire
4  Shazam                Quatre doigts, pouce replié
5  Cube 3D               Cinq doigts, pouce écarté, ou poing fermé
0  Codex                 Index et auriculaire
```

La main droite pilote les actions. La retirer arrête les commandes et le
mode reste sélectionné. Après une erreur Mac, corriger les permissions puis
resélectionner le mode. PyAutoGUI conserve son arrêt de sécurité aux coins.

Le suivi utilise la position récente de chaque paume pour corriger les inversions
passagères. Une disparition de moins de 0,20 s met le mouvement en pause.
Évite de superposer les mains. Si un doigt reste caché, remets la paume face
à la caméra. Aucun mouvement de souris n’est extrapolé en l’absence de main.

## Commandes par mode

### Volume

Replier majeur, annulaire et auriculaire. Écarter le pouce de l’index.
La jauge verte indique la cible, la jaune la dernière valeur relue sur le Mac.
Le bandeau est intégré à l’application. T relit le volume de sortie.

### Souris et bureaux

**Pointer.** Lever l’index, pouce replié. Le cercle se centre sur la position de départ.
Le suivi combine les mouvements de l’index et de la paume pour atténuer les
petites rotations. Dans le cercle vert, un doigt immobile arrête la souris.
Le cercle passe à l’orange quand le curseur avance en continu. Plus le doigt
dépasse le bord, plus le curseur va vite. Pour recentrer, fermer le poing
droit un quart de seconde puis relever l’index.

**Cliquer.** Écarter le pouce en gardant l’index levé, puis le ramener.
Le curseur se recentre au relâchement.

**Faire défiler.** Lever ensemble l’index et le majeur. La position des deux
bouts de doigts dans l’image détermine le sens et la vitesse.

| Position des doigts | Effet |
|---|---|
| Au-dessus de la zone centrale | Descendre dans la page |
| Dans la bande centrale de 22 % | Arrêter le défilement |
| Au-dessous de la zone centrale | Remonter dans la page |

Maintenir les doigts près du centre pour lire lentement. Les rapprocher du
bord pour accélérer. Le défilement commence après 0,19 s et envoie un cran
toutes les 0,38 à 0,095 s selon la distance.

**Naviguer.** Pour changer d’onglet, partir du milieu et balayer horizontalement
avec deux doigts. Relâcher entre deux balayages. Balayer horizontalement la
main ouverte pour changer de bureau. Vers la droite, le geste demande le
bureau de gauche et vers la gauche, celui de droite. Le déplacement horizontal
doit couvrir au moins 9,5 % de la largeur du cadre en 0,65 s. Une jauge jaune
indique la progression. Attendre 0,85 s entre deux balayages.

Sur les autres bureaux, un aperçu caméra en haut à droite affiche les doigts
détectés, le mode en cours de sélection et le retour de la dernière action.
Les clics passent à travers cet aperçu. Au retour sur le bureau de Gesture
Studio, il disparaît et la fenêtre principale reprend la surface disponible.
Pour couper cet aperçu, passer `window.preview` à `false` et redémarrer.

Si la jauge se remplit mais que le bureau reste le même, vérifier qu’il existe
un bureau dans le sens demandé. Tester Ctrl + flèche gauche ou droite au clavier.
Vérifier les raccourcis Mission Control dans les réglages Clavier de macOS
et le droit Accessibilité du lanceur Python. Après correction, sélectionner
de nouveau le mode 1.

### Shazam

- **Ouvrir ou arrêter** avec l’index et l’auriculaire droits levés durant
  0,55 s, ou avec K. Relâcher avant de répéter.
- **Relancer l’écoute** avec la paume droite ouverte durant 0,7 s, la touche J
  ou le bouton dans Gesture Studio. Cette commande redémarre le processus
  lancé par Gesture Studio et remet à zéro le morceau et le décalage.
  Si le processus est arrêté, elle le lance. Une autre instance ouverte à la
  main reste indépendante.
- Le bouton Reset de Karaoke Live corrige seulement le décalage des paroles.

Le script externe utilise le micro et les services de reconnaissance et de
paroles. Depuis Gesture Studio, il écoute cinq secondes et attend trois
secondes entre les essais. Le temps de réponse réseau s’ajoute à ces durées.
Si la reconnaissance manque des morceaux, remonter `shazam.sample_seconds`
à 8 dans la configuration, recharger avec R puis relancer l’écoute.

Le suivi continue fenêtre masquée ou sur un autre bureau tant que l’application
reste ouverte et que le Mac est éveillé. Une lecture caméra interrompue
déclenche une nouvelle tentative automatique.

### Codex

La sélection ouvre le projet avec codex app. Attendre que le dossier
soit ouvert au premier plan. Montrer la paume droite 0,8 s pour envoyer
Ctrl+Maj+V à Codex. Nécessite le chat vocal disponible dans l’application,
l’accès au micro pour Codex et l’accessibilité pour le lanceur Python.
GestureControl ne capture pas le son. Le fil de discussion dépend de Codex.

### Cube

Montrer les cinq doigts de la main gauche, pouce écarté. En cas de confusion
avec Shazam, montrer seulement le poing gauche pendant 0,65 s, ou taper 5.

Déplacer, écarter et incliner les deux index pour manipuler la forme.
Le zoom suit toute la distance entre les doigts. Les touches + et − multiplient
ou divisent le zoom par 1,25 sans plafond prédéfini. Une forme très agrandie
peut sortir du cadre. Réduire le zoom pour la retrouver.
Pour changer de forme, pincer le pouce et l’index droits, les séparer puis
pincer à nouveau. Espacer les deux fermetures de 0,16 à 0,72 s. La touche N
produit le même effet. Le cycle est **cube → pyramide → octaèdre → cube**.

### Dessin

Noir sur blanc au départ. Avec chaque main, joindre réellement pouce et index
devant la paume et garder le bout des doigts visible. Le tracé commence après
deux images consécutives, en conservant le premier point. La profondeur estimée
permet de rejeter une superposition de doigts éloignés. Pour traverser la page
sans écrire, séparer les doigts avant de bouger. Une brève perte du suivi
peut reprendre le même trait si le doigt réapparaît tout près dans les 0,32 s.
Une ouverture nette des doigts termine le trait. Pour un cercle, parcourir
au moins 82 % d’un tour et maintenir la pince près du point de départ.
Maintenir la pince immobile 0,48 s au bout d’une ligne ou d’un cercle pour
régulariser le trait, puis relâcher. Balayer horizontalement avec la paume
droite ouverte sur 16 % du cadre en moins de 0,48 s pour tout effacer.
U restaure les traits après un effacement.
Pour les autres outils, utiliser la main droite. Index et majeur
droits levés pendant 0,18 s pour gommer. Pendant ce geste, écarter le pouce et
l’index gauches pour agrandir la gomme, les rapprocher pour la réduire (12 à
155 px). Le diamètre est affiché et conservé quand on retire la main gauche.
La main gauche n’écrit pas pendant le réglage. Relâcher sa pince avant de
reprendre le dessin. Une seule pression sur U annule tout le passage de gomme.
Index et auriculaire pendant 0,45 s pour passer
à la couleur suivante. Relâcher avant de recommencer.

## Clavier de secours dans la fenêtre active

0 à 5 modes, T lire le volume ou tester la souris active,
K ouvrir ou arrêter Shazam, J relancer l’écoute, N changer de forme en 3D,
R recharger, Q ou Échap quitter.

### Dessin

6 à 9 couleurs, +/- taille, U annuler, C tout effacer, B fond blanc
ou caméra, S exporter dans drawings/ sur fond blanc sans image de la caméra.
