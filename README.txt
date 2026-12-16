GESTURE STUDIO  /  macOS

Dans le dossier du projet, lancer .venv/bin/python gesture_control.py
Pour une nouvelle installation, utiliser Python avec Tk, créer .venv puis installer
les dépendances avec .venv/bin/python -m pip install -r requirements.txt
Le modèle MediaPipe est téléchargé au premier démarrage. La webcam est traitée
localement. Autoriser la caméra et, pour souris et bureaux, l’accessibilité
du lanceur dans Réglages Système > Confidentialité et sécurité.

NAVIGATION À UNE MAIN

Départ en dessin. Lever index, majeur et annulaire pendant 0,65 s.
Le menu suspend les commandes Mac. Maintenir le geste choisi 0,6 s puis relâcher.
Sans choix, retour après 8 s au mode courant désactivé.

1  Volume     Index
2  Souris     Index et majeur
3  Bureaux    Index et auriculaire
4  Cube 3D    Main ouverte
5  Dessin     Poing fermé

Dans Volume, Souris et Bureaux, former un OK (pouce et index en contact,
trois autres doigts levés) pendant 0,85 s pour activer ou désactiver les
commandes. Relâcher. Ce geste ne remplace pas les permissions de macOS.
Changer de mode, ouvrir le menu, recharger ou retirer la main pendant 2 s
désactive les commandes. Pour arrêter immédiatement le mouvement, retirer la
main. Le mécanisme de sécurité de PyAutoGUI reste actif aux coins de l’écran.

UTILISATION

Volume — Replier majeur, annulaire et auriculaire. Écarter le pouce de l’index.
La jauge verte indique la cible, la jaune la dernière valeur relue sur le Mac.
Le bandeau est intégré à l’application. T relit le volume de sortie.
Souris — Index seul pour déplacer, pincer pour cliquer. Lever deux doigts et
monter ou descendre pour défiler. Balayer horizontalement la main ouverte
pour envoyer Ctrl+Tab ou Ctrl+Maj+Tab à l’application au premier plan.
Bureaux — Balayer main ouverte pour Ctrl+flèche (plusieurs espaces requis).
Index et auriculaire levés 0,8 s lancent le script Shazam configuré.
Cube — Deux index pour déplacer, écarter et incliner le cube.
Dessin — Pincer pour tracer, relâcher pour lever le pinceau. Index et majeur
pendant 0,18 s pour gommer. Index et auriculaire pendant 0,45 s pour passer
à la couleur suivante. Relâcher avant de recommencer.

CLAVIER DE SECOURS (fenêtre active)

1 à 5 modes, A activer/désactiver, T lire le volume ou tester la souris active,
K lancer Shazam en mode Bureaux actif, R recharger, Q ou Échap quitter.
Dessin — 6 à 9 couleurs, +/- taille, U annuler, C tout effacer, B fond blanc
ou caméra, S exporter dans drawings/ sur fond blanc sans image de la caméra.

DÉVELOPPEMENT

gesture_control.py coordonne capture, suivi et fenêtre. controller.py gère
les états ACTIVE, MENU et RELEASE. Chaque fichier de intents/ contient un
mode. Les entrées macOS sont dans mac_actions.py et l’affichage dans studio.py.
gestures.json règle les poses (index, majeur, annulaire, auriculaire, 1 levé,
0 plié, * indifférent), le pincement, les durées, la palette BGR, les touches
et les seuils. Mettre les descriptions à jour si les poses changent. Les
identifiants de modes et d’actions correspondent aux modules Python.
Augmenter mouse.margin augmente la sensibilité. Redémarrer pour les paramètres
de caméra et les dimensions initiales. Erreurs dans gesture_feedback.log.

Tests sans caméra ni actions Mac
.venv/bin/python -m unittest discover -v
.venv/bin/python -m tests.window_demo  (ouvre brièvement une fenêtre)
