# Gesture Studio

Contrôle du Mac par webcam, dessin à deux mains et manipulation d’un cube 3D.
Le suivi des mains est local. L’application démarre en mode souris, avec la fenêtre agrandie.

**[Guide des gestes et des touches](docs/gestes.md)** · **[Réglages](config/gestures.json)** · **[Point d’entrée](gesture_control.py)**

## Lancer sur macOS

Depuis le dossier du projet, si l’environnement est déjà installé, lance simplement

```sh
.venv/bin/python gesture_control.py
```

Pour une première installation, utilise Python avec Tk et exécute ces commandes avant le lancement.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Le premier démarrage télécharge le modèle MediaPipe. Autorise la caméra dans les réglages de confidentialité de macOS. Pour la souris et les raccourcis, autorise aussi le lanceur Python dans **Accessibilité**.

## Par où commencer dans le code ?

Pour comprendre un clic, suis le parcours de la main droite.

1. [gesture_control.py](gesture_control.py) appelle [main()](src/app.py), qui crée la fenêtre et lance le suivi en arrière-plan.
2. [capture.py](src/capture.py) lit une image. [hand_tracking.py](src/hand_tracking.py) repère les doigts. [continuity.py](src/continuity.py) suit les paumes entre deux images pour limiter les inversions gauche-droite.
3. [controller.py](src/controller.py) attribue les rôles gauche et droite, identifie les gestes et transmet une observation `Frame` au mode actif.
4. [mouse.py](src/intents/mouse.py) mesure l’écartement du pouce. Si le seuil est franchi, [mac_actions.py](src/mac_actions.py) envoie le clic au Mac.
5. [studio.py](src/studio.py) affiche la dernière image et les indications. Le suivi continue en arrière-plan. Sur un autre bureau, [preview.py](src/preview.py) affiche la caméra et les gestes dans un panneau macOS non interactif.

La machine à états de [controller.py](src/controller.py) distingue trois situations. En `ACTIVE`, le mode traite les gestes. En `SELECTING`, la main gauche maintient un choix. En `LOCKED`, le choix a été validé et le même geste ne peut pas le déclencher en boucle.

## Où modifier un comportement ?

Chaque mode est une classe dans [src/intents/](src/intents/). Sa méthode `update` reçoit les gestes. La méthode `render` peut ajouter un dessin à l’image et `key` traite les raccourcis propres au mode.

| Fichier | Responsabilité |
|---|---|
| [base.py](src/intents/base.py) | Gestes maintenus, délais entre actions et détection des balayages. |
| [__init__.py](src/intents/__init__.py) | Registre `INTENTS` qui relie les noms de la configuration aux classes. |
| [mouse.py](src/intents/mouse.py) | Cercle d’accélération, clic, défilement, onglets et bureaux. |
| [drawing.py](src/intents/drawing.py) | Pinceaux, gomme, couleurs, historique et export PNG. |
| [shapes.py](src/intents/shapes.py) | Reconnaissance et correction des droites et des cercles. |
| [volume.py](src/intents/volume.py) | Conversion du pincement en volume et retour de macOS. |
| [shazam.py](src/intents/shazam.py) | Lancement, arrêt et relance du script de karaoké externe. |
| [cube.py](src/intents/cube.py) | Double pince, position, rotation, taille et projection des trois formes. |
| [voice.py](src/intents/voice.py) | Ouverture du projet dans Codex et demande de chat vocal. |

Le [lanceur de karaoké](src/karaoke_launcher.py) charge le fichier externe `karaoke.py` dans son environnement Python. Les délais de capture et de nouvelle tentative ne changent que dans ce processus. Les chemins du projet voisin se règlent dans la section `shazam`.

## Réglages et fichiers locaux

[config/gestures.json](config/gestures.json) associe chaque numéro à un mode dans `modes` et chaque action à un geste dans `bindings`. [settings.py](src/settings.py) vérifie ces valeurs. Appuie sur **R** pour les recharger. Redémarre pour la caméra, la taille initiale et les paramètres du panneau flottant.

- Une pose décrit l’index, le majeur, l’annulaire et l’auriculaire, dans cet ordre. `1` signifie levé, `0` replié et `*` indifférent. Ainsi, `1100` correspond à l’index et au majeur levés.
- `navigation.swap_hands` inverse les rôles si la caméra les attribue à l’envers.
- `mouse.radius` règle le rayon du cercle, `mouse.gain` le suivi direct et `mouse.speed` la vitesse supplémentaire en pixels par seconde.
- `drawing` regroupe la palette BGR, les largeurs et les seuils du pincement.

[paths.py](src/paths.py) situe les dossiers à partir de la racine du projet. Le modèle dans `models/`, les erreurs dans `logs/gesture_feedback.log` et les exports dans `drawings/` restent sur le Mac grâce à [.gitignore](.gitignore). [requirements.txt](requirements.txt) liste les dépendances Python. [src/__init__.py](src/__init__.py) et [tests/__init__.py](tests/__init__.py) identifient les deux paquets Python.

### Ajuster les gestes

| Paramètre | Valeur initiale | Effet |
|---|---|---|
| `tracking.grace` | 0,20 s | Durée de conservation des repères après une perte brève. |
| `navigation.thumb_spread` | 0,63 | Seuil entre quatre et cinq doigts, en longueurs de paume. |
| `mouse.radius` | 0,28 | Rayon de suivi direct en proportion du petit côté du cadre. |
| `mouse.palm_weight` | 0,38 | Part du mouvement de la paume dans le déplacement du pointeur. |
| `mouse.boost_range` | 0,18 | Distance au-delà du rayon pour atteindre la vitesse maximale supplémentaire. |
| `mouse.scroll_slow` et `mouse.scroll_interval` | 0,38 et 0,095 s | Délais entre crans près du centre et au bord. Augmenter pour ralentir. |
| `drawing.pinch_on` et `drawing.pinch_off` | 0,235 et 0,36 | Seuils de fermeture et d’ouverture en longueurs de paume. |
| `drawing.depth_limit` | 0,32 | Écart maximal en profondeur entre pouce et index. |
| `drawing.confirm_frames` | 2 | Nombre d’images nécessaires pour débuter un trait. |
| `cube.double_seconds` | 0,72 s | Intervalle maximal entre les deux pinces. |

Pour la gomme, `drawing.eraser_min` et `drawing.eraser_max` fixent le diamètre en pixels. `drawing.occlusion_seconds` limite la pause en cours de trait. Le sens des bureaux se règle avec `bindings.desktop.invert`. Désactive `window.maximize` pour conserver la taille de fenêtre choisie ou `window.preview` pour masquer la caméra hors du bureau principal.

## Vérifier les changements

Les tests utilisent les mains simulées de [fixtures.py](tests/fixtures.py). Aucun ne demande l’accès à la webcam physique.

| Commande | Ce qu’elle vérifie |
|---|---|
| `.venv/bin/python -m unittest discover -v` | [Modes et gestes](tests/test_studio.py), [bureaux et dessin](tests/test_workspace.py), [suivi et relance](tests/test_continuity.py), [suivi en arrière-plan et reprise caméra](tests/test_background.py). |
| `.venv/bin/python -m tests.window_demo` | [Affichage des six modes](tests/window_demo.py) dans deux tailles de fenêtre. |
| `.venv/bin/python -m tests.startup_demo` | [Démarrage complet](tests/startup_demo.py) de Tk et MediaPipe sur des images simulées. |
| `.venv/bin/python -m tests.preview_demo` | [Panneau flottant](tests/preview_demo.py) avec une image et un déplacement entre bureaux simulés. |
