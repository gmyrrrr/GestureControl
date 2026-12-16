GESTURE STUDIO  /  macOS

Dans le dossier du projet, lancer .venv/bin/python gesture_control.py
Pour une nouvelle installation, utiliser Python avec Tk, créer .venv puis installer
les dépendances avec .venv/bin/python -m pip install -r requirements.txt
Le modèle MediaPipe est téléchargé au premier démarrage. La webcam est traitée
localement. Autoriser la caméra et, pour souris et bureaux, l’accessibilité
du lanceur dans Réglages Système > Confidentialité et sécurité.

NAVIGATION DIRECTE

Départ en dessin. Montrer uniquement la main gauche pendant 0,65 s sans
pincer. Le mode est directement opérationnel, sans geste d’activation.
Le panneau affiche les doigts détectés à gauche (G) et à droite (D).
La caméra inverse les mains. navigation.swap_hands vaut true pour compenser.
Sur une caméra sans inversion, choisir false puis taper R.

1  Souris et bureaux     Index
2  Dessin                Index et majeur
3  Volume                Index, majeur et annulaire
4  Shazam                Quatre doigts, pouce replié
5  Cube 3D               Cinq doigts, pouce écarté
0  Codex                 Index et auriculaire

La main droite pilote les actions. La retirer arrête les commandes et le
mode reste sélectionné. Après une erreur Mac, corriger les permissions puis
resélectionner le mode. PyAutoGUI conserve son arrêt de sécurité aux coins.

UTILISATION

Volume — Replier majeur, annulaire et auriculaire. Écarter le pouce de l’index.
La jauge verte indique la cible, la jaune la dernière valeur relue sur le Mac.
Le bandeau est intégré à l’application. T relit le volume de sortie.
Souris et bureaux — Lever l’index, pouce replié, pour centrer le cercle.
Dans le cercle, le curseur suit les déplacements du doigt. Au-delà du bord,
la souris continue à avancer, même doigt immobile. Plus on dépasse, plus
elle va vite. Fermer le poing puis relever l’index pour recentrer.
Écarter le pouce pour cliquer, puis le ramener pour reprendre le suivi.
Deux doigts maintenus en haut font descendre la page, en bas ils la font
monter. Revenir au milieu pour arrêter. Balayer horizontalement avec deux
doigts pour changer d’onglet. Relâcher entre deux balayages.
Balayer horizontalement la main ouverte pour changer de bureau (Ctrl+flèche).
Shazam — Index et auriculaire droits levés 0,8 s lancent le script Shazam configuré.
Relâcher et refaire ce geste pour arrêter cette instance uniquement.
Le suivi continue fenêtre masquée ou sur un autre bureau tant que l’application
reste ouverte et que le Mac est éveillé. Une lecture caméra interrompue
déclenche une nouvelle tentative automatique.
Codex — La sélection ouvre le projet avec codex app. Attendre que le dossier
soit ouvert au premier plan. Montrer la paume droite 0,8 s pour envoyer
Ctrl+Maj+V à Codex. Nécessite le chat vocal disponible dans l’application,
l’accès au micro pour Codex et l’accessibilité pour le lanceur Python.
GestureControl ne capture pas le son. Le fil de discussion dépend de Codex.
Cube — Deux index pour déplacer, écarter et incliner le cube.
Dessin — Noir sur blanc au départ. Pincer avec chaque main indépendamment.
Maintenir la pince immobile 0,6 s au bout d’une ligne ou d’un cercle pour
régulariser le trait, puis relâcher. Balayer horizontalement avec la paume
droite ouverte sur 16 % du cadre en moins de 0,48 s pour tout effacer.
U restaure les traits après un effacement.
Pour les autres outils, utiliser la main droite. Index et majeur
pendant 0,18 s pour gommer. Index et auriculaire pendant 0,45 s pour passer
à la couleur suivante. Relâcher avant de recommencer.

CLAVIER DE SECOURS (fenêtre active)

0 à 5 modes, T lire le volume ou tester la souris active,
K lancer ou arrêter Shazam en mode Shazam, R recharger, Q ou Échap quitter.
Dessin — 6 à 9 couleurs, +/- taille, U annuler, C tout effacer, B fond blanc
ou caméra, S exporter dans drawings/ sur fond blanc sans image de la caméra.

DÉVELOPPEMENT

gesture_control.py coordonne capture, suivi et fenêtre. controller.py gère
les états ACTIVE, SELECTING et LOCKED. Chaque fichier de intents/ contient un
mode. Les entrées macOS sont dans mac_actions.py et l’affichage dans studio.py.
gestures.json règle les poses (index, majeur, annulaire, auriculaire, 1 levé,
0 plié, * indifférent), le pincement, les durées, la palette BGR, les touches
et les seuils. Mettre les descriptions à jour si les poses changent. Les
identifiants de modes et d’actions correspondent aux modules Python.
mouse.radius règle le rayon en proportion du petit côté de l’image.
mouse.gain règle le suivi direct et mouse.speed règle la vitesse en pixels par seconde. mouse.thumb_click règle
la distance du pouce en proportion de la paume. Redémarrer pour les paramètres
de caméra et les dimensions initiales. Erreurs dans gesture_feedback.log.

Tests sans caméra ni actions Mac
.venv/bin/python -m unittest discover -v
.venv/bin/python -m tests.window_demo  (ouvre brièvement une fenêtre)
